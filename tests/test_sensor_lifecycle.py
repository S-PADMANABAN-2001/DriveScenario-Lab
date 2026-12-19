import os
import tempfile
import io
import json
import threading
import time
import unittest
from unittest import mock

from src.sensor_lifecycle import (SensorCapture, cleanup_sensor_capture,
                                  resolve_output_path, save_sensor_data)


class FakeSensor(object):
    def __init__(self, stop_error=None):
        self.callback = None
        self.stops = 0
        self.stop_error = stop_error

    def listen(self, callback):
        self.callback = callback

    def stop(self):
        self.stops += 1
        if self.stop_error:
            raise self.stop_error


class FakeActor(object):
    def __init__(self):
        self.destroyed = False

    def destroy(self):
        self.destroyed = True


class FakeWorld(object):
    def __init__(self, fail=False):
        self.restored = False
        self.fail = fail

    def apply_settings(self, _settings):
        if self.fail:
            raise RuntimeError("restore failed")
        self.restored = True


class FakeLocation(object):
    x, y, z = 1.25, 2.5, 3.75


class FakeCamera(object):
    def get_transform(self):
        return self

    def get_inverse_matrix(self):
        return [[1, 0], [0, 1]]


class FakeLead(object):
    bounding_box = None

    def __init__(self):
        self.bounding_box = self

    def get_world_vertices(self, _transform):
        return [FakeLocation()]

    def get_transform(self):
        return self


class SensorLifecycleTests(unittest.TestCase):
    def test_start_save_and_idempotent_stop(self):
        sensor = FakeSensor()
        saved = []
        capture = SensorCapture((("camera", sensor),), lambda name, data: saved.append((name, data)))
        capture.start()
        sensor.callback(type("Frame", (), {"frame": 1})())
        capture.stop_and_drain(0.1)
        capture.stop_and_drain(0.1)
        counts, errors = capture.snapshot()
        self.assertTrue(capture.listeners_started)
        self.assertEqual(saved[0][0], "camera")
        self.assertEqual(counts["camera"], 1)
        self.assertEqual(errors, [])
        self.assertEqual(sensor.stops, 1)

    def test_late_callback_is_ignored(self):
        sensor = FakeSensor()
        saved = []
        capture = SensorCapture((("lidar", sensor),), lambda name, data: saved.append(data))
        capture.start()
        capture.stop_and_drain(0.1)
        sensor.callback(object())
        self.assertEqual(saved, [])
        self.assertEqual(capture.snapshot()[0]["lidar"], 0)

    def test_drain_waits_for_callback_writer(self):
        sensor = FakeSensor()
        entered = threading.Event()
        release = threading.Event()

        def writer(_name, _data):
            entered.set()
            release.wait(1)

        capture = SensorCapture((("camera", sensor),), writer)
        capture.start()
        callback_thread = threading.Thread(target=sensor.callback, args=(object(),))
        callback_thread.start()
        self.assertTrue(entered.wait(0.2))
        drain_done = threading.Event()
        drain_thread = threading.Thread(target=lambda: (capture.stop_and_drain(1), drain_done.set()))
        drain_thread.start()
        time.sleep(0.02)
        self.assertFalse(drain_done.is_set())
        release.set()
        callback_thread.join(1)
        drain_thread.join(1)
        self.assertTrue(drain_done.is_set())
        self.assertEqual(capture.snapshot()[0]["camera"], 1)

    def test_records_writer_and_stop_errors(self):
        sensor = FakeSensor(RuntimeError("stop failed"))

        def writer(_name, _data):
            raise IOError("write failed")

        capture = SensorCapture((("camera", sensor),), writer)
        capture.start()
        sensor.callback(type("Frame", (), {"frame": 7})())
        capture.stop_and_drain(0.1)
        self.assertEqual(capture.snapshot()[1], ["camera frame 7: write failed", "camera stop: stop failed"])

    def test_output_path_stays_inside_run_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            target = resolve_output_path(directory, "cleanup-error.log")
            self.assertEqual(os.path.dirname(target), os.path.realpath(directory))
            with self.assertRaises(ValueError):
                resolve_output_path(directory, "../outside.log")
            with self.assertRaises(ValueError):
                resolve_output_path(directory, os.path.abspath("outside.log"))
            with mock.patch("src.sensor_lifecycle.os.path.commonpath", side_effect=ValueError("different drives")):
                with self.assertRaises(ValueError):
                    resolve_output_path(directory, "inside.log")

    def test_saves_camera_and_lidar_frames_with_manifest(self):
        class CameraFrame(object):
            frame, timestamp, raw_data = 8, 1.23456, b"image"

            def save_to_disk(self, filename):
                with open(filename, "wb") as output:
                    output.write(self.raw_data)

        class LidarFrame(object):
            frame, timestamp, raw_data = 9, 2.0, b"x" * 32

        with tempfile.TemporaryDirectory() as directory:
            os.makedirs(os.path.join(directory, "sensors", "camera_front"))
            os.makedirs(os.path.join(directory, "sensors", "lidar_roof"))
            manifest = io.StringIO()
            save_sensor_data("camera_front", CameraFrame(), directory, manifest, FakeCamera(), FakeLead())
            save_sensor_data("lidar_roof", LidarFrame(), directory, manifest, None, None)
            records = [json.loads(line) for line in manifest.getvalue().splitlines()]
            self.assertEqual(records[0]["target_bbox_world_vertices"][0]["x"], 1.25)
            self.assertEqual(records[1]["point_count"], 2)
            self.assertTrue(os.path.isfile(os.path.join(directory, "sensors", "camera_front", "frame_000008.png")))

    def test_cleanup_restores_and_destroys_after_drain(self):
        actor = FakeActor()
        world = FakeWorld()
        manifest = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            cleanup_sensor_capture(None, [actor], manifest, world, object(), directory)
        self.assertTrue(actor.destroyed)
        self.assertTrue(manifest.closed)
        self.assertTrue(world.restored)

    def test_cleanup_records_restore_error_safely(self):
        world = FakeWorld(fail=True)
        with tempfile.TemporaryDirectory() as directory:
            cleanup_sensor_capture(None, [], io.StringIO(), world, object(), directory)
            with open(os.path.join(directory, "cleanup-error.log"), "r") as error_file:
                self.assertIn("restore failed", error_file.read())

    def test_cleanup_timeout_preserves_live_callback_resources(self):
        class TimedOutCapture(object):
            listeners_started = True

            def stop_and_drain(self, _timeout):
                raise RuntimeError("still running")

        actor = FakeActor()
        world = FakeWorld()
        manifest = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            cleanup_sensor_capture(TimedOutCapture(), [actor], manifest, world, object(), directory)
            with open(os.path.join(directory, "cleanup-error.log"), "r") as error_file:
                self.assertIn("remained active", error_file.read())
        self.assertFalse(actor.destroyed)
        self.assertFalse(manifest.closed)
        self.assertFalse(world.restored)


if __name__ == "__main__":
    unittest.main()
