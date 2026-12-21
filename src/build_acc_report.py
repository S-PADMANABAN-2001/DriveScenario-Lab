"""Build a lightweight, offline client-facing report from real CARLA ACC traces."""
from __future__ import print_function
import argparse
import csv
import hashlib
import html
import json
import math
import os
import shutil
import struct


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


def bbox_overlay(record, width, height):
    matrix = record.get("world_to_sensor")
    vertices = record.get("target_bbox_world_vertices")
    if not matrix or not vertices:
        return ""
    fov = 100.0
    focal = width / (2.0 * math.tan(math.radians(fov / 2.0)))
    projected = []
    for point in vertices:
        x, y, z = point["x"], point["y"], point["z"]
        cam_x = sum(matrix[0][i] * v for i, v in enumerate((x, y, z, 1.0)))
        cam_y = sum(matrix[1][i] * v for i, v in enumerate((x, y, z, 1.0)))
        cam_z = sum(matrix[2][i] * v for i, v in enumerate((x, y, z, 1.0)))
        if cam_x > 0.1:
            projected.append((focal * cam_y / cam_x + width / 2.0, -focal * cam_z / cam_x + height / 2.0))
    if len(projected) < 2:
        return ""
    x1=max(0,min(p[0] for p in projected)); y1=max(0,min(p[1] for p in projected))
    x2=min(width,max(p[0] for p in projected)); y2=min(height,max(p[1] for p in projected))
    if x2 <= x1 or y2 <= y1:
        return ""
    return '<svg class="bbox" viewBox="0 0 %d %d" aria-label="Simulator ground truth target box"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/><text x="%.1f" y="%.1f">CARLA GROUND TRUTH</text></svg>' % (width,height,x1,y1,x2-x1,y2-y1,x1,max(12,y1-5))


