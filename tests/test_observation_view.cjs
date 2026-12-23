const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const path=require('node:path');
const code=fs.readFileSync(path.resolve(__dirname,'../inkui/web/education-observations.js'),'utf8');
function loadViewer(){
  const controls={};
  function el(){
    return {listeners:{},children:[],textContent:'',
      append(...nodes){this.children.push(...nodes);},
      addEventListener(key,fn){this.listeners[key]=fn;},
      replaceChildren(...nodes){this.children=nodes;}};
  }
  const document={getElementById:id=>(controls[id]??=el()),createDocumentFragment:el,createElement:el};
  vm.runInNewContext(code,{document});
  return {controls,async read(data){
    const file=controls['obs-file'];
    file.files=[new Blob([JSON.stringify(data)])];
    await file.listeners.change();
  }};
}
const payload={
  format:'orgo.education-reviewed-evidence/1',automatic_grade:false,mission_id:'demo',
  items:[{review:'teacher_accepted',observation:'Bien',step_id:'a',role:'a',curriculum_ids:[]}]
};
const reference={session_id:'s1',source_version:'1.2',revision:3};
test('legacy files are marked, batches and references are visible and clearable',async()=>{
  const {controls,read}=loadViewer();
  await read(payload);
  assert.match(controls['obs-title'].textContent,/Provenance incomplète/);
  await read({...payload,...reference,batch:{number:2,count:3,total_items:4}});
  assert.match(controls['obs-title'].textContent,/Séance s1.*Version source 1.2.*Révision 3.*Lot 2 sur 3/);
  assert.equal(controls['obs-result'].hidden,false);
  controls['obs-clear'].listeners.click();
  assert.equal(controls['obs-title'].textContent,'');
  assert.equal(controls['obs-result'].hidden,true);
});
test('converted observations preserve provenance and reject invalid revisions or batches',async()=>{
  const {controls,read}=loadViewer();
  const inkui={...payload,...reference,format:'inkui.education-observations/1',grade:null,
    items:[{...payload.items[0],status:'rubric_review_required'}]};
  await read(inkui);
  assert.match(controls['obs-title'].textContent,/Séance s1/);
  for(const changes of [{revision:-1},{batch:{number:3,count:2,total_items:2}},{grade:1}]){
    await read({...inkui,...changes});
    assert.equal(controls['obs-result'].hidden,true);
    assert.equal(controls['obs-title'].textContent,'');
  }
});
