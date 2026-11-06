function cardOwnerIllustrationNodes(run){
 const batch=button('Prepare selected Builder batch',()=>comparisonEditor(run,{handoff:true}),true);
 return run.card_owner_delivery?[batch,button('Inspect Builder handoff & artwork receipts',()=>runDetail(run.card_owner_delivery.id))]:[batch,button('Prepare Builder handoff',()=>prepareCardOwner(run)),el('p','muted','Send the reviewed designs and exact prompts into Builder’s existing artwork workflow.')];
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
 const control=u.control,controlPanel=panel('Native execution controls');
 controlPanel.append(el('p','muted','Pause asks Builder to stop after its current step. Checking or pausing never starts or resumes artwork. Image allowances are counts, not a dollar budget.'));
 async function controlAction(action){for(const b of controlPanel.querySelectorAll('button'))b.disabled=true;status.textContent=action==='pause'?'Requesting a native pause after the saved step…':'Checking native pause and pending requests…';try{await api('/v1/dreamer/card-owner/control',{run_id:run.id,action},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message+' Inspect the saved control receipt before retrying.';}}
 if(!(t.lease_until*1000>Date.now())&&(receipt||control?.receipt)){controlPanel.append(button('Check native execution controls',()=>controlAction('check'),true));if(control?.state!=='awaiting_receipt')controlPanel.append(button('Pause Builder after current step',()=>controlAction('pause'),true));}
 if(!receipt&&!control?.receipt)controlPanel.append(el('p','muted','Import the exact designs and acknowledge Builder readback to enable these controls.'));
 if(control){controlPanel.append(el('p','muted','Observed '+date(control.observed_at||control.at)+' · '+control.state));if(control.error)controlPanel.append(el('p','attention',control.error.reason));const c=control.receipt;if(c){controlPanel.append(el('p','prose',(c.pauseRequested?'Pause requested':'No pause requested')+' · '+(c.workerActive?'native worker still active':'no active native worker observed')),el('p','muted',c.imageCount+'/'+c.totalCards+' saved artwork · '+c.savedCards+' registered Cards · '+c.attempts+' provider attempts'),jsonDetails('Pending provider calls · inspect in Builder before any retry',c.pendingCalls),jsonDetails('Exact native control receipt',c));}}
 nodes.push(controlPanel,artworkExecutionPanel(run));
 if(receipt){nodes.push(el('p','prose','Native run: '+receipt.state+' · '+(receipt.imageCount||0)+' saved artworks · '+(receipt.savedCards||0)+' registered Cards'),el('p','muted','Use the explicit artwork allocation to run Builder. A design import does not certify artwork, custody or human acceptance.'));
  for(const c of receipt.cards||[]){const frozen=(run.prepared_packet?.cards||[]).find(x=>x.record.id===c.source.id);const p=panel(frozen?JSON.parse(frozen.record_json).body.name:c.source.id);p.append(badge(c.state),button('Read source design',()=>recordDetail(c.source),true));if(c.image)p.append(el('p','muted','Artwork digest '+c.image.sha256));if(c.registration)p.append(jsonDetails('Native registration and custody receipt',c.registration));p.append(cardCustodyPanel(run,c));nodes.push(p);}}
 if(run.prepared_packet)nodes.push(jsonDetails('Exact design packet · '+m.bytes+' bytes',run.prepared_packet));
 if(run.payload_visibility)nodes.push(el('p','attention',run.payload_visibility.reason));
 if(receipt)nodes.push(jsonDetails('Verified Builder readback',receipt));for(const a of u.attempts)nodes.push(jsonDetails('Import attempt · '+date(a.at)+' · '+a.status,a));return nodes;
}

function artworkExecutionPanel(run){
 const u=run.units[0].result,e=u.execution,p=panel('Artwork execution'),busy=e&&['starting','running','awaiting_receipt'].includes(e.state);
 p.append(el('p','muted','Builder uses the saved exact model, quality, size and prompts. A new allocation can spend API credit. Request counts are enforced; dollar cost and model availability are unknown.'));
 if(e){p.append(badge(e.state),el('p','prose',(e.permits||[]).length+' / '+e.image_limit+' request permits consumed · deadline '+date(new Date(e.deadline*1000).toISOString())),el('p','muted','Allocation by '+e.author+' · '+date(e.created_at)));if(e.reason)p.append(el('p','attention',e.reason));if(e.receipt)p.append(jsonDetails('Native execution result',e.receipt));p.append(button('Refresh execution state',()=>runDetail(run.id),true));
  if(busy)p.append(button('Reconcile finished execution',async()=>{try{await api('/v1/dreamer/card-owner/execution-reconcile',{run_id:run.id},crypto.randomUUID());await runDetail(run.id);}catch(err){p.append(el('p','attention',err.message));}},true));
 }
 if(!busy&&run.delivery_telemetry.acknowledged)p.append(button('Allocate artwork requests',()=>artworkAllocation(run)));
 return p;
}
function artworkAllocation(run){
 const form=el('form'),limit=field('image_limit','Maximum new image requests','number','1'),duration=field('minutes','Execution window in minutes (6–30)','number','30'),author=field('author','Allocation by','text',''),status=el('p','muted','Nothing starts until you explicitly authorize and submit this allocation.');status.setAttribute('role','status');
 limit.querySelector('input').min='1';limit.querySelector('input').max=String(run.manifest.cards);duration.querySelector('input').min='6';duration.querySelector('input').max='30';form.className='inline-form';
 const pay=el('input'),resume=el('input');pay.type=resume.type='checkbox';pay.required=true;pay.name='authorize_paid_requests';resume.name='resume_paused';
 const payLabel=el('label'),resumeLabel=el('label');payLabel.append(pay,document.createTextNode('I authorize paid image requests for this exact batch; this is a request allowance, not a dollar cap.'));resumeLabel.append(resume,document.createTextNode('Also authorize continuing this exact native run if it is paused.'));
 const checks=el('div','evidence-picker');checks.append(payLabel,resumeLabel);
 const packet=run.prepared_packet;form.append(el('p','prose',(packet?.model||'Unknown model')+' · '+run.manifest.quality+' · 1024 × 1536 · '+run.manifest.cards+' frozen designs'),limit,duration,author,checks,status);
 const start=el('button','hapa-btn','Start authorized artwork');start.type='submit';form.append(start);showDetail('Allocate Builder artwork',[form],run.purpose);
 form.addEventListener('submit',async event=>{event.preventDefault();start.disabled=true;status.textContent='Recording allocation and starting the owned native process…';const values=new FormData(form);try{await api('/v1/dreamer/card-owner/execute',{run_id:run.id,image_limit:Number(values.get('image_limit')),seconds:60*Number(values.get('minutes')),author:values.get('author'),authorize_paid_requests:pay.checked,resume_paused:resume.checked},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' Inspect execution state before submitting again.';form.append(button('Inspect saved execution',()=>runDetail(run.id),true));}finally{start.disabled=false;}});
}

function cardCustodyPanel(run,card){
 const p=panel('Native Card origin'),entry=run.units[0].result.custody?.[card.source.id],controls=el('div','actions'),status=el('p','muted');status.setAttribute('role','status');
 p.append(el('p','muted','Create a durable native identity from this exact reviewed design before artwork. Artwork, publication, subscriber acknowledgement and canon remain separate.'),badge(entry?.state||'not_checked'),controls,status);
 const busy=run.units[0].result.lease_until*1000>Date.now();
 async function act(action){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent=action==='create'?'Creating and verifying this native Card origin…':'Reading this exact native Card origin…';try{await api('/v1/dreamer/card-owner/custody',{run_id:run.id,source:card.source,action},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message+' Inspect the saved receipt before trying another write.';p.append(button('Inspect saved state',()=>runDetail(run.id),true));}}
 if(!busy){controls.append(button('Check native Card origin',()=>act('check'),true));if(entry?.state==='ready'&&entry.checked_at*1000+60000>Date.now()&&run.manifest.deadline*1000>Date.now())controls.append(button('Create native Card origin',()=>act('create')));}
 else status.textContent='Another owner action has a saved lease. Read its result before starting this action.';
 if(entry){p.append(el('p','muted',entry.attempts.length+' / 3 creation attempts · '+entry.checks+' / 12 checks'));if(entry.error)p.append(el('p','attention',entry.error.reason));
  if(entry.receipt){const r=entry.receipt;p.append(el('p','prose',r.exists?'Native origin verified: '+r.nativeCardId:'No native origin observed for this exact design.'),el('p','muted','Artwork: '+r.artworkState+' · native publication: '+r.publication.state+' · subscriber acknowledgement: '+(r.publication.durableAcknowledgement?'verified':'not verified')),jsonDetails('Exact native origin receipt',r));if(r.publication.precedingUnacknowledged)p.append(el('p','attention',r.publication.precedingUnacknowledged+' earlier native events await acknowledgement, beginning at sequence '+r.publication.firstUnacknowledgedSequence+'. Selected delivery cannot skip the origin order; this read uploads none of them.'));if(r.publication.reason)p.append(el('p','attention',r.publication.reason));}}
 return p;
}