def lidar_svg(path, record):
    raw = open(path, "rb").read()
    width, height = 540, 300
    margin = 26
    side_range, forward_range = 22.0, 45.0
    points = []
    for x, y, z, intensity in struct.iter_unpack("<ffff", raw[:len(raw) - len(raw) % 16]):
        if 0.0 <= x <= forward_range and abs(y) <= side_range:
            px = margin + (y + side_range) / (2 * side_range) * (width - margin * 2)
            py = height - margin - x / forward_range * (height - margin * 2)
            opacity = max(0.25, min(0.9, 0.25 + intensity * 0.65))
            points.append('<circle cx="%.1f" cy="%.1f" r="1.2" fill="#78d4ff" opacity="%.2f"/>' % (px,py,opacity))
    guides=[]
    for distance in (10,20,30,40):
        y=height-margin-distance/forward_range*(height-margin*2)
        guides.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#38506a"/><text x="%d" y="%.1f" fill="#91a4ba" font-size="10">%dm</text>' % (margin,y,width-margin,y,margin+3,y-2,distance))
    return '<svg class="lidar" viewBox="0 0 %d %d" role="img" aria-label="Top-down view rendered from raw CARLA LiDAR point cloud">%s<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#f4c95d" stroke-width="2"/>%s</svg>' % (width,height,"".join(guides),width/2,height-margin,width/2,height-margin-18,"".join(points))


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
    sensor_evidence = []
    assets_dir = os.path.join(run_dir, "report-assets")
    os.makedirs(assets_dir, exist_ok=True)
    for item in comparison["runs"]:
        label = item["label"]
        rows = read_rows(os.path.join(run_dir,label,"samples.csv"))
        run_items.append((label, rows, item["time_gap_s"], item["metrics"], item["events"]))
        manifest_path = os.path.join(run_dir,label,"sensor_manifest.jsonl")
        records=[]
        if os.path.isfile(manifest_path):
            with open(manifest_path,"r") as f:
                records=[json.loads(line) for line in f if line.strip()]
        rgb=[x for x in records if x.get("sensor")=="camera_front"]
        lidar=[x for x in records if x.get("sensor")=="lidar_roof"]
        brake=item["metrics"].get("first_brake_event_s")
        chosen_rgb=min(rgb,key=lambda x:abs(x["timestamp_s"]-brake)) if rgb and brake is not None else (rgb[0] if rgb else None)
        chosen_lidar=min(lidar,key=lambda x:abs(x["timestamp_s"]-brake)) if lidar and brake is not None else (lidar[0] if lidar else None)
        if chosen_rgb:
            asset="%s-camera-brake.png" % label
            shutil.copyfile(os.path.join(run_dir,label,chosen_rgb["file"].replace("/",os.sep)),os.path.join(assets_dir,asset))
            chosen_rgb=dict(chosen_rgb,report_asset=asset,overlay=bbox_overlay(chosen_rgb,640,360))
        if chosen_lidar:
            asset="%s-lidar-brake.svg" % label
            svg=lidar_svg(os.path.join(run_dir,label,chosen_lidar["file"].replace("/",os.sep)),chosen_lidar)
            with open(os.path.join(assets_dir,asset),"w",encoding="utf-8") as f: f.write(svg)
            chosen_lidar=dict(chosen_lidar,report_asset=asset,svg=svg)
        sensor_evidence.append({"label":label,"camera":chosen_rgb,"lidar":chosen_lidar,"camera_count":len(rgb),"lidar_count":len(lidar)})
    by_name = {x[0]: x for x in run_items}
    b = by_name["baseline"]
    c = by_name["candidate"]
    bm, cm = b[3], c[3]
    earlier = round(bm["first_brake_event_s"] - cm["first_brake_event_s"], 2)
    sensor_json=[]
    for x in sensor_evidence:
        sensor_json.append({
            "label": x["label"],
            "camera_count": x["camera_count"],
            "lidar_count": x["lidar_count"],
            "camera": None if not x["camera"] else {
                "frame": x["camera"]["frame"],
                "timestamp_s": x["camera"]["timestamp_s"],
                "file": x["camera"]["report_asset"],
                "annotation": "CARLA ground-truth target bounding box"},
            "lidar": None if not x["lidar"] else {
                "frame": x["lidar"]["frame"],
                "timestamp_s": x["lidar"]["timestamp_s"],
                "file": x["lidar"]["report_asset"],
                "point_count": x["lidar"].get("point_count", 0)}})
    data = {"run_id": comparison["run_id"], "map": comparison["map"], "provenance": "CARLA 0.9.11, actor/map ground truth, synchronized fixed-step simulation; ego vehicle uses CARLA physics and VehicleControl. This does not test camera perception or represent a production ACC safety result.", "acceptance": acceptance, "sensors": sensor_json, "baseline": {"time_gap_s": b[2], "metrics": bm, "events": b[4]}, "candidate": {"time_gap_s": c[2], "metrics": cm, "events": c[4]}, "interpretation": {"candidate_braked_earlier_by_s": earlier, "meaning": "The larger configured simulation time gap requested braking earlier in this cut-in run. This is a demonstrator result, not proof of safer real-world behavior."}, "source": {"title": "IIHS examines driver-assistance features in road and track tests", "url": IIHS_URL}}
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
        cards.append('<article class="metric %s"><div class="eyebrow">%s · simulation setting</div><div class="big">%.1f <small>seconds</small></div><div class="label">Configured following gap</div><hr/><div class="kv"><span>Brake request</span><b>%s</b></div><div class="kv"><span>Closest measured gap</span><b>%.2f m</b></div><div class="kv"><span>Lowest measured headway</span><b>%.2f s</b></div><div class="kv"><span>Front-camera frames</span><b>%d</b></div><div class="kv"><span>LiDAR scans</span><b>%d</b></div></article>' % (cls,name.title(),gap,ev,metrics["min_positive_gap_m"],metrics["min_time_headway_s"],metrics.get("camera_frames",0),metrics.get("lidar_frames",0)))
    sensor_panels=[]
    for ev in sensor_evidence:
        label=ev["label"].title()
        cam=ev["camera"]
        lid=ev["lidar"]
        if cam:
            sensor_panels.append('<article class="sensorcard"><h3>%s · front camera · t=%.2f s</h3><div class="imagewrap"><img src="report-assets/%s" alt="Raw CARLA front camera frame for %s">%s</div><p class="small">RGB frame %s. Yellow box is projected from CARLA’s target-actor ground truth for review; it is not an object detector output.</p></article>' % (label,cam["timestamp_s"],cam["report_asset"],label,cam.get("overlay",""),cam["frame"]))
        if lid:
            sensor_panels.append('<article class="sensorcard"><h3>%s · roof LiDAR · t=%.2f s</h3>%s<p class="small">Raw scan frame %s · %s points, shown in top-down forward range. This plot is generated from CARLA LiDAR returns, with distance rings.</p></article>' % (label,lid["timestamp_s"],lid["svg"],lid["frame"],lid.get("point_count",0)))
    title = "ACC cut-in: the effect of a longer following gap"
    earlier_copy = "The longer-gap setting asked the car to brake <strong>%.1f seconds earlier</strong> in this run." % earlier
    checkline = "Scenario checks: %d of %d passed (these check the demo pipeline, not vehicle safety)." % (sum(1 for v in (acceptance or {}).get("checks", {}).values() if v), len((acceptance or {}).get("checks", {})))
    content = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s</title><style>
