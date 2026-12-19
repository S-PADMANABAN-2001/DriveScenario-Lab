import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const runDir=path.resolve(process.argv[2]||'');
if(!process.argv[2]||!fs.existsSync(path.join(runDir,'acceptance.json')))throw new Error('Usage: node validate_acc_requirements.mjs <run-directory>');
const readJson=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const acceptance=readJson(path.join(runDir,'acceptance.json'));
const traceability=readJson(path.join(ROOT,'requirements/acc_traceability.json'));
function hasArtifact(rel){
  if(fs.existsSync(path.join(runDir,rel)))return true;
  return ['baseline','candidate'].every(label=>{
    const file=path.join(runDir,label,rel);
    if(!rel.includes('*'))return fs.existsSync(file);
    const dir=path.join(runDir,label,path.dirname(rel));
    const suffix=path.basename(rel).split('*').pop();
    return fs.existsSync(dir)&&fs.readdirSync(dir).some(name=>name.endsWith(suffix));
  });
}
const items=traceability.requirements.map(req=>({id:req.id,status:req.id==='ACC-REQ-004'?(acceptance.status==='passed'?'passed':'failed'):(req.evidence.every(hasArtifact)?'evidence_present':'review_needed'),evidence:req.evidence}));
const result={checked_utc:new Date().toISOString(),run_id:path.basename(runDir),status:items.every(x=>x.status==='passed'||x.status==='evidence_present')?'passed':'failed',items,scope:'Evidence presence and demonstrator acceptance only; no safety approval.'};
fs.writeFileSync(path.join(runDir,'requirements-validation.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
if(result.status!=='passed')process.exitCode=2;
