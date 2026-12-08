'use strict';
const $ = id => document.getElementById(id);
const element = (tag, text, cls) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
let session=null;
let submitting=false;
const typeLabels={single_choice:'Un seul choix',multiple_choice:'Plusieurs choix',numeric:'Réponse numérique',exact_text:'Réponse courte',rubric:'Production · correction humaine'};
const statusLabels={correct:'Réponse exacte',incorrect:'À reprendre',unanswered:'Sans réponse',pending_review:'À évaluer',human_reviewed:'Évaluation humaine'};
function showError(error){$('error').textContent=error.message||String(error);$('error').hidden=false;}
async function api(path,payload){const response=await fetch(path,payload===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const result=await response.json();if(!response.ok)throw Error(result.error||'Opération impossible');return result;}
function save(){try{sessionStorage.setItem('inkui-session',JSON.stringify(session));}catch(_){/* Storage may be unavailable in private browsing. */}}
function answers(){const out={};for(const item of session.exam.items){const inputs=document.getElementsByName(item.id);if(item.kind==='single_choice'){const checked=Array.from(inputs).find(x=>x.checked);if(checked)out[item.id]=checked.value;}else if(item.kind==='multiple_choice'){out[item.id]=Array.from(inputs).filter(x=>x.checked).map(x=>x.value);}else{out[item.id]=inputs[0].value;}}return out;}
function progress(){const values=answers();const count=Object.values(values).filter(v=>Array.isArray(v)?v.length:String(v).trim().length).length;$('answered').textContent=count;$('progress').value=count;session.draft=values;save();}
function renderExam(){
  $('intro').hidden=true;$('workspace').hidden=false;$('result').hidden=true;$('exam-form').hidden=false;$('refresh').hidden=true;
  $('exam-title').textContent=session.exam.title;$('exam-scope').textContent=session.exam.scope==='demo'?'EXAMEN DE DÉMONSTRATION':'EXAMEN · ITEMS APPROUVÉS';
  $('total').textContent=session.exam.items.length;$('progress').max=session.exam.items.length;
  $('release-note').textContent=session.exam.feedback_policy==='immediate'?'La rétroaction automatique apparaît après la remise.':'La rétroaction sera publiée après la remise par la personne responsable.';
  $('questions').replaceChildren();
  session.exam.items.forEach((item,index)=>{
    const field=element('fieldset',undefined,'question');field.append(element('legend',`${String(index+1).padStart(2,'0')} / ${typeLabels[item.kind]}`));
    field.append(element('h2',item.prompt));if(item.stimulus)field.append(element('p',item.stimulus,'stimulus'));
    if(item.options){for(const [n,option] of item.options.entries()){const label=element('label',undefined,'option');const input=element('input');input.type=item.kind==='single_choice'?'radio':'checkbox';input.name=item.id;input.id=`answer-${index}-${n}`;input.value=option.id;const previous=session.draft?.[item.id];input.checked=Array.isArray(previous)?previous.includes(option.id):previous===option.id;label.append(input,element('span',option.text));field.append(label);}}
    else{const id=`answer-${index}`;const label=element('label','Ta réponse','answer-label');label.htmlFor=id;const input=element(item.kind==='rubric'?'textarea':'input');if(item.kind!=='rubric')input.type='text';if(item.kind==='numeric')input.inputMode='decimal';input.id=id;input.name=item.id;input.maxLength=20000;input.value=session.draft?.[item.id]||'';field.append(label,input);if(item.response_hint)field.append(element('p',item.response_hint,'hint'));}
    field.append(element('p',`${item.points} point${Number(item.points)>1?'s':''}`,'hint'));$('questions').append(field);
  });progress();
}
function renderResult(result){
  $('exam-form').hidden=true;$('result').hidden=false;$('refresh').hidden=false;$('result').replaceChildren();
  const header=element('div',undefined,'result-head');
  if(result.status==='awaiting_release'){header.append(element('h2','Copie remise'),element('p',result.message));}
  else if(result.status==='provisional'){header.append(element('h2','La correction se poursuit'),element('p',`${result.graded_subtotal} point(s) acquis sur les éléments déjà corrigés. ${result.pending_count} production(s) attendent une évaluation humaine.`),element('p','Aucune note finale tant que la correction n’est pas complète.'));}
  else{header.append(element('h2',`${result.score} / ${result.max_points}`),element('p','Correction complète de cette tentative. Ce score ne constitue pas une décision de maîtrise.'));}
  $('result').append(header);
  for(const row of result.items||[]){const card=element('article',undefined,`result-card ${row.status==='pending_review'?'pending':row.status}`);const source=session.exam.items.find(x=>x.id===row.item_id);card.append(element('h3',source?.prompt||row.item_id),element('strong',statusLabels[row.status]||row.status),element('p',row.feedback),element('p',`Prochaine étape · ${row.next_step}`,'next'));$('result').append(card);}
  session.submitted=true;save();$('result').focus();
}
async function start(){if(submitting)return;$('start').disabled=true;$('new-exam').disabled=true;$('error').hidden=true;try{session=await api('/api/start',{});save();renderExam();}catch(error){showError(error);}finally{$('start').disabled=false;$('new-exam').disabled=false;}}
$('start').addEventListener('click',start);
$('new-exam').addEventListener('click',()=>{if(!session||session.submitted||confirm('Commencer une nouvelle tentative ? Les réponses non remises de cette page seront remplacées.'))start();});
$('exam-form').addEventListener('input',progress);
$('exam-form').addEventListener('submit',async event=>{event.preventDefault();if(submitting)return;submitting=true;$('submit').disabled=true;$('error').hidden=true;try{const payload={format:'inkui.attempt/1.0',exam_id:session.exam.exam_id,exam_digest:session.exam.exam_digest,answers:answers()};renderResult(await api(`/api/submit/${encodeURIComponent(session.attempt_id)}`,payload));}catch(error){showError(error);}finally{submitting=false;$('submit').disabled=false;}});
$('refresh').addEventListener('click',async()=>{try{$('error').hidden=true;renderResult(await api(`/api/results/${encodeURIComponent(session.attempt_id)}`));}catch(error){showError(error);}});
(async()=>{try{const stored=sessionStorage.getItem('inkui-session');if(stored){session=JSON.parse(stored);renderExam();if(session.submitted)renderResult(await api(`/api/results/${encodeURIComponent(session.attempt_id)}`));}}catch(error){showError(error);}})();