:root{color-scheme:dark;--bg:#08111e;--panel:#101d2e;--line:#26384c;--muted:#a7b6c9;--text:#f3f7fb;--cyan:#38bdf8;--orange:#fb923c;--green:#34d399}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 72%% -15%%,#163252 0,transparent 48%%),var(--bg);color:var(--text);font:16px/1.55 Segoe UI,Arial,sans-serif}.wrap{max-width:1140px;margin:auto;padding:36px 26px 50px}.tag{display:inline-block;color:#8bdcff;border:1px solid #27506b;border-radius:20px;padding:5px 12px;font-size:12px;letter-spacing:.08em;text-transform:uppercase}.hero{padding:24px 0 18px}h1{font-size:clamp(34px,5vw,58px);line-height:1.05;max-width:820px;margin:16px 0}h2{font-size:22px;margin:0 0 14px}h3{font-size:16px;margin:0 0 10px}p{color:var(--muted);margin:8px 0}.lede{font-size:19px;max-width:760px}.status{background:#0b2430;border:1px solid #1f5960;border-radius:12px;padding:14px 18px;margin:20px 0;display:flex;gap:12px;align-items:center}.check{color:var(--green);font-size:22px}.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin:20px 0}.metric,.panel,.sensorcard{background:linear-gradient(150deg,#132238,#0d1928);border:1px solid var(--line);border-radius:16px;padding:21px}.metric.baseline{border-top:3px solid var(--orange)}.metric.candidate{border-top:3px solid var(--cyan)}.eyebrow{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em}.big{font-size:46px;font-weight:750;line-height:1.25;margin-top:4px}.big small{font-size:15px;font-weight:500;color:var(--muted)}.label{color:var(--muted)}hr{border:0;border-top:1px solid var(--line);margin:16px 0}.kv{display:flex;justify-content:space-between;gap:15px;padding:5px 0;color:var(--muted)}.kv b{color:var(--text);text-align:right}.panel{margin:16px 0}.legend{display:inline-flex;gap:8px;align-items:center;margin:0 18px 12px 0;color:var(--muted);font-size:14px}.legend b{color:var(--text)}.dot{width:9px;height:9px;border-radius:50%%;display:inline-block}.dot.baseline{background:var(--orange)}.dot.candidate{background:var(--cyan)}svg{width:100%%;height:auto;background:#091422;border-radius:10px}.sensorgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.sensorcard{min-width:0}.imagewrap{position:relative;width:100%%;aspect-ratio:16/9;overflow:hidden;background:#091422;border-radius:10px}.imagewrap img{position:absolute;width:100%%;height:100%%;object-fit:contain}.bbox{position:absolute;width:100%%;height:100%%;left:0;top:0;background:transparent}.bbox rect{stroke:#f6d365;stroke-width:2;fill:#f6d365;fill-opacity:.08}.bbox text{fill:#fff1a8;font-size:11px;font-weight:bold;paint-order:stroke;stroke:#08111e;stroke-width:2px}.lidar{width:100%%;height:auto}.grid{stroke:#24364a;stroke-width:1}.axis{stroke:#73859b;stroke-width:1}.tick{fill:#a7b6c9;font-size:12px}.axislabel{fill:#dce8f5;font-size:13px}.note{border-left:3px solid #fbbf24;padding:10px 14px;background:#28220f;border-radius:0 8px 8px 0;color:#e7d7a7}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.step{padding:14px;border:1px solid var(--line);border-radius:12px;background:#0b1725}.step b{display:block;margin-bottom:5px}.small{font-size:13px}.source{font-size:14px}.source a{color:#78d5ff}.footer{padding-top:12px;border-top:1px solid var(--line);margin-top:26px;color:var(--muted)}@media(max-width:700px){.cards,.steps,.sensorgrid{grid-template-columns:1fr}.wrap{padding:22px 16px}.big{font-size:38px}}
</style></head><body><main class="wrap"><span class="tag">Real CARLA run · %(run_id)s · Town03</span><header class="hero"><h1>%(title)s</h1><p class="lede">A slower car moves into the lane ahead. We compare how two following-gap settings change when the demo controller asks the ego car to brake.</p></header><div class="status"><span class="check">✓</span><span><b>Observed in simulation:</b> %(earlier)s<br/><span class="small">%(checkline)s</span></span></div><section class="cards">%(cards)s</section><section class="panel"><h2>What happened over time</h2><div>%(legend)s</div>%(chart)s<p class="small">Solid lines show the measured distance between vehicles. Dashed lines show each setting’s requested following distance at the ego’s current speed. A request to brake begins when measured gap falls below the configured gap. Data: synchronized CARLA actor positions and speeds.</p></section><section class="panel"><h2>What the sensors captured</h2><p class="small">The front camera stores RGB frames; the LiDAR stores raw x, y, z, intensity returns. Each view below is selected at the closest sensor time to that run’s first brake request. The yellow camera box is computed from CARLA actor ground truth, not a perception model.</p><div class="sensorgrid">%(sensor_panels)s</div></section><section class="panel"><h2>The story in three steps</h2><div class="steps"><div class="step"><b>1 · A car cuts in</b><span class="small">A slower target moves from the adjacent lane into the ego vehicle’s path.</span></div><div class="step"><b>2 · The gap shrinks</b><span class="small">The controller compares measured distance with the selected time-gap setting.</span></div><div class="step"><b>3 · Braking starts</b><span class="small">A longer setting requests braking earlier in this repeatable simulation.</span></div></div></section><section class="panel"><h2>How to read this result</h2><p>This is a simulation, not an OEM calibration. Both time-gap values and the controller logic are demonstrator parameters. A later minimum headway can be below its configured value because the vehicle takes time to respond after braking begins.</p><p class="note">CARLA supplies perfect actor positions here. This run does not evaluate cameras, object detection, sensor delay, road traffic variation, or production-vehicle safety. A real-world safety conclusion cannot be drawn from this result.</p><p class="source">Why test cut-ins: <a href="%(source_url)s" rel="noreferrer">%(source_title)s</a> (IIHS discusses the limits of driver-assistance features in road and track testing).</p></section><footer class="footer small">Evidence: <code>baseline/samples.csv</code>, <code>candidate/samples.csv</code>, sensor PNG and BIN frames, scenario and metadata JSON, and <code>run.log</code> in this run folder. Python standard library only; report works offline.</footer></main></body></html>''' % {"title":html.escape(title),"run_id":html.escape(comparison["run_id"]),"earlier":earlier_copy,"checkline":checkline,"cards":"".join(cards),"legend":"".join(labels),"chart":chart([(x[0],x[1],x[2]) for x in run_items]),"sensor_panels":"".join(sensor_panels),"source_url":IIHS_URL,"source_title":"IIHS examines driver-assistance features in road and track tests"}
    with open(os.path.join(run_dir,"report.html"),"w",encoding="utf-8") as f:
        f.write(content)
    md = """# ACC cut-in run %s

## Plain-language finding

A slower vehicle entered the ego car's lane. The 1.8 s time-gap candidate requested braking %.1f seconds earlier than the 1.2 s baseline in this CARLA run.

| Measure | Baseline | Candidate |
|---|---:|---:|
| Configured simulation time gap | %.1f s | %.1f s |
| First brake request | %.1f s | %.1f s |
| Minimum positive gap | %.2f m | %.2f m |
| Minimum measured headway | %.2f s | %.2f s |
| In-lane samples | %d | %d |

## Provenance and limits

CARLA 0.9.11, Town03, fixed 0.1 s steps, seed 7. Ego vehicle used CARLA physics and longitudinal `VehicleControl`. The target followed a deterministic kinematic trajectory. Positions and lane occupancy came from CARLA actor/map ground truth; camera and LiDAR captured supplementary evidence. The controller used actor/map ground truth. These settings are simulation parameters, not OEM or regulatory limits. This run does not establish real-world safety or production readiness.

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
