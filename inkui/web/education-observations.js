'use strict';
(()=>{
 const by=id=>document.getElementById(id),input=by('obs-file'),result=by('obs-result'),items=by('obs-items'),status=by('obs-status');let revision=0;
 const clear=()=>{revision++;result.hidden=true;items.replaceChildren();by('obs-title').textContent='';status.textContent='';input.value='';};
 const sourceTitle=data=>{
  const parts=[data.mission_id];
  const complete=['session_id','source_version','revision'].every(k=>Object.hasOwn(data,k));
  for(const [key,label] of [['session_id','Séance'],['source_version','Version source']]){
   if(!Object.hasOwn(data,key))continue;
   if(typeof data[key]!=='string'||!data[key].trim())throw Error('Provenance de séance invalide');
   parts.push(label+' '+data[key]);
  }
  if(Object.hasOwn(data,'revision')){
   if(!Number.isSafeInteger(data.revision)||data.revision<0)throw Error('Révision de séance invalide');
   parts.push('Révision '+data.revision);
  }
  if(!complete)parts.push('Provenance incomplète');
  if(Object.hasOwn(data,'batch')){
   const b=data.batch;
   if(!complete||!b||![b.number,b.count,b.total_items].every(Number.isInteger)||
      b.number<1||b.number>b.count||b.count<2||b.count>b.total_items||b.total_items>80||
      !data.items.length||data.items.length>b.total_items-b.count+1)throw Error('Lot incomplet ou invalide');
   parts.push('Lot '+b.number+' sur '+b.count+' ('+data.items.length+' observations sur '+b.total_items+')');
  }
  return parts.join(' · ');
 };
 by('obs-clear').addEventListener('click',clear);
 input.addEventListener('change',async()=>{
  const f=input.files?.[0];const current=++revision;result.hidden=true;items.replaceChildren();by('obs-title').textContent='';status.textContent='';
  if(!f)return;
  try{
   if(f.size>400000)throw Error('Fichier trop volumineux');
   const data=JSON.parse(await f.text());if(current!==revision)return;
   const orgo=data?.format==='orgo.education-reviewed-evidence/1', inkui=data?.format==='inkui.education-observations/1';
   if((!orgo&&!inkui)||data.automatic_grade!==false||(inkui&&data.grade!==null)||!Array.isArray(data.items)||data.items.length>80||typeof data.mission_id!=='string')throw Error('Export incompatible');
   const titleText=sourceTitle(data);
   const fragment=document.createDocumentFragment();
   for(const i of data.items){
    if(!i||(orgo&&i.review!=='teacher_accepted')||(inkui&&i.status!=='rubric_review_required')||typeof i.observation!=='string'||typeof i.role!=='string'||typeof i.step_id!=='string'||!Array.isArray(i.curriculum_ids)||i.curriculum_ids.some(c=>typeof c!=='string'))throw Error('Observation non revue ou invalide');
    const article=document.createElement('article');article.className='observation';
    const title=document.createElement('h3');title.textContent=i.role+' · '+i.step_id;
    const p=document.createElement('p');p.textContent=i.observation;
    const reference=document.createElement('p');reference.textContent='Rattachements : '+(i.curriculum_ids.join(', ')||'aucun')+' — à examiner pour le barème';
    article.append(title,p,reference);fragment.append(article);
   }
   by('obs-title').textContent=titleText;items.replaceChildren(fragment);result.hidden=false;status.textContent=data.items.length+' observation(s) à examiner — aucune note.';
  }catch(e){if(current===revision){status.textContent=e instanceof Error?e.message:'Lecture impossible';}}
  finally{if(current===revision)input.value='';}
 });
})();
