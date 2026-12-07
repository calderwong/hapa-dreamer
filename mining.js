const miningSchema='hapa.dreamer.mining.v1';
const miningCategories=['decision','intention','task','skill','lesson','question','research_lead','lore','card'];
function miningNodes(record){
 const b=record.body,nodes=[el('p','prose',b.text),el('p','muted','Mined by '+b.actor+' · '+b.method),el('p','prose','Limitations: '+b.limitations),button('Open producing cycle',()=>runDetail(b.run_id),true)];
 nodes.push(badge(b.review?'Reviewed edition':'Awaiting review'),el('p','muted','Acceptance is an attributed review, not verification of a source’s reported success or permission to publish.'));
 if(b.review)nodes.push(el('p','prose',b.review.actor+' · '+b.review.reason));
 if(!b.candidates.length)nodes.push(empty('No useful candidates',b.no_candidate_reason));
 const filters=el('div','actions'),search=el('input'),category=el('select'),list=el('div');search.type='search';search.placeholder='Find a mined candidate';search.setAttribute('aria-label','Find a mined candidate');
 for(const value of ['',...miningCategories]){const o=el('option','',value.replaceAll('_',' ')||'All candidate types');o.value=value;category.append(o);}category.setAttribute('aria-label','Candidate type');filters.append(search,category);nodes.push(filters,list);
 function draw(){list.replaceChildren();for(const c of b.candidates.filter(c=>(!category.value||c.category===category.value)&&JSON.stringify(c).toLowerCase().includes(search.value.toLowerCase()))){const p=panel(c.title),review=b.review?.decisions.find(d=>d.concept_id===c.concept_id);p.append(badge(c.category),badge(c.basis),badge(review?.disposition||'proposed'),el('p','prose',c.text),el('p','muted','Confidence: '+c.confidence+' · '+c.confidence_basis),el('p','prose','Limits: '+c.limitations),el('p','muted','Intended owner: '+c.intended_owner+' · '+c.novelty+' · '+c.novelty_reason));if(review)p.append(el('p','prose','Review: '+review.reason));for(const a of c.anchors){p.append(el('blockquote','prose',a.quote),button('Open exact supporting evidence',()=>evidenceDetail({id:a.evidence_id}),true));}for(const ref of c.related_records||[])p.append(button('Open related edition',()=>recordDetail(ref),true));list.append(p);}}
 search.addEventListener('input',draw);category.addEventListener('change',draw);draw();
 const latest=record.history?.at(-1)?.revision;if(latest&&latest!==record.revision)nodes.push(button('Open latest review edition',()=>recordDetail({id:record.id}),true));else nodes.push(button('Review mined candidates',()=>openMiningReview(record)));
 return nodes;
}
async function openMiningEditor(run,plan){
 const form=el('form'),status=el('p','muted','Reading frozen evidence and existing concepts…');status.setAttribute('role','status');form.append(status);showDetail('Mine selected evidence',[form],'Agent / operator findings');
 try{
  const [evidence,records]=await Promise.all([Promise.all(run.manifest.source_refs.map(id=>api('/v1/dreamer/evidence/detail?id='+encodeURIComponent(id)))),api('/v1/dreamer/records?limit=100')]);
  for(const [key,label,type] of [['actor','Attributed miner / agent'],['method','How was this evidence examined?','textarea'],['text','Summary of what this selection teaches','textarea'],['limitations','Coverage and interpretation limits','textarea']])form.append(field(key,label,type));
  for(const ev of evidence){const d=el('details');d.append(el('summary','',ev.title),el('p','prose',ev.excerpt));form.append(d);}
  const rows=el('div'),entries=[],reason=field('no_candidate_reason','Why did this selection yield no useful candidates?','textarea');form.append(rows,reason);
  function counts(){reason.hidden=!!entries.length;reason.querySelector('textarea').required=!entries.length;status.textContent=entries.length+' candidate(s). Findings are agent/operator interpretations. Saving does not execute a model.';}
  function add(){if(entries.length>=32){status.textContent='Split larger selections after these 32 candidates.';return;}const box=el('fieldset'),inputs={},entry={};box.append(el('legend','','Mined candidate'));
   function addField(key,label,type='text'){const f=field(key,label,type);inputs[key]=f.querySelector('input,textarea');box.append(f);}
   function addChoice(key,label,values){const f=choiceField(key,label,values.map(v=>Array.isArray(v)?v:[v,v.replaceAll('_',' ')]));inputs[key]=f.querySelector('select');box.append(f);}
   addChoice('category','Candidate type',miningCategories);for(const [key,label,type] of [['concept_id','Stable concept key'],['title','Candidate title'],['text','Candidate finding','textarea']])addField(key,label,type);
   addChoice('basis','What kind of claim is this?',['source_report','source_observation','inference','creative_lore']);addChoice('confidence','Confidence',['low','medium','high']);
   for(const [key,label] of [['confidence_basis','Why this confidence?'],['limitations','What remains unproven?'],['intended_owner','Intended owner']])addField(key,label,'textarea');
   addChoice('novelty','Relationship to prior work',['new_candidate','related','reuse']);addField('novelty_reason','What is new or reused?','textarea');
   const available=records.items.filter(r=>!r.restricted_sources?.length);addChoice('related','Related saved edition (optional)',[['','No prior edition selected'],...available.map(r=>[r.id,r.title+' · edition '+r.revision])]);
   addChoice('evidence','Supporting evidence',evidence.map(e=>[e.id,e.title]));addField('quote','Exact supporting quotation (up to 2,000 characters)','textarea');
   entry.read=()=>{const value=Object.fromEntries(Object.entries(inputs).map(([k,i])=>[k,i.value])),ev=evidence.find(e=>e.id===value.evidence),quote=value.quote;
    const quoted=Array.from(quote);const offset=ev.excerpt.indexOf(quote);if(!quote||offset<0||ev.excerpt.indexOf(quote,offset+1)>=0)throw new Error('Use a nonempty, uniquely identifying exact quotation from the selected evidence.');const start=Array.from(ev.excerpt.slice(0,offset)).length;
    const related=available.find(r=>r.id===value.related);delete value.evidence;delete value.quote;delete value.related;return {...value,anchors:[{evidence_id:ev.id,start,end:start+quoted.length,quote}],related_records:related?[{id:related.id,revision:related.revision,digest:related.digest}]:[]};};
   box.append(button('Remove mined candidate',()=>{box.remove();entries.splice(entries.indexOf(entry),1);counts();},true));entries.push(entry);rows.append(box);counts();}
  form.append(button('Add mined candidate',add,true));const save=button('Save mined findings',()=>form.requestSubmit());form.append(save,button('Back to cycle',()=>runDetail(run.id),true));counts();
  form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;status.textContent='Checking exact quotations and saving findings with their producing cycle…';try{const f=new FormData(form),mining=Object.fromEntries(['actor','method','text','limitations','no_candidate_reason'].map(k=>[k,f.get(k)]));mining.candidates=entries.map(x=>x.read());await api('/v1/dreamer/cycles/advance',{run_id:run.id,step:plan.step,mining},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' Inspect retained state before retrying an uncertain response.';}finally{save.disabled=false;}});
 }catch(e){status.textContent=e.message;}
}
function openMiningReview(record){
 const form=el('form'),status=el('p','muted'),choices=[];status.setAttribute('role','status');form.append(field('actor','Reviewer / agent'),field('reason','Overall review and its limits','textarea'));
 for(const c of record.body.candidates){const box=panel(c.title),decision=choiceField('decision','Disposition',[['deferred','Defer'],['accepted','Accept for cultivation'],['rejected','Reject']]),reason=field('reason','Reason for this candidate’s disposition','textarea');box.append(el('p','prose',c.text));for(const a of c.anchors)box.append(el('blockquote','prose',a.quote));box.append(decision,reason);form.append(box);choices.push({c,decision,reason});}
 const save=button('Save review edition',()=>form.requestSubmit());form.append(status,save);showDetail('Review mined candidates',[form],'Original findings retained');
 form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;status.textContent='Saving an attributed review edition…';try{const review={actor:form.querySelector('[name=actor]').value,reason:form.querySelector('[name=reason]').value,decisions:choices.map(({c,decision,reason})=>({concept_id:c.concept_id,disposition:decision.querySelector('select').value,reason:reason.querySelector('textarea').value}))};const result=await api('/v1/dreamer/records',{id:record.id,expected_revision:record.revision,kind:record.kind,title:record.title,source_refs:record.source_refs,body:{...record.body,review}},crypto.randomUUID());await recordDetail(result);}catch(err){status.textContent=err.message+' Read the latest edition before retrying.';}finally{save.disabled=false;}});
}
