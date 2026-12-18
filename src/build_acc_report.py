"""Build a lightweight, offline client-facing report from real CARLA ACC traces."""
from __future__ import print_function
import argparse
import csv
import hashlib
import html
import json
import os


IIHS_URL = "https://www.iihs.org/news/detail/iihs-examines-driver-assistance-features-in-road-track-tests"


def read_rows(path):
    with open(path, "r") as f:
        return list(csv.DictReader(f))


def line_path(rows, key, x0, y0, width, height, xmin, xmax, ymin, ymax):
    pts = []
    for r in rows:
        try:
            x = float(r["sim_time_s"])
            y = float(r[key])
        except (ValueError, TypeError):
            continue
        x = max(xmin, min(xmax, x))
        y = max(ymin, min(ymax, y))
        px = x0 + (x - xmin) / (xmax - xmin) * width
        py = y0 + height - (y - ymin) / (ymax - ymin) * height
        pts.append("%.1f,%.1f" % (px, py))
    return " ".join(pts)


def chart(runs):
    x0, y0, w, h = 64, 28, 810, 255
    xmax, ymax = 14.0, 50.0
    items = []
    for i in range(6):
        val = ymax * i / 5.0
        y = y0 + h - h * i / 5.0
        items.append('<line x1="%s" y1="%.1f" x2="%s" y2="%.1f" class="grid"/><text x="52" y="%.1f" class="tick" text-anchor="end">%d</text>' % (x0, y, x0+w, y, y+4, int(val)))
    for i in range(8):
        val = xmax * i / 7.0
        x = x0 + w * i / 7.0
        items.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" class="grid"/><text x="%.1f" y="304" class="tick" text-anchor="middle">%.0f</text>' % (x, y0, x, y0+h, x, val))
    colors = {"baseline": "#fb923c", "candidate": "#38bdf8"}
    for label, rows, gap in runs:
        col = colors[label]
        items.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' % (line_path(rows,"gap_m",x0,y0,w,h,0,xmax,0,ymax), col))
        items.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="6 5" opacity=".65"/>' % (line_path(rows,"desired_gap_m",x0,y0,w,h,0,xmax,0,ymax), col))
    return '<svg viewBox="0 0 920 340" role="img" aria-label="Measured gap compared to configured target gap over CARLA simulation time">%s<line x1="%s" y1="%s" x2="%s" y2="%s" class="axis"/><line x1="%s" y1="%s" x2="%s" y2="%s" class="axis"/><text x="465" y="332" class="axislabel" text-anchor="middle">Simulation time (seconds)</text><text transform="translate(18 160) rotate(-90)" class="axislabel" text-anchor="middle">Distance (metres)</text></svg>' % ("".join(items),x0,y0+h,x0+w,y0+h,x0,y0,x0,y0+h)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True)
    a = p.parse_args()
    run_dir = os.path.abspath(a.run_dir)
    with open(os.path.join(run_dir,"comparison.json"),"r") as f:
        comparison = json.load(f)
    acceptance_path = os.path.join(run_dir, "acceptance.json")
    acceptance = None
    if os.path.isfile(acceptance_path):
        with open(acceptance_path, "r") as f:
            acceptance = json.load(f)
    run_items = []
    for item in comparison["runs"]:
        label = item["label"]
        rows = read_rows(os.path.join(run_dir,label,"samples.csv"))
        run_items.append((label, rows, item["time_gap_s"], item["metrics"], item["events"]))
    by_name = {x[0]: x for x in run_items}
    b = by_name["baseline"]
    c = by_name["candidate"]
    bm, cm = b[3], c[3]
    earlier = round(bm["first_brake_event_s"] - cm["first_brake_event_s"], 2)
    data = {"run_id": comparison["run_id"], "map": comparison["map"], "provenance": "CARLA 0.9.11, actor/map ground truth, synchronized fixed-step simulation; ego vehicle uses CARLA physics and VehicleControl. This does not test camera perception or represent a production ACC safety result.", "acceptance": acceptance, "baseline": {"time_gap_s": b[2], "metrics": bm, "events": b[4]}, "candidate": {"time_gap_s": c[2], "metrics": cm, "events": c[4]}, "interpretation": {"candidate_braked_earlier_by_s": earlier, "meaning": "The larger configured POC time gap requested braking earlier in this cut-in run. This is a demonstrator result, not proof of safer real-world behavior."}, "source": {"title": "IIHS examines driver-assistance features in road and track tests", "url": IIHS_URL}}
    with open(os.path.join(run_dir,"report.json"),"w") as f:
        json.dump(data,f,indent=2)
    labels = []
    for x in run_items:
        name, rows, gap, metrics, events = x
        status = "Brake requested at %.1f s" % metrics["first_brake_event_s"] if metrics["first_brake_event_s"] is not None else "No brake request"
        labels.append('<div class="legend"><span class="dot %s"></span><b>%s</b><span>%.1f s set gap</span><span>%s</span></div>' % (name,name.title(),gap,status))
    cards = []
    for x in run_items:
        name, rows, gap, metrics, events = x
        cls = "baseline" if name == "baseline" else "candidate"
        ev = "%.1f s" % metrics["first_brake_event_s"] if metrics["first_brake_event_s"] is not None else "No request"
        cards.append('<article class="metric %s"><div class="eyebrow">%s · POC setting</div><div class="big">%.1f <small>seconds</small></div><div class="label">Configured following gap</div><hr/><div class="kv"><span>Brake request</span><b>%s</b></div><div class="kv"><span>Closest measured gap</span><b>%.2f m</b></div><div class="kv"><span>Lowest measured headway</span><b>%.2f s</b></div></article>' % (cls,name.title(),gap,ev,metrics["min_positive_gap_m"],metrics["min_time_headway_s"]))
    title = "ACC cut-in: the effect of a longer following gap"
    earlier_copy = "The longer-gap setting asked the car to brake <strong>%.1f seconds earlier</strong> in this run." % earlier
    checkline = "Scenario checks: %d of %d passed (these check the demo pipeline, not vehicle safety)." % (sum(1 for v in (acceptance or {}).get("checks", {}).values() if v), len((acceptance or {}).get("checks", {})))
    content = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s</title><style>
