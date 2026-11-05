function knowledgeDossierNodes(r){
 const delivery=r.knowledge_delivery;
 return delivery?[el('p','prose','Knowledge delivery: '+delivery.effective_state),button('Inspect knowledge delivery and receipt',()=>runDetail(delivery.id))]:[button('Prepare knowledge delivery',()=>prepareKnowledge(r)),el('p','muted','No delivery receipt exists for this exact edition.')];
}
function prepareKnowledge(r){
 const form=el('form'),author=field('author','Delivery attribution','text','Codex /root'),status=el('p','muted','Prepare one immutable private research document for Second Brain. Review the exact payload before applying.');status.setAttribute('role','status');
 const save=el('button','hapa-btn','Prepare document');save.type='submit';form.append(author,status,save);showDetail('Prepare knowledge delivery',[form],r.title);
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Preparing the exact edition and destination…';try{const out=await api('/v1/dreamer/knowledge/prepare',{record_id:r.id,revision:r.revision,author:new FormData(form).get('author')},crypto.randomUUID());await runDetail(out.run_id);}catch(err){status.textContent=err.message+' Inspect run history before retrying an uncertain save.';}finally{save.disabled=false;}});
}
function knowledgeRunNodes(run){
 const m=run.manifest,t=run.delivery_telemetry,u=run.units[0].result,controls=el('div','actions'),status=el('p','muted','Each action is finite. Nothing runs automatically after this step.');status.setAttribute('role','status');
 const nodes=[el('p','prose',t.acknowledged?'Second Brain readback acknowledged this exact document.':'Knowledge-owner acknowledgement pending.'),el('p','muted','Private research · Canon not promoted · '+t.apply_attempts+'/'+t.max_apply_attempts+' write attempts · '+t.checks+'/'+t.max_checks+' owner checks'),el('p','muted','Destination: '+m.owner+' · '+m.article.slug),el('p','muted',t.recovery),button('Read source dossier',()=>recordDetail(m.record),true),controls,status];
 async function action(name){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent=name==='apply'?'Applying the exact private document through Second Brain…':'Checking the owner article and search index against the exact payload…';try{await api('/v1/dreamer/knowledge/advance',{run_id:run.id,action:name},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' No automatic retry was made.';controls.append(button('Inspect saved delivery',()=>runDetail(run.id),true));}}
 if(t.lease_until*1000>Date.now())nodes.push(el('p','attention','Owner action may be in flight until '+date(t.lease_until)+'. Reload its saved state before another action.'));
 else{controls.append(button(t.acknowledged?'Verify current owner projection':'Check / reconcile owner receipt',()=>action('check'),true));if(run.status==='ready')controls.append(button('Apply exact document to Second Brain',()=>action('apply')));}
 if(t.last_error)nodes.push(el('p','attention',t.last_error.reason));
 if(run.prepared_document){const d=el('details');d.append(el('summary','','Inspect exact delivery document · '+m.bytes+' bytes'),el('pre','prose',run.prepared_document));nodes.push(d);}
 if(run.payload_visibility)nodes.push(el('p','attention',run.payload_visibility.reason));
 if(u.receipt)nodes.push(jsonDetails('Verified owner receipt',u.receipt));
 for(const a of u.attempts)nodes.push(jsonDetails('Write attempt · '+date(a.at)+' · '+a.status,a));
 return nodes;
}
