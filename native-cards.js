/* Native model proposals remain distinct from reviewed six-field designs. */
async function nativeCardRuns(after=''){
 showDetail('Native Hell Week designs',[el('p','loading','Reading saved Builder runs…')]);
 try{const d=await api('/v1/dreamer/native-cards/runs?'+new URLSearchParams({after})),nodes=[el('p','muted',d.scope)];
 for(const r of d.items){const p=panel(r.name);p.append(badge(r.state),el('p','muted',r.error||r.designs+' planned designs · '+r.schema));if(!r.error)p.append(button('Browse saved designs',()=>nativeRunDesigns(r.id),true));nodes.push(p);}
 if(!d.items.length)nodes.push(empty('No native runs in this page','Builder owns the source runs.'));
 if(d.next_cursor)nodes.push(button('Next native runs',()=>nativeCardRuns(d.next_cursor),true));showDetail('Native Hell Week designs',nodes,'Read existing owner output');
 }catch(e){showDetail('Native designs unavailable',[el('p','attention',e.message)]);}
}
async function nativeRunDesigns(run_id,after=0){
 showDetail('Saved native designs',[el('p','loading','Reading this page of owner designs…')]);
 try{const d=await api('/v1/dreamer/native-cards/designs?'+new URLSearchParams({run_id,after})),nodes=[button('Back to native runs',()=>nativeCardRuns(),true)];
 for(const r of d.items){const p=panel(r.title);p.append(el('p','muted',r.error||(r.existing_design?'Already reviewed in Dreamer · open its original edition':'Owner state: '+r.native_state+' · '+r.missing_fields.length+' fields need completion')));if(!r.error)p.append(button('Inspect native design',()=>nativeCardDetail(run_id,r.ordinal),true));nodes.push(p);}
 if(!d.items.length)nodes.push(empty('No saved designs yet','A prepared native run can have no design output.'));
 if(d.next_offset!==null)nodes.push(button('Next designs',()=>nativeRunDesigns(run_id,d.next_offset),true));showDetail(d.name,nodes,'Native design selection');
 }catch(e){showDetail('Native designs unavailable',[el('p','attention',e.message)]);}
}
function nativeOutputNodes(raw){
 const d=raw.design,nodes=[el('p','attention','These are saved native model statements and creative proposals. Review preserves their classifications; it does not verify the claims or implement the skills.')];
 for(const [key,label] of [['facts','Native factual claims'],['desires','Desires'],['uncertainties','Uncertainties'],['lore','Lore'],['skills','Proposed skills'],['evidence_quotes','Evidence quotations'],['unverifiedEvidenceQuotes','Unverified quotations'],['validationWarnings','Native validation warnings'],['visual_thesis','Visual thesis']]){
  if(d[key]!==undefined){const p=panel(label);p.append(typeof d[key]==='string'?el('p','prose',d[key]):jsonDetails('Read '+label.toLowerCase(),d[key]));nodes.push(p);}}
 nodes.push(jsonDetails('Original structured output · all native fields',raw),jsonDetails('Source spans and native commitments',raw.source));return nodes;
}
function nativeDesignNodes(d){
 const nodes=[];
 for(const [key,label] of [['name','A · Card name'],['description','B · Description'],['flavor_text','C · Flavor text']]){const p=panel(label);p.append(el('p','prose',d[key]||'Not recorded in this native design.'));nodes.push(p);}
 const skills=panel('D · Skills and abilities');
 for(const a of d.abilities||[]){skills.append(el('h3','',a.name||'Unnamed ability'));for(const [key,label] of [['purpose','Purpose'],['trigger','Trigger'],['effect','Effect'],['limits','Limits'],['implementation_status','Implementation status']])skills.append(el('p','prose',label+': '+(a[key]||'Not recorded.')));}
 if(!d.abilities?.length)skills.append(el('p','muted','No abilities recorded.'));nodes.push(skills);
 const parameters=panel('E · Parameters');for(const p of d.parameters||[])parameters.append(el('p','prose',typeof p==='object'&&p!==null?JSON.stringify(p):String(p)));if(!d.parameters?.length)parameters.append(el('p','prose',d.no_parameters_reason||'No parameters or explanation recorded.'));nodes.push(parameters);
 const prompt=panel('F · Image prompt');prompt.append(el('p','prose',d.image_prompt||'Not recorded.'));nodes.push(prompt);return nodes;
}
async function nativeCardDetail(run_id,ordinal,returnTo=null,returnLabel='Back to gallery results'){
 showDetail('Native Card',[el('p','loading','Reading exact native output…')]);
 try{const d=await api('/v1/dreamer/native-cards/design?'+new URLSearchParams({run_id,ordinal})),form=el('form'),status=el('p','muted',d.missing_fields.length?'Needs completion: '+d.missing_fields.join('; '):'All fields still require explicit review.');status.setAttribute('role','status');
 const save=el('button','hapa-btn','Pin for six-field review');save.type='submit';form.append(field('author','Review attribution','text','Codex /root'),status,save);
 showDetail(d.draft.name,[...(returnTo?[button(returnLabel,returnTo,true)]:[]),...nativeDesignNodes(d.draft),...artworkNodes(d),...nativeOutputNodes(d.raw),d.existing_design?button('Open existing reviewed Dreamer design',()=>recordDetail(d.existing_design,{returnTo:()=>nativeCardDetail(run_id,ordinal,returnTo,returnLabel),returnLabel:'Back to native artwork receipt'})):form],'Saved native output · '+d.native_state);
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Pinning this exact native edition…';try{const r=await api('/v1/dreamer/native-cards/pin',{run_id,ordinal,revision:d.revision,author:new FormData(form).get('author')},crypto.randomUUID());await recordDetail(r);}catch(err){status.textContent=err.message;}finally{save.disabled=false;}});
 }catch(e){showDetail('Native Card unavailable',[el('p','attention',e.message),...(returnTo?[button(returnLabel,returnTo,true)]:[])]);}
}
function nativeCandidateDetail(r){
 const nodes=[button('Inspect native artwork and receipt',()=>nativeCardDetail(r.body.run_id,r.body.ordinal),true),el('p','prose',r.body.draft.description),...nativeOutputNodes(r.native_output),button('Complete six-field review',()=>nativeReviewEditor(r))];
 if(r.reviewed_design)nodes.push(button('Open reviewed design',()=>recordDetail(r.reviewed_design),true));
 showDetail(r.title,nodes,'Native candidate · original edition retained');
}
function nativeReviewEditor(r){
 const d=r.body.draft,form=el('form'),inputs={},status=el('p','muted','Review the proposed skills and missing fields. The original native output stays attached.');status.setAttribute('role','status');
 form.append(field('author','Attributed reviewer','text','Codex /root'),field('reason','Review decision and changes','textarea'));
 for(const [key,label,type] of [['name','A · Card name'],['description','B · Description','textarea'],['flavor_text','C · Flavor text · authored Lore','textarea'],['image_prompt','F · Image prompt','textarea']]){const f=field(key,label,type,d[key]);inputs[key]=f.querySelector('input,textarea');form.append(f);}
 const abilities=cultivationRows('Abilities',[['name','Name'],['purpose','Purpose'],['trigger','Trigger / preconditions'],['effect','Effect'],['limits','Limits'],['implementation_status','Implementation status · proposed, lore or executable']]);for(const a of d.abilities)abilities.add(a);
 const parameters=cultivationRows('Parameters',[['name','Name'],['type','Type','choice'],['value','Value'],['domain','Unit or domain'],['constraints','Constraints'],['purpose','Purpose']]);for(const p of d.parameters)parameters.add(p);
 const empty=field('no_parameters_reason','E · Explain if no parameters apply','textarea',d.no_parameters_reason),omitted=field('omitted_skills_reason','Explain any omission of all native skills','textarea');empty.querySelector('textarea').required=false;omitted.querySelector('textarea').required=false;
 const save=el('button','hapa-btn','Save reviewed design');save.type='submit';form.append(abilities.box,parameters.box,empty,omitted,status,save,button('Read original native output',()=>nativeCandidateDetail(r),true));showDetail('Review '+r.title,[form],'Six fields · exact native provenance');
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Validating and saving the reviewed design…';try{
 const typed=parameters.read().map(p=>{if(p.type==='boolean'){if(!['true','false'].includes(p.value))throw new Error('Boolean values use true or false.');p.value=p.value==='true';}else if(p.type!=='string'){if(!p.value.trim())throw new Error('Supply a numeric value.');p.value=Number(p.value);if(!Number.isFinite(p.value)||(p.type==='integer'&&!Number.isInteger(p.value)))throw new Error('Invalid numeric parameter.');}return p;});
 const f=new FormData(form),design={...Object.fromEntries(Object.entries(inputs).map(([k,i])=>[k,i.value])),abilities:abilities.read(),parameters:typed,no_parameters_reason:f.get('no_parameters_reason')};
 const out=await api('/v1/dreamer/native-cards/review',{candidate_id:r.id,candidate_revision:r.revision,expected_revision:r.reviewed_design?.revision||0,author:f.get('author'),reason:f.get('reason'),omitted_skills_reason:f.get('omitted_skills_reason'),design},crypto.randomUUID());await recordDetail(out);
 }catch(err){status.textContent=err.message+' Inspect saved designs before retrying an uncertain response.';}finally{save.disabled=false;}});
}
