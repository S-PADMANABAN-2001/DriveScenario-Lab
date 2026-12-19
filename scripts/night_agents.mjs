import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';

export function nightAgents(folder, scenario, repair) {
  const env = {SystemRoot:'C:/Windows', USERPROFILE:process.env.USERPROFILE,
    APPDATA:process.env.APPDATA, LOCALAPPDATA:process.env.LOCALAPPDATA,
    PATH:'C:/Windows/System32;C:/Windows', TEMP:'G:/NightShift_H/temp', TMP:'G:/NightShift_H/temp',
    TIRION_HOME:'G:/NightShift_H/state/tirion', TIRION_SETTINGS_PATH:'G:/NightShift_H/state/tirion/user-settings.toml'};
  fs.mkdirSync(folder,{recursive:true});
  const file = name => path.join(folder,name);
  const read = name => JSON.parse(fs.readFileSync(file(name),'utf8').replace(/^\uFEFF/,''));
  const log = message => {
    console.log(message);
    const event = {event:'agent',stage:'agents',utc:new Date().toISOString(),message};
    fs.appendFileSync(path.join(folder,'..','soak.jsonl'),JSON.stringify(event)+'\n');
  };
  function decide(role, instructions, options) {
    const record = role+'-decision.json';
    if (!fs.existsSync(file(record))) {
      log(role+' is evaluating the evidence');
      const prompt = instructions+' Write only '+role+'.json in the current directory. Use JSON with keys action and reason. Choose action from '+options.join(', ')+'. Give a short plain English reason. Do not run other programs or change source files.';
      fs.writeFileSync(file(role+'.txt'),prompt);
      fs.rmSync(file(role+'.json'),{force:true});
      execFileSync('G:/NightShift_H/tools/tirion/tirion.exe',['--prompt',prompt,'--format','result-json','--result-file',file(role+'-result.json'),'--timeout','180'],
        {cwd:folder,env,timeout:210000,windowsHide:true,stdio:'ignore'});
      const answer=read(role+'.json');
      if(!options.includes(answer.action)||typeof answer.reason!=='string'||!answer.reason.trim()) throw Error('Invalid '+role+' decision');
      fs.renameSync(file(role+'.json'),file(record));
    }
    const decision=read(record);
    log(role+' / '+decision.action+' / '+decision.reason.slice(0,350));
    return decision;
  }
  return {
    plan(findings,gate){
      const evidence=read('evidence.json');
      const analyst=decide('Analyst','Review ACC data and memory in MB. Decide whether to repeat the reference, explore a small speed variation, or pause for unreliable evidence. Empty history means initial calibration. '+JSON.stringify(evidence),['reference','explore','pause']);
      const options=analyst.action==='explore'?['reference','slower','faster']:['reference','pause'];
      const planner=analyst.action==='pause'?analyst:decide('Planner','Select next lead speed for a paired cut-in. Reference 15, slower 14, faster 16 km/h. Use reference for initial calibration. '+JSON.stringify({analyst,evidence}),options);
      if(planner.action==='pause')throw Error('Agent requested operator review');
      const config=JSON.parse(fs.readFileSync(scenario,'utf8').replace(/^\uFEFF/,''));
      config.scenario.lead_speed_kmh={reference:15,slower:14,faster:16}[planner.action];
      fs.writeFileSync(file('scenario.json'),JSON.stringify(config,null,2));
      log('Sonar main '+gate.status+' / '+findings.length+' open findings');
      return planner;
    },
    async triage(findings,gate){
      const eligible=findings.filter(f=>f.rule==='python:S6903'&&f.component.endsWith(':src/build_replay_report.py'));
      const counts={};
      for(const f of findings) counts[f.rule]=(counts[f.rule]||0)+1;
      const choice=decide('Quality','Prioritize the Sonar rules. Repair eligible UTC defects if present. Otherwise record a prioritized follow-up. Pause for blocking gate failures. '+JSON.stringify({counts,gate:gate.status,eligible:eligible.length}),eligible.length?['repair','review','pause']:['review','pause']);
      if(choice.action==='pause')throw Error('Quality agent requested review');
      if(choice.action==='repair' && !process.argv.includes('--verify-agents'))return repair.repair(eligible);
      return choice;
    },
    async finish(){
      const decision=await repair.publish();
      fs.writeFileSync(file('gate-decision.json'),JSON.stringify(decision,null,2));
      log('Quality / '+decision.status+' / '+(decision.sha||'No merge'));
      return decision;
    }
  };
}
