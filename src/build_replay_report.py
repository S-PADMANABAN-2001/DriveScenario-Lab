#!/usr/bin/env python3
"""Build DriveScenario Lab's deterministic offline replay report (Python stdlib only)."""
import argparse
import datetime
import html
import json
from string import Template
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = {
    "REF-LDWS-01": ("NTSB HIR-24-08, section 2.3.3.2", "https://www.ntsb.gov/investigations/AccidentReports/Reports/HIR2408.pdf"),
    "REF-LDWS-02": ("Euro NCAP Lateral Support Systems Test Protocol", "https://cdn.euroncap.com/media/20895/euro-ncap-lss-test-protocol-v10.pdf"),
    "REF-ACC-01": ("IIHS: Adaptive cruise control, road and track tests", "https://www.iihs.org/news/detail/iihs-examines-driver-assistance-features-in-road-track-tests"),
    "REF-ACC-02": ("EU Road Safety Thematic Report: ADAS", "https://road-safety.transport.ec.europa.eu/system/files/2022-04/Road_Safety_Thematic_Report_ADAS_2021.pdf"),
    "REF-CARLA-01": ("CARLA 0.9.11 Python API", "https://carla.readthedocs.io/en/0.9.11/python_api/"),
    "REF-CARLA-02": ("CARLA lane invasion sensor reference", "https://carla.readthedocs.io/en/0.9.10/ref_sensors/"),
}

def status(value, limit, comparison):
    if value is None or not math.isfinite(value):
        return "NOT EVALUATED"
    return ("PASS" if value >= limit else "INVESTIGATE") if comparison == "min" else ("PASS" if value <= limit else "INVESTIGATE")

def analyze(source):
    criteria = source["criteria"]
    results = []
    for scenario in source["scenarios"]:
        rows = []
        s = scenario["series"]
        if scenario["feature"] == "ACC":
            for variant, config in scenario["variants"].items():
                headway = [r * config["range_scale"] / max(1.0, v + config["speed_adjustment_mps"]) for r, v in zip(s["target_range_m"], s["host_speed_mps"])]
                min_headway = min(headway)
                rows.append({"variant": variant, "label": config["label"], "metric_name": "Time headway", "metric_unit": "s", "metric_value": round(min_headway, 3), "criterion": criteria["acc_min_time_headway_s"], "criterion_text": "minimum headway ≥ simulation demo parameter", "status": status(min_headway, criteria["acc_min_time_headway_s"], "min"), "series": [{"time": t, "value": round(v, 3)} for t, v in zip(s["time_s"], headway)], "annotation_time": scenario["cut_in_time_s"]})
        else:
            for variant, config in scenario["variants"].items():
                lead = scenario["lane_crossing_time_s"] - config["warning_time_s"]
                rows.append({"variant": variant, "label": config["label"], "metric_name": "Warning lead", "metric_unit": "s", "metric_value": round(lead, 3), "criterion": criteria["ldws_min_warning_lead_s"], "criterion_text": "warning lead ≥ simulation demo parameter", "status": status(lead, criteria["ldws_min_warning_lead_s"], "min"), "metric_name": "Warning activation state (0/1)", "series": [{"time": t, "value": 1 if t >= config["warning_time_s"] else 0} for t in s["time_s"]], "annotation_time": config["warning_time_s"], "visibility_proxy": [{"time": t, "value": round(v, 3)} for t, v in zip(s["time_s"], s["marking_visibility_proxy"])]})
        results.append({"scenario_id": scenario["scenario_id"], "feature": scenario["feature"], "title": scenario["title"], "question": scenario["question"], "reference_ids": scenario["reference_ids"], "variants": rows, "delta": round(rows[1]["metric_value"] - rows[0]["metric_value"], 3)})
    return {"schema_version": "0.1", "run_id": source["run_id"], "provenance": source["provenance"], "criteria_label": criteria["type"], "criteria": criteria, "scenarios": results, "generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"), "references": {k: {"title": v[0], "url": v[1]} for k, v in REFERENCE.items()}}

