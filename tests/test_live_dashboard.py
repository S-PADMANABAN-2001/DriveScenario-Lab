import datetime
import base64
import http.client
import importlib.util
import json
import os
import struct
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock
from http.server import HTTPServer

from scripts import build_morning_report
from scripts import live_dashboard
from scripts import evidence_paths


class LiveDashboardTests(unittest.TestCase):
    def test_dashboard_summarizes_real_events_and_interruption(self):
        with tempfile.TemporaryDirectory() as root:
            session = os.path.join(root, "acc-soak-test")
            run = os.path.join(root, "acc-cutin-test")
            baseline = os.path.join(run, "baseline")
            os.makedirs(os.path.join(baseline, "sensors", "camera_front"))
            os.makedirs(os.path.join(baseline, "sensors", "lidar_roof"))
            with open(os.path.join(baseline, "samples.csv"), "w") as f:
                f.write("sim_time_s,gap_m,desired_gap_m,event\n0.1,20,18,\n0.2,15,17,ACC_BRAKE_REQUEST\n")
            with open(os.path.join(baseline, "sensors", "camera_front", "frame_000001.png"), "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\npng-bytes")
            with open(os.path.join(baseline, "sensors", "lidar_roof", "frame_000001.bin"), "wb") as f:
                f.write(struct.pack("<ffff", 10.0, 1.0, 0.0, 0.8))
            os.makedirs(session)
            started = datetime.datetime.now(datetime.timezone.utc).isoformat()
            ended = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=12)).isoformat()
            events = [
                {"event": "start", "utc": started, "duration_hours": 6},
                {"event": "cycle", "index": 1, "status": "passed", "acceptance": "passed", "started_utc": started, "ended_utc": ended, "run_dir": run},
                {"event": "interruption_reported", "observed_utc": ended, "cause": "test interruption"},
            ]
            with open(os.path.join(session, "soak.jsonl"), "w") as f:
                for event in events:
                    f.write(json.dumps(event) + "\n")
            with mock.patch.object(live_dashboard, "RUNS", root):
                result = live_dashboard.status_data()
            self.assertEqual(result["passed_cycles"], 1)
            self.assertEqual(result["stage"], "interrupted")
            self.assertEqual(result["conditions"]["baseline"]["camera_count"], 1)
            self.assertEqual(result["conditions"]["baseline"]["lidar_count"], 1)
            self.assertIn("ACC_BRAKE_REQUEST", result["morning"])

    def test_lidar_endpoint_renders_subsampled_svg(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "scan.bin")
            with open(path, "wb") as f:
                f.write(struct.pack("<ffff", 10.0, 1.0, 0.0, 0.8))
            status, content_type, body = live_dashboard.lidar_response(path)
            self.assertEqual(status, 200)
            self.assertEqual(content_type, "image/svg+xml; charset=utf-8")
            self.assertIn(b"<circle", body)

    def test_morning_report_keeps_interruption_and_does_not_claim_six_hours(self):
        with tempfile.TemporaryDirectory() as session:
            now = datetime.datetime.now(datetime.timezone.utc).isoformat()
            events = [
                {"event": "start", "utc": now, "duration_hours": 6},
                {"event": "interruption_reported", "observed_utc": now, "cause": "operator-reported system hang"},
            ]
            with open(os.path.join(session, "soak.jsonl"), "w") as f:
                for event in events:
                    f.write(json.dumps(event) + "\n")
            report = build_morning_report.build(session)
            self.assertEqual(report["status"], "in_progress")
            self.assertFalse(report["six_hour_work_requirement_met"])
            self.assertTrue(os.path.isfile(os.path.join(session, "morning-report.html")))

    def test_morning_report_marks_six_hours_only_from_recorded_work(self):
        with tempfile.TemporaryDirectory() as root:
            session = os.path.join(root, "acc-soak-test")
            os.makedirs(session)
            now = datetime.datetime.now(datetime.timezone.utc)
            events = [{"event": "start", "utc": now.isoformat(), "duration_hours": 6}]
            run = os.path.join(os.path.dirname(session), "acc-cutin-evidence")
            os.makedirs(run)
            metrics = {"first_brake_event_s": 2.0, "min_positive_gap_m": 8.0, "camera_frames": 12, "lidar_frames": 13}
            with open(os.path.join(run, "acceptance.json"), "w") as f:
                json.dump({"status": "passed"}, f)
            with open(os.path.join(run, "comparison.json"), "w") as f:
                json.dump({"runs": [{"label": "baseline", "metrics": metrics}, {"label": "candidate", "metrics": metrics}]}, f)
            for i in range(3):
                start = now + datetime.timedelta(hours=2 * i)
                end = start + datetime.timedelta(hours=2)
                events.append({"event": "cycle", "index": i + 1, "status": "passed", "started_utc": start.isoformat(), "ended_utc": end.isoformat(), "run_dir": run})
            events.append({"event": "finish", "status": "completed", "utc": (now + datetime.timedelta(hours=6)).isoformat()})
            with open(os.path.join(session, "soak.jsonl"), "w") as f:
                for event in events:
                    f.write(json.dumps(event) + "\n")
            with open(os.path.join(session, "result.json"), "w") as f:
                json.dump({"status": "completed", "started_utc": now.isoformat(), "ended_utc": (now + datetime.timedelta(hours=6)).isoformat(), "duration_hours": 6}, f)
            report = build_morning_report.build(session)
            self.assertTrue(report["six_hour_work_requirement_met"])

    def test_local_http_dashboard_serves_view_and_status(self):
        with tempfile.TemporaryDirectory() as root:
            session = os.path.join(root, "acc-soak-test")
            baseline = os.path.join(root, "acc-cutin-test", "baseline")
            os.makedirs(os.path.join(baseline, "sensors", "camera_front"))
            os.makedirs(os.path.join(baseline, "sensors", "lidar_roof"))
            with open(os.path.join(baseline, "sensors", "camera_front", "frame.png"), "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\npng-bytes")
            with open(os.path.join(baseline, "sensors", "lidar_roof", "frame.bin"), "wb") as f:
                f.write(struct.pack("<ffff", 10.0, 1.0, 0.0, 0.8))
            os.makedirs(session)
            with open(os.path.join(session, "soak.jsonl"), "w") as f:
                f.write(json.dumps({"event": "start", "utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}) + "\n")
            with mock.patch.object(live_dashboard, "RUNS", root):
                server = HTTPServer(("127.0.0.1", 0), live_dashboard.DashboardHandler)
                thread = threading.Thread(target=server.serve_forever)
                thread.daemon = True
                thread.start()
                try:
                    client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=2)
                    client.request("GET", "/")
                    page = client.getresponse()
                    self.assertEqual(page.status, 200)
                    self.assertIn(b"Live scenario room", page.read())
                    client.request("GET", "/api/status")
                    response = client.getresponse()
                    payload = json.loads(response.read().decode("utf-8"))
                    self.assertEqual(response.status, 200)
                    self.assertEqual(payload["session"], "acc-soak-test")
                    client.request("GET", "/frame/camera?condition=baseline")
                    camera = client.getresponse()
                    self.assertEqual(camera.status, 200)
                    frame = json.loads(camera.read().decode('utf-8'))
                    self.assertEqual(frame['type'], 'image/png')
                    self.assertEqual(base64.b64decode(frame['data']), b"\x89PNG\r\n\x1a\npng-bytes")
                    client.request("GET", "/frame/lidar?condition=baseline")
                    lidar = client.getresponse()
                    self.assertEqual(lidar.status, 200)
                    frame = json.loads(lidar.read().decode('utf-8'))
                    self.assertEqual(frame['type'], 'image/svg+xml')
                    self.assertIn(b"<circle", base64.b64decode(frame['data']))
                    client.request("GET", "/frame/camera?condition=invalid")
                    self.assertEqual(client.getresponse().status, 400)
                    client.request("GET", "/not-found")
                    self.assertEqual(client.getresponse().status, 404)
                    client.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(2)

    def test_image_response_handles_missing_files(self):
        status, _content_type, _body = live_dashboard.image_response(None)
        self.assertEqual(status, 404)

    def test_runner_import_uses_configured_run_root_without_carla(self):
        script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "src", "run_carla_acc.py")
        sys.path.insert(0, os.path.dirname(script))
        fake_carla = types.ModuleType("carla")
        try:
            with mock.patch.dict(os.environ, {"DRIVE_SCENARIO_RUNS_ROOT": "G:/NightShift_H/DriveScenario-Lab/runs"}):
                with mock.patch.dict(sys.modules, {"carla": fake_carla}):
                    spec = importlib.util.spec_from_file_location("run_carla_acc_coverage", script)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    self.assertEqual(module.DEFAULT_OUT, os.environ["DRIVE_SCENARIO_RUNS_ROOT"])
        finally:
            sys.path.remove(os.path.dirname(script))


if __name__ == "__main__":
    unittest.main()
