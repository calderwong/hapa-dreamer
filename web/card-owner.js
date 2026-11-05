function cardOwnerIllustrationNodes(run){
 return run.card_owner_delivery?[button('Inspect Builder handoff & artwork receipts',()=>runDetail(run.card_owner_delivery.id))]:[button('Prepare Builder handoff',()=>prepareCardOwner(run)),el('p','muted','Send the reviewed designs and exact prompts into Builder’s existing artwork workflow.')];
}
function prepareCardOwner(run){
 const form=el('form'),author=field('author','Attribution','text','Codex /root'),qualityLabel=el('label'),quality=el('select'),status=el('p','muted','Requires an explicit model, 1024 × 1536 dimensions and no unsupported settings. Preparation saves the handoff without generating artwork.');status.setAttribute('role','status');
 quality.name='quality';for(const value of ['low','medium','high']){const o=el('option','',value);o.value=value;quality.append(o);}qualityLabel.append(el('span','','Requested image quality'),quality);
 const save=el('button','hapa-btn','Prepare exact designs');save.type='submit';form.append(author,qualityLabel,status,save);showDetail('Prepare Builder handoff',[form],run.purpose);
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Saving the exact designs, prompts and settings…';try{const out=await api('/v1/dreamer/card-owner/prepare',{illustration_run:run.id,author:new FormData(form).get('author'),quality:quality.value},crypto.randomUUID());await runDetail(out.run_id);}catch(err){status.textContent=err.message+' Inspect saved runs before retrying an uncertain save.';}finally{save.disabled=false;}});
}
function cardOwnerRunNodes(run){
 const m=run.manifest,t=run.delivery_telemetry,u=run.units[0].result,receipt=u.receipt,controls=el('div','actions'),status=el('p','muted','Builder owns artwork execution and Card custody. These controls import reviewed designs and read saved progress.');status.setAttribute('role','status');
 const nodes=[el('p','prose',t.acknowledged?'Builder readback matches every reviewed design and prompt.':'Builder import acknowledgement pending.'),el('p','muted',m.cards+' designs · requested quality '+m.quality+' · '+t.apply_attempts+'/'+t.max_apply_attempts+' import attempts · '+t.checks+'/'+t.max_checks+' checks'),button('Open source illustration run',()=>runDetail(m.illustration_run),true),controls,status];
 async function action(name){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent=name==='apply'?'Saving reviewed designs in Builder…':'Reading Builder’s saved designs, artwork and custody receipts…';try{await api('/v1/dreamer/card-owner/advance',{run_id:run.id,action:name},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message;controls.append(button('Inspect saved handoff',()=>runDetail(run.id),true));}}
 if(t.lease_until*1000>Date.now())nodes.push(el('p','attention','An owner action may still be in progress. Inspect saved history before another action.'));
 else{controls.append(button('Check Builder progress & receipts',()=>action('check'),true));if(run.status==='ready')controls.append(button('Import reviewed designs into Builder',()=>action('apply')));}
 if(t.last_error)nodes.push(el('p','attention',t.last_error.reason));
 if(receipt){nodes.push(el('p','prose','Native run: '+receipt.state+' · '+(receipt.imageCount||0)+' saved artworks · '+(receipt.savedCards||0)+' registered Cards'),el('p','muted','Execution remains an explicit action in Builder’s Hell Week workflow. A design import does not certify artwork, custody or human acceptance.'));
  for(const c of receipt.cards||[]){const frozen=(run.prepared_packet?.cards||[]).find(x=>x.record.id===c.source.id);const p=panel(frozen?JSON.parse(frozen.record_json).body.name:c.source.id);p.append(badge(c.state),button('Read source design',()=>recordDetail(c.source),true));if(c.image)p.append(el('p','muted','Artwork digest '+c.image.sha256));if(c.registration)p.append(jsonDetails('Native registration and custody receipt',c.registration));nodes.push(p);}}
 if(run.prepared_packet)nodes.push(jsonDetails('Exact design packet · '+m.bytes+' bytes',run.prepared_packet));
 if(run.payload_visibility)nodes.push(el('p','attention',run.payload_visibility.reason));
 if(receipt)nodes.push(jsonDetails('Verified Builder readback',receipt));for(const a of u.attempts)nodes.push(jsonDetails('Import attempt · '+date(a.at)+' · '+a.status,a));return nodes;
}
