function cardOwnerIllustrationNodes(run){
 const batch=button('Prepare selected Builder batch',()=>comparisonEditor(run,{handoff:true}),true);
 return run.card_owner_delivery?[batch,button('Inspect Builder handoff & artwork receipts',()=>runDetail(run.card_owner_delivery.id))]:[batch,button('Prepare Builder handoff',()=>prepareCardOwner(run)),el('p','muted','Send the reviewed designs and exact prompts into Builder’s existing artwork workflow.')];
}

async function loadCardQueue(container){
 const p=panel('Saved illustration queue'),form=el('form','toolbar'),controls={},selected=new Map();
 for(const [key,label] of [['q','Card name or saved image prompt'],['model','Model'],['run','Illustration run'],['set_id','Card set']]){
  const f=field(key,label,key==='q'?'search':'text');controls[key]=f.querySelector('input');controls[key].required=false;form.append(f);
 }
 const state=choiceField('state','Queue state',[['','All states']]),order=choiceField('sort','Order',[['updated','Last changed first'],['queued','Queued earliest first'],['name','Card name'],['state','Queue state, then name']]);
 controls.state=state.querySelector('select');controls.sort=order.querySelector('select');form.append(state,order);
 const advanced=el('details'),advancedFields=el('div','toolbar');advanced.append(el('summary','','Concept, source, Lore, review & queued dates'),advancedFields);
 for(const [key,label] of [['concept','Concept'],['card_type','Declared Card type'],['source','Source collection'],['lore','Lore entry / edition'],['review','Design review'],['admission','New-work admission'],['blocker','Recorded blocker']]){
  const f=choiceField(key,label,[['','Any']]);controls[key]=f.querySelector('select');advancedFields.append(f);
 }
 for(const [key,label] of [['queued_from','Queued on or after (UTC)'],['queued_to','Queued on or before (UTC)']]){
  const f=field(key,label,'date');controls[key]=f.querySelector('input');controls[key].required=false;advancedFields.append(f);
 }
 advancedFields.append(el('p','muted','Uses exact saved editions and attributed queue decisions. Unknown means not recorded; import does not imply review. No recorded blocker does not establish current native eligibility.'));form.append(advanced);
 const submit=el('button','hapa-btn','Find Cards');submit.type='submit';form.append(submit);
 const status=el('p','muted'),rows=el('div','collection'),more=button('More queued Cards',()=>read(true),true),refresh=button('Refresh queue',()=>read(false),true);
 const selectionStatus=el('p','muted','0 Cards selected'),batch=button('Review / control selected Cards',()=>queueControlDialog([...selected.values()],()=>{selected.clear();selectionChanged();read();}),true);
 const clear=button('Clear selection',()=>{selected.clear();for(const input of rows.querySelectorAll('input[type="checkbox"]'))input.checked=false;selectionChanged();},true);
 function selectionChanged(){selectionStatus.textContent=selected.size+' explicitly selected Cards. Selection keeps exact IDs and versions across pages; unseen matches are never selected.';batch.disabled=!selected.size;}
 selectionChanged();status.setAttribute('role','status');more.hidden=true;p.append(form,status,refresh,selectionStatus,batch,clear,rows,more);container.append(p);
 let report=null,busy=false;
 const query=()=>Object.fromEntries(Object.entries(controls).map(([k,v])=>[k,v.value]));
 const sameQuery=()=>report&&Object.entries(query()).every(([k,v])=>report.criteria[k]===v);
 form.addEventListener('input',()=>{more.disabled=!sameQuery();});
 form.addEventListener('change',()=>{more.disabled=!sameQuery();});
 async function read(append=false){
  if(busy||append&&!sameQuery())return;busy=true;submit.disabled=refresh.disabled=more.disabled=true;
  for(const c of Object.values(controls))c.disabled=true;
  const token=activeRequest;status.textContent='Reading saved queue, exact designs and dated owner receipts…';
  try{
   const params=new URLSearchParams({...query(),limit:'20'});
   if(append){params.set('after',String(report.next_cursor));params.set('watermark',report.watermark);}
   const next=await api('/v1/dreamer/queue?'+params);if(token!==activeRequest)return;
   report=next;if(!append)rows.replaceChildren();
   for(const item of next.items){
    const row=el('div','source-row');row.append(el('h3','',item.body.name||item.id),badge(item.state),...lineageNotice(item.lineage));
    const pick=el('label','evidence-picker'),check=el('input');check.type='checkbox';check.checked=selected.has(item.id);
    pick.append(check,document.createTextNode(' Select '+(item.body.name||item.id)+' for an exact batch decision'));row.prepend(pick);
    check.addEventListener('change',()=>{if(check.checked){if(selected.size>=128){check.checked=false;selectionStatus.textContent='Select at most 128 exact Cards.';return;}selected.set(item.id,{id:item.id,version:item.version,name:item.body.name||item.id});}else selected.delete(item.id);selectionChanged();});
    row.append(el('p','muted','New-work admission: '+item.admission+' · Queue review: '+item.controls.review+' · Recorded blocker: '+item.blocker));
    row.append(button('Review / control this Card',()=>queueControlDialog([{id:item.id,version:item.version,name:item.body.name||item.id}],()=>read()),true));
    row.append(el('p','muted','Queued '+date(item.queued_at)+' · Updated '+date(item.updated_at)+' · Model: '+(item.model||'not available')));
    if(item.visibility)row.append(el('p','attention',item.visibility.reason));
    else row.append(button('Read six-field design',()=>recordDetail({id:item.body.id,revision:item.body.revision}),true));
    if(!item.visibility&&item.metadata){
     const shown=(key)=>item.metadata[key].map(v=>v==='__unknown__'?'not recorded':next.labels?.[key]?.[v]||v).join(', ');
     row.append(el('p','muted','Concept: '+shown('concept')+' · Type: '+shown('card_type')+' · Review: '+shown('review')),
      el('p','muted','Sources: '+shown('source')+' · Lore: '+shown('lore')));
    }
    row.append(button('Inspect run & frozen prompt',()=>runDetail(item.run_id),true));
    if(item.body.owner_receipt){const o=item.body.owner_receipt;row.append(el('p','muted','Builder: '+o.state+' · checked '+date(o.observed_at)),button('Inspect Builder receipts',()=>runDetail(o.handoff),true));}
    if(item.body.custody_receipt){const c=item.body.custody_receipt;row.append(el('p','muted','Native origin verified · '+date(c.observed_at)+' · delivery: '+(c.publication?.state||'not checked')),button('Inspect native Card origin',()=>runDetail(c.handoff),true));}
    row.append(jsonDetails('Exact queue, set and run references',{queue:item.id,set:item.set_id,run:item.run_id}));rows.append(row);
   }
   status.textContent=rows.children.length+' shown · '+next.total+' matching / '+next.queue_total+' saved queue items. Queued date is run creation; updated date follows saved state and receipts.';
   if(!next.items.length&&!append)rows.append(empty(next.queue_total?'No matching queued Cards':'No prepared illustration runs',next.queue_total?'Change the filters. Saved designs and prior run histories are retained.':'Create a set, then prepare a run with a model choice.'));
   more.hidden=next.next_cursor===null;
   if(!append){
    for(const key of ['concept','card_type','source','lore','review','admission','blocker']){
     const selected=controls[key].value;controls[key].replaceChildren();
     for(const value of ['',...next.facets[key]]){const o=el('option','',value===''?'Any':value==='__unknown__'?'Not recorded':next.labels?.[key]?.[value]||value);o.value=value;controls[key].append(o);}
     if(selected&&!next.facets[key].includes(selected)){const o=el('option','',selected+' (not in current scope)');o.value=selected;controls[key].append(o);}controls[key].value=selected;
    }
    const selected=controls.state.value;controls.state.replaceChildren();for(const value of ['',...next.facets.state]){const o=el('option','',value||'All states');o.value=value;controls.state.append(o);}if(selected&&!next.facets.state.includes(selected)){const o=el('option','',selected);o.value=selected;controls.state.append(o);}controls.state.value=selected;
    for(const [key,facet] of [['model','model'],['run','run_id'],['set_id','set_id']]){p.querySelector('[data-queue-facet="'+key+'"]')?.remove();const list=el('datalist');list.id='queue-filter-'+key;list.dataset.queueFacet=key;for(const value of next.facets[facet]){const o=el('option');o.value=value;list.append(o);}p.append(list);controls[key].setAttribute('list',list.id);}
   }
  }catch(e){status.textContent=e.message+' Earlier displayed rows remain dated results; refresh to start a current queue view.';more.hidden=true;}
  finally{busy=false;submit.disabled=refresh.disabled=false;for(const c of Object.values(controls))c.disabled=false;more.disabled=!sameQuery();}
 }
 form.addEventListener('submit',e=>{e.preventDefault();read();});await read();
}