:root{color-scheme:dark;--bg:#08111e;--panel:#101d2e;--line:#26384c;--muted:#a7b6c9;--text:#f3f7fb;--cyan:#38bdf8;--orange:#fb923c;--green:#34d399}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 72%% -15%%,#163252 0,transparent 48%%),var(--bg);color:var(--text);font:16px/1.55 Segoe UI,Arial,sans-serif}.wrap{max-width:1140px;margin:auto;padding:36px 26px 50px}.tag{display:inline-block;color:#8bdcff;border:1px solid #27506b;border-radius:20px;padding:5px 12px;font-size:12px;letter-spacing:.08em;text-transform:uppercase}.hero{padding:24px 0 18px}h1{font-size:clamp(34px,5vw,58px);line-height:1.05;max-width:820px;margin:16px 0}h2{font-size:22px;margin:0 0 14px}p{color:var(--muted);margin:8px 0}.lede{font-size:19px;max-width:760px}.status{background:#0b2430;border:1px solid #1f5960;border-radius:12px;padding:14px 18px;margin:20px 0;display:flex;gap:12px;align-items:center}.check{color:var(--green);font-size:22px}.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin:20px 0}.metric,.panel{background:linear-gradient(150deg,#132238,#0d1928);border:1px solid var(--line);border-radius:16px;padding:21px}.metric.baseline{border-top:3px solid var(--orange)}.metric.candidate{border-top:3px solid var(--cyan)}.eyebrow{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em}.big{font-size:46px;font-weight:750;line-height:1.25;margin-top:4px}.big small{font-size:15px;font-weight:500;color:var(--muted)}.label{color:var(--muted)}hr{border:0;border-top:1px solid var(--line);margin:16px 0}.kv{display:flex;justify-content:space-between;gap:15px;padding:5px 0;color:var(--muted)}.kv b{color:var(--text);text-align:right}.panel{margin:16px 0}.legend{display:inline-flex;gap:8px;align-items:center;margin:0 18px 12px 0;color:var(--muted);font-size:14px}.legend b{color:var(--text)}.dot{width:9px;height:9px;border-radius:50%%;display:inline-block}.dot.baseline{background:var(--orange)}.dot.candidate{background:var(--cyan)}svg{width:100%%;height:auto;background:#091422;border-radius:10px}.grid{stroke:#24364a;stroke-width:1}.axis{stroke:#73859b;stroke-width:1}.tick{fill:#a7b6c9;font-size:12px}.axislabel{fill:#dce8f5;font-size:13px}.note{border-left:3px solid #fbbf24;padding:10px 14px;background:#28220f;border-radius:0 8px 8px 0;color:#e7d7a7}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.step{padding:14px;border:1px solid var(--line);border-radius:12px;background:#0b1725}.step b{display:block;margin-bottom:5px}.small{font-size:13px}.source{font-size:14px}.source a{color:#78d5ff}.footer{padding-top:12px;border-top:1px solid var(--line);margin-top:26px;color:var(--muted)}@media(max-width:700px){.cards,.steps{grid-template-columns:1fr}.wrap{padding:22px 16px}.big{font-size:38px}}
</style></head><body><main class="wrap"><span class="tag">Real CARLA run · %(run_id)s · Town03</span><header class="hero"><h1>%(title)s</h1><p class="lede">A slower car moves into the lane ahead. We compare how two following-gap settings change when the demo controller asks the ego car to brake.</p></header><div class="status"><span class="check">✓</span><span><b>Observed in simulation:</b> %(earlier)s<br/><span class="small">%(checkline)s</span></span></div><section class="cards">%(cards)s</section><section class="panel"><h2>What happened over time</h2><div>%(legend)s</div>%(chart)s<p class="small">Solid lines show the measured distance between vehicles. Dashed lines show each setting’s requested following distance at the ego’s current speed. A request to brake begins when measured gap falls below the configured gap. Data: synchronized CARLA actor positions and speeds.</p></section><section class="panel"><h2>The story in three steps</h2><div class="steps"><div class="step"><b>1 · A car cuts in</b><span class="small">A slower target moves from the adjacent lane into the ego vehicle’s path.</span></div><div class="step"><b>2 · The gap shrinks</b><span class="small">The controller compares measured distance with the selected time-gap setting.</span></div><div class="step"><b>3 · Braking starts</b><span class="small">A longer setting requests braking earlier in this repeatable simulation.</span></div></div></section><section class="panel"><h2>How to read this result</h2><p>This is a proof of concept, not an OEM calibration. Both time-gap values and the controller logic are demonstrator parameters. A later minimum headway can be below its configured value because the vehicle takes time to respond after braking begins.</p><p class="note">CARLA supplies perfect actor positions here. This run does not evaluate cameras, object detection, sensor delay, road traffic variation, or production-vehicle safety. A real-world safety conclusion cannot be drawn from this result.</p><p class="source">Why test cut-ins: <a href="%(source_url)s" rel="noreferrer">%(source_title)s</a> (IIHS discusses the limits of driver-assistance features in road and track testing).</p></section><footer class="footer small">Evidence: <code>baseline/samples.csv</code>, <code>candidate/samples.csv</code>, scenario and metadata JSON, and <code>run.log</code> in this run folder. Python standard library only; report works offline.</footer></main></body></html>''' % {"title":html.escape(title),"run_id":html.escape(comparison["run_id"]),"earlier":earlier_copy,"checkline":checkline,"cards":"".join(cards),"legend":"".join(labels),"chart":chart([(x[0],x[1],x[2]) for x in run_items]),"source_url":IIHS_URL,"source_title":"IIHS examines driver-assistance features in road and track tests"}
    with open(os.path.join(run_dir,"report.html"),"w",encoding="utf-8") as f:
        f.write(content)
    md = """# ACC cut-in run %s

## Plain-language finding

A slower vehicle entered the ego car's lane. The 1.8 s time-gap candidate requested braking %.1f seconds earlier than the 1.2 s baseline in this CARLA run.

| Measure | Baseline | Candidate |
|---|---:|---:|
| Configured POC time gap | %.1f s | %.1f s |
| First brake request | %.1f s | %.1f s |
| Minimum positive gap | %.2f m | %.2f m |
| Minimum measured headway | %.2f s | %.2f s |
| In-lane samples | %d | %d |

## Provenance and limits

CARLA 0.9.11, Town03, fixed 0.1 s steps, seed 7. Ego vehicle used CARLA physics and longitudinal `VehicleControl`. The target followed a deterministic kinematic trajectory. Positions and lane occupancy came from CARLA actor/map ground truth; there were no camera or perception sensors. These settings are POC parameters, not OEM or regulatory limits. This run does not establish real-world safety or production readiness.

Scenario/pipeline acceptance: %d of %d checks passed (`acceptance.json`). This checks that the demo scenario and response occurred; it is not a safety assessment.

Reference: [IIHS road and track testing of driver-assistance features](%s).

See `report.html`, `report.json`, raw CSVs, per-run `scenario.json`, `metadata.json`, and top-level `run.log` for the complete evidence trail.
""" % (comparison["run_id"],earlier,b[2],c[2],bm["first_brake_event_s"],cm["first_brake_event_s"],bm["min_positive_gap_m"],cm["min_positive_gap_m"],bm["min_time_headway_s"],cm["min_time_headway_s"],bm["in_lane_samples"],cm["in_lane_samples"],sum(1 for v in (acceptance or {}).get("checks", {}).values() if v),len((acceptance or {}).get("checks", {})),IIHS_URL)
    with open(os.path.join(run_dir,"summary.md"),"w",encoding="utf-8") as f:
        f.write(md)
    manifest=[]
    for root, dirs, files in os.walk(run_dir):
        for name in sorted(files):
            if name == "SHA256SUMS.txt":
                continue
            path=os.path.join(root,name)
            digest=hashlib.sha256(open(path,"rb").read()).hexdigest()
            manifest.append("%s  %s" % (digest,os.path.relpath(path,run_dir)))
    with open(os.path.join(run_dir,"SHA256SUMS.txt"),"w") as f:
        f.write("\n".join(manifest)+"\n")
    print(os.path.join(run_dir,"report.html"))
    print(os.path.join(run_dir,"summary.md"))


if __name__ == "__main__":
    main()