def svg_chart(item):
    all_values = [p["value"] for v in item["variants"] for p in v["series"]]
    low, high = min(all_values), max(all_values)
    if high - low < 0.001: high = low + 1
    w, h, pad = 720, 210, 34
    colors = {"baseline": "#ffad66", "candidate": "#60e7c2"}
    lines = []
    for variant in item["variants"]:
        pts = variant["series"]
        coords = []
        for i, p in enumerate(pts):
            x = pad + i * (w - 2 * pad) / max(1, len(pts) - 1)
            y = h - pad - ((p["value"] - low) / (high - low)) * (h - 2 * pad)
            coords.append((x, y))
        path = " ".join(("M" if i == 0 else "L") + "%.1f %.1f" % point for i, point in enumerate(coords))
        lines.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' % (path, colors[variant["variant"]]))
        lines.extend('<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>' % (x, y, colors[variant["variant"]]) for x, y in coords)
    ticks = ''.join('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#26364b"/><text x="12" y="%s" fill="#8da2bb" font-size="11">%.2f</text>' % (pad, y, w-pad, y, y+4, high-(i/3)*(high-low)) for i,y in enumerate([pad, h/2, h-pad]))
    return '<svg viewBox="0 0 %s %s" role="img" aria-label="%s comparison chart">%s%s</svg>' % (w,h,html.escape(item["feature"]),ticks,''.join(lines))


