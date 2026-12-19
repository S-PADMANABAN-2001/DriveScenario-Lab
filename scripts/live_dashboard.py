"""Low-overhead local viewer for live ACC evidence and soak events."""
from __future__ import print_function
import argparse
import base64
import csv
import datetime
import glob
import html
import json
import os
import struct
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
if __package__:
    from .evidence_paths import parse_time
else:
    from evidence_paths import parse_time


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_PARENT = os.path.dirname(ROOT)
PROJECT_ROOT = os.path.dirname(REPO_PARENT) if os.path.basename(REPO_PARENT).lower() == "worktrees" else ROOT
RUNS = os.environ.get("DRIVE_SCENARIO_RUNS_ROOT", os.path.join(PROJECT_ROOT, "runs"))

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DriveScenario Lab · ACC Live View</title>
<style>
:root{color-scheme:dark;--bg:#09111d;--panel:#111d2b;--panel2:#162538;--line:#27394d;--text:#edf4fb;--muted:#9db0c4;--cyan:#46c8e8;--lime:#a5e36d;--amber:#ffc857;--red:#ff7171}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 30% -20%,#173047 0,transparent 50%),var(--bg);color:var(--text);font:15px/1.45 Segoe UI,Arial,sans-serif}main{max-width:1500px;margin:auto;padding:26px}.top{display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid var(--line);padding-bottom:18px}.brand{display:flex;align-items:center;gap:13px}.mark{width:42px;height:42px;border-radius:13px;background:linear-gradient(145deg,#5ce1ed,#3f80cf);display:grid;place-items:center;font-weight:900;color:#07111c}.eyebrow,.small,.muted{color:var(--muted)}.eyebrow{text-transform:uppercase;letter-spacing:.14em;font-size:11px;font-weight:700}.top h1{font-size:24px;margin:2px 0}.pill{padding:7px 12px;border:1px solid var(--line);border-radius:99px;color:var(--lime);background:#10241e}.grid{display:grid;gap:16px}.kpis{grid-template-columns:repeat(5,minmax(130px,1fr));margin:18px 0}.card,.panel{background:linear-gradient(145deg,var(--panel),#0e1926);border:1px solid var(--line);border-radius:17px;box-shadow:0 12px 34px #0002}.card{padding:17px}.card .value{font-size:27px;font-weight:750;margin:6px 0 1px}.card .label{color:var(--muted);font-size:13px}.panel{padding:18px;margin:16px 0}.panelhead{display:flex;justify-content:space-between;align-items:end;gap:10px;margin-bottom:13px}.panel h2{margin:0;font-size:18px}.twocol{grid-template-columns:minmax(0,1.35fr) minmax(300px,.85fr)}.sensorgrid{grid-template-columns:repeat(2,minmax(0,1fr))}.sensor{background:#09131f;border:1px solid var(--line);border-radius:13px;overflow:hidden;min-width:0}.sensorhead{padding:11px 13px;display:flex;justify-content:space-between;border-bottom:1px solid var(--line);font-weight:650}.sensorbody{height:270px;display:grid;grid-template-rows:minmax(0,1fr);grid-template-columns:minmax(0,1fr);overflow:hidden;place-items:center;background:#07101a}.sensor img{width:100%;height:100%;object-fit:contain}.empty{color:#7f93a8;text-align:center;padding:20px}.sensorfoot{padding:10px 13px;color:var(--muted);font-size:12px}.chartwrap{height:290px}.chartwrap canvas{width:100%;height:100%}.alerts{display:flex;gap:8px;flex-wrap:wrap}.alert{padding:7px 10px;border-radius:9px;background:#172b3e;border:1px solid #314a62;color:#cde2f6}.alert.good{color:var(--lime);border-color:#315b43;background:#11251c}.alert.warn{color:var(--amber);border-color:#6c5128;background:#2a2112}.alert.bad{color:var(--red);border-color:#623439;background:#291719}.timeline{display:grid;gap:8px;max-height:280px;overflow:auto}.event{display:grid;grid-template-columns:105px 1fr auto;gap:12px;border-bottom:1px solid #203044;padding:8px 0}.event:last-child{border:0}.event time{color:var(--muted);font-variant-numeric:tabular-nums}.tag{color:var(--cyan);font-size:12px}.report{white-space:pre-wrap;color:#d9e5ef;background:#0a1521;border:1px solid var(--line);border-radius:11px;padding:14px}.footer{padding:20px 0;color:var(--muted);font-size:12px}a{color:var(--cyan)}@media(max-width:950px){.kpis{grid-template-columns:repeat(2,1fr)}.twocol,.sensorgrid{grid-template-columns:1fr}}@media(max-width:540px){main{padding:14px}.top{align-items:flex-start}.top h1{font-size:20px}.kpis{grid-template-columns:1fr 1fr}.event{grid-template-columns:1fr;gap:2px}}
</style></head><body><main>
<header class="top"><div class="brand"><div class="mark">DS</div><div><div class="eyebrow">DriveScenario Lab · ACC validation</div><h1>Live scenario room</h1><div class="small">A slower car cuts in. Watch what the two following-gap settings do.</div></div></div><div id="connection" class="pill">Connecting…</div></header>
<section class="panel" style="border-top:3px solid var(--cyan)">
<div class="eyebrow">Adaptive cruise control &nbsp; / &nbsp; Town03</div>
<h2 id="finding" style="font-size:clamp(20px,2.2vw,32px);margin:8px 0">Waiting for paired measurements</h2>
<div class="grid sensorgrid" id="comparison"></div>
<div class="panelhead" style="margin-top:16px"><b id="work"></b><span class="small">Cooling and downtime excluded</span></div>
<progress id="progress" max="21600" value="0" style="width:100%;accent-color:var(--lime)"></progress>
</section>
<section class="panel"><h2>Agent decisions</h2><div id="decisions" class="timeline"></div></section>
<section class="grid kpis"><article class="card"><div class="eyebrow">Campaign timeline</div><div id="elapsed" class="value">—</div><div id="session" class="label">Includes logged cooling and interruption time</div></article><article class="card"><div class="eyebrow">Passed cycles</div><div id="cycles" class="value">0</div><div id="cycleLabel" class="label">Evidence checks still pending</div></article><article class="card"><div class="eyebrow">Current stage</div><div id="stage" class="value">Idle</div><div id="scenario" class="label">Ready for CARLA</div></article><article class="card"><div class="eyebrow">Available memory</div><div id="memory" class="value">—</div><div class="label">Last supervisor reading</div></article><article class="card"><div class="eyebrow">Acceptance</div><div id="acceptance" class="value">Waiting</div><div id="acceptanceLabel" class="label">Scenario checks are not safety approval</div></article></section>
<section class="panel"><div class="panelhead"><div><div class="eyebrow">What needs attention</div><h2>Run alerts</h2></div><span class="small" id="updated">Updating every 3 seconds</span></div><div id="alerts" class="alerts"></div></section>
<section class="panel"><div class="panelhead"><div><div class="eyebrow">Directly from the saved CARLA trace</div><h2>Distance between the cars</h2></div><div class="small">Orange = baseline / Blue = candidate / Solid = measured gap · dashed = selected following distance</div></div><div class="chartwrap"><canvas id="chart"></canvas></div><div class="small">The chart updates while samples are written. After lane entry, a gap below the target triggers the demonstrator's brake request.</div></section>
<section class="panel"><div class="panelhead"><div><div class="eyebrow">Actual sensor files</div><h2>Camera and LiDAR, side by side</h2></div><div class="small">Camera and LiDAR share a frame number within each run when available</div></div><div class="grid sensorgrid"><article class="sensor"><div class="sensorhead"><span>Baseline · front camera</span><span id="bc">0 frames</span></div><div class="sensorbody"><img id="baselineCamera" alt="Latest saved baseline CARLA camera frame" hidden><div class="empty" id="bcEmpty">Waiting for baseline camera frame</div></div><div class="sensorfoot">CARLA RGB capture; overlay is simulator ground truth, not an object detector.</div></article><article class="sensor"><div class="sensorhead"><span>Baseline · roof LiDAR</span><span id="bl">0 scans</span></div><div class="sensorbody"><img id="baselineLidar" alt="Top down plot from latest baseline CARLA LiDAR returns" hidden><div class="empty" id="blEmpty">Waiting for baseline LiDAR scan</div></div><div class="sensorfoot">Top-down view is plotted from the raw CARLA point cloud.</div></article><article class="sensor"><div class="sensorhead"><span>Candidate · front camera</span><span id="cc">0 frames</span></div><div class="sensorbody"><img id="candidateCamera" alt="Latest saved candidate CARLA camera frame" hidden><div class="empty" id="ccEmpty">Waiting for candidate camera frame</div></div><div class="sensorfoot">CARLA RGB capture; overlay is simulator ground truth, not an object detector.</div></article><article class="sensor"><div class="sensorhead"><span>Candidate · roof LiDAR</span><span id="cl">0 scans</span></div><div class="sensorbody"><img id="candidateLidar" alt="Top down plot from latest candidate CARLA LiDAR returns" hidden><div class="empty" id="clEmpty">Waiting for candidate LiDAR scan</div></div><div class="sensorfoot">Top-down view is plotted from the raw CARLA point cloud.</div></article></div></section>
<section class="grid twocol"><article class="panel"><div class="panelhead"><div><div class="eyebrow">Latest work history</div><h2>Supervisor history</h2></div><span class="tag" id="logName">No active log</span></div><div id="timeline" class="timeline"></div></article><article class="panel"><div class="panelhead"><div><div class="eyebrow">Plain-language summary</div><h2>Morning report</h2></div></div><div id="morning" class="report">Waiting for the first supervisor event.</div></article></section>
<footer class="footer">Evidence stays in the local G: project folder. CARLA actor positions are ground truth; this demonstrator does not validate production vehicle safety.</footer></main>
<script>
const $=id=>document.getElementById(id);let lastStamp='';
function esc(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function fmt(s){s=Math.max(0,Math.floor(s||0));return String(Math.floor(s/3600)).padStart(2,'0')+':'+String(Math.floor(s%3600/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0')}
function draw(series){const c=$('chart'),r=c.getBoundingClientRect(),d=window.devicePixelRatio||1;c.width=Math.max(10,r.width*d);c.height=Math.max(10,r.height*d);const x=c.getContext('2d');x.scale(d,d);let w=r.width,h=r.height,L=48,R=12,T=14,B=32,pw=w-L-R,ph=h-T-B;x.clearRect(0,0,w,h);x.font='12px Segoe UI';x.strokeStyle='#25394e';x.fillStyle='#8fa5bb';for(let i=0;i<=4;i++){let y=T+ph*i/4;x.beginPath();x.moveTo(L,y);x.lineTo(L+pw,y);x.stroke();x.fillText((40-10*i)+' m',5,y+4)}for(let i=0;i<=7;i++){let xx=L+pw*i/7;x.beginPath();x.moveTo(xx,T);x.lineTo(xx,T+ph);x.stroke();x.fillText((i*2)+'s',xx-8,T+ph+18)}[['baseline','#ffad5a'],['candidate','#45c9ec']].forEach(([name,col])=>{let a=series[name]||[];for(let k=0;k<2;k++){x.beginPath();x.lineWidth=k?1.5:2.5;x.strokeStyle=col;x.globalAlpha=k?.55:1;x.setLineDash(k?[5,5]:[]);let started=false;a.forEach(p=>{let t=Number(p.sim_time_s),v=Number(k?p.desired_gap_m:p.gap_m);if(!Number.isFinite(t)||!Number.isFinite(v))return;let xx=L+Math.min(14,Math.max(0,t))/14*pw,yy=T+ph-(Math.min(40,Math.max(0,v))/40)*ph;if(!started){x.moveTo(xx,yy);started=true}else x.lineTo(xx,yy)});x.stroke()}x.globalAlpha=1;x.setLineDash([])});x.fillStyle='#9db0c4';x.fillText('Simulation time',w/2-43,h-4)}
async function setImage(id,empty,url,has){$(id).hidden=!has;$(empty).hidden=has;if(has){try{const r=await fetch(url,{cache:'no-store'});if(!r.ok)throw Error('Frame unavailable');const frame=await r.json();$(id).src='data:'+frame.type+';base64,'+frame.data}catch(e){$(id).hidden=true;$(empty).hidden=false}}}
function compareRuns(d){
 const metrics=['baseline','candidate'].map(k=>d.conditions[k].metrics);
 $('comparison').replaceChildren();
 metrics.forEach((m,i)=>{
 const box=document.createElement('div');box.className='card';box.style.color=i?'#45c9ec':'#ffad5a';
 const rows=d.traces[i?'candidate':'baseline'],last=rows.at(-1);
 box.textContent=(i?'Candidate  1.8 s':'Baseline  1.2 s')+'   /   '+(last?last.sim_time_s+' s recorded':'Waiting for samples')+
 (m.first_brake_event_s==null?'':'   /   Brake request '+m.first_brake_event_s+' s')+
 (m.min_positive_gap_m==null?'':'   /   Closest gap '+m.min_positive_gap_m.toFixed(2)+' m');
 $('comparison').appendChild(box)});
 const [a,b]=metrics;
 const delta=a.first_brake_event_s-b.first_brake_event_s,gap=b.min_positive_gap_m-a.min_positive_gap_m;
 $('finding').textContent=metrics.every(m=>Number.isFinite(m.first_brake_event_s)&&Number.isFinite(m.min_positive_gap_m))?
 'At 1.8 s, braking was requested '+(delta===0?'at the same time':Math.abs(delta).toFixed(2)+' s '+(delta>0?'earlier':'later'))+'. Minimum gap changed by '+(gap>0?'+':'')+gap.toFixed(2)+' m.':'Comparing how soon the car responds to a cut-in';
 $('work').textContent=fmt(d.active_seconds)+' of '+fmt(d.target_seconds)+' in passing cycles';
 $('progress').max=d.target_seconds;$('progress').value=d.active_seconds;
}
function paint(d){compareRuns(d);
 const feed=$('decisions');
 feed.replaceChildren();
 for(const message of d.decisions||[]){
   const row=document.createElement('div');
   row.className='alert';
   row.textContent=message;
   feed.appendChild(row);
 }
 if(!feed.childElementCount)feed.textContent='Waiting for the first agent decision';
$('connection').textContent=d.connected?'● Live · '+d.stage:'● No active run';$('connection').style.color=d.connected?'#a5e36d':'#9db0c4';$('elapsed').textContent=fmt(d.elapsed_seconds);$('session').textContent=d.session||'Includes logged cooling and interruption time';$('cycles').textContent=d.passed_cycles;$('cycleLabel').textContent=d.failed_cycles+' failed · '+d.interruptions+' interruptions · '+fmt(d.active_seconds)+' cycle work';$('stage').textContent=d.stage||'Idle';$('scenario').textContent=d.current_run?'ACC slower-car cut-in · '+d.current_run:'Ready for CARLA';$('memory').textContent=d.free_memory_mb==null?'—':Math.round(d.free_memory_mb/1024*10)/10+' GB';$('acceptance').textContent=d.acceptance||'Waiting';$('acceptance').style.color=d.acceptance==='passed'?'#a5e36d':d.acceptance==='failed'?'#ff7171':'#edf4fb';$('acceptanceLabel').textContent=d.acceptance==='passed'?'Scenario checks passed':'Checks track the demo pipeline, not road safety';$('logName').textContent=d.session||'No active log';$('updated').textContent='Updated '+new Date().toLocaleTimeString();let alerts=[];if(d.interruptions)alerts.push(['warn',d.interruptions+' recorded interruption(s)']);if(d.stage==='cooldown')alerts.push(['good','CARLA is stopped for the scheduled cooling break']);if(d.stage==='paused_low_memory')alerts.push(['bad','Paused safely: free memory is below the configured floor']);if(d.stage==='interrupted')alerts.push(['warn','Run was interrupted; last checkpoint is preserved']);if(d.stage==='running')alerts.push(['good','Scenario pipeline is collecting evidence']);if(d.stage==='failed')alerts.push(['bad','Cycle failed. Inspect the attempt log before restarting.']);if(d.acceptance==='failed')alerts.push(['bad','Latest scenario acceptance failed; inspect the run log']);if(d.sensor_errors)alerts.push(['bad',d.sensor_errors+' sensor callback error(s)']);if(!alerts.length)alerts.push(['','No active alerts']);$('alerts').innerHTML=alerts.map(a=>'<span class="alert '+a[0]+'">'+esc(a[1])+'</span>').join('');draw(d.traces||{});[['baseline','Camera','camera','bc'],['baseline','LiDAR','lidar','bl'],['candidate','Camera','camera','cc'],['candidate','LiDAR','lidar','cl']].forEach(([condition,label,kind,count])=>{let n=(d.conditions[condition]||{})[kind+'_count']||0;$(count).textContent=n+' '+(kind==='camera'?'frames':'scans')+' / '+(d.conditions[condition].pair||'unpaired');let id=condition+(kind==='camera'?'Camera':'Lidar'),empty=count+'Empty';setImage(id,empty,'/'+(kind==='camera'?'frame/camera':'frame/lidar')+'?condition='+condition,n>0)});$('timeline').innerHTML=(d.events||[]).slice(-12).reverse().map(e=>'<div class="event"><time>'+esc(e.time||'')+'</time><span>'+esc(e.message||e.event||'event')+'</span><span class="tag">'+esc(e.status||'')+'</span></div>').join('')||'<div class="empty">The run log will appear here.</div>';$('morning').textContent=d.morning||'Waiting for run evidence.'}
async function refresh(){try{const r=await fetch('/api/status',{cache:'no-store'});const d=await r.json();paint(d);if(d.stage==='stale'){const a=document.createElement('span');a.className='alert bad';a.textContent='Supervisor heartbeat is stale. Check the terminal before resuming.';$('alerts').appendChild(a)}}catch(e){$('connection').textContent='Dashboard reconnecting…'}}refresh();setInterval(refresh,3000);window.addEventListener('resize',()=>refresh());
</script></body></html>'''


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (IOError, ValueError):
        return {}


def read_events(path):
    out = []
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except IOError:
        pass
    return out


def latest_dir(pattern, activity_file=None):
    matches = [p for p in glob.glob(os.path.join(RUNS, pattern)) if os.path.isdir(p)]
    if activity_file:
        return max(matches, key=lambda p: os.path.getmtime(os.path.join(p, activity_file)) if os.path.isfile(os.path.join(p, activity_file)) else os.path.getmtime(p)) if matches else None
    return max(matches, key=os.path.getmtime) if matches else None


def sensor_files(folder, suffix):
    return sorted(glob.glob(os.path.join(folder, "sensors", "*", "*" + suffix))) if os.path.isdir(folder) else []


def status_data():
    soak_dir = latest_dir("acc-soak-*", "soak.jsonl")
    log_path = os.path.join(soak_dir, "soak.jsonl") if soak_dir else ""
    events = read_events(log_path) if log_path else []
    checkpoint = read_json(os.path.join(soak_dir, "checkpoint.json")) if soak_dir else {}
    result = read_json(os.path.join(soak_dir, "result.json")) if soak_dir else {}
    all_cycles = [e for e in events if e.get("event") == "cycle"]
    passed = sum(1 for e in all_cycles if e.get("status") == "passed")
    failed = sum(1 for e in all_cycles if e.get("status") == "failed")
    interruptions = sum(1 for e in events if e.get("event") in ("interruption_reported", "cycle_interrupted", "exception", "stop"))
    start = next((e for e in events if e.get("event") == "start"), {})
    latest_cycle = next((e for e in reversed(all_cycles) if e.get("run_dir")), {})
    # The current CARLA run exists before its cycle is committed to the log.
    run_dir = latest_dir("acc-cutin-*")
    run_name = os.path.basename(run_dir) if run_dir else None
    conditions = {}
    traces = {}
    latest_event = None
    total_sensor_errors = 0
    for name in ("baseline", "candidate"):
        folder = os.path.join(run_dir, name) if run_dir else ""
        samples = []
        sample_path = os.path.join(folder, "samples.csv") if folder else ""
        if os.path.isfile(sample_path):
            try:
                with open(sample_path, "r", encoding="utf-8-sig", newline="") as f:
                    samples = list(csv.DictReader(f))[-240:]
            except (IOError, csv.Error):
                pass
        traces[name] = samples
        cams, lids = sensor_files(folder, ".png"), sensor_files(folder, ".bin")
        camera_map = {os.path.splitext(os.path.basename(f))[0]: f for f in cams}
        lidar_map = {os.path.splitext(os.path.basename(f))[0]: f for f in lids}
        pair = max(camera_map.keys() & lidar_map.keys(), default=None)
        metrics = read_json(os.path.join(folder, "metrics.json")) if folder else {}
        meta = read_json(os.path.join(folder, "metadata.json")) if folder else {}
        total_sensor_errors += int(metrics.get("sensor_error_count", len(meta.get("sensor_errors", []))) or 0)
        if samples:
            latest_event = next((r.get("event") for r in reversed(samples) if r.get("event")), latest_event)
        conditions[name] = {"pair": pair, "camera_count": len(cams), "lidar_count": len(lids), "camera_latest": camera_map.get(pair) or (cams[-1] if cams else None), "lidar_latest": lidar_map.get(pair) or (lids[-1] if lids else None), "sample_count": len(samples), "metrics": metrics}
    acceptance = read_json(os.path.join(run_dir, "acceptance.json")) if run_dir else {}
    stage = "idle"
    if events:
        stage = events[-1].get("stage") or events[-1].get("event", "idle")
        if events[-1].get("event") == "cooldown_start":
            stage = "cooldown"
        elif events[-1].get("event") == "interruption_reported":
            stage = "interrupted"
        elif events[-1].get("event") == "low_memory_pause":
            stage = "paused_low_memory"
        elif events[-1].get("event") == "finish":
            stage = events[-1].get("status", "finished")
        elif events[-1].get("event") == "resume":
            stage = "running"
        elif events[-1].get("event") == "cycle_start":
            stage = "running"
        elif events[-1].get("event") == "carla_started":
            stage = "starting"
        if stage in ("running", "cooldown", "starting"):
            try:
                last_seen = parse_time(events[-1]["utc"])
                age = (datetime.datetime.now(datetime.timezone.utc) - last_seen).total_seconds()
                if age > (240 if stage == "starting" else 120):
                    stage = "stale"
            except (KeyError, ValueError, TypeError):
                pass
    elif result:
        stage = result.get("status", "finished")
    observed_start = start.get("utc")
    elapsed = 0
    if observed_start:
        try:
            then = parse_time(observed_start)
            end_stamp = result.get("ended_utc") or result.get("observed_utc")
            if not end_stamp and events and events[-1].get("event") == "finish":
                end_stamp = events[-1].get("utc")
            until = parse_time(end_stamp) if end_stamp else datetime.datetime.now(datetime.timezone.utc)
            elapsed = max(0.0, (until - then).total_seconds())
        except ValueError:
            pass
    active_seconds = 0.0
    for cycle_event in all_cycles:
        if cycle_event.get("status") != "passed":
            continue
        try:
            started = parse_time(cycle_event["started_utc"])
            ended = parse_time(cycle_event["ended_utc"])
            active_seconds += max(0.0, (ended - started).total_seconds())
        except (ValueError, KeyError):
            continue
    finished = events[-1].get("event") == "finish" if events else bool(result)
    event_tail = []
    for e in events[-16:]:
        t = e.get("utc") or e.get("ended_utc") or e.get("observed_utc") or ""
        try:
            t = parse_time(t).strftime("%H:%M:%S UTC")
        except (ValueError, AttributeError):
            pass
        msg = e.get("message") or e.get("reason") or e.get("status") or e.get("event", "event")
        if e.get("event") == "cycle":
            msg = "Cycle %s — %s, acceptance %s" % (e.get("index", "?"), e.get("status", "?"), e.get("acceptance", "unknown"))
        elif e.get("event") == "cooldown_start":
            msg = "Cooling break — CARLA stopped"
        elif e.get("event") == "interruption_reported":
            msg = "Interruption recorded — " + str(e.get("cause", "system stopped"))
        elif e.get("event") == "resume":
            msg = "Resumed at next uncompleted cycle"
        event_tail.append({"time": t, "message": str(msg), "event": e.get("event"), "status": e.get("status")})
    memory_values = [e.get("free_memory_mb") for e in reversed(events) if e.get("free_memory_mb") is not None]
    free_mb = memory_values[0] if memory_values else checkpoint.get("free_memory_mb")
    target = int(start.get("target_cycles", 0) or 0)
    total = ""
    if acceptance.get("status"):
        total = acceptance.get("status")
    elif latest_event:
        total = "Pending"
    if finished:
        line1 = "%d ACC pipeline cycles were recorded; %d passed and %d failed." % (len(all_cycles), passed, failed)
        line2 = "%d interruption events are in the log. The last scenario event was: %s." % (interruptions, latest_event or "No sample event captured yet")
    else:
        line1 = "%d cycles have passed so far; the supervisor state is %s." % (passed, stage)
        line2 = "%d interruptions are recorded. The latest scenario event is: %s." % (interruptions, latest_event or "Waiting for the first sample")
    if failed:
        line3 = "Review each failed cycle log; this report does not hide failed or incomplete work."
    elif interruptions:
        line3 = "The interruption history is preserved. Completed cycles remain recorded."
    else:
        line3 = "This is pipeline evidence from CARLA ground truth, not a real-road safety result."
    decisions = [e.get("message") for e in events if e.get("event") == "agent"][-6:]
    return {"decisions": decisions, "connected": stage in ("agents", "running", "starting", "cycle", "heartbeat", "carla_started", "cooldown", "cooldown_end"), "stage": stage, "session": os.path.basename(soak_dir) if soak_dir else None, "elapsed_seconds": elapsed, "active_seconds": active_seconds, "passed_cycles": passed, "failed_cycles": failed, "target_seconds": checkpoint.get("target_work_seconds", 21600), "target_cycles": target, "interruptions": interruptions, "current_run": run_name, "acceptance": total, "free_memory_mb": free_mb, "sensor_errors": total_sensor_errors, "conditions": conditions, "traces": traces, "events": event_tail, "morning": line1 + "\n" + line2 + "\n" + line3, "log_path": log_path, "finished": finished}


def image_response(path):
    if not path or not os.path.isfile(path):
        return 404, "text/plain; charset=utf-8", b"No sensor frame saved yet."
    try:
        with open(path, "rb") as f:
            data = f.read()
            if not data.startswith(b'\x89PNG\r\n\x1a\n'):
                return 404, "text/plain; charset=utf-8", b"Invalid PNG frame."
            return 200, "image/png", data
    except IOError:
        return 404, "text/plain; charset=utf-8", b"Sensor frame is not ready."


def lidar_response(path):
    if not path or not os.path.isfile(path):
        return image_response(None)
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except IOError:
        return image_response(None)
    point_total = len(raw) // 16
    stride = max(1, point_total // 1300)
    points = []
    for i in range(0, point_total, stride):
        x, y, z, intensity = struct.unpack_from("<ffff", raw, i * 16)
        if 0 <= x <= 45 and abs(y) <= 22:
            px = 270 + y / 44.0 * 500
            py = 263 - x / 45.0 * 235
            points.append('<circle cx="%.1f" cy="%.1f" r="1.7" fill="#5be0ee" opacity="%.2f"/>' % (px, py, max(.3, min(.9, .3 + intensity * .6))))
    body = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 300" style="background:#07101a"><g stroke="#294257" fill="none">' + ''.join('<line x1="24" y1="%d" x2="516" y2="%d"/><circle cx="270" cy="263" r="%d"/>' % (263-r*235//45,263-r*235//45,r*235//45) for r in (10,20,30,40)) + '</g><g>' + ''.join(points) + '</g><path d="M260 270 L270 246 L280 270Z" fill="#ffc857"/><text x="22" y="22" fill="#aabbd0" font-size="12">CARLA raw points · forward 45 m</text></svg>'
    return 200, "image/svg+xml; charset=utf-8", body.encode("utf-8")


def json_bytes(value):
    # Encode HTML entities as JSON escapes so clients recover the original strings.
    encoded = html.escape(json.dumps(value, ensure_ascii=True), quote=False)
    return (encoded.replace("&lt;", "\\u003c").replace("&gt;", "\\u003e")
            .replace("&amp;", "\\u0026")).encode("utf-8")


class DashboardHandler(BaseHTTPRequestHandler):
    def send_headers(self, code, content_type, length):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            page = PAGE.encode("utf-8")
            self.send_headers(200, "text/html; charset=utf-8", len(page))
            self.wfile.write(page)
            return
        elif parsed.path == "/api/status":
            payload = json_bytes(status_data())
            self.send_headers(200, "application/json; charset=utf-8", len(payload))
            self.wfile.write(payload)
            return
        elif parsed.path in ("/frame/camera", "/frame/lidar"):
            condition = parse_qs(parsed.query).get("condition", ["baseline"])[0]
            if condition not in ("baseline", "candidate"):
                self.send_error(400, "condition must be baseline or candidate")
                return
            data = status_data()["conditions"].get(condition, {})
            response = image_response(data.get("camera_latest")) if parsed.path.endswith("camera") else lidar_response(data.get("lidar_latest"))
            code, _content_type, body = response
            if code != 200:
                self.send_error(404, "Frame not ready")
                return
            frame_type = "image/png" if parsed.path.endswith("camera") else "image/svg+xml"
            payload = json_bytes({"type": frame_type, "data": base64.b64encode(body).decode("ascii")})
            self.send_headers(200, "application/json; charset=utf-8", len(payload))
            self.wfile.write(payload)
            return
        else:
            self.send_error(404)
            return

    def log_message(self, _format, *_args):
        return


def main():
    parser = argparse.ArgumentParser(description="Serve a local live ACC run dashboard")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), DashboardHandler)
    print("ACC live dashboard on 127.0.0.1, port %d" % args.port)
    print("Local-only server; press Ctrl+C to stop.")
    try:
        # Loopback only; this viewer has no credentials or remote listener.
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
