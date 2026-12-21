"""Regression tests for the campaign report and its review evidence."""
import json
import os
import tempfile
import unittest

from scripts import build_morning_report as report


class MorningReportTests(unittest.TestCase):
    def test_completed_campaign_includes_measurements_and_review(self):
        with tempfile.TemporaryDirectory() as root:
            session = os.path.join(root, 'acc-soak-test')
            run = os.path.join(root, 'acc-cutin-test')
            review = os.path.join(session, 'agents-0001')
            os.makedirs(os.path.join(run, 'baseline'))
            os.makedirs(review)

            def write(path, value):
                with open(path, 'w', encoding='utf-8') as stream:
                    json.dump(value, stream)

            write(os.path.join(run, 'baseline', 'scenario.json'), {'lead_speed_kmh': 15})
            write(os.path.join(run, 'acceptance.json'), {'status': 'passed'})
            write(os.path.join(run, 'comparison.json'), {'runs': [
                {'label': 'baseline', 'metrics': {'min_positive_gap_m': 7.0}},
                {'label': 'candidate', 'metrics': {'min_positive_gap_m': 9.0}}]})
            write(os.path.join(session, 'result.json'), {
                'status': 'completed', 'started_utc': '2026-12-19T00:00:00Z',
                'ended_utc': '2026-12-19T06:00:00Z'})
            write(os.path.join(session, 'operator-review.json'), {'summary': 'Reviewed'})
            write(os.path.join(review, 'sonar.json'), {'gate': {'status': 'OK'}, 'total': 2})
            write(os.path.join(review, 'gate-decision.json'), {'status': 'merged'})
            write(os.path.join(review, 'repair-pr.json'), {'url': 'https://example.com/pr/1'})
            with open(os.path.join(session, 'soak.jsonl'), 'w', encoding='utf-8') as stream:
                stream.write(json.dumps({'event': 'cycle', 'status': 'passed', 'run_dir': run,
                    'started_utc': '2026-12-19T00:00:00Z', 'ended_utc': '2026-12-19T06:00:00Z'}) + '\n')
            result = report.build(session)
            self.assertTrue(result['six_hour_work_requirement_met'])
            with open(os.path.join(session, 'morning-report.md'), encoding='utf-8') as stream:
                markdown = stream.read()
            self.assertIn('15 km/h', markdown)
            self.assertIn('Recorded merges 1', markdown)
            self.assertIn('https://example.com/pr/1', markdown)
            with open(os.path.join(session, 'morning-report.html'), encoding='utf-8') as stream:
                page = stream.read()
            self.assertIn('Last accepted cut-in', page)
            self.assertIn('+2.000 m', page)
            self.assertIn('main OK', page)


if __name__ == '__main__':
    unittest.main()