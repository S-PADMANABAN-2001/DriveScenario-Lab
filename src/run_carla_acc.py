"""Small, deterministic CARLA 0.9.11 ACC cut-in proof of concept.

Uses CARLA map/actor ground truth (no camera or perception claim). Python 3.7 compatible.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import threading
import random
import time
import traceback
from datetime import datetime

import carla


ROOT = r"G:\NightShift_H\DriveScenario-Lab"
DEFAULT_OUT = os.path.join(ROOT, "runs")
DT = 0.1
DURATION = 14.0
SENSOR_TICK = 0.5
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 360
EGO_TARGET_KMH = 55.0
LEAD_TARGET_KMH = 15.0
STANDSTILL_M = 4.0
CUT_IN_AT = 0.2
CUT_IN_DURATION = 0.6
WARMUP = 30
BASELINE_GAP = 1.2
CANDIDATE_GAP = 1.8
CAMERA_FOV = 100.0
LIDAR_CHANNELS = 16
LIDAR_RANGE = 50
LIDAR_POINTS_PER_SECOND = 32000
SCENARIO_CONFIG = {}


def speed(actor):
    v = actor.get_velocity()
    return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)


def xyz(loc):
    return {"x": round(loc.x, 3), "y": round(loc.y, 3), "z": round(loc.z, 3)}


def matrix_list(values):
    return [[round(float(v), 8) for v in row] for row in values]


def choose_lanes(world):
    """Find straight spawn with valid same-direction adjacent driving lane."""
    carla_map = world.get_map()
    occupied = [a.get_location() for a in world.get_actors().filter("vehicle.*")]
    for sp in carla_map.get_spawn_points():
        if any(sp.location.distance(p) < 8.0 for p in occupied):
            continue
        wp = carla_map.get_waypoint(sp.location, project_to_road=True, lane_type=carla.LaneType.Driving)
        if not wp or abs(wp.lane_id) == 0:
            continue
        for side in ("left", "right"):
            adj = wp.get_left_lane() if side == "left" else wp.get_right_lane()
            if not adj or adj.lane_type != carla.LaneType.Driving or adj.lane_id * wp.lane_id <= 0:
                continue
            # Check a usable straight segment and retain parallel lane waypoints.
            ego_wps, lead_wps = [], []
            valid = True
            e = wp
            for d in range(0, 101, 5):
                if d > 0:
                    following = e.next(5.0)
                    if not following:
                        valid = False
                        break
                    e = min(following, key=lambda x: abs(((x.transform.rotation.yaw - wp.transform.rotation.yaw + 180) % 360) - 180))
                a = e.get_left_lane() if side == "left" else e.get_right_lane()
                if not a or a.lane_type != carla.LaneType.Driving or a.lane_id * e.lane_id <= 0:
                    valid = False
                    break
                if abs(e.transform.rotation.yaw - wp.transform.rotation.yaw) > 18:
                    valid = False
                    break
                ego_wps.append(e)
                lead_wps.append(a)
            if valid:
                return side, ego_wps, lead_wps
    raise RuntimeError("Could not find a 100 m straight route with a same-direction adjacent lane")


def run_one(client, map_name, gap_s, out_dir, seed):
    os.makedirs(out_dir, exist_ok=True)
    world = client.get_world()
    original = world.get_settings()
    settings = world.get_settings()
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = DT
    # RGB camera data requires CARLA rendering. Keep a very small sensor stream and no display video.
    settings.no_rendering_mode = False
    world.apply_settings(settings)
    actors = []
    started = time.time()
    status = "failed"
    events = []
    sensor_lock = threading.Lock()
    sensor_drained = threading.Condition(sensor_lock)
    sensor_in_flight = 0
    sensor_callbacks_enabled = True
    sensor_stop_requested = False
    sensor_listeners_started = False
    sensor_counts = {"camera_front": 0, "lidar_roof": 0}
    sensor_errors = []
    sensors_root = os.path.join(out_dir, "sensors")
    os.makedirs(os.path.join(sensors_root, "camera_front"), exist_ok=True)
    os.makedirs(os.path.join(sensors_root, "lidar_roof"), exist_ok=True)
    manifest_path = os.path.join(out_dir, "sensor_manifest.jsonl")
    manifest_file = open(manifest_path, "w", buffering=1)
    try:
        random.seed(seed)
        side, ego_route, lead_route = choose_lanes(world)
        # Ego begins at the route start. A kinematic lead begins ahead in its adjacent lane.
        ego_bp = world.get_blueprint_library().filter("vehicle.*model3*")[0]
        ego_bp.set_attribute("role_name", "acc_ego")
        lead_bp = world.get_blueprint_library().filter("vehicle.*model3*")[0]
        lead_bp.set_attribute("role_name", "cut_in_lead")
        ego_tf = ego_route[0].transform
        ego_tf.location.z += 0.3  # map waypoints can sit slightly below the collision-safe spawn height
        ego = world.try_spawn_actor(ego_bp, ego_tf)
        if not ego:
            raise RuntimeError("Ego spawn point occupied; choose another valid route")
        actors.append(ego)
        lead_idx = 9  # 45 m ahead, same station in adjacent lane
        lead_tf = lead_route[lead_idx].transform
        lead_tf.location.z += 0.3
        lead = world.try_spawn_actor(lead_bp, lead_tf)
        if not lead:
            raise RuntimeError("Lead spawn failed at adjacent lane start")
        actors.append(lead)
        lead.set_simulate_physics(False)
        blueprint_library = world.get_blueprint_library()
        camera_bp = blueprint_library.find("sensor.camera.rgb")
        camera_bp.set_attribute("image_size_x", str(CAMERA_WIDTH))
        camera_bp.set_attribute("image_size_y", str(CAMERA_HEIGHT))
        camera_bp.set_attribute("fov", str(CAMERA_FOV))
        camera_bp.set_attribute("sensor_tick", str(SENSOR_TICK))
        camera_tf = carla.Transform(carla.Location(x=1.6, z=1.35), carla.Rotation(pitch=-3.0))
        camera = world.spawn_actor(camera_bp, camera_tf, attach_to=ego)
        actors.append(camera)
        lidar_bp = blueprint_library.find("sensor.lidar.ray_cast")
        lidar_bp.set_attribute("channels", str(LIDAR_CHANNELS))
        lidar_bp.set_attribute("range", str(LIDAR_RANGE))
        lidar_bp.set_attribute("points_per_second", str(LIDAR_POINTS_PER_SECOND))
        lidar_bp.set_attribute("rotation_frequency", str(1.0 / SENSOR_TICK))
        lidar_bp.set_attribute("sensor_tick", str(SENSOR_TICK))
        lidar = world.spawn_actor(lidar_bp, carla.Transform(carla.Location(z=1.8)), attach_to=ego)
        actors.append(lidar)

        def save_sensor(sensor_name, data):
            nonlocal sensor_in_flight
            with sensor_drained:
                if not sensor_callbacks_enabled:
                    return
                sensor_in_flight += 1
            try:
                suffix = ".png" if sensor_name == "camera_front" else ".bin"
                rel = os.path.join("sensors", sensor_name, "frame_%06d%s" % (data.frame, suffix)).replace("\\", "/")
                destination = os.path.join(out_dir, rel.replace("/", os.sep))
                if sensor_name == "camera_front":
                    data.save_to_disk(destination)
                    # Save simulator-truth geometry so a report overlay can be clearly labeled as ground truth.
                    world_to_sensor = matrix_list(camera.get_transform().get_inverse_matrix())
                    vertices = lead.bounding_box.get_world_vertices(lead.get_transform())
                    corners = [xyz(v) for v in vertices]
                    extra = {"world_to_sensor": world_to_sensor, "target_bbox_world_vertices": corners}
                    byte_count = len(data.raw_data)
                else:
                    with open(destination, "wb") as lidar_file:
                        lidar_file.write(data.raw_data)
                    extra = {"point_count": len(data.raw_data) // 16, "point_format": "little-endian float32 x,y,z,intensity"}
                    byte_count = len(data.raw_data)
                record = {"sensor": sensor_name, "frame": int(data.frame), "timestamp_s": round(float(data.timestamp), 4), "file": rel, "byte_count": byte_count}
                record.update(extra)
                with sensor_lock:
                    manifest_file.write(json.dumps(record, sort_keys=True) + "\n")
                    sensor_counts[sensor_name] += 1
            except Exception as exc:
                with sensor_lock:
                    sensor_errors.append("%s frame %s: %s" % (sensor_name, getattr(data, "frame", "?"), exc))
            finally:
                with sensor_drained:
                    sensor_in_flight -= 1
                    sensor_drained.notify_all()

        def stop_and_drain_sensors(timeout):
            nonlocal sensor_callbacks_enabled, sensor_stop_requested
            # Close the callback gate first: already-running callbacks are
            # counted below, while any late queued callback becomes a no-op.
            with sensor_drained:
                sensor_callbacks_enabled = False
                should_stop_sensors = not sensor_stop_requested
                sensor_stop_requested = True
            if should_stop_sensors:
                for sensor_name, sensor in (("camera_front", camera), ("lidar_roof", lidar)):
                    try:
                        sensor.stop()
                    except Exception as exc:
                        with sensor_lock:
                            sensor_errors.append("%s stop: %s" % (sensor_name, exc))
            deadline = time.time() + timeout
            with sensor_drained:
                while sensor_in_flight:
                    remaining = deadline - time.time()
                    if remaining <= 0:
                        raise RuntimeError("Sensor callbacks did not drain within %.1f seconds" % timeout)
                    sensor_drained.wait(remaining)

        sensor_listeners_started = True
        camera.listen(lambda data: save_sensor("camera_front", data))
        lidar.listen(lambda data: save_sensor("lidar_roof", data))
        for _ in range(WARMUP):
            ego.apply_control(carla.VehicleControl(throttle=1.0, gear=1, manual_gear_shift=True))
            world.tick()
        ego.apply_control(carla.VehicleControl(throttle=0.35, gear=1, manual_gear_shift=True))
        samples_path = os.path.join(out_dir, "samples.csv")
        fields = ["carla_frame", "sim_time_s", "ego_x", "ego_y", "lead_x", "lead_y", "in_lane", "gap_m", "ego_speed_mps", "lead_speed_mps", "relative_speed_mps", "headway_s", "desired_gap_m", "throttle", "brake", "event"]
        with open(samples_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for frame in range(int(DURATION / DT)):
                t = frame * DT
                carla_frame = world.get_snapshot().frame + 1
                # Target moves down its adjacent-lane route, then smoothly cuts into ego lane.
                progress = max(0.0, min(1.0, (t - CUT_IN_AT) / CUT_IN_DURATION))
                smooth = progress * progress * (3 - 2 * progress)
                idx_float = 9 + t * (LEAD_TARGET_KMH / 3.6) / 5.0
                idx = min(len(ego_route) - 1, int(idx_float))
                frac = idx_float - int(idx_float)
                idx2 = min(idx + 1, len(ego_route) - 1)
                ae, al = lead_route[idx], lead_route[idx2]
                # keep lead waypoint at matching station; interpolate lateral offset to ego lane
                base = ae.transform
                target_e = ego_route[idx]
                target_loc = carla.Location(
                    x=base.location.x * (1 - smooth) + target_e.transform.location.x * smooth,
                    y=base.location.y * (1 - smooth) + target_e.transform.location.y * smooth,
                    z=base.location.z * (1 - smooth) + target_e.transform.location.z * smooth)
                yaw_delta = ((target_e.transform.rotation.yaw - base.rotation.yaw + 180) % 360) - 180
                target_rot = carla.Rotation(pitch=base.rotation.pitch, yaw=base.rotation.yaw + yaw_delta * smooth, roll=0)
                lead_tf = carla.Transform(target_loc, target_rot)
                lead.set_transform(lead_tf)
                ego_v = speed(ego)
                # Compute gap along route axis; lateral occupancy is explicit event truth.
                ewp = world.get_map().get_waypoint(ego.get_location(), project_to_road=True, lane_type=carla.LaneType.Driving)
                lwp = world.get_map().get_waypoint(lead.get_location(), project_to_road=True, lane_type=carla.LaneType.Driving)
                ego_loc, lead_loc = ego.get_location(), lead.get_location()
                forward = ego.get_transform().get_forward_vector()
                gap = (lead_loc.x - ego_loc.x) * forward.x + (lead_loc.y - ego_loc.y) * forward.y
                lateral_offset = abs((lead_loc.x - ego_loc.x) * forward.y - (lead_loc.y - ego_loc.y) * forward.x)
                # Lane occupancy from CARLA actor geometry; robust across junction road-id changes.
                in_lane = bool(ewp and lwp and lateral_offset < 1.8 and gap > 0)
                lead_speed = LEAD_TARGET_KMH / 3.6
                rel_speed = ego_v - lead_speed
                headway = gap / max(ego_v, 0.1) if in_lane and gap > 0 else None
                desired_gap = STANDSTILL_M + gap_s * ego_v
                throttle = 0.0
                brake = 0.0
                event = ""
                if t < CUT_IN_AT:
                    speed_error = EGO_TARGET_KMH / 3.6 - ego_v
                    throttle = max(0.0, min(0.45, 0.18 + 0.10 * speed_error))
                elif in_lane and gap > 0:
                    if gap < desired_gap:
                        # transparent POC proportional deceleration request, capped at 4 m/s^2
                        decel = min(4.0, max(0.0, 0.22 * (desired_gap - gap) + max(0.0, rel_speed) * 0.7))
                        brake = min(0.8, decel / 6.0)
                        event = "ACC_BRAKE_REQUEST"
                    else:
                        # Maintain the set speed until the measured gap reaches the configured buffer.
                        speed_error = EGO_TARGET_KMH / 3.6 - ego_v
                        if speed_error < -0.5:
                            brake = min(0.55, -speed_error / 12.0)
                        else:
                            throttle = max(0.0, min(0.45, 0.18 + 0.10 * speed_error))
                else:
                    # Before lane entry, the ego is in free driving and tracks its configured speed.
                    speed_goal = EGO_TARGET_KMH / 3.6 if not in_lane else lead_speed
                    speed_error = speed_goal - ego_v
                    if speed_error < -0.5:
                        brake = min(0.55, -speed_error / 12.0)
                    else:
                        throttle = max(0.0, min(0.45, 0.18 + 0.10 * speed_error))
                ego.apply_control(carla.VehicleControl(throttle=throttle, brake=brake, gear=1, manual_gear_shift=True))
                if event and (not events or events[-1]["name"] != event):
                    events.append({"sim_time_s": round(t, 3), "name": event, "gap_m": round(gap, 3), "desired_gap_m": round(desired_gap, 3)})
                writer.writerow({"carla_frame": carla_frame, "sim_time_s": round(t, 3), "ego_x": round(ego_loc.x, 3), "ego_y": round(ego_loc.y, 3), "lead_x": round(lead_loc.x, 3), "lead_y": round(lead_loc.y, 3), "in_lane": int(in_lane), "gap_m": round(gap, 3), "ego_speed_mps": round(ego_v, 3), "lead_speed_mps": round(lead_speed, 3), "relative_speed_mps": round(rel_speed, 3), "headway_s": "" if headway is None else round(headway, 3), "desired_gap_m": round(desired_gap, 3), "throttle": round(throttle, 3), "brake": round(brake, 3), "event": event})
                world.tick()
        status = "completed"
        # Metrics computed solely from saved raw CARLA trace.
        rows = list(csv.DictReader(open(samples_path, newline="")))
        occupied = [r for r in rows if r["in_lane"] == "1" and float(r["gap_m"]) > 0]
        min_gap = min((float(r["gap_m"]) for r in occupied), default=None)
        min_headway = min((float(r["headway_s"]) for r in occupied if r["headway_s"]), default=None)
        max_brake = max((float(r["brake"]) for r in rows), default=0)
        first, last = rows[0], rows[-1]
        ego_displacement = math.sqrt((float(last["ego_x"]) - float(first["ego_x"])) ** 2 + (float(last["ego_y"]) - float(first["ego_y"])) ** 2)
        deadline = time.time() + 8.0
        expected_sensor_frames = int(DURATION / SENSOR_TICK)
        while time.time() < deadline:
            with sensor_lock:
                enough_frames = min(sensor_counts.values()) >= max(4, expected_sensor_frames // 2)
            if enough_frames:
                break
            time.sleep(0.05)
        stop_and_drain_sensors(10.0)
        with sensor_lock:
            final_counts = dict(sensor_counts)
            final_errors = list(sensor_errors)
            manifest_file.flush()
        metrics = {"source": "derived from samples.csv", "sample_count": len(rows), "in_lane_samples": len(occupied), "ego_displacement_m": round(ego_displacement, 3), "camera_frames": final_counts["camera_front"], "lidar_frames": final_counts["lidar_roof"], "sensor_error_count": len(final_errors), "min_positive_gap_m": min_gap, "min_time_headway_s": min_headway, "max_brake_command_0_1": max_brake, "first_brake_event_s": events[0]["sim_time_s"] if events else None}
        with open(os.path.join(out_dir, "metrics.json"), "w") as f:
            json.dump(metrics, f, indent=2)
        with open(os.path.join(out_dir, "events.json"), "w") as f:
            json.dump(events, f, indent=2)
        cfg = {"scenario_id": SCENARIO_CONFIG.get("id"), "source": SCENARIO_CONFIG.get("source"), "scenario": "same-direction adjacent-lane cut-in", "control": "longitudinal ego uses CARLA physics; target trajectory is kinematic CARLA actor ground truth", "candidate_time_gap_s": gap_s, "standstill_gap_m": STANDSTILL_M, "ego_speed_target_kmh": EGO_TARGET_KMH, "lead_speed_kmh": LEAD_TARGET_KMH, "cut_in_start_s": CUT_IN_AT, "cut_in_duration_s": CUT_IN_DURATION, "fixed_delta_s": DT, "duration_s": DURATION, "random_seed": seed, "sensor_capture": {"camera_front": {"type": "sensor.camera.rgb", "width": CAMERA_WIDTH, "height": CAMERA_HEIGHT, "fov_deg": CAMERA_FOV, "sensor_tick_s": SENSOR_TICK}, "lidar_roof": {"type": "sensor.lidar.ray_cast", "channels": LIDAR_CHANNELS, "range_m": LIDAR_RANGE, "points_per_second": LIDAR_POINTS_PER_SECOND, "sensor_tick_s": SENSOR_TICK}}, "assessment": "POC parameters only; not OEM or regulatory limits"}
        with open(os.path.join(out_dir, "scenario.json"), "w") as f:
            json.dump(cfg, f, indent=2)
        meta = {"status": status, "started_utc": datetime.utcnow().isoformat() + "Z", "map": map_name, "carla_server_version": str(client.get_server_version()), "carla_client_version": str(client.get_client_version()), "python": "3.7.9", "mode": "synchronous, fixed-step, low-resolution RGB and LiDAR sensors", "route_adjacent_side": side, "elapsed_wall_s": round(time.time() - started, 2), "sensor_errors": final_errors, "evidence_scope": "CARLA RGB/LiDAR sensor samples plus map/actor ground truth; ego uses VehicleControl; ground-truth target boxes are annotations, not perception results"}
        with open(os.path.join(out_dir, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
        return {"dir": out_dir, "metrics": metrics, "events": events, "meta": meta}
    finally:
        sensors_stopped_and_drained = not sensor_listeners_started
        if sensor_listeners_started:
            try:
                stop_and_drain_sensors(10.0)
                sensors_stopped_and_drained = True
            except Exception:
                pass
        if sensors_stopped_and_drained:
            for actor in reversed(actors):
                try:
                    actor.destroy()
                except Exception:
                    pass
            try:
                manifest_file.close()
            except Exception:
                pass
            try:
                world.apply_settings(original)
            except Exception:
                with open(os.path.join(out_dir, "cleanup-error.log"), "w") as cleanup_file:
                    cleanup_file.write(traceback.format_exc())
        else:
            with open(os.path.join(out_dir, "cleanup-error.log"), "w") as cleanup_file:
                cleanup_file.write("Sensor callbacks remained active after the bounded drain timeout; actors, manifest, and world settings were left untouched to avoid racing a live callback.\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=2000)
    p.add_argument("--out", default=DEFAULT_OUT)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--scenario-config", default=os.path.join(ROOT, "data", "scenarios", "acc_cutin_v1.json"))
    a = p.parse_args()
    global SCENARIO_CONFIG, DT, DURATION, SENSOR_TICK, CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FOV, LIDAR_CHANNELS, LIDAR_RANGE, LIDAR_POINTS_PER_SECOND, EGO_TARGET_KMH, LEAD_TARGET_KMH, STANDSTILL_M, CUT_IN_AT, CUT_IN_DURATION, BASELINE_GAP, CANDIDATE_GAP
    with open(a.scenario_config, "r", encoding="utf-8-sig") as config_file:
        SCENARIO_CONFIG = json.load(config_file)
    sim = SCENARIO_CONFIG["simulator"]
    case = SCENARIO_CONFIG["scenario"]
    sensors = SCENARIO_CONFIG["sensors"]
    DT = float(sim["fixed_delta_s"]); DURATION = float(sim["duration_s"])
    SENSOR_TICK = float(sensors["front_camera"]["sensor_tick_s"])
    CAMERA_WIDTH = int(sensors["front_camera"]["width"]); CAMERA_HEIGHT = int(sensors["front_camera"]["height"])
    CAMERA_FOV = float(sensors["front_camera"]["fov_deg"])
    LIDAR_CHANNELS = int(sensors["roof_lidar"]["channels"]); LIDAR_RANGE = float(sensors["roof_lidar"]["range_m"])
    LIDAR_POINTS_PER_SECOND = int(sensors["roof_lidar"]["points_per_second"])
    EGO_TARGET_KMH = float(case["ego_target_speed_kmh"]); LEAD_TARGET_KMH = float(case["lead_speed_kmh"])
    STANDSTILL_M = float(case["standstill_gap_m"]); CUT_IN_AT = float(case["cut_in_start_s"])
    CUT_IN_DURATION = float(case["cut_in_duration_s"])
    BASELINE_GAP = float(case["baseline_time_gap_s"]); CANDIDATE_GAP = float(case["candidate_time_gap_s"])
    a.seed = int(sim["seed"] if a.seed is None else a.seed)
    run_id = datetime.utcnow().strftime("acc-cutin-%Y%m%dT%H%M%SZ")
    root = os.path.join(a.out, run_id)
    os.makedirs(root, exist_ok=True)
    log = open(os.path.join(root, "run.log"), "w", buffering=1)
    print("run_id=" + run_id, file=log)
    try:
        client = carla.Client(a.host, a.port)
        client.set_timeout(30.0)
        client.get_world()
        map_name = client.get_world().get_map().name
        if str(sim.get("map", "Town03")) not in map_name: raise RuntimeError("Connected CARLA map does not match configured map: " + map_name)
        results = []
        for label, gap in (("baseline", BASELINE_GAP), ("candidate", CANDIDATE_GAP)):
            out = os.path.join(root, label)
            print("START " + label + " gap_s=" + str(gap), file=log)
            try:
                result = run_one(client, map_name, gap, out, a.seed)
                results.append({"label": label, "time_gap_s": gap, "metrics": result["metrics"], "events": result["events"]})
                print("DONE " + label + " " + json.dumps(result["metrics"]), file=log)
            except Exception:
                err = traceback.format_exc()
                with open(os.path.join(out, "error.log"), "w") as ef:
                    ef.write(err)
                print("FAIL " + label + "\n" + err, file=log)
                raise
        baseline = results[0]["metrics"]
        candidate = results[1]["metrics"]
        both_braked = baseline["first_brake_event_s"] is not None and candidate["first_brake_event_s"] is not None
        both_gaps = baseline["min_positive_gap_m"] is not None and candidate["min_positive_gap_m"] is not None
        checks = {
            "both_runs_have_140_samples": baseline["sample_count"] == 140 and candidate["sample_count"] == 140,
            "ego_moved_in_both_runs": baseline["ego_displacement_m"] > 2 and candidate["ego_displacement_m"] > 2,
            "cut_in_entered_lane_in_both_runs": baseline["in_lane_samples"] > 0 and candidate["in_lane_samples"] > 0,
            "camera_captured_in_both_runs": baseline["camera_frames"] >= 10 and candidate["camera_frames"] >= 10,
            "lidar_captured_in_both_runs": baseline["lidar_frames"] >= 10 and candidate["lidar_frames"] >= 10,
            "sensor_callbacks_had_no_errors": baseline["sensor_error_count"] == 0 and candidate["sensor_error_count"] == 0,
            "brake_requested_in_both_runs": baseline["first_brake_event_s"] is not None and candidate["first_brake_event_s"] is not None,
            "candidate_requested_braking_earlier": both_braked and candidate["first_brake_event_s"] < baseline["first_brake_event_s"],
            "candidate_kept_larger_minimum_gap": both_gaps and candidate["min_positive_gap_m"] > baseline["min_positive_gap_m"]
        }
        with open(os.path.join(root, "acceptance.json"), "w") as f:
            json.dump({"status": "passed" if all(checks.values()) else "failed", "checks": checks, "scope": "scenario/pipeline acceptance only; not a safety assessment"}, f, indent=2)
        if not all(checks.values()):
            raise RuntimeError("ACC scenario acceptance failed; see acceptance.json and raw traces")
        summary = {"run_id": run_id, "map": map_name, "runs": results, "caveat": "Repeatable CARLA proof of concept using ground-truth actor state. Controller and cut-in parameters are illustrative, not an OEM design or safety claim."}
        with open(os.path.join(root, "comparison.json"), "w") as f:
            json.dump(summary, f, indent=2)
        print("COMPLETE " + run_id, file=log)
        print(json.dumps(summary, indent=2))
    except Exception:
        log.write("TOP_LEVEL_FAILURE\n" + traceback.format_exc())
        raise
    finally:
        log.close()


if __name__ == "__main__":
    main()
