"""Thread-safe lifecycle helpers for CARLA sensor output callbacks."""
import os
import json
import threading
import time
import traceback


def resolve_output_path(base_dir, relative_path):
    """Resolve a relative output filename and reject paths outside its run folder."""
    if os.path.isabs(relative_path):
        raise ValueError("Output filename must be relative to the run directory")
    base = os.path.realpath(base_dir)
    destination = os.path.realpath(os.path.join(base, relative_path))
    try:
        common = os.path.commonpath((base, destination))
    except ValueError:
        raise ValueError("Output filename must stay inside the run directory")
    if common != base:
        raise ValueError("Output filename must stay inside the run directory")
    return destination


def save_sensor_data(sensor_name, data, out_dir, manifest_file, camera, lead):
    """Save one sensor frame and its explicitly labeled simulator annotations."""
    suffix = ".png" if sensor_name == "camera_front" else ".bin"
    relative = os.path.join("sensors", sensor_name, "frame_%06d%s" % (data.frame, suffix)).replace("\\", "/")
    destination = resolve_output_path(out_dir, relative.replace("/", os.sep))
    if sensor_name == "camera_front":
        data.save_to_disk(destination)
        transform = camera.get_transform().get_inverse_matrix()
        world_to_sensor = [[round(float(value), 8) for value in row] for row in transform]
        vertices = lead.bounding_box.get_world_vertices(lead.get_transform())
        corners = [{"x": round(v.x, 3), "y": round(v.y, 3), "z": round(v.z, 3)} for v in vertices]
        extra = {"world_to_sensor": world_to_sensor, "target_bbox_world_vertices": corners}
        byte_count = len(data.raw_data)
    else:
        with open(destination, "wb") as lidar_file:
            lidar_file.write(data.raw_data)
        extra = {"point_count": len(data.raw_data) // 16, "point_format": "little-endian float32 x,y,z,intensity"}
        byte_count = len(data.raw_data)
    record = {"sensor": sensor_name, "frame": int(data.frame), "timestamp_s": round(float(data.timestamp), 4), "file": relative, "byte_count": byte_count}
    record.update(extra)
    manifest_file.write(json.dumps(record, sort_keys=True) + "\n")


def cleanup_sensor_capture(sensor_capture, actors, manifest_file, world, original_settings, out_dir):
    """Drain callbacks before destroying their actors, closing files, or restoring the world."""
    drained = sensor_capture is None or not sensor_capture.listeners_started
    if sensor_capture is not None and sensor_capture.listeners_started:
        try:
            sensor_capture.stop_and_drain(10.0)
            drained = True
        except Exception:
            pass
    if drained:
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
            world.apply_settings(original_settings)
        except Exception:
            with open(resolve_output_path(out_dir, "cleanup-error.log"), "w") as cleanup_file:
                cleanup_file.write(traceback.format_exc())
    else:
        with open(resolve_output_path(out_dir, "cleanup-error.log"), "w") as cleanup_file:
            cleanup_file.write("Sensor callbacks remained active after the bounded drain timeout; actors, manifest, and world settings were left untouched to avoid racing a live callback.\n")


class SensorCapture(object):
    """Start sensors, account for callbacks, and stop only after writers drain."""

    def __init__(self, sensors, writer):
        self._sensors = tuple(sensors)
        self._writer = writer
        self._condition = threading.Condition()
        self._in_flight = 0
        self._enabled = True
        self._stop_requested = False
        self._listeners_started = False
        self._counts = dict((name, 0) for name, _sensor in self._sensors)
        self._errors = []

    @property
    def listeners_started(self):
        return self._listeners_started

    def start(self):
        self._listeners_started = True
        for name, sensor in self._sensors:
            sensor.listen(lambda data, sensor_name=name: self._save(sensor_name, data))

    def _save(self, name, data):
        with self._condition:
            if not self._enabled:
                return
            self._in_flight += 1
        try:
            self._writer(name, data)
            with self._condition:
                self._counts[name] += 1
        except Exception as exc:
            with self._condition:
                self._errors.append("%s frame %s: %s" % (name, getattr(data, "frame", "?"), exc))
        finally:
            with self._condition:
                self._in_flight -= 1
                self._condition.notify_all()

    def stop_and_drain(self, timeout):
        with self._condition:
            self._enabled = False
            should_stop = not self._stop_requested
            self._stop_requested = True
        if should_stop:
            for name, sensor in self._sensors:
                try:
                    sensor.stop()
                except Exception as exc:
                    with self._condition:
                        self._errors.append("%s stop: %s" % (name, exc))
        deadline = time.time() + timeout
        with self._condition:
            while self._in_flight:
                remaining = deadline - time.time()
                if remaining <= 0:
                    raise RuntimeError("Sensor callbacks did not drain within %.1f seconds" % timeout)
                self._condition.wait(remaining)

    def snapshot(self):
        with self._condition:
            return dict(self._counts), list(self._errors)