function queueControlDialog(selection,onSaved){
 const frozen=selection.map(x=>({...x})),form=el('form','inline-form'),actor=field('actor','Decision by'),reason=field('reason','Reason','textarea');
 const action=choiceField('action','Decision',[['approve','Approve this design occurrence'],['request_revision','Request a design revision'],['reject','Reject this design occurrence'],['pause','Pause new-work admission'],['resume','Resume eligible local admission'],['cancel','Cancel new-work admission']]);
 const status=el('p','muted','This saves a local queue decision. It starts no work, spends nothing, and does not clear native pauses or renew deadlines. Already admitted work may finish; its results and readback remain available.');status.setAttribute('role','status');
 const list=el('ul');for(const x of frozen)list.append(el('li','',x.name+' · queue version '+x.version));
 const save=el('button','hapa-btn','Save decision for '+frozen.length+' selected Cards');save.type='submit';
 form.append(el('p','prose','Frozen selection · '+frozen.length+' Cards. Cancellation is retained for this run; use a separate explicit run for later work.'),list,jsonDetails('Exact selected IDs and versions',frozen.map(({id,version})=>({id,version}))),action,actor,reason,status,save);
 showDetail('Review & control the saved queue',[form],'Attributed decision · existing history retained');
 let requestKey=crypto.randomUUID();
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;const data=new FormData(form);status.textContent='Checking exact versions and saving the whole selected decision…';
  try{const result=await api('/v1/dreamer/queue/control',{items:frozen.map(({id,version})=>({id,version})),action:data.get('action'),actor:data.get('actor'),reason:data.get('reason')},requestKey);
   showDetail('Queue decision saved',[el('p','prose',result.note),jsonDetails('Saved versions and decisions',result.items),button('Return to queue',()=>{$('#detail').close();onSaved();})]);
  }catch(err){status.textContent=err.message+' The saved selection and prior histories are retained. Inspect or refresh the queue before changing this decision.';save.disabled=false;}
 });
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
 async function act(action){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent={create:'Creating and verifying this native Card origin…',check:'Reading this exact native Card origin…',stage:'Staging this exact private design in Builder…',send:'Sending this exact native event and reading its acknowledgement…'}[action];try{await api('/v1/dreamer/card-owner/custody',{run_id:run.id,source:card.source,action},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message+' Inspect the saved receipt before trying another write.';p.append(button('Inspect saved state',()=>runDetail(run.id),true));}}
 if(!busy){controls.append(button('Check native Card origin',()=>act('check'),true));if(entry?.state==='ready'&&entry.checked_at*1000+60000>Date.now()&&run.manifest.deadline*1000>Date.now())controls.append(button('Create native Card origin',()=>act('create')));}
 else status.textContent='Another owner action has a saved lease. Read its result before starting this action.';
 const capability=run.publication_capability||{actions:[],reason:'Selected publication capability has not been read from this server.'},pub=entry?.receipt?.publication;
 p.append(el('p','muted',capability.reason));
 const authorizations=entry?.publication_authorizations||[],authorization=authorizations.at(-1);
 const fresh=!busy&&entry?.state==='origin_verified'&&entry.checked_at*1000+60000>Date.now();
 for(const [action,label] of [['stage','Stage selected private design'],['send','Send selected native event']]){
  const available=capability.actions.includes(action),b=button(label,()=>act(action),true);
  const admitted=authorization?authorization.state==='authorized'&&authorization.action===action&&authorization.deadline*1000>Date.now()&&authorization.consumed<authorization.max_attempts:run.manifest.deadline*1000>Date.now();
  b.disabled=!fresh||!available||!admitted||(action==='stage'?pub?.state!=='not_staged':pub?.state!=='pending'||pub?.precedingUnacknowledged!==0);
  b.title=!available?capability.reason:!admitted?'A current authorization for this exact action is required. The original handoff stays unchanged.':!fresh?'Check the exact native origin before writing.':action==='send'&&pub?.precedingUnacknowledged?'Earlier native events require owner reconciliation.':'One selected design only; no artwork or backlog dispatch.';
  controls.append(b);
 }
 if(entry?.receipt?.exists){
  const box=panel('Separate publication authorization'),form=el('form'),feedback=el('p','muted');feedback.setAttribute('role','status');
  box.append(el('p','prose','Authorize one staging or exact-send attempt for this design. This does not perform it, renew the original handoff, reset lifetime attempts, resume generation or permit backlog uploads. Owner registration and queue controls still apply.'));
  form.append(choiceField('publication_action','One permitted action',[['stage','Stage one private design'],['send','Send its exact native event']]),field('actor','Authorizing actor','text',''),field('reason','Current authorization and owner-boundary evidence','textarea',''),field('deadline','New publication deadline · ISO time with timezone','text',new Date(Date.now()+3600000).toISOString()));
  const save=el('button','button','Authorize one publication attempt');save.type='submit';save.disabled=busy||entry.state!=='origin_verified'||!capability.actions.length;form.append(save,feedback);box.append(form);
  let key=crypto.randomUUID(),packet=null;
  form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;feedback.textContent='Recording this explicit scope; no native action is being started…';try{const next={run_id:run.id,source:card.source,action:'authorize_publication',...Object.fromEntries(new FormData(form))};if(packet&&JSON.stringify(packet)!==JSON.stringify(next))key=crypto.randomUUID();packet=next;await api('/v1/dreamer/card-owner/custody',packet,key);await runDetail(run.id);}catch(err){feedback.textContent=err.message+' The form is retained; inspect saved history before retrying.';save.disabled=false;}});
  if(authorization){box.append(el('p','muted',authorization.action+' · '+authorization.state+' · '+authorization.consumed+'/'+authorization.max_attempts+' attempts · expires '+date(new Date(authorization.deadline*1000).toISOString())),jsonDetails('Publication authorization history',authorizations));
   if(authorization.state==='authorized'&&!busy)box.append(button('Revoke this publication authorization',async()=>{if(!form.reportValidity())return;status.textContent='Revoking this exact authorization…';try{await api('/v1/dreamer/card-owner/custody',{run_id:run.id,source:card.source,action:'revoke_publication',authorization_id:authorization.id,actor:new FormData(form).get('actor'),reason:new FormData(form).get('reason')},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message;}},true));
  }
  p.append(box);
 }
 if(entry?.publication_attempts?.length)p.append(el('p','muted',entry.publication_attempts.filter(x=>x.action==='stage').length+' / 3 staging attempts · '+entry.publication_attempts.filter(x=>x.action==='send').length+' / 3 selected-send attempts'),jsonDetails('Publication attempt history',entry.publication_attempts));
 if(pub?.delivery?.error||pub?.delivery?.held)p.append(el('p','attention',pub.delivery.error||pub.delivery.held));
 if(entry){p.append(el('p','muted',entry.attempts.length+' / 3 creation attempts · '+entry.checks+' / 12 checks'));if(entry.error)p.append(el('p','attention',entry.error.reason));
  if(entry.receipt){const r=entry.receipt;p.append(el('p','prose',r.exists?'Native origin verified: '+r.nativeCardId:'No native origin observed for this exact design.'),el('p','muted','Artwork: '+r.artworkState+' · native publication: '+r.publication.state+' · subscriber acknowledgement: '+(r.publication.durableAcknowledgement?'verified':'not verified')),jsonDetails('Exact native origin receipt',r));if(r.publication.precedingUnacknowledged)p.append(el('p','attention',r.publication.precedingUnacknowledged+' earlier native events await acknowledgement, beginning at sequence '+r.publication.firstUnacknowledgedSequence+'. Selected delivery cannot skip the origin order; this read uploads none of them.'));if(r.publication.reason)p.append(el('p','attention',r.publication.reason));}}
 return p;
}
