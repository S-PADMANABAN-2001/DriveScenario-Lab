"""Small, deterministic CARLA 0.9.11 ACC cut-in proof of concept.

Uses CARLA map/actor ground truth (no camera or perception claim). Python 3.7 compatible.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import random
import time
import traceback
from datetime import datetime

import carla


ROOT = r"G:\NightShift_H\ODD-Sentinel"
DEFAULT_OUT = os.path.join(ROOT, "runs")
DT = 0.1
DURATION = 14.0
EGO_TARGET_KMH = 55.0
LEAD_TARGET_KMH = 15.0
STANDSTILL_M = 4.0
CUT_IN_AT = 0.2
CUT_IN_DURATION = 0.6
WARMUP = 30


def speed(actor):
    v = actor.get_velocity()
    return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)


def xyz(loc):
    return {"x": round(loc.x, 3), "y": round(loc.y, 3), "z": round(loc.z, 3)}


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
    settings.no_rendering_mode = True
    world.apply_settings(settings)
    actors = []
    started = time.time()
    status = "failed"
    events = []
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
        for _ in range(WARMUP):
            ego.apply_control(carla.VehicleControl(throttle=1.0, gear=1, manual_gear_shift=True))
            world.tick()
        ego.apply_control(carla.VehicleControl(throttle=0.35, gear=1, manual_gear_shift=True))
        samples_path = os.path.join(out_dir, "samples.csv")
        fields = ["sim_time_s", "ego_x", "ego_y", "lead_x", "lead_y", "in_lane", "gap_m", "ego_speed_mps", "lead_speed_mps", "relative_speed_mps", "headway_s", "desired_gap_m", "throttle", "brake", "event"]
        with open(samples_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for frame in range(int(DURATION / DT)):
                t = frame * DT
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
                writer.writerow({"sim_time_s": round(t, 3), "ego_x": round(ego_loc.x, 3), "ego_y": round(ego_loc.y, 3), "lead_x": round(lead_loc.x, 3), "lead_y": round(lead_loc.y, 3), "in_lane": int(in_lane), "gap_m": round(gap, 3), "ego_speed_mps": round(ego_v, 3), "lead_speed_mps": round(lead_speed, 3), "relative_speed_mps": round(rel_speed, 3), "headway_s": "" if headway is None else round(headway, 3), "desired_gap_m": round(desired_gap, 3), "throttle": round(throttle, 3), "brake": round(brake, 3), "event": event})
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
        metrics = {"source": "derived from samples.csv", "sample_count": len(rows), "in_lane_samples": len(occupied), "ego_displacement_m": round(ego_displacement, 3), "min_positive_gap_m": min_gap, "min_time_headway_s": min_headway, "max_brake_command_0_1": max_brake, "first_brake_event_s": events[0]["sim_time_s"] if events else None}
        with open(os.path.join(out_dir, "metrics.json"), "w") as f:
            json.dump(metrics, f, indent=2)
        with open(os.path.join(out_dir, "events.json"), "w") as f:
            json.dump(events, f, indent=2)
        cfg = {"scenario": "same-direction adjacent-lane cut-in", "control": "longitudinal ego uses CARLA physics; target trajectory is kinematic CARLA actor ground truth", "candidate_time_gap_s": gap_s, "standstill_gap_m": STANDSTILL_M, "ego_speed_target_kmh": EGO_TARGET_KMH, "lead_speed_kmh": LEAD_TARGET_KMH, "cut_in_start_s": CUT_IN_AT, "cut_in_duration_s": CUT_IN_DURATION, "fixed_delta_s": DT, "duration_s": DURATION, "random_seed": seed, "assessment": "POC parameters only; not OEM or regulatory limits"}
        with open(os.path.join(out_dir, "scenario.json"), "w") as f:
            json.dump(cfg, f, indent=2)
        meta = {"status": status, "started_utc": datetime.utcnow().isoformat() + "Z", "map": map_name, "carla_server_version": str(client.get_server_version()), "carla_client_version": str(client.get_client_version()), "python": "3.7.9", "mode": "synchronous, fixed-step, no-rendering, no sensors", "route_adjacent_side": side, "elapsed_wall_s": round(time.time() - started, 2), "evidence_scope": "CARLA map/actor ground truth; longitudinal ego VehicleControl; no perception validation"}
        with open(os.path.join(out_dir, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
        return {"dir": out_dir, "metrics": metrics, "events": events, "meta": meta}
    finally:
        for actor in reversed(actors):
            try:
                actor.destroy()
            except Exception:
                pass
        world.apply_settings(original)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=2000)
    p.add_argument("--out", default=DEFAULT_OUT)
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()
    run_id = datetime.utcnow().strftime("acc-cutin-%Y%m%dT%H%M%SZ")
    root = os.path.join(a.out, run_id)
    os.makedirs(root, exist_ok=True)
    log = open(os.path.join(root, "run.log"), "w", buffering=1)
    print("run_id=" + run_id, file=log)
    try:
        client = carla.Client(a.host, a.port)
        client.set_timeout(10.0)
        client.get_world()
        map_name = client.get_world().get_map().name
        results = []
        for label, gap in (("baseline", 1.2), ("candidate", 1.8)):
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
