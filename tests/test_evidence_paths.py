import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

from scripts import build_morning_report as report
from scripts import evidence_paths as paths
from scripts import live_dashboard as dashboard


class EvidencePathTests(unittest.TestCase):
    def test_child_directory_rejects_untrusted_names(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(os.path.normcase(paths.child_directory(root, 'acc-soak-123', 'acc-soak-')), os.path.normcase(os.path.realpath(os.path.join(root, 'acc-soak-123'))))
            for name in (None, '../acc-soak-x', 'acc-soak-../x', 'acc-soak-x\\y', 'acc-soak-ä'):
                with self.assertRaises(ValueError):
                    paths.child_directory(root, name, 'acc-soak-')

    def test_time_parses_windows_and_utc_timestamps(self):
        a = paths.parse_time('2026-12-19T01:06:21.6635934Z')
        b = paths.parse_time('2026-12-19T01:06:21Z')
        self.assertEqual(a.microsecond, 663593)
        self.assertEqual(b.utcoffset(), datetime.timedelta(0))
        self.assertEqual(paths.parse_time('2026-12-19T01:06:21.12+01:00').microsecond, 120000)

    def test_missing_and_malformed_files_are_ignored(self):
        with tempfile.TemporaryDirectory() as root:
            missing = os.path.join(root, 'missing')
            self.assertEqual(report.read_json(missing), {})
            self.assertEqual(report.read_log(missing), [])
            self.assertEqual(dashboard.read_json(missing), {})
            self.assertEqual(dashboard.read_events(missing), [])
            with open(missing, 'w') as f:
                f.write('invalid\n{"event":"start"}\n')
            self.assertEqual(report.read_json(missing), {})
            self.assertEqual(dashboard.read_json(missing), {})
            self.assertEqual(report.read_log(missing), [{'event': 'start'}])
            self.assertEqual(dashboard.read_events(missing), [{'event': 'start'}])
            self.assertEqual(report.duration(None, None), 0)

    def test_invalid_frame_is_not_served_as_html(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, 'frame.png')
            with open(path, 'wb') as f:
                f.write(b'<script>alert(1)</script>')
            self.assertEqual(dashboard.image_response(path)[0], 404)

    def test_json_response_escapes_html_without_changing_data(self):
        value = {'message': '<script> & text'}
        payload = dashboard.json_bytes(value)
        self.assertNotIn(b'<', payload)
        self.assertNotIn(b'&', payload)
        self.assertEqual(json.loads(payload.decode('utf-8')), value)

    def test_dashboard_without_runs_and_with_cooldown(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(dashboard, 'RUNS', root):
            self.assertEqual(dashboard.status_data()['stage'], 'idle')
            session = os.path.join(root, 'acc-soak-test')
            os.makedirs(session)
            with open(os.path.join(session, 'soak.jsonl'), 'w') as f:
                f.write('{"event":"start","utc":"2026-12-19T01:00:00Z"}\n')
                f.write('{"event":"cooldown_start","reason":"scheduled_cooldown"}\n')
            data = dashboard.status_data()
            self.assertEqual(data['stage'], 'cooldown')
            self.assertIn('Cooling break', data['events'][-1]['message'])

    def test_report_ignores_paths_outside_run_directory(self):
        with tempfile.TemporaryDirectory() as root:
            session = os.path.join(root, 'acc-soak-test')
            os.makedirs(session)
            with open(os.path.join(session, 'soak.jsonl'), 'w') as f:
                f.write('{"event":"cycle","status":"passed","run_dir":"../../private.json"}\n')
            result = report.build(session)
            self.assertIsNone(result['latest_complete_run'])

    def test_stale_heartbeat_is_not_reported_as_live(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(dashboard, 'RUNS', root):
            session = os.path.join(root, 'acc-soak-test')
            os.makedirs(session)
            with open(os.path.join(session, 'soak.jsonl'), 'w') as f:
                f.write('{"event":"cycle_start","utc":"2020-01-01T00:00:00Z"}\n')
            data = dashboard.status_data()
            self.assertEqual(data['stage'], 'stale')
            self.assertFalse(data['connected'])

    def test_report_command_resolves_only_project_sessions(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, 'acc-soak-test'))
            with mock.patch.object(report, 'RUNS', root), mock.patch('sys.argv', ['report', '--session-dir', 'acc-soak-test']):
                report.main()
            self.assertTrue(os.path.isfile(os.path.join(root, 'acc-soak-test', 'morning-report.html')))


if __name__ == '__main__':
    unittest.main()
