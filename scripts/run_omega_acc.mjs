import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const PROJECT_ROOT=path.basename(path.dirname(ROOT)).toLowerCase()==='worktrees'?path.dirname(path.dirname(ROOT)):ROOT;
const omegaEntry=root=>path.join(root,'node_modules','@future-agi','omega-core','dist','index.js');
const omegaPath=fs.existsSync(omegaEntry(ROOT))?omegaEntry(ROOT):omegaEntry(PROJECT_ROOT);
const bundle=path.join(path.dirname(omegaPath),'omega-project-bundle.mjs');
const omega=await import(pathToFileURL(fs.existsSync(bundle)?bundle:omegaPath).href);
const {defineWorkflow,toolStep,tool,createOmega}=omega;
const PY='F:/CARLA_0.9.11/WindowsNoEditor/PythonAPI/examples/carla911_env/Scripts/python.exe';
const runRoot=process.env.DRIVE_SCENARIO_RUNS_ROOT||path.join(ROOT,'runs');
const records=[]; let activeRun=null;
const utc=()=>new Date().toISOString();
function latestRun(){return fs.readdirSync(runRoot,{withFileTypes:true}).filter(x=>x.isDirectory()&&x.name.startsWith('acc-cutin-')).map(x=>path.join(runRoot,x.name)).sort((a,b)=>fs.statSync(b).mtimeMs-fs.statSync(a).mtimeMs)[0];}
function save(name,obj){fs.writeFileSync(path.join(activeRun,name),JSON.stringify(obj,null,2));}
function call(exe,args,opts={}){const r=spawnSync(exe,args,{cwd:ROOT,encoding:'utf8',windowsHide:true,...opts});if(r.status!==0)throw new Error(`${exe} failed (${r.status}): ${(r.stderr||r.stdout||'').slice(-1800)}`);return r.stdout||'';}
function scanTree(dir,base=dir,out=[]){for(const ent of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,ent.name);if(ent.isDirectory()){if(['node_modules','.git','.venv','runs','worktrees'].includes(ent.name))continue;scanTree(p,base,out);}else if(/\.(py|ps1|mjs|js|json)$/.test(ent.name))out.push(p);}return out;}
const stages={
 scenario:()=>{const cfg=JSON.parse(fs.readFileSync(process.env.ACC_SCENARIO || path.join(ROOT,'data/scenarios/acc_cutin_v1.json'),'utf8').replace(/^\uFEFF/,''));if(cfg.simulator.version!=='0.9.11'||cfg.scenario.candidate_time_gap_s<=cfg.scenario.baseline_time_gap_s)throw new Error('Scenario config invalid');activeRun=latestRun();return {role:'Scenario & provenance agent',scenario_id:cfg.id,source:cfg.source.url,parameters_valid:true,existing_sensor_run:activeRun};},
 simulate:()=>{
 if(process.argv.includes('--recorded')){
   const replay=path.join(runRoot,'acc-cutin-recorded');
   if(!fs.existsSync(path.join(replay,'comparison.json')))throw Error('Missing recorded run');
   activeRun=replay;
   return {role:'Recorded evidence import',run_dir:activeRun,source:'offline recovery drill'};
 }
 call(PY,[path.join(ROOT,'src/run_carla_acc.py'),'--out',runRoot,'--scenario-config',process.env.ACC_SCENARIO || path.join(ROOT,'data/scenarios/acc_cutin_v1.json'),'--port',process.env.ACC_PORT||'2000']);activeRun=latestRun();return {role:'CARLA execution agent',run_dir:activeRun,acceptance:JSON.parse(fs.readFileSync(path.join(activeRun,'acceptance.json'),'utf8')).status};},
 report:()=>{if(!activeRun)activeRun=latestRun();call(PY,[path.join(ROOT,'src/build_acc_report.py'),'--run-dir',activeRun]);return {role:'Evidence & analysis agent',run_dir:activeRun,report:path.join(activeRun,'report.html'),camera_frames:JSON.parse(fs.readFileSync(path.join(activeRun,'baseline/metrics.json'),'utf8')).camera_frames,lidar_frames:JSON.parse(fs.readFileSync(path.join(activeRun,'baseline/metrics.json'),'utf8')).lidar_frames};},
 requirements:()=>{if(!activeRun)activeRun=latestRun();call('G:/NightShift_H/tools/node-v22.23.5-win-x64/node.exe',[path.join(ROOT,'scripts/validate_acc_requirements.mjs'),activeRun]);const result=JSON.parse(fs.readFileSync(path.join(activeRun,'requirements-validation.json'),'utf8'));return {role:'Requirements traceability agent',result:path.join(activeRun,'requirements-validation.json'),status:result.status,passed:result.items.filter(x=>x.status==='passed'||x.status==='evidence_present').length,total:result.items.length};},
 security:()=>{if(!activeRun)activeRun=latestRun();const findings=[];for(const f of scanTree(ROOT)){const text=fs.readFileSync(f,'utf8');if(/\b(eval\s*\(|exec\s*\(|child_process\.exec\s*\(|shell\s*:\s*true)/i.test(text))findings.push({file:path.relative(ROOT,f),severity:'review',rule:'dynamic execution or shell invocation'});if(/-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:api[_-]?key|secret|token)\s*[:=]\s*['"][A-Za-z0-9_\-]{24,}/i.test(text))findings.push({file:path.relative(ROOT,f),severity:'high',rule:'possible hardcoded credential'});}const git='G:/NightShift_H/tools/mingit-2.56.1/cmd/git.exe';const diff=spawnSync(git,['-C',ROOT,'diff','--check'],{encoding:'utf8',windowsHide:true});const result={checked_utc:utc(),scope:'Local static heuristic plus git diff whitespace check; not a penetration test or full dependency audit.',findings,diff_check_exit:diff.status,tracked_secret_files:spawnSync(git,['-C',ROOT,'ls-files','.env','.env.*'],{encoding:'utf8',windowsHide:true}).stdout.trim()};fs.mkdirSync(path.join(activeRun,'security'),{recursive:true});fs.writeFileSync(path.join(activeRun,'security/security-review.json'),JSON.stringify(result,null,2));if(findings.some(x=>x.severity==='high')||diff.status!==0)throw new Error('Security review gate failed; inspect security/security-review.json');return {role:'Security review agent',result:path.join(activeRun,'security/security-review.json'),findings:findings.length};},
 package:()=>{if(!activeRun)activeRun=latestRun();const files=[];const walk=d=>{for(const ent of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,ent.name);if(ent.isDirectory())walk(p);else if(!['SHA256SUMS.txt','artifact-manifest.json'].includes(ent.name)){const data=fs.readFileSync(p);files.push({path:path.relative(activeRun,p).replaceAll('\\','/'),bytes:data.length,sha256:crypto.createHash('sha256').update(data).digest('hex')});}}};walk(activeRun);fs.writeFileSync(path.join(activeRun,'artifact-manifest.json'),JSON.stringify({run_id:path.basename(activeRun),created_utc:utc(),files},null,2));return {role:'Evidence packaging agent',manifest:path.join(activeRun,'artifact-manifest.json'),artifact_count:files.length,remote_push:'not-performed: run artifacts stay local; source milestones are committed and pushed separately'};}
};
const tools=Object.entries(stages).map(([id,fn])=>tool({name:`acc_${id}`,description:`Run DriveScenario Lab ${id} stage`,execute:()=>fn()}));
const workflow=defineWorkflow({name:'DriveScenario Lab ACC evidence pipeline',id:'drive-scenario-acc-poc-v1',version:'1.0.0',description:'Scenario provenance, CARLA execution, sensor report, requirements traceability, security review, and hashed evidence package.',steps:tools.map((t,i)=>toolStep(`stage_${i+1}_${Object.keys(stages)[i]}`,t,{arguments:{}}))});
const orchestrationDir=path.join(runRoot,'omega-orchestrations');fs.mkdirSync(orchestrationDir,{recursive:true});const stamp=new Date().toISOString().replace(/[:.]/g,'-');const eventPath=path.join(orchestrationDir,`workflow-${stamp}.jsonl`);const checkpointPath=process.env.ACC_CHECKPOINT||path.join(orchestrationDir,`checkpoint-${stamp}.json`);
const journalDir=path.join(orchestrationDir,'tool-journal');fs.mkdirSync(journalDir,{recursive:true});process.env.OMEGA_TOOL_JOURNAL_DIR=journalDir;
const app=createOmega({tools});
const onEvent=event=>{records.push({at:utc(),kind:event.kind,nodeId:event.nodeId||null});fs.appendFileSync(eventPath,JSON.stringify({at:utc(),kind:event.kind,nodeId:event.nodeId||null})+'\n');if(event.checkpoint){
  fs.writeFileSync(checkpointPath+'.tmp',JSON.stringify({checkpoint:event.checkpoint,activeRun,updated_utc:utc()},null,2));
  fs.renameSync(checkpointPath+'.tmp',checkpointPath);
  if(process.argv.includes('--stop-after-report') && event.checkpoint.completedNodeIds?.includes('stage_3_report')){
    console.log('Recovery checkpoint: '+checkpointPath);
    process.exit(75);
  }
}};
const resumeArg=process.argv.indexOf('--resume');
let result;
if(resumeArg>=0){const saved=JSON.parse(fs.readFileSync(process.argv[resumeArg+1],'utf8').replace(/^\uFEFF/,''));const checkpoint=saved.checkpoint||saved;
if(checkpoint.completedNodeIds?.includes('stage_2_simulate')){
  if(!saved.activeRun || path.dirname(path.resolve(saved.activeRun))!==path.resolve(runRoot) || !fs.existsSync(path.join(saved.activeRun,'acceptance.json'))) throw Error('Missing simulation evidence for checkpoint');
  activeRun=saved.activeRun;
}
const input=checkpoint.state?.input||{started_utc:utc()};result=await app.resumeWorkflow(workflow,input,{checkpoint,onEvent});}
else {result=await app.runWorkflow(workflow,{started_utc:utc()},{onEvent});}
fs.writeFileSync(path.join(orchestrationDir,`result-${stamp}.json`),JSON.stringify({status:result.status,run_id:result.workflowRunId,events:records,output:result},null,2));
console.log(JSON.stringify({status:result.status,workflow_run_id:result.workflowRunId,activeRun,events:records.length,event_log:eventPath,checkpoint:checkpointPath},null,2));
if(result.status!=='succeeded')process.exitCode=1;