def build_html(report):
    cards = []
    for item in report["scenarios"]:
        before, after = item["variants"]
        ldws = item["feature"] == "LDWS"
        title = "Faded lane markings on a curve" if ldws else "A car merges into the following gap"
        intro = "A vehicle drifts toward the lane edge while the painted line is harder to see." if ldws else "Another car merges into the space in front of a car using adaptive cruise control."
        why = "Worn markings and poor visibility can make lane lines harder for camera-based warning systems to detect." if ldws else "Changing traffic can challenge adaptive cruise control; road tests caution that speed control is not dependable in every situation."
        metric = "Warning before crossing the lane line" if ldws else "Time between the two vehicles"
        limit = after["criterion"]
        scale = max(limit * 1.5, before["metric_value"] * 1.12, after["metric_value"] * 1.12)
        marker = min(96, limit / scale * 100)
        oldbar = min(100, before["metric_value"] / scale * 100)
        newbar = min(100, after["metric_value"] / scale * 100)
        state1 = "Needs review" if before["status"] == "INVESTIGATE" else "Meets demo target"
        state2 = "Meets demo target" if after["status"] == "PASS" else "Needs review"
        takeaway = ("The example warning moves from %.2f to %.2f seconds before crossing. That is above the %.2f-second demo target, but both warning times are illustrative—not measured from a detector." % (before["metric_value"], after["metric_value"], limit)) if ldws else ("The example time gap moves from %.2f to %.2f seconds. The candidate only just clears the %.2f-second demo target, so it needs more testing." % (before["metric_value"], after["metric_value"], limit))
        what_example = "The key question: how early would a warning arrive before the car crosses the lane line?" if ldws else "The key question: how much time remains between the two cars as traffic changes?"
        response = "Possible direction: evaluate earlier warnings as lane-line visibility drops, including when to report that the line cannot be seen reliably." if ldws else "Possible direction: evaluate a more cautious response when another car joins the lane. This page does not run an ACC controller or verify a software fix."
        caveat = "CARLA's lane-invasion sensor reports map-based lane crossing. It does not prove a camera detected a faded line; camera evidence must be measured separately." if ldws else "This replay calculates time gap from fixture values. It is not a real CARLA cut-in recording or production ACC response."
        refs = ''.join('<a href="%s" target="_blank" rel="noreferrer">%s ↗</a>' % (html.escape(report["references"][rid]["url"], quote=True), html.escape(report["references"][rid]["title"])) for rid in item["reference_ids"])
        detail = html.escape(json.dumps({"scenario_id": item["scenario_id"], "metric": before["metric_name"], "criterion": after["criterion_text"], "threshold": limit, "provenance": report["provenance"]}, indent=2))
        scene = '<div class="road"><span class="lane">FAINT LANE LINE</span><i class="car main"></i><span class="arrow">↗</span><small>Illustration · not a simulator screenshot</small></div>' if ldws else '<div class="road acc"><span class="lane">MERGING CAR</span><i class="car host"></i><i class="car merge"></i><span class="arrow">↘</span><small>Illustration · not a simulator screenshot</small></div>'
        cards.append('''<article class="story"><header><div><span class="kicker">%s</span><h2>%s</h2><p class="intro">%s</p></div><span class="badge %s">%s</span></header>%s<div class="explain"><section><b>Why it matters</b><p>%s</p></section><section><b>What this example shows</b><p>%s</p></section></div><section class="result"><div class="result-head"><h3>%s</h3><span>Demo target: at least %.1f seconds</span></div><div class="bar"><label>Starting example</label><div class="track"><i class="old" style="width:%s%%"></i><b style="left:%s%%"></b></div><strong>%.2f s</strong><em>%s</em></div><div class="bar"><label>Illustrative change</label><div class="track"><i class="new" style="width:%s%%"></i><b style="left:%s%%"></b></div><strong>%.2f s</strong><em>%s</em></div><small class="target-key">White marker = demo target</small><p class="takeaway">%s</p></section><section class="response"><b>Possible engineering direction</b><p>%s</p></section><details><summary>Sources and technical notes</summary><div class="refs">%s</div><p class="caveat">%s</p><pre>%s</pre>%s</details></article>''' % (html.escape(item["scenario_id"]), html.escape(title), html.escape(intro), "ok" if after["status"] == "PASS" else "watch", html.escape(state2), scene, html.escape(why), html.escape(what_example), html.escape(metric), limit, oldbar, marker, before["metric_value"], html.escape(state1), newbar, marker, after["metric_value"], html.escape(state2), html.escape(takeaway), html.escape(response), refs, html.escape(caveat), detail, svg_chart(item)))
    embedded = json.dumps(report, ensure_ascii=False).replace('</', '<\\/')
    page = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DriveScenario Lab · Demo overview</title><style>
