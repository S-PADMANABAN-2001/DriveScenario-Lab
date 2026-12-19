"""Build a client-readable report from one local ACC soak session."""
from __future__ import print_function
import argparse
import datetime
import html
import json
import os
import ntpath
if __package__:
    from .evidence_paths import child_directory, parse_time
else:
    from evidence_paths import child_directory, parse_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.dirname(ROOT)
PROJECT_ROOT = os.path.dirname(PARENT) if os.path.basename(PARENT).lower() == 'worktrees' else ROOT
RUNS = os.environ.get('DRIVE_SCENARIO_RUNS_ROOT', os.path.join(PROJECT_ROOT, 'runs'))


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (IOError, ValueError):
        return {}


def read_log(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except IOError:
        pass
    return rows


def duration(start, end):
    try:
        a = parse_time(start)
        b = parse_time(end)
        return max(0.0, (b - a).total_seconds())
    except (ValueError, AttributeError):
        return 0.0


def build(session_dir):
    session_dir = os.path.abspath(session_dir)
    events = read_log(os.path.join(session_dir, "soak.jsonl"))
    result = read_json(os.path.join(session_dir, "result.json"))
    checkpoint = read_json(os.path.join(session_dir, "checkpoint.json"))
    cycles = [x for x in events if x.get("event") == "cycle"]
    passed = [x for x in cycles if x.get("status") == "passed"]
    failed = [x for x in cycles if x.get("status") == "failed"]
    cool = [x for x in events if x.get("event") in ("cooldown_start", "cooldown_end")]
    interruptions = [x for x in events if x.get("event") in ("interruption_reported", "cycle_interrupted", "exception", "stop")]
    start_event = next((x for x in events if x.get("event") == "start"), {})
    end_utc = result.get("ended_utc") or (events[-1].get("observed_utc") if events else None) or (events[-1].get("utc") if events else None)
    start_utc = result.get("started_utc") or start_event.get("utc")
    active_seconds = sum(duration(x.get("started_utc"), x.get("ended_utc")) for x in passed)
    wall_seconds = duration(start_utc, end_utc)
    last_good = next((x for x in reversed(passed) if x.get("run_dir")), None)
    recorded_run = last_good.get("run_dir") if last_good else checkpoint.get("run_dir")
    latest_run = None
    if recorded_run:
        try:
            latest_run = child_directory(os.path.dirname(session_dir), ntpath.basename(recorded_run), 'acc-cutin-')
        except ValueError:
            pass
    acceptance = {}
    metrics = {}
    if latest_run:
        acceptance = read_json(os.path.join(latest_run, "acceptance.json"))
        comparison = read_json(os.path.join(latest_run, "comparison.json"))
        runs = {x.get("label"): x for x in comparison.get("runs", [])}
        metrics = {name: runs.get(name, {}).get("metrics", {}) for name in ("baseline", "candidate")}
    complete_six = result.get("status") == "completed" and active_seconds >= 6 * 3600
    observed = end_utc or datetime.datetime.now(datetime.timezone.utc).isoformat()
    report = {
        "session": os.path.basename(session_dir),
        "status": result.get("status", checkpoint.get("status", "in_progress")),
        "started_utc": start_utc,
        "ended_or_observed_utc": observed,
        "wall_elapsed_seconds": round(wall_seconds, 1),
        "cycle_work_seconds": round(active_seconds, 1),
        "target_hours": result.get("duration_hours", start_event.get("duration_hours")),
        "passed_cycles": len(passed),
        "failed_cycles": len(failed),
        "cooldown_events": len(cool),
        "interruption_events": len(interruptions),
        "six_hour_work_requirement_met": bool(complete_six),
        "acceptance": acceptance,
        "latest_complete_run": latest_run,
        "comparison_metrics": metrics,
        "interruption_notes": [x.get("cause") or x.get("reason") or x.get("message") for x in interruptions],
        "scope": "CARLA ACC proof-of-concept pipeline evidence; not a real-world safety assessment. Reported interruption times are approximate when not present in the supervisor log."
    }
    report["headline"] = ("Six hours of cycle work completed" if complete_six else
                          ("Run interrupted; completed cycles and logs are preserved" if interruptions or report["status"] == "interrupted" else
                           "Run in progress; six-hour requirement is not yet met"))
    with open(os.path.join(session_dir, "morning-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    bullets = [
        "**Session:** %s" % report["session"],
        "**Status:** %s" % report["status"],
        "**Cycles:** %d passed, %d failed" % (len(passed), len(failed)),
        "**Cycle work time:** %.1f hours; **campaign timeline:** %.1f hours" % (active_seconds / 3600.0, wall_seconds / 3600.0),
        "**Cooling events:** %d; **interruption events:** %d" % (len(cool) // 2, len(interruptions)),
        "**Six-hour work requirement:** %s" % ("met" if complete_six else "not met"),
        "**Last confirmed acceptance:** %s" % acceptance.get("status", "not available")]
    if metrics:
        for label in ("baseline", "candidate"):
            m = metrics.get(label, {})
            if m:
                bullets.append("**%s:** first brake request %s s; minimum positive gap %s m; camera %s frames; LiDAR %s scans" % (label.title(), m.get("first_brake_event_s", "—"), m.get("min_positive_gap_m", "—"), m.get("camera_frames", "—"), m.get("lidar_frames", "—")))
    if report["interruption_notes"]:
        bullets.append("**Interruption note:** " + "; ".join(str(x) for x in report["interruption_notes"]))
    bullets.append("**Evidence scope:** " + report["scope"])
    md = "# Morning report — %s\n\n%s\n\n## What happened\n\n%s\n" % (report["session"], report["headline"], "\n".join("- " + x for x in bullets))
    with open(os.path.join(session_dir, "morning-report.md"), "w", encoding="utf-8") as f:
        f.write(md)
    palette = {"completed": "#173c2b", "interrupted": "#49371a", "failed": "#4a2225", "in_progress": "#1b354a"}
    tone = palette.get(report["status"], "#49371a")
    rows = "".join("<li>%s</li>" % html.escape(x) for x in bullets)
    page = """<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Morning report</title><style>body{margin:0;background:#0b1018;color:#edf4fb;font:16px/1.55 Segoe UI,Arial,sans-serif}main{max-width:900px;margin:40px auto;padding:0 20px}.card{background:linear-gradient(135deg,#1b1c1c,#101720);border:1px solid #344050;border-radius:14px;padding:24px}.top{display:flex;justify-content:space-between;gap:16px;color:#f7ce48;font-size:13px;letter-spacing:.12em;text-transform:uppercase}.status{display:inline-block;margin:16px 0;padding:7px 11px;border-radius:8px;background:%s;color:#ffe09a;text-transform:uppercase;font-size:12px;letter-spacing:.1em}h1{font-size:28px;line-height:1.25}li{margin:10px 0;color:#c6d4e2}.fine{color:#9db0c4;font-size:13px}</style><main><section class='card'><div class='top'><b>✦ Morning report</b><span>%s</span></div><div class='status'>%s</div><h1>%s</h1><ul>%s</ul><p class='fine'>Artifacts, source logs, and checkpoints remain in this session folder.</p></section></main></html>""" % (tone, html.escape(str(observed)), html.escape(str(report["status"])), html.escape(report["headline"]), rows)
    with open(os.path.join(session_dir, "morning-report.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return report


def main():
    p = argparse.ArgumentParser(description="Generate a plain-language ACC soak report")
    p.add_argument("--session-dir", required=True)
    args = p.parse_args()
    session = child_directory(RUNS, ntpath.basename(os.path.normpath(args.session_dir)), 'acc-soak-')
    if not os.path.isdir(session):
        p.error('Session folder was not found in the project runs directory')
    print(json.dumps(build(session), indent=2))


if __name__ == "__main__":
    main()
