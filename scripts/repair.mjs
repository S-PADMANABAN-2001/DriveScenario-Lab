import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {setTimeout as wait} from 'node:timers/promises';

const repo = 'S-PADMANABAN-2001/DriveScenario-Lab';
const gitExe = 'G:/NightShift_H/tools/mingit-2.56.1/cmd/git.exe';
const env = {SystemRoot:'C:/Windows', USERPROFILE:process.env.USERPROFILE,
  APPDATA:process.env.APPDATA, LOCALAPPDATA:process.env.LOCALAPPDATA,
  PATH:'C:/Windows/System32;C:/Windows', TEMP:'G:/NightShift_H/temp', TMP:'G:/NightShift_H/temp',
  TIRION_HOME:'G:/NightShift_H/state/tirion', TIRION_SETTINGS_PATH:'G:/NightShift_H/state/tirion/user-settings.toml'};
const requireState = (ok, reason) => { if (!ok) throw Error(reason); };

export function repairJob({root,out,save,sonar}) {
  const git = (...args) => execFileSync(gitExe,args,{cwd:root,env,encoding:'utf8',windowsHide:true}).trim();
  let token, patch, base, file, issue;
  async function github(route,method='GET',body) {
    if (!token) {
      token=process.env.GH_TOKEN;
      if (!token) {
        const result=execFileSync(gitExe,['credential','fill'],{cwd:root,env,encoding:'utf8',
          input:'protocol=https\nhost=github.com\n\n',windowsHide:true,stdio:['pipe','pipe','ignore']});
        token=result.match(/^password=(.+)$/m)?.[1];
      }
      requireState(token,'GitHub authentication required');
    }
    const response=await fetch('https://api.github.com/repos/'+repo+route,{
      method,redirect:'error',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
      body:JSON.stringify(body),signal:AbortSignal.timeout(30000)});
    requireState(response.ok,'GitHub '+route+' returned '+response.status);
    return response.json();
  }
  async function repair(findings) {
    issue=findings.find(f=>f.rule==='python:S6903' && f.component.endsWith(':src/build_replay_report.py'));
    if(!issue) return {status:'no eligible timestamp issue'};
    file='src/build_replay_report.py';
    base=(await github('/commits/main')).sha;
    const original=git('show',base+':'+file);
    const old='datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"';
    requireState(original.includes(old),'Unexpected source revision');
    const dir=path.join(out,'proposal');
    fs.mkdirSync(dir);
    const copy=path.join(dir,'report.py');
    fs.writeFileSync(copy,original+'\n');
    const prompt='Edit only report.py in this directory. Resolve Sonar python:S6903 on line '+Number(issue.line)+
      '. Replace datetime.datetime.utcnow() with datetime.datetime.now(datetime.timezone.utc). Preserve the UTC Z suffix by replacing the trailing +00:00 with Z using .replace("+00:00", "Z") after isoformat(). Keep microsecond=0. Use double quotes. Change nothing else. Do not run commands outside this folder, git, or CARLA.';
    save('handoff.json',{issue,base,prompt});
    execFileSync('G:/NightShift_H/tools/tirion/tirion.exe',['--prompt',prompt,'--format','result-json','--result-file',path.join(out,'tirion-result.json'),'--timeout','300'],
      {cwd:dir,env,windowsHide:true,timeout:330000,stdio:'ignore'});
    const proposed=fs.readFileSync(copy,'utf8').replaceAll('\r\n','\n').trim();
    const expected=original.replace(old,'datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")');
    requireState(proposed===expected,'Patch outside approved UTC transformation');
    patch=proposed+'\n';
    return {status:'validated',issue:issue.id};
  }
  async function publish(){
    if(!patch) return {status:'held',merge_allowed:false};
    const branch='codex/utc-'+base.slice(0,12);
    const source=await github('/contents/'+file+'?ref='+base);
    requireState(Buffer.from(source.content,'base64').toString().trim()===git('show',base+':'+file),'Source mismatch');
    await github('/git/refs','POST',{ref:'refs/heads/'+branch,sha:base});
    const change=await github('/contents/'+file,'PUT',{message:'Use timezone-aware UTC in replay report ('+issue.id+')',branch,sha:source.sha,content:Buffer.from(patch).toString('base64')});
    const sha=change.commit.sha;
    const pull=await github('/pulls','POST',{head:branch,base:'main',title:'Preserve UTC timestamps in replay reports',body:'Omega and Tirion addressed Sonar '+issue.id+'. Merge requires both Sonar checks on '+sha+'.'});
    const route='/pulls/'+pull.number;
    save('repair-pr.json',{sha,base,url:pull.html_url});
    for(let i=0;i<40;i++){
      await wait(15000);
      const checks=(await github('/commits/'+sha+'/check-runs')).check_runs;
      const required=[['sonarqubecloud','SonarCloud Code Analysis'],['github-actions','sonar-analysis']];
      const ready=required.every(([app,name])=>checks.some(c=>c.head_sha===sha && c.name===name && c.app.slug===app && c.conclusion==='success'));
      save('checks.json',checks.map(c=>({name:c.name,sha:c.head_sha,result:c.conclusion})));
      if(!ready || checks.some(c=>c.conclusion!=='success')) continue;
      const current=await github(route);
      requireState(current.head.sha===sha && current.base.sha===base && current.base.ref==='main' && current.state==='open' && !current.draft && current.changed_files===1 && current.commits===1,'PR changed');
      if(current.mergeable_state!=='clean') continue;
      const search=await sonar('issues/search',{componentKeys:'S-PADMANABAN-2001_DriveScenario-Lab',pullRequest:String(pull.number),resolved:'false'});
      requireState(search.total===0,'Outstanding PR issues');
      const result=await github(route+'/merge','PUT',{sha,merge_method:'squash'});
      save('gate-decision.json',{sha,merge_allowed:true,result});
      requireState(result.merged,'Merge rejected');
      return {status:'merged',sha:result.sha};
    }
    throw Error('Required checks did not pass within ten minutes');
  }
  return {repair,publish};
}
