// Replay the cleaned sample through the exact browser prediction functions.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=p=>fs.readFileSync(p,'utf8');
const script=read('dashboard.html').split('<script>')[1].split('</script>')[0];
const elements={};
const canvas={
  scale(){},fillRect(){},fillText(){},beginPath(){},arc(){},fill(){},lineTo(){},stroke(){}
};
const context=vm.createContext({document:{getElementById(id){
 return elements[id]??={children:[],rows:[],clientWidth:800,clientHeight:400,getContext:()=>canvas};
}}});
const api=vm.runInContext(script+'\n;({predict,render,runs:db.runs,openTab,eda,curves,drawMap,info})',context);
const sample=read('runs/extended/input/clean.jsonl').trim().split('\n').map(JSON.parse);
assert.equal(api.info.study.trials.length,42);
assert.ok(api.info.study.trials.every(t=>t.converged&&Math.abs(t.silhouette)<=1&&t.tag_coverage>0));
api.eda();
api.curves();
assert.ok(elements.trialTable.innerHTML.includes('Silhouette'));
context.document.getElementById('title').value='How to open an Android activity?';
context.document.getElementById('body').value='Start another activity with an intent';
elements.demo.onsubmit({preventDefault(){}});
assert.ok(elements.related.innerHTML.includes('stackoverflow.com/questions'));
assert.ok(elements.answer.innerHTML.includes('Cụm'));
for(const [i,r] of api.runs.entries()){
 api.render(i);
 if(r.jobs){
  context.document.getElementById('jobRun').value=i;
  api.openTab('jobs');
  assert.ok(elements.jobTable.innerHTML.includes(r.jobs.at(-1).job));
  assert.equal(r.jobs.length,Number(r.A.stats.iterations)+Number(r.B.stats.iterations)+2);
 }
 const root=r.recipe?'runs/refined/k'+r.config.k:'runs/extended';
 for(const m of 'AB'){
  elements[m].onclick();
  api.drawMap();
  assert.ok(elements.key.innerHTML.includes('data-id'));
  assert.equal(api.info[r.recipe?'filtered':'base'][m].points.length,sample.length);
  const truth=JSON.parse(read(root+'/'+r.config.engine+'/'+m+'/assignments.json'));
  let errors=0;
  for(const [idx,[id,,,head,body]] of sample.entries()){
   assert.equal(api.info.questions[idx][0], id);
   assert.equal(r[m].labels[idx],truth[id][0]);
   const hit=api.predict(m,head.join(' '),body.join(' '));
   if(hit?.k!==truth[id][0]) errors++;
  }
  console.log(root,m,sample.length,'mismatches',errors);
  assert.equal(errors,0);
  assert.equal(api.predict(m,'the a is',''),null);
 }
}
