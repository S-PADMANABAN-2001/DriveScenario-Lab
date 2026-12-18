#!/usr/bin/env python3
"""Build ODD Sentinel's deterministic offline replay report (Python stdlib only)."""
import argparse
import datetime
import html
import json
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
                rows.append({"variant": variant, "label": config["label"], "metric_name": "Time headway", "metric_unit": "s", "metric_value": round(min_headway, 3), "criterion": criteria["acc_min_time_headway_s"], "criterion_text": "minimum headway ≥ POC demo parameter", "status": status(min_headway, criteria["acc_min_time_headway_s"], "min"), "series": [{"time": t, "value": round(v, 3)} for t, v in zip(s["time_s"], headway)], "annotation_time": scenario["cut_in_time_s"]})
        else:
            for variant, config in scenario["variants"].items():
                lead = scenario["lane_crossing_time_s"] - config["warning_time_s"]
                rows.append({"variant": variant, "label": config["label"], "metric_name": "Warning lead", "metric_unit": "s", "metric_value": round(lead, 3), "criterion": criteria["ldws_min_warning_lead_s"], "criterion_text": "warning lead ≥ POC demo parameter", "status": status(lead, criteria["ldws_min_warning_lead_s"], "min"), "metric_name": "Warning activation state (0/1)", "series": [{"time": t, "value": 1 if t >= config["warning_time_s"] else 0} for t in s["time_s"]], "annotation_time": config["warning_time_s"], "visibility_proxy": [{"time": t, "value": round(v, 3)} for t, v in zip(s["time_s"], s["marking_visibility_proxy"])]})
        results.append({"scenario_id": scenario["scenario_id"], "feature": scenario["feature"], "title": scenario["title"], "question": scenario["question"], "reference_ids": scenario["reference_ids"], "variants": rows, "delta": round(rows[1]["metric_value"] - rows[0]["metric_value"], 3)})
    return {"schema_version": "0.1", "run_id": source["run_id"], "provenance": source["provenance"], "criteria_label": criteria["type"], "criteria": criteria, "scenarios": results, "generated_utc": datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z", "references": {k: {"title": v[0], "url": v[1]} for k, v in REFERENCE.items()}}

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
        klass = "good" if after["status"] == "PASS" else "watch"
        refs = ''.join('<a href="%s" target="_blank" rel="noreferrer">%s ↗</a>' % (html.escape(report["references"][rid]["url"], quote=True), html.escape(rid)) for rid in item["reference_ids"])
        cards.append('''<article class="scenario"><div class="scenario-head"><div><span class="eyebrow">%s · %s</span><h2>%s</h2><p>%s</p></div><span class="tag %s">%s → %s</span></div><div class="metrics"><div><small>Baseline · %s</small><strong>%s <em>%s</em></strong></div><div><small>Candidate · %s</small><strong>%s <em>%s</em></strong></div><div><small>Change</small><strong>%+.3f <em>%s</em></strong></div></div><div class="chart">%s</div><div class="chart-legend"><span><i class="orange"></i>Baseline</span><span><i class="mint"></i>Candidate</span><span class="metric-label">%s · POC parameters</span></div><div class="response"><b>POC response to investigate</b><p>%s</p></div><div class="sources"><small>REFERENCE LINKS</small>%s</div></article>''' % (html.escape(item["feature"]), html.escape(item["scenario_id"]), html.escape(item["title"]), html.escape(item["question"]), klass, before["status"], after["status"], html.escape(before["label"]), before["metric_value"], html.escape(before["metric_unit"]), html.escape(after["label"]), after["metric_value"], html.escape(after["metric_unit"]), item["delta"], html.escape(before["metric_unit"]), svg_chart(item), html.escape(before["metric_name"]), html.escape("LDWS: compare warning timing under reduced lane-marking visibility; verify with actual perception evidence. ACC: compare cut-in gap response and validate against explicitly approved engineering criteria." if item["feature"] == "LDWS" else "ACC: compare candidate gap-control response after cut-in; this replay does not represent an OEM controller or a production calibration."), refs))
    refs = ''.join('<a href="%s" target="_blank" rel="noreferrer"><b>%s</b> %s ↗</a>' % (html.escape(v["url"], quote=True), html.escape(k), html.escape(v["title"])) for k,v in report["references"].items())
    embedded = json.dumps(report, ensure_ascii=False).replace('</', '<\\/')
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ODD Sentinel · Evidence Review</title><style>
:root{color-scheme:dark;--bg:#08111d;--panel:#101d2d;--line:#223247;--text:#edf5ff;--muted:#9aadc3;--mint:#60e7c2;--orange:#ffad66;--blue:#80bfff}*{box-sizing:border-box}body{margin:0;background:radial-gradient(1000px 500px at 80%% -10%%,#173653 0,transparent 60%%),var(--bg);color:var(--text);font:15px/1.5 Segoe UI,Inter,system-ui,sans-serif}.wrap{max-width:1180px;margin:auto;padding:34px 26px 60px}.top{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);padding-bottom:22px}.brand{font-weight:750;letter-spacing:.12em;font-size:13px;color:var(--mint)}.run{font:12px Consolas,monospace;color:var(--muted)}.hero{padding:38px 0 28px;max-width:830px}.eyebrow{font:11px Consolas,monospace;text-transform:uppercase;letter-spacing:.14em;color:var(--blue)}h1{font-size:clamp(34px,5vw,58px);line-height:1.02;margin:12px 0 14px;letter-spacing:-.04em}.hero p{font-size:17px;color:#bdcbda;margin:0}.notice{border:1px solid #805b37;background:#2c2118;color:#ffd9ad;padding:14px 17px;border-radius:12px;margin:12px 0 24px}.overview{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0 32px}.tile,.scenario{background:linear-gradient(145deg,#122033,#0d1826);border:1px solid var(--line);border-radius:16px}.tile{padding:17px}.tile small,.metrics small{display:block;color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.08em}.tile strong{display:block;font-size:18px;margin-top:7px}.scenario{padding:22px;margin:16px 0 22px}.scenario-head{display:flex;justify-content:space-between;gap:20px;align-items:flex-start}.scenario h2{margin:6px 0;font-size:24px}.scenario-head p{margin:0;color:var(--muted)}.tag{white-space:nowrap;border-radius:99px;padding:7px 11px;font:11px Consolas,monospace;background:#272117;color:var(--orange)}.tag.good{background:#0e302c;color:var(--mint)}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:24px 0 8px}.metrics>div{border-left:2px solid var(--line);padding:5px 12px}.metrics strong{display:block;font-size:28px;margin-top:3px}.metrics em{font-style:normal;font-size:13px;color:var(--muted)}.chart{border:1px solid var(--line);background:#09131f;border-radius:12px;padding:8px 8px 0;margin-top:16px}.chart svg{display:block;width:100%%;height:auto}.chart-legend{display:flex;gap:18px;align-items:center;padding:12px 4px;color:var(--muted);font-size:12px}.chart-legend i{display:inline-block;width:8px;height:8px;border-radius:99px;margin-right:6px}.orange{background:var(--orange)}.mint{background:var(--mint)}.metric-label{margin-left:auto}.response{border-left:2px solid var(--blue);padding:8px 14px;margin:10px 0 18px;background:#111e2c}.response b{color:var(--blue);font-size:12px;text-transform:uppercase;letter-spacing:.06em}.response p{margin:6px 0;color:#c8d5e5}.sources{border-top:1px solid var(--line);padding-top:14px;display:flex;gap:9px;flex-wrap:wrap}.sources small{width:100%%;font-size:10px;color:var(--muted);letter-spacing:.12em}.sources a,.refgrid a{color:#b9d8ff;text-decoration:none;border:1px solid var(--line);padding:6px 9px;border-radius:8px;font-size:12px}.sources a:hover,.refgrid a:hover{border-color:var(--blue)}.section-title{font-size:12px;color:var(--muted);letter-spacing:.14em;text-transform:uppercase;margin:34px 0 12px}.refgrid{display:flex;flex-wrap:wrap;gap:8px}.foot{border-top:1px solid var(--line);margin-top:40px;padding-top:18px;color:var(--muted);font-size:12px}.foot b{color:#ffd9ad}@media(max-width:700px){.wrap{padding:22px 14px}.overview{grid-template-columns:1fr}.scenario-head{display:block}.tag{display:inline-block;margin-top:12px}.metrics strong{font-size:22px}.metric-label{width:100%%;margin:0}}
</style></head><body><main class="wrap"><header class="top"><div class="brand">◉ ODD SENTINEL</div><div class="run">RUN %s · GENERATED %s</div></header><section class="hero"><span class="eyebrow">ADAS VALIDATION INTELLIGENCE · REPLAY MODE</span><h1>From scenario to evidence.</h1><p>A traceable engineering review of two ADAS edge cases. Each trace links scenario, measured signal, finding, candidate response, and source.</p></section><div class="notice"><b>ILLUSTRATIVE SYNTHETIC REPLAY — NOT CARLA EVIDENCE.</b> The fixture demonstrates the analysis and visualization pipeline only. Thresholds below are POC demo parameters, not OEM or regulatory requirements.</div><div class="overview"><div class="tile"><small>Use cases</small><strong>ACC cut-in · LDWS curved departure</strong></div><div class="tile"><small>Evidence mode</small><strong>Deterministic local fixture</strong></div><div class="tile"><small>Review boundary</small><strong>Engineering investigation, not safety approval</strong></div></div><div class="section-title">Scenario evidence · baseline vs candidate</div>%s<div class="section-title">Source register</div><div class="refgrid">%s</div><footer class="foot"><b>Interpretation:</b> Candidate results are computed from explicitly illustrative fixture transforms. They are not measured vehicle performance, a rectification claim, or proof of safe behavior. Replace replay with instrumented CARLA output and approved engineering criteria before drawing validation conclusions.<br><br>Run %s · provenance %s<br>Machine record: <code>report.json</code> · Engineering summary: <code>report.md</code></footer></main><script type="application/json" id="run-data">%s</script></body></html>''' % (html.escape(report["run_id"]), html.escape(report["generated_utc"]), ''.join(cards), refs, html.escape(report["run_id"]), html.escape(report["provenance"]), embedded)

def main():
    parser = argparse.ArgumentParser(description="Build ODD Sentinel replay evidence report")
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
    lines = ["# ODD Sentinel — Replay POC", "", "> Illustrative synthetic fixture only; not CARLA or vehicle evidence.", "", "Run: `%s`" % report["run_id"], "", "All limits are explicitly labelled POC demo parameters, not OEM or regulatory criteria.", ""]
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




