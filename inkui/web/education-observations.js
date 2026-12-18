'use strict';
(()=>{
 const by=id=>document.getElementById(id),input=by('obs-file'),result=by('obs-result'),items=by('obs-items'),status=by('obs-status');let revision=0;
 const clear=()=>{revision++;result.hidden=true;items.replaceChildren();by('obs-title').textContent='';status.textContent='';input.value='';};
 by('obs-clear').addEventListener('click',clear);
 input.addEventListener('change',async()=>{
  const f=input.files?.[0];const current=++revision;result.hidden=true;items.replaceChildren();status.textContent='';
  if(!f)return;
  try{
   if(f.size>400000)throw Error('Fichier trop volumineux');
   const data=JSON.parse(await f.text());if(current!==revision)return;
   const orgo=data?.format==='orgo.education-reviewed-evidence/1', inkui=data?.format==='inkui.education-observations/1';
   if((!orgo&&!inkui)||data.automatic_grade!==false||(inkui&&data.grade!==null)||!Array.isArray(data.items)||data.items.length>80||typeof data.mission_id!=='string')throw Error('Export incompatible');
   const fragment=document.createDocumentFragment();
   for(const i of data.items){
    if((orgo&&i.review!=='teacher_accepted')||(inkui&&i.status!=='rubric_review_required')||typeof i.observation!=='string'||typeof i.role!=='string'||typeof i.step_id!=='string'||!Array.isArray(i.curriculum_ids)||i.curriculum_ids.some(c=>typeof c!=='string'))throw Error('Observation non revue ou invalide');
    const article=document.createElement('article');article.className='observation';
    const title=document.createElement('h3');title.textContent=i.role+' · '+i.step_id;
    const p=document.createElement('p');p.textContent=i.observation;
    const reference=document.createElement('p');reference.textContent='Rattachements : '+(i.curriculum_ids.join(', ')||'aucun')+' — à examiner pour le barème';
    article.append(title,p,reference);fragment.append(article);
   }
   by('obs-title').textContent=data.mission_id;items.replaceChildren(fragment);result.hidden=false;status.textContent=data.items.length+' observation(s) à examiner — aucune note.';
  }catch(e){if(current===revision){status.textContent=e instanceof Error?e.message:'Lecture impossible';}}
  finally{if(current===revision)input.value='';}
 });
})();