:root{color-scheme:dark;--bg:#08111d;--line:#293b50;--text:#eff6ff;--muted:#aab9c9;--mint:#60e7c2;--orange:#ffad66;--blue:#80bfff}*{box-sizing:border-box}body{margin:0;background:radial-gradient(850px 380px at 80% -10%,#193a55 0,transparent 60%),var(--bg);color:var(--text);font:16px/1.55 Segoe UI,Inter,system-ui,sans-serif}.wrap{max-width:960px;margin:auto;padding:26px 20px 48px}.top{display:flex;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:14px}.brand{font-size:13px;font-weight:800;letter-spacing:.12em;color:var(--mint)}.run{font:12px Consolas,monospace;color:var(--muted)}.hero{padding:36px 0 20px;max-width:780px}.eyebrow,.kicker{font:11px Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--blue)}h1{font-size:clamp(35px,6vw,58px);line-height:1.04;letter-spacing:-.04em;margin:12px 0}.hero p{font-size:19px;color:#c7d4e2;margin:0}.banner{border:1px solid #795936;background:#2b2119;color:#ffe1bd;padding:14px 17px;border-radius:12px;margin:15px 0}.summary{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:16px 0 28px}.tile,.story{background:linear-gradient(145deg,#122033,#0c1724);border:1px solid var(--line);border-radius:16px}.tile{padding:14px}.tile small{display:block;color:var(--muted);font-size:12px}.tile strong{display:block;margin-top:5px;font-size:15px}.section{margin:26px 0 12px;color:var(--muted);font:11px Consolas,monospace;letter-spacing:.13em;text-transform:uppercase}.story{padding:20px;margin:13px 0 19px}.story header{display:flex;justify-content:space-between;gap:16px}.story h2{font-size:25px;line-height:1.2;margin:6px 0}.intro{font-size:17px;color:#c7d4e2;margin:0}.badge{align-self:flex-start;border-radius:99px;padding:8px 11px;font-size:12px;font-weight:700;white-space:nowrap;background:#2b2119;color:#ffdda9}.badge.ok{background:#10322e;color:var(--mint)}.road{height:130px;position:relative;margin:17px 0 5px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:linear-gradient(90deg,transparent 27%,#52677f 27% 28%,transparent 28% 72%,#52677f 72% 73%,transparent 73%),linear-gradient(90deg,#0a1522 0 100%)}.road:before{content:'';position:absolute;left:50%;height:100%;border-left:3px dashed #bdc8d3;opacity:.35}.road.acc:before{opacity:.65}.road small{position:absolute;right:8px;bottom:5px;color:#b8c5d4;font-size:10px;background:#08111dde;padding:2px 5px}.lane{position:absolute;top:10px;left:12px;color:#d2deeb;font-size:11px}.car{position:absolute;width:36px;height:54px;border-radius:10px;top:62px;left:47%;background:var(--mint);box-shadow:inset 0 8px #19384c}.car.host{top:70px;left:47%;background:var(--blue)}.car.merge{top:18px;left:63%;background:var(--orange);transform:rotate(-18deg)}.arrow{position:absolute;left:54%;top:41px;color:var(--orange);font-size:22px}.explain{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:17px 0}.explain section{border-left:2px solid var(--line);padding:4px 12px}.explain b,.response b{font-size:12px;color:#c0d8f0}.explain p,.response p{margin:6px 0 0;color:#d1dce7}.result{background:#091521;border:1px solid var(--line);border-radius:13px;padding:15px}.result-head{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px}.result h3{margin:0;font-size:18px}.result-head span{color:#c8dbed;background:#17283a;border-radius:8px;padding:7px 9px;font-size:12px}.bar{display:grid;grid-template-columns:130px minmax(50px,1fr) 62px 107px;align-items:center;gap:9px;margin:12px 0}.bar label{font-size:13px;color:#ced9e5}.track{height:13px;background:#1b2939;border-radius:99px;position:relative;overflow:visible}.track i{height:100%;display:block;border-radius:99px}.old{background:var(--orange)}.new{background:var(--mint)}.track b{position:absolute;top:-4px;width:2px;height:21px;background:#fff;box-shadow:0 0 0 2px #091521}.bar strong{text-align:right;font-size:16px}.bar em{font-size:11px;color:var(--muted);font-style:normal}.target-key{display:block;margin-left:139px;color:var(--muted);font-size:11px}.takeaway{background:#112031;color:#e2ebf5;border-radius:8px;padding:10px 12px;margin:12px 0 0}.response{border-left:2px solid var(--blue);background:#0e1a28;padding:10px 13px;margin:14px 0}.response p{color:#d0dce8}details{border-top:1px solid var(--line);padding-top:12px;margin-top:14px}summary{cursor:pointer;color:#b9d8ff;font-size:13px;font-weight:650}.refs{display:flex;gap:7px;flex-wrap:wrap;margin:11px 0}.refs a{color:#c4ddfa;text-decoration:none;border:1px solid var(--line);border-radius:8px;padding:7px 9px;font-size:12px}.caveat{background:#282218;color:#ffe0b2;border-radius:8px;padding:10px;font-size:13px}details pre{white-space:pre-wrap;color:var(--muted);font-size:11px}.footer{border-top:1px solid var(--line);margin-top:28px;padding-top:14px;color:var(--muted);font-size:12px}.footer b{color:#ffe1bd}@media(max-width:650px){.wrap{padding:18px 12px}.summary{grid-template-columns:1fr}.story header{display:block}.badge{display:inline-block;margin-top:10px}.explain{grid-template-columns:1fr;gap:7px}.bar{grid-template-columns:108px minmax(35px,1fr) 54px}.bar em{grid-column:2/4}.target-key{margin-left:117px}.result-head{display:block}.result-head span{display:inline-block;margin-top:8px}}
</style></head><body><main class="wrap"><header class="top"><div class="brand">◉ DRIVESCENARIO LAB</div><div class="run">DEMO REVIEW · $run</div></header><section class="hero"><span class="eyebrow">A PLAIN-LANGUAGE LOOK AT TWO DRIVER-ASSISTANCE CASES</span><h1>Can the system spot a problem—and show its work?</h1><p>DriveScenario Lab connects a driving situation to evidence, explains what may need attention, and compares a possible engineering response.</p></section><div class="banner"><b>DEMO PREVIEW — EXAMPLE DATA ONLY.</b> This page contains no CARLA recording or vehicle test. Values are illustrative. The demo target is not an industry safety limit.</div><div class="summary"><div class="tile"><small>What you’ll see</small><strong>Two familiar road situations</strong></div><div class="tile"><small>Example outcome</small><strong>Both example measures improve</strong></div><div class="tile"><small>Evidence today</small><strong>No real simulator run included yet</strong></div></div><div class="section">The story behind each example</div>$cards<footer class="footer"><b>What this preview can—and cannot—say:</b> it demonstrates the analysis and explanation flow. It does not show a real warning system, a proven repair, or safe vehicle behavior. Next, these same cases need controlled CARLA recordings and a repeatable before/after comparison. The lane-crossing sensor verifies map-based departure; camera-based marking detection must be measured separately.<br><br>Run $run · data source: $provenance · Expand each example for source links and technical notes.</footer></main><script type="application/json" id="run-data">$data</script></body></html>'''
    return Template(page).substitute(run=html.escape(report["run_id"]), cards="".join(cards), provenance=html.escape(report["provenance"]), data=embedded)


def main():
    parser = argparse.ArgumentParser(description="Build DriveScenario Lab replay evidence report")
    parser.add_argument("--input", default=str(ROOT / "data" / "fixtures" / "poc_replay.json"))
    parser.add_argument("--out", default=str(ROOT / "reports" / "demo-replay"))
    args = parser.parse_args()
    source = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    if source.get("provenance") != "ILLUSTRATIVE_SYNTHETIC_FIXTURE_NOT_CARLA_EVIDENCE":
        raise SystemExit("Replay input must declare the expected fixture provenance")
    report = analyze(source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "report.html").write_text(build_html(report), encoding="utf-8")
    lines = ["# DriveScenario Lab — Replay simulation", "", "> Illustrative synthetic fixture only; not CARLA or vehicle evidence.", "", "Run: `%s`" % report["run_id"], "", "All limits are explicitly labelled simulation demo parameters, not OEM or regulatory criteria.", ""]
    for s in report["scenarios"]:
        lines.extend(["## %s — %s" % (s["feature"], s["title"]), "", s["question"], "", "| Variant | Metric | Status |", "|---|---:|---|"])
        for v in s["variants"]:
            lines.append("| %s | %.3f %s | %s |" % (v["label"], v["metric_value"], v["metric_unit"], v["status"]))
        lines.extend(["", "References: " + ", ".join(s["reference_ids"]), ""])
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("Built deterministic replay report:", out)
    for s in report["scenarios"]:
        print("%s: %s %.3f -> %s %.3f (%+.3f)" % (s["scenario_id"], s["variants"][0]["status"], s["variants"][0]["metric_value"], s["variants"][1]["status"], s["variants"][1]["metric_value"], s["delta"]))
    print("Provenance:", report["provenance"])

if __name__ == "__main__":
    main()
