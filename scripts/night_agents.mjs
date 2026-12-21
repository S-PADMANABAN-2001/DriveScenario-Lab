import fs from 'node:fs';
import path from 'node:path';


export function nightAgents(folder, scenario, repair) {
  fs.mkdirSync(folder,{recursive:true});
  const file = name => path.join(folder,name);
  const read = name => JSON.parse(fs.readFileSync(file(name),'utf8').replace(/^\uFEFF/,''));
  const log = message => {
    console.log(message);
    const event = {event:'agent',stage:'agents',utc:new Date().toISOString(),message};
    fs.appendFileSync(path.join(folder,'..','soak.jsonl'),JSON.stringify(event)+'\n');
  };
  async function decide(role, instructions, options) {
    const record=role+'-decision.json';
    if (!fs.existsSync(file(record))) {
      log(role+' is evaluating the evidence');
      const prompt=instructions+' Choose one action from '+options.join(', ')+'. Return JSON with action and reason.';
      fs.writeFileSync(file(role+'.txt'),prompt);
      const response=await fetch('http://127.0.0.1:9931/v1/chat/completions', {
        method:'POST', headers:{'Content-Type':'application/json'}, signal:AbortSignal.timeout(180000),
        body:JSON.stringify({model:'qwen2.5-1.5b-instruct-q4_k_m.gguf',temperature:0.2,max_tokens:160,
          messages:[{role:'system',content:'You are a bounded ACC test agent. Return only the requested JSON.'},{role:'user',content:prompt}],
          response_format:{type:'json_schema',json_schema:{name:'decision',strict:true,schema:{type:'object',
            properties:{action:{type:'string',enum:options},reason:{type:'string'}},required:['action','reason'],additionalProperties:false}}}})
      });
      if (!response.ok) throw Error('Local model HTTP '+response.status);
      const result=await response.json();
      fs.writeFileSync(file(role+'-result.json'),JSON.stringify(result,null,2));
      const answer=JSON.parse(result.choices[0].message.content);
      if(role==='Planner') answer.reason='Selected lead speed '+({reference:15,slower:14,faster:16})[answer.action]+' km/h';
      if(role==='Quality') answer.reason=instructions.split(' Quality evidence: ').at(-1);
      if(!options.includes(answer.action)||typeof answer.reason!=='string'||!answer.reason.trim()) throw Error('Invalid '+role+' decision');
      fs.writeFileSync(file(record),JSON.stringify(answer,null,2));
    }
    const decision=read(record);
    log(role+' / '+decision.action+' / '+decision.reason.slice(0,350));
    return decision;
  }
  return {
    async plan(findings,gate){
      const evidence=read('evidence.json');
      const unreliable=evidence.free_mb<3000 || evidence.history.some(h=>!Array.isArray(h.metrics)||h.metrics.some(m=>m.sensor_error_count>0||m.sample_count<140));
      const analyst=await decide('Analyst','The goal is a six-hour run. Stable evidence is a reason to continue. Choose reference or explore for valid data; pause only for unreliable evidence. Empty history means initial calibration. '+JSON.stringify(evidence),unreliable?['pause']:['reference','explore']);
      const speeds={reference:15,slower:14,faster:16};
      const recent=evidence.history.slice(-2).map(h=>h.lead_kmh);
      const remaining=Object.keys(speeds).filter(k=>!recent.includes(speeds[k]));
      const options=!recent.length?['reference']:remaining.includes('reference') && analyst.action==='reference'?['reference']:remaining;
      log('Coverage plan / available lead speeds '+options.map(k=>speeds[k]).join(', ')+' km/h');
      const planner=analyst.action==='pause'?analyst:await decide('Planner','Select next lead speed for a paired cut-in. Reference 15, slower 14, faster 16 km/h. Use reference for initial calibration. '+JSON.stringify({analyst,evidence}),options);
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
      if(gate.status!=='OK') throw Error('Sonar main requires review: '+gate.status);
      const rules=Object.keys(counts);
      const summary='Main gate '+gate.status+' / '+findings.length+' findings retrieved / '+eligible.length+' eligible repairs';
      const choice=await decide('Quality','Choose repair for an eligible UTC issue or prioritize a rule for review. '+JSON.stringify(counts)+' Quality evidence: '+summary,eligible.length?['repair','review']:(rules.length?rules:['review']));
      if(rules.includes(choice.action)) log('Review priority / '+choice.action+' / '+counts[choice.action]+' findings');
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
