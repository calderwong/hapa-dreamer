const cycleStageNames=['Turns & mining','History & intentions','Repositories','Story & gaps','Research','Boards & priorities','Context handoff','Photos & cultivation','Ecosystem Truth','Narrative','Cards','Dashboard'];
const cycleKinds={0:['narrative_entry','card_design','finding'],1:['history_review'],2:['finding','truth_review'],3:['story_frame','gap','watch'],4:['research'],5:['board_proposal'],7:['finding','narrative_entry','card_design'],8:['truth_review','finding'],9:['narrative_entry','chapter','book','volume','synopsis'],10:['card_design','card_set']};
const cycleActionLabels={capture_current:'Plan and capture current registered conversations',execute:'Execute a native capture or media request',reconcile:'Reconcile attention with current owner tasks',compose:'Compose saved records and owner results',mine:'Mine useful candidates from selected evidence',owner_run:'Follow an existing owner outcome',lore_cards:'Author Lore and consider Cards together',not_requested:'Outside this cycle',author:'Add outputs during this cycle',reuse:'Reuse selected editions',native:'Native execution requested · held',card_queue:'Prepare saved Card set for illustration',context:'Compile cycle handoff',dashboard:'Link cycle dashboard'};
const cycleOwnerKinds={0:['capture_execution'],4:['research','knowledge_delivery'],5:['board_delivery'],7:['media_delivery','media_ingest'],10:['card_owner_delivery']};
async function openCycleEditor(seed={}){
 const form=el('form'),state=el('p','muted','Loading saved sources and editions…');state.setAttribute('role','status');
 form.append(field('purpose','What should this cycle accomplish?','text',seed.purpose||'Cultivate selected Hapa work'),el('p','muted','Preparation freezes this scope. It starts no worker, capture, media processing or model spending. Start/Continue advances connected actions. Capture and media execution use exact existing owner requests; thinking stages wait for agent input. Unsupported native actions remain held.'),state);
 showDetail('Prepare a dreaming cycle',[form],'Finite work · exact outputs');
 try{
  const [overview,records,runs]=await Promise.all([api('/v1/dreamer/overview'),api('/v1/dreamer/records?limit=100'),api('/v1/dreamer/runs?limit=100')]);
  if(seed.ownerRun&&!runs.items.some(r=>r.id===seed.ownerRun)){const r=await api('/v1/dreamer/runs/detail?id='+encodeURIComponent(seed.ownerRun));runs.items.push({...r,kind:r.manifest.kind});}
  const sourcePick=el('fieldset'),legend=el('legend','','Saved source observations');sourcePick.append(legend);
  for(const s of overview.sources){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.name='source';input.value=s.id;input.checked=(seed.sources||[]).includes(s.id);label.append(input,document.createTextNode(s.id+' · '+s.status+' · '+date(s.observed_at)));sourcePick.append(label);}form.append(sourcePick);
  const evidencePicker=await cycleEvidencePicker(seed.evidence||[]);form.append(evidencePicker);
  const goals=records.items.filter(r=>r.kind==='goal'&&!r.restricted_sources?.length),goalPick=el('fieldset');goalPick.append(el('legend','','Intentions (optional)'));
  for(const g of goals){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.name='goal';input.value=g.id;label.append(input,document.createTextNode(g.title+' · edition '+g.revision));goalPick.append(label);}form.append(goalPick);
  const plans=[];
  for(const step of [0,7,1,2,8,3,4,5,9,10,11,6]){
   const box=panel(step+' · '+cycleStageNames[step]),options=[['not_requested',cycleActionLabels.not_requested]];
   if(cycleKinds[step])options.push(['author',cycleActionLabels.author],['reuse',cycleActionLabels.reuse],['compose',cycleActionLabels.compose]);
   if([0,4,7,10].includes(step))options.push(['native',cycleActionLabels.native]);
   if([0,7].includes(step))options.push(['execute',cycleActionLabels.execute]);
   if(step===0)options.push(['mine',cycleActionLabels.mine],['capture_current',cycleActionLabels.capture_current]);
   if(step===9)options.push(['lore_cards',cycleActionLabels.lore_cards]);
   if(step===10)options.push(['card_queue',cycleActionLabels.card_queue]);
   if(cycleOwnerKinds[step])options.push(['owner_run',cycleActionLabels.owner_run]);
   if(step===8)options.push(['reconcile',cycleActionLabels.reconcile]);if(step===6)options.push(['context',cycleActionLabels.context]);if(step===11)options.push(['dashboard',cycleActionLabels.dashboard]);
   const action=choiceField('action_'+step,'Action',options,seed.ownerRun&&step===7?'owner_run':step===8?'reconcile':step===6?'context':step===11?'dashboard':seed.mine&&step===0?'mine':seed.cultivate&&step===9?'lore_cards':seed.cultivate&&step===10?'card_queue':'not_requested');box.append(action);
   const picker=el('div','ordered-picker'),items=records.items.filter(r=>(cycleKinds[step]||[]).includes(r.kind)&&!r.restricted_sources?.length);
   for(const r of items){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.value=r.id;label.append(input,document.createTextNode(r.title+' · '+r.kind+' · edition '+r.revision));picker.append(label);}box.append(picker);
   const cardOptions=el('div');if(step===10){const sets=records.items.filter(r=>r.kind==='card_set'&&!r.restricted_sources?.length);cardOptions.append(choiceField('card_set','Saved Card set',[['from_narrative','New set from this cycle’s Lore'],...sets.map(r=>[r.id,r.title+' · edition '+r.revision])]),field('model','Planned image model','text','Not yet selected'),choiceField('card_completion','Stage completes when',[['prepared','The queue is prepared'],['owner_registered','Artwork and custody receipts are recorded']]),el('p','muted','Artwork execution remains an explicit action in the linked Builder run. Waiting for receipts does not authorize spending or resume a paused run.'));box.append(cardOptions);}
   const ownerOptions=el('div');if(cycleOwnerKinds[step]){const eligible=runs.items.filter(r=>cycleOwnerKinds[step].includes(r.kind)&&!r.visibility);ownerOptions.append(choiceField('owner_'+step,'Existing run',[['','Choose an exact run'],...eligible.map(r=>[r.id,r.purpose+' · '+r.status])],step===7?seed.ownerRun||'':''),el('p','muted','First 100 saved runs in creation order. Stage 0 requires a completed frozen capture index; mining remains separate. Stage 4 follows either the cited local dossier or Second Brain acknowledgement; stage 5 requires a native board receipt; stage 7 follows exact selected media receipt/catalog correspondence (partial coverage remains labeled); stage 10 requires artwork and custody.'));box.append(ownerOptions);}
   const executionOptions=el('div');if([0,7].includes(step)){const eligible=runs.items.filter(r=>(step===0?['capture_preview','capture_execution']:['media_ingest']).includes(r.kind)&&!r.visibility);executionOptions.append(choiceField('execution_'+step,'Native work to execute',[['','Choose the exact request'],...eligible.map(r=>[r.id,r.purpose+' · '+r.kind+' · '+r.status])]),el('p','muted','Uses this saved request and its native controls. Completion covers its frozen input scope; the full-source continuation task remains separate. No model spending or external publication is added.'));if(step===7)executionOptions.append(choiceField('continue_media_round','Metadata discovery scope',[['no','Only this saved request'],['yes','Continue its entire saved population across windows']]),el('p','muted','Whole-population continuation reuses committed pages and the same native owner. New windows are prepared after the previous one finishes and releases. Metadata completion keeps backup, indexing and cultivation open.'));if(step===0)executionOptions.append(field('capture_seconds','Capture execution window in seconds','number','600'),choiceField('publish_reading','After capture',[['yes','Publish the native reading edition'],['no','Capture only; keep reading publication pending']]));box.append(executionOptions);}
   const composedOwners=el('fieldset');composedOwners.append(el('legend','','Existing owner results · choose up to eight'));
   const composedKinds=[...(cycleOwnerKinds[step]||[]),...(step===10?['illustration']:[])];
   for(const r of runs.items.filter(r=>composedKinds.includes(r.kind)&&!r.visibility)){const label=el('label','check-row'),i=el('input');i.type='checkbox';i.name='composed_owner_'+step;i.value=r.id;label.append(i,document.createTextNode(r.kind+' · '+r.purpose+' · '+r.status));composedOwners.append(label);}
   composedOwners.append(el('p','muted','Records and each owner result retain independent criteria. Existing illustration runs verify saved queue membership and prompts; artwork and publication remain separate. Nothing is dispatched or duplicated.'));box.append(composedOwners);
   function refresh(){const v=action.querySelector('select').value;picker.hidden=!['reuse','compose'].includes(v);executionOptions.hidden=!['execute','capture_current'].includes(v);const nativePick=executionOptions.querySelector('select');if(nativePick)nativePick.parentElement.hidden=v==='capture_current';cardOptions.hidden=v!=='card_queue';ownerOptions.hidden=v!=='owner_run';composedOwners.hidden=v!=='compose'||!composedKinds.length;}action.addEventListener('change',refresh);refresh();
   plans.push({step,action,picker,items});form.append(box);
  }
  form.append(el('p','muted','Edition pickers show up to 100 current authored heads. Older exact editions remain available through their existing readers and the cycle API. “Add outputs” leaves the stage pending for agent/operator authoring; it does not invent a synthesis.'));
  const save=button('Save prepared cycle',()=>form.requestSubmit());form.append(save);state.textContent='Choose 1–16 saved sources and the actions this cycle needs. '+(records.visibility?.excluded_count||0)+' unavailable editions are excluded from these pickers; see Hidden & Restricted for their recorded reasons.';
  form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;state.textContent='Saving selected scope and pending stages…';try{
   const f=new FormData(form);
   const stages=plans.map(p=>{const action=p.action.querySelector('select').value,out={step:p.step,action};if(action==='capture_current')out.request={source:'turns-ledger',seconds:Number(f.get('capture_seconds')),publish_reading:f.get('publish_reading')==='yes',refresh_sources:f.get('publish_reading')==='yes'};if(action==='execute'){const native=runs.items.find(r=>r.id===f.get('execution_'+p.step));if(!native)throw new Error('Choose the native request to execute.');out.request=native.kind==='capture_preview'?{preview_id:native.id}:{run_id:native.id};if(p.step===7&&f.get('continue_media_round')==='yes')out.request.continue_round=true;if(p.step===0)Object.assign(out.request,{seconds:Number(f.get('capture_seconds')),publish_reading:f.get('publish_reading')==='yes',refresh_sources:f.get('publish_reading')==='yes'});}if(action==='lore_cards')out.maintain_narrative=true;if(action==='owner_run')out.owner_run={id:f.get('owner_'+p.step)};if(action==='compose')out.owner_runs=f.getAll('composed_owner_'+p.step).map(id=>({id}));if(['reuse','compose'].includes(action))out.outputs=p.items.filter(r=>[...p.picker.querySelectorAll('input:checked')].some(i=>i.value===r.id)).map(r=>({id:r.id,revision:r.revision,digest:r.digest}));if(action==='card_queue'){out.completion=f.get('card_completion');out.settings={width:1024,height:1536};const set=records.items.find(r=>r.id===f.get('card_set'));if(f.get('card_set')==='from_narrative')Object.assign(out,{set_from_stage:9,model:f.get('model')});else{if(!set)throw new Error('Choose a saved Card set.');Object.assign(out,{set_id:set.id,set_revision:set.revision,model:f.get('model')});}}return out;});
   const result=await api('/v1/dreamer/cycles/prepare',{purpose:f.get('purpose'),deadline:null,sources:f.getAll('source'),source_refs:f.getAll('cycle_evidence'),...(seed.mediaReview?{media_review:seed.mediaReview}:{}),goals:goals.filter(g=>f.getAll('goal').includes(g.id)).map(g=>({id:g.id,revision:g.revision,digest:g.digest})),stages},crypto.randomUUID());await runDetail(result.run_id);
  }catch(err){state.textContent=err.message+' Inspect saved run history before retrying an uncertain response.';}finally{save.disabled=false;}});
 }catch(e){state.textContent=e.message;}
}
function cycleRunNodes(run,navigation={}){
 const m=run.manifest,t=run.cycle_telemetry,nodes=[el('p','prose',t.accepted+' local stages completed · '+t.pending+' pending · '+t.held+' held · '+t.output_count+' linked outputs'),el('p','muted',m.deadline?'Earlier execution deadline: '+date(m.deadline):'This work stays open until completed or cancelled. Each action saves its progress.'),el('p','muted',m.native_dispatch?'Connected native stages run through the existing managed service. Thinking stages use named agent work; no model is launched by pickup.':'Thinking stages accept agent-authored results; no model is launched by pickup.')];
 const keepOpen=humanCycleKeepOpen(run);if(keepOpen)nodes.push(keepOpen);
 if(run.narrative_review_state)nodes.push(...cycleNarrativeStateNodes(run.narrative_review_state,{returnTo:()=>runDetail(run.id,navigation),returnLabel:'Back to cultivation cycle'}));
 if(m.media_review)nodes.push(button('Back to originating media review',()=>runDetail(m.media_review.id),true));
 const controls=el('div','actions'),status=el('p','muted');status.setAttribute('role','status');
 if(t.no_progress)nodes.push(el('p','attention',t.no_progress+' held stage(s) have no changed owner result. Repeated checks are not completed work.'));
 const driver=run.execution_driver||{};
 nodes.push(el('h3','','Automatic continuation'),el('p','prose',driver.enabled?'On · '+(driver.state==='waiting_for_agent'?'Waiting for saved agent work; eligible steps continue when it arrives.':'The existing service advances this dream even with this view closed.'):'Off · Start this dream to continue eligible work automatically.'));
 if(driver.reason)nodes.push(el('p','muted',driver.reason));
 if(driver.service_error)nodes.push(el('p','attention',driver.service_error));
 nodes.push(el('p','muted','Uses this saved scope and its existing workers. A stage failure holds that stage and its dependents; independent work and partial reports continue. Pauses stay paused. Thinking, spending and publication retain their own controls.'));
 async function action(name,extra={}){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent=name==='advance'?'Committing the selected stage and output links…':'Saving '+name+'…';try{await api('/v1/dreamer/cycles/'+(['advance','continue','start'].includes(name)?name:'control'),{run_id:run.id,...(['advance','continue','start'].includes(name)?extra:{action:name,...extra})},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message+' No automatic retry was made.';controls.append(button('Inspect retained state',()=>runDetail(run.id),true));}}
 if(!['completed_for_scope','cancelled','deadline_expired'].includes(run.effective_state)){
  if(run.status!=='paused'){
   if(!driver.enabled||driver.service_error)controls.append(button('Start / continue this dream',()=>action('start')));
   controls.append(button('Advance one step',()=>action('continue'),true));
   if(run.units.some(u=>u.stage==='6'&&u.status==='pending'))controls.append(button('Save progress report',()=>action('advance',{step:6}),true));
  }
  if(run.status==='paused')controls.append(button('Resume cycle',()=>action('resume')));else controls.append(button('Pause cycle',()=>action('pause')));
  controls.append(button('Cancel remaining work',()=>action('cancel'),true));
 }
 nodes.push(controls,status);if(run.visibility){nodes.push(el('p','attention',run.visibility.reason),button('Inspect source visibility',()=>render('visibility'),true));return nodes;}
 for(const u of run.units){const plan=m.stages.find(p=>String(p.step)===u.stage),p=panel(plan.step+' · '+plan.name),result=u.result;p.append(badge(u.status),el('p','',cycleActionLabels[plan.action]||plan.action));
  if(t.author_updates_supported&&plan.action==='author'&&u.status==='accepted'&&!['paused','completed_for_scope','cancelled','deadline_expired'].includes(run.effective_state)){
   const reason=el('input');reason.placeholder='What new results or corrections should this step include?';reason.maxLength=2000;reason.setAttribute('aria-label','Reason to update this completed step');
   const update=button('Update this step',async()=>{if(!reason.value.trim()){reason.focus();return;}update.disabled=true;await action('update_author_stage',{step:plan.step,reason:reason.value.trim()});},true);
   p.append(el('p','muted','Add late results to this active dream. Earlier editions and attempts remain saved; backups and native jobs are not restarted.'),reason,update);
  }
  if(result.failure_scope==='stage'){
   p.append(el('p','attention','This failure is isolated. Independent work can continue; this stage will not retry automatically.'));
   if(!['paused','completed_for_scope','cancelled','deadline_expired'].includes(run.effective_state)){
    const reason=el('input');reason.placeholder='What was repaired or changed?';reason.setAttribute('aria-label','Reason to retry this stage');
    p.append(reason,button('Retry this stage after repair',()=>{if(!reason.value.trim()){reason.focus();return;}return action('retry_stage',{step:plan.step,reason:reason.value.trim()});},true));
   }
  }
  if(result.narrative_phase==='awaiting_proposals')p.append(el('p','prose','Lore and Card consideration are saved. Record Chapter, Book, Volume and synopsis proposals before this stage completes.'));
  if(result.narrative_proposals){p.append(el('p','muted',result.narrative_proposals.meaning));for(const [kind,d] of Object.entries(result.narrative_proposals.decisions))p.append(el('p','prose',kind+': '+d.disposition+' · '+d.reason));}
  if(result.mined_candidates!==undefined)p.append(el('p','prose',result.mined_candidates+' mined candidates'+(result.no_candidate_reason?' · '+result.no_candidate_reason:'')));
  if(result.candidate_count!==undefined)p.append(el('p','prose',result.candidate_count+' Card candidates · '+result.new_designs+' new designs · '+result.reused_designs+' reused concepts'+(result.no_candidate_reason?' · '+result.no_candidate_reason:'')));
  if(result.no_progress)p.append(badge('No progress'),el('p','attention',result.reason));
  else if(result.reason&&!result.owner_progress)p.append(el('p','attention',result.reason));if(result.origin)p.append(el('p','muted',['reused','reused_owner'].includes(result.origin)?'Reused saved editions or owner receipts; no new synthesis or native execution claimed.':result.origin==='linked_owner'?'Existing owner outcome linked; observation saved.':result.origin==='linked_narrative_proposals'?'Exact Narrative proposals linked; local reviews remain separate.':'New local output committed.'));
  for(const o of result.outputs||[]){if(o.type==='record')p.append(button('Open '+o.kind+' · edition '+o.revision,()=>recordDetail(o,{returnTo:()=>runDetail(run.id,navigation),returnLabel:'Back to cultivation cycle'}),true));else if(o.type==='run')p.append(button(o.kind==='illustration'?'Open Card queue run & prompts':'Open linked owner run',()=>runDetail(o.id,{returnTo:()=>runDetail(run.id,navigation),returnLabel:'Back to cultivation cycle'}),true));else p.append(el('p','muted',o.scope));}
  if(plan.action==='dashboard'){
   p.append(button('Check destination updates',()=>action('advance',{step:11}),true));
   if(result.destinations){const d=result.destinations;p.append(el('h3','','Where the dream’s work landed'),el('p','muted','Readback '+date(d.checked_at)+' · historical editions remain in the cycle.'),dataTable(['Output','Destination','State','What this means'],[...d.local,...d.owners].map(r=>[button(r.title,()=>recordDetail(r.record),true),r.destination,badge(r.state),r.reason])),el('p','muted',d.source_meaning),dataTable(['Source','Compared state'],d.sources.map(r=>[r.id,badge(r.state)])));}
  }
  if(result.attention)p.append(button('Read saved attention reconciliation',()=>showAttention(result.attention),true));
  if(plan.step===7&&plan.action==='execute'){
   const b=result.media_backlog;
   if(b)p.append(el('h3','','Originals → searchable media'),el('p','prose',Number(b.cursor+Object.keys(b.held_resolutions||{}).length).toLocaleString()+' indexed or reused from accepted results of '+Number(b.target).toLocaleString()+' unfinished identities · '+Number(b.held-Object.keys(b.held_resolutions||{}).length).toLocaleString()+' held for existing work or failed-attempt review'),el('p','muted','The complete saved journal backlog advances in batches of eight. This is acquisition and indexing, separate from the metadata census and cultivation.'),button('Inspect acquisition population & results',()=>openMediaBacklog(run.id),true));
   else if(result.media_population?.state==='complete'&&!['paused','cancelled','deadline_expired'].includes(run.effective_state)){
    const attach=button('Connect unfinished original acquisition',async()=>{attach.disabled=true;try{await api('/v1/dreamer/cycles/media-backlog',{run_id:run.id,lane:plan.execution.media_population.lane},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message;}finally{attach.disabled=false;}});
    p.append(attach,el('p','muted','Save all unfinished identities from the native acquisition journal. Start / continue then processes eligible work; prior failed attempts remain held.'));
   }
  }
  if(plan.execution?.media_population){const target=plan.execution.media_population,progress=run.owner_progress?.find(o=>String(o.step)===u.stage)?.media_population||result.media_population;p.append(el('h3','','Known media population'),el('p','prose',target.lane+' · '+Number(progress?.cursor??target.cursor).toLocaleString()+' / '+Number(target.target).toLocaleString()+' native metadata positions committed'),el('p','muted','Frozen round '+target.round_id+'. Each saved window below contains its counts and changed items. Backup, indexing and cultivation are separate unfinished outcomes.'));}if(result.target_inventory)p.append(el('p','prose',result.target_inventory.files+' registered files · '+result.target_inventory.pending_bytes.toLocaleString()+' bytes beyond saved cursors when planned.'),button('Inspect frozen capture inventory',()=>runDetail(result.capture_preview),true));
  if(plan.execution?.media_population&&u.status!=='accepted'){
   for(const repair of result.media_repairs||[])p.append(el('p','prose','Applied repair: '+repair.reason),el('p','muted','Continues from '+Number(repair.cursor).toLocaleString()+' committed positions. Previous attempt remains in linked owner runs.'));
   p.append(button('Attach reviewed media repair',()=>openMediaRepair(run,result.child_id||plan.execution.input_id),true));
  }
  const owner=run.owner_progress?.find(o=>String(o.step)===u.stage);if(owner)p.append(...cycleOwnerNodes(owner));
  if(plan.owner_run&&!(result.outputs||[]).length)p.append(button('Open linked owner run',()=>runDetail(plan.owner_run.id),true));
  if(plan.owner_runs&&!(result.outputs||[]).length)for(const ref of plan.owner_runs)p.append(button('Open selected '+ref.kind,()=>runDetail(ref.id),true));
  if(plan.completion==='owner_registered')p.append(el('p','muted','Stage criterion: exact saved artwork and custody receipts.'));
  if(['execute','capture_current'].includes(plan.action))p.append(el('p','prose',result.child_id?'Native run: '+result.child_id:plan.action==='capture_current'?'Continue plans the current registered Codex inventory once, then captures that frozen scope. The registered local chat sources also refresh before reading publication; remote-only acquisition remains separately tracked.':'The exact selected request will run when you choose Start / continue connected work.'),el('p','muted',(result.execution_actions||0)+' native actions committed; no automatic dispatch retry.'));
  if(u.status==='held'&&result.owner_progress&&!['execute','capture_current'].includes(plan.action)&&!['paused','cancelled','deadline_expired'].includes(run.effective_state)){
   const observe=button(owner?.changed_since_recorded?'Record changed owner result':result.no_progress?'No new owner result':'Check for a changed result',()=>action('advance',{step:plan.step}));
   observe.disabled=!!result.no_progress&&!owner?.changed_since_recorded;p.append(observe,button('Refresh saved owner view',()=>runDetail(run.id),true));
  }
  if(['author','mine','lore_cards'].includes(plan.action))p.append(button('Agent work · brief, progress & results',()=>openAgentWork(run.id,plan.step),true));
  if(plan.depends_on.length)p.append(el('p','muted','Depends on stages '+plan.depends_on.join(', ')));
  if(u.status==='pending'&&!['paused','cancelled','deadline_expired'].includes(run.effective_state)){
   if(['execute','capture_current'].includes(plan.action))p.append(button('Continue connected work',()=>action('continue')));
   else if(plan.action==='mine')p.append(button('Submit mined candidates',()=>openMiningEditor(run,plan)));
   else if(plan.action==='lore_cards')p.append(result.narrative_phase==='awaiting_proposals'?button('Complete Narrative proposals',()=>openCycleNarrativeProposals(run)):button('Author Lore + Cards',()=>openLoreCardsEditor(run,plan)));
   else if(plan.action==='author')p.append(button('Choose completed outputs',()=>linkCycleOutputs(run,plan)),el('p','muted','Author through the existing views or agent contract, then link exact editions.'));
   else p.append(button('Advance '+plan.name,()=>action('advance',{step:plan.step})));
  }
  nodes.push(p);
 }
 return nodes;
}
function cycleOwnerNodes(o){if(o.members){const nodes=[badge(o.satisfied?'Selected results verified':'Selected results incomplete'),el('p','prose',o.reason),el('p','muted',o.basis)];for(const member of o.members)nodes.push(el('h3','',member.run.kind+' · '+member.criterion),...cycleOwnerNodes(member));return nodes;}const nodes=[badge(o.state==='withdrawn'?'Knowledge withdrawn':o.state==='withdrawal_pending'?'Withdrawal pending':o.satisfied?'Saved owner criterion met':'Owner outcome pending'),el('p','prose',o.reason),el('p','muted',o.basis+' Observed '+date(o.observed_at))];if(o.saved_native_observations?.length)for(const native of o.saved_native_observations)nodes.push(el('p','muted','Saved native observation '+date(native.observed_at)+' · origin '+(native.origin_verified?'verified':'unverified')+' · publication '+native.publication.state+' · acknowledgement '+(native.publication.durableAcknowledgement?'verified':'not verified')+(native.publication.precedingUnacknowledged?' · '+native.publication.precedingUnacknowledged+' preceding events pending':'')));if(o.expected_cards!==undefined)nodes.push(el('p','',o.saved_images+'/'+o.expected_cards+' saved images · '+o.registered_cards+'/'+o.expected_cards+' custody receipts'));if(o.execution?.state)nodes.push(el('p','',o.execution.state+' · '+o.execution.permits_consumed+' / '+o.execution.image_limit+' request permits consumed'));if(o.checked_at)nodes.push(el('p','muted','Owner readback '+date(new Date(o.checked_at*1000).toISOString())));if(o.control?.pauseRequested)nodes.push(badge('Native run paused'));if(o.run)nodes.push(button('Inspect owner work & controls',()=>runDetail(o.run.id),true));if(o.withdrawal)nodes.push(button('Inspect knowledge withdrawal',()=>runDetail(o.withdrawal.id),true));if(o.dossier)nodes.push(button('Open cited dossier',()=>recordDetail(o.dossier),true));return nodes;}
async function linkCycleOutputs(run,plan){
 const form=el('form'),status=el('p','muted','Loading eligible outputs…');status.setAttribute('role','status');form.append(el('p','','Choose 1–8 exact saved editions. Linking preserves their earlier creation history.'),status);showDetail('Outputs for '+plan.name,[form],'Cycle stage · exact editions');
 try{const records=await api('/v1/dreamer/records?limit=100'),items=records.items.filter(r=>cycleKinds[plan.step].includes(r.kind)&&!r.restricted_sources?.length),picker=el('div','ordered-picker');for(const r of items){const label=el('label','check-row'),i=el('input');i.type='checkbox';i.name='record';i.value=r.id;label.append(i,document.createTextNode(r.title+' · '+r.kind+' · edition '+r.revision));picker.append(label);}const save=button('Link selected outputs',()=>form.requestSubmit());form.append(picker,save,button('Back to cycle',()=>runDetail(run.id),true));status.textContent=items.length+' eligible outputs among the latest 100 authored records.';form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Validating exact editions and committing links…';try{const f=new FormData(form),outputs=items.filter(r=>f.getAll('record').includes(r.id)).map(r=>({id:r.id,revision:r.revision,digest:r.digest}));await api('/v1/dreamer/cycles/advance',{run_id:run.id,step:plan.step,outputs},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' Inspect the cycle before retrying an uncertain response.';}finally{save.disabled=false;}});}catch(e){status.textContent=e.message;}
}

async function openMediaBacklog(rid,offset=0){
 const nodes=[el('p','muted','Loading the saved acquisition population…')];showDetail('Photos acquisition',nodes,'Dream execution · originals and search');
 try{const d=await api('/v1/dreamer/cycles/media-backlog?run_id='+encodeURIComponent(rid)+'&offset='+offset),b=d.backlog,content=[el('p','prose',Number(b.cursor+Object.keys(b.held_resolutions||{}).length).toLocaleString()+' indexed or reused from accepted results · '+Number(b.eligible-b.cursor).toLocaleString()+' eligible remaining · '+Number(b.held-Object.keys(b.held_resolutions||{}).length).toLocaleString()+' held · '+Number(b.target).toLocaleString()+' total unfinished when planned'),el('p','muted',d.scope)];
  content.push(button('Continue cultivation · inputs to saved outputs',()=>openCultivationCoverage(rid)));
  const table=el('table'),head=el('tr');for(const text of ['Photos identity','State','What happens next'])head.append(el('th','',text));table.append(head);
  for(const item of d.items){const row=el('tr');for(const text of [item.uuid,item.state,item.reason==='prior_attempt_requires_owner_review'?'Review the preserved failed/consumed attempt':item.reason?'Reuse and reconcile existing original or partial work':item.state==='indexed'?'Original, catalog and search verified':item.state==='active'?'Current native batch':'Waiting for its saved batch'])row.append(el('td','',text));table.append(row);}content.push(table);
  for(const batch of d.batches)content.push(button('Read indexed batch '+(batch.start+1)+'–'+batch.end,()=>openMediaReadingBatch(rid,batch.start),true));
  const freshness=el('p','muted','Updates every 15 seconds while open; native work continues in the existing service.');content.push(freshness);
  if(offset)content.push(button('Previous identities',()=>openMediaBacklog(rid,Math.max(0,offset-50)),true));if(d.next_offset!==null)content.push(button('Next identities',()=>openMediaBacklog(rid,d.next_offset),true));content.push(button('Back to dream',()=>runDetail(rid),true));showDetail('Photos acquisition',content,'Dream execution · originals and search');
  // One read at a time. Closing or replacing this detail ends the chain; updates
  // never reopen the dialog, reset scroll/focus, launch work or create a window.
  async function refresh(){if(!table.isConnected||!$('#detail').open)return;try{if(!document.hidden){const latest=await api('/v1/dreamer/cycles/media-backlog?run_id='+encodeURIComponent(rid)+'&offset='+offset);if(!table.isConnected||!$('#detail').open)return;const b=latest.backlog;content[0].textContent=Number(b.cursor+Object.keys(b.held_resolutions||{}).length).toLocaleString()+' indexed or reused from accepted results · '+Number(b.eligible-b.cursor).toLocaleString()+' eligible remaining · '+Number(b.held-Object.keys(b.held_resolutions||{}).length).toLocaleString()+' held · '+Number(b.target).toLocaleString()+' total unfinished when planned';for(let i=0;i<latest.items.length;i++){const item=latest.items[i],row=table.rows[i+1];if(row&&row.cells[0].textContent===item.uuid){row.cells[1].textContent=item.state;if(!item.reason)row.cells[2].textContent=item.state==='indexed'?'Original, catalog and search verified':item.state==='active'?'Current native batch':'Waiting for its saved batch';}}freshness.textContent='Checked '+new Date().toLocaleTimeString()+'. Updates every 15 seconds while open.';}}catch(e){if(freshness.isConnected)freshness.textContent='Update unavailable: '+e.message+' Last reading retained.';}finally{if(table.isConnected&&$('#detail').open)setTimeout(refresh,15000);}}
  setTimeout(refresh,15000);
 }catch(e){showDetail('Photos acquisition',[el('p','attention',e.message),button('Back to dream',()=>runDetail(rid),true)]);}
}

function cycleContextNodes(b,record){const nodes=[el('p','muted','Snapshot of work completed before this handoff was saved. Open the originating cycle for current progress.'),el('p','prose',b.text),el('h3','','Next action'),el('p','prose',b.next_action),button('Open originating cycle',()=>runDetail(b.cycle_id),true)];
 if(b.detail_parts){nodes.push(el('p','muted',b.output_count+' exact output editions · '+b.reading_batch_count+' reading batches · '+b.detail_parts.length+' preserved history pages'),button('Read complete frozen dream history',async()=>{try{const pages=[];for(const ref of b.detail_parts){const r=await api('/v1/dreamer/records/detail?id='+encodeURIComponent(ref.id)+'&revision='+ref.revision);if(r.digest!==ref.digest||r.body.snapshot_digest!==b.detail_digest||r.body.ordinal!==pages.length)throw new Error('Saved history page binding changed');pages.push(r.body.text);}const full=JSON.parse(pages.join(''));if(full.cycle_id!==b.cycle_id)throw new Error('Saved cycle identity changed');showDetail('Complete frozen dream history',cycleContextNodes(full));}catch(e){showDetail('Dream history unavailable',[el('p','attention',e.message)]);}},true));}
 if(b.briefing){const p=panel('Handoff briefing');p.append(el('p','prose',b.briefing.summary),el('h3','','Remaining work & limits'),el('p','prose',b.briefing.remaining),el('h3','','Next useful action'),el('p','prose',b.briefing.next_action),el('p','muted','Authored by '+b.briefing.author+' · supporting stages '+b.briefing.basis_steps.join(', ')+'. This is attributed synthesis, not independent acceptance or new execution authority.'));nodes.splice(1,0,p);}
 if(record){const latest=Math.max(record.revision,...record.history.map(h=>h.revision));if(latest>record.revision)nodes.splice(1,0,button('Read latest handoff briefing · edition '+latest,()=>recordDetail({id:record.id,revision:latest}),true));else nodes.splice(1,0,button(b.briefing?'Amend handoff briefing':'Add handoff briefing',()=>editCycleBriefing(record),true));}
 for(const s of b.stages){const p=panel(s.step+' · '+s.name);p.append(badge(s.state==='being_compiled'?'this saved handoff':s.state),el('p','muted',cycleActionLabels[s.action]||s.action));if(s.attention_receipt)p.append(el('p','muted',s.attention_receipt.remaining+' attention items remain open · '+s.attention_receipt.changes+' changed statements'),button('Read originating reconciliation',()=>runDetail(s.attention_receipt.run_id),true));if(s.narrative_proposals){p.append(el('p','muted',s.narrative_proposals.meaning));for(const [kind,d] of Object.entries(s.narrative_proposals.decisions))p.append(el('p','prose',kind+': '+d.disposition+' · '+d.reason));}if(s.reason&&!s.owner_progress)p.append(el('p','attention',s.reason));if(s.owner_progress)p.append(...cycleOwnerNodes(s.owner_progress));for(const o of s.outputs){if(o.type==='record')p.append(button('Open '+o.kind+' · edition '+o.revision,()=>recordDetail(o),true));else if(o.type==='run')p.append(button('Open linked run',()=>runDetail(o.id),true));}nodes.push(p);}if(b.narrative_review_snapshot)nodes.push(el('h3','','Narrative reviews when this context was saved'),...cycleNarrativeStateNodes(b.narrative_review_snapshot));if(b.media_review)nodes.push(button('Back to originating media review',()=>runDetail(b.media_review.id),true));nodes.push(jsonDetails('Frozen sources and exact editions',b));return nodes;}

function cycleNarrativeStateNodes(state,navigation={}){const p=panel('Narrative proposal review');p.append(el('p','muted',state.meaning));for(const e of state.editions)p.append(button(e.record.kind+' · edition '+e.record.revision+' · '+e.curation+(e.sealed?' · sealed':'')+' · fidelity '+e.fidelity.replaceAll('_',' '),()=>narrativeDetail(e.record,navigation),true));if(state.accepted_synopsis)p.append(button('Read recorded accepted synopsis',()=>narrativeDetail(state.accepted_synopsis,navigation),true));else p.append(el('p','prose','No accepted synopsis was recorded in this view. Proposed text has not replaced the living summary.'));return [p];}

async function editCycleBriefing(record){
 const form=el('form'),prior=record.body.briefing||{},status=el('p','muted');status.setAttribute('role','status');
 form.append(field('summary','What did this cycle establish? (up to 500 words)','textarea',prior.summary||''),field('remaining','Remaining work and limits','textarea',prior.remaining||''),field('next_action','Next useful action','textarea',prior.next_action||''),field('author','Author','text',prior.author||''));
 const basis=el('fieldset');basis.append(el('legend','','Supporting stages'));
 for(const stage of record.body.stages.filter(s=>s.step!==6&&s.state!=='not_requested')){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.name='basis_steps';input.value=String(stage.step);input.checked=(prior.basis_steps||[]).includes(stage.step);label.append(input,document.createTextNode(stage.step+' · '+stage.name+' · '+stage.state));basis.append(label);}
 const save=button('Save briefing edition',()=>form.requestSubmit());form.append(basis,el('p','muted','Cite the saved stages supporting your summary. This app checks those references, not the truth of your prose. The original cycle snapshot, source links and earlier editions remain intact.'),save,button('Back to saved handoff',()=>recordDetail(record),true),status);
 showDetail('Summarize this dreaming cycle',[form],'Attributed handoff');
 form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;status.textContent='Saving the briefing and preserving the original snapshot…';try{const f=new FormData(form),briefing={summary:f.get('summary'),remaining:f.get('remaining'),next_action:f.get('next_action'),author:f.get('author'),basis_steps:f.getAll('basis_steps').map(Number)};const saved=await api('/v1/dreamer/records',{id:record.id,expected_revision:record.revision,kind:'context',title:record.title,source_refs:record.source_refs,body:{...record.body,briefing}},crypto.randomUUID());await recordDetail(saved);}catch(err){status.textContent=err.message+' Read the current handoff before retrying an uncertain response.';}finally{save.disabled=false;}});
}

async function openAgentWork(runId,step){
 showDetail('Agent work',[el('p','loading','Reading the stage brief and saved progress…')],'Dreaming');
 try{
  const packet=await api('/v1/dreamer/agent-work?'+new URLSearchParams({run_id:runId,step})),work=packet.work||{},nodes=[el('p','prose',packet.purpose),el('h3','','What this step should produce'),el('p','prose',packet.instruction),badge(packet.stage_state),el('p','muted',packet.execution)];
  if(packet.history)nodes.push(el('p','muted',packet.history.meaning),button('Read all '+packet.history.input_count+' input batches and '+packet.history.completed_count+' completions',()=>openAgentHistory(runId,step),true));
  if(work.worker)nodes.push(el('p','prose','Assigned to '+work.worker+' · '+work.state));
  if(work.checkpoint)nodes.push(el('h3','','Saved progress'),markdown(work.checkpoint));
  if(work.summary)nodes.push(el('h3','','Delivered result'),markdown(work.summary));
  nodes.push(el('h3','','Read the inputs'),el('p','muted',packet.reading));
  for(const batch of packet.input_batches||[])nodes.push(el('h3','','Added reading material'),el('p','prose',batch.scope),el('p','muted',batch.reason+' · '+batch.source_refs.length+' saved citations'));
  for(const batch of packet.completed_batches||[])nodes.push(el('p','prose',batch.outputs.length+' saved outputs · '+(batch.finished_stage?'Stage marked complete':batch.remaining_work)));
  if(packet.ready&&work.state!=='claimed'&&packet.submission.optional_payload?.includes('finish_stage'))nodes.push(button('Add fresh source material',()=>openAgentInputs(runId,step),true));
  for(const ev of packet.evidence)nodes.push(button(ev.title+' · '+ev.kind,()=>evidenceDetail(ev,{returnTo:()=>openAgentWork(runId,step),returnLabel:'Back to agent work'}),true));
  for(const prior of packet.prior_results)for(const ref of prior.outputs||[])if(ref.type==='record')nodes.push(button('Stage '+prior.step+' · '+ref.kind,()=>recordDetail(ref),true));else if(ref.type==='run')nodes.push(button('Stage '+prior.step+' · owner result',()=>runDetail(ref.id),true));
  const form=el('form'),status=el('p','muted');status.setAttribute('role','status');
  form.append(field('worker','Agent or operator name','text',work.worker||''));
  async function send(action,extra={}){status.textContent='Saving '+action+'…';try{const worker=new FormData(form).get('worker');await api('/v1/dreamer/agent-work/'+action,{run_id:runId,step,worker,claim_id:work.id,input_digest:packet.input_digest,...extra},crypto.randomUUID());await openAgentWork(runId,step);}catch(e){status.textContent=e.message+' Saved progress remains available; no automatic retry was made.';}}
  form.addEventListener('submit',e=>e.preventDefault());
  if(packet.ready&&work.state!=='claimed')form.append(button('Take this work',()=>send('claim')));
  if(work.state==='claimed'){
   form.append(field('summary','Progress or delivery summary','textarea',work.checkpoint||''),button('Save progress',()=>send('checkpoint',{summary:new FormData(form).get('summary')})),button('Release for reassignment',()=>send('release',{reason:new FormData(form).get('summary')}),true));
   const advanced=el('details'),result=field('result','Completed stage payload (JSON)','textarea',JSON.stringify({...Object.fromEntries(packet.submission.required_payload.map(k=>[k,null])),...(packet.submission.optional_payload?.includes('finish_stage')?{finish_stage:false,finish_input:false,remaining_work:'Describe the source work still remaining.'}:{})},null,2));advanced.append(el('summary','','Submit structured agent result'),result,el('p','muted','Uses the same content rules as existing authoring views. A saved claim is not completion.'));
   advanced.append(button('Save authored results',()=>{try{send('submit',{summary:new FormData(form).get('summary'),result:JSON.parse(new FormData(form).get('result'))});}catch(e){status.textContent='Enter valid result JSON: '+e.message;}}));form.append(advanced);
  }
  form.append(status);nodes.push(form,jsonDetails('Complete agent packet & submission contract',packet),button('Back to cycle',()=>runDetail(runId),true));showDetail(packet.name+' · agent work',nodes,'Dreaming · named work');
 }catch(e){showDetail('Agent work unavailable',[el('p','attention',e.message)]);}
}

async function openMediaRepair(run,predecessor){
 const form=el('form'),status=el('p','muted');status.setAttribute('role','status');
 form.append(el('p','prose','Use this after fixing the native worker and releasing its failed job. Attach an unused request prepared under the reviewed code for the same media population. Completed pages and the failed attempt are retained. This does not start a worker.'),field('successor','Prepared replacement request ID'),field('reason','What was fixed and verified?'),status);
 const save=button('Attach repair to this dream',()=>form.requestSubmit());form.append(save);
 form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;try{const f=new FormData(form);await api('/v1/dreamer/cycles/media-repair',{run_id:run.id,predecessor,successor:f.get('successor'),reason:f.get('reason')},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message;}finally{save.disabled=false;}});
 showDetail('Continue after a media repair',[form],'Existing dream · retained progress');
}

async function openAgentInputs(runId,step){
 const form=el('form'),status=el('p','muted');status.setAttribute('role','status');
 form.append(el('p','prose','Attach saved source passages that became available after the dream started. Their source links and reading scope stay in history. A reading batch does not mark the full stage complete.'),field('refs','Saved evidence IDs, one per line','textarea'),field('scope','What this reading batch covers, and what remains','textarea'),field('reason','Why these inputs are needed','textarea'),field('goals','Optional exact goal editions (JSON array)','textarea','[]'),status);
 const save=button('Add reading material',()=>form.requestSubmit());form.append(save);
 form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;try{const f=new FormData(form);await api('/v1/dreamer/agent-work/inputs',{run_id:runId,step,source_refs:f.get('refs').split(/\s+/).filter(Boolean),scope:f.get('scope'),reason:f.get('reason'),goals:JSON.parse(f.get('goals')||'[]')},crypto.randomUUID());await openAgentWork(runId,step);}catch(err){status.textContent=err.message;}finally{save.disabled=false;}});
 showDetail('Add current sources',[form],'Dreaming · attributable reading batch');
}

async function openCultivationCoverage(rid,step=9,offset=0){
 showDetail('Media cultivation',[el('p','loading','Matching indexed batches to saved authored work…')],'Dreaming · continue unfinished work');
 try{
  const read=()=>api('/v1/dreamer/cycles/cultivation-coverage?'+new URLSearchParams({run_id:rid,step,offset}));
  let data=await read();
  const root=el('section'),select=el('select'),summary=el('p','prose'),state=el('p','muted'),next=el('p','prose'),table=el('table'),nav=el('div','actions');
  select.setAttribute('aria-label','Cultivation stage');state.setAttribute('role','status');
  for(const [id,label] of [[9,'Narrative and Lore'],[1,'History'],[3,'Story and knowledge gaps'],[4,'Research'],[10,'Cards']]){const o=el('option','',label);o.value=id;o.selected=id===step;select.append(o);}
  select.onchange=()=>openCultivationCoverage(rid,Number(select.value));
  const pick=button('Pick up next unfinished batch',async()=>{
   pick.disabled=true;state.textContent='Resolving the next unfinished batch and saving complete reading references…';
   try{data=await read();if(!data.can_pick_up){render();return;}await api('/v1/dreamer/agent-work/media-inputs',{run_id:rid,step,start:data.next_batch.start},crypto.randomUUID());await openAgentWork(rid,step);}
   catch(e){state.textContent=e.message;}finally{if(pick.isConnected)pick.disabled=!data.can_pick_up;}
  });
  function render(){
   const c=data.counts;
   summary.textContent=c.authored_items+' media items with saved outputs · '+c.attached_items+' attached, awaiting output · '+c.unattached_items+' indexed, awaiting pickup · '+c.awaiting_acquisition+' awaiting acquisition · '+c.held_items+' held · '+c.target_items+' in this acquisition population';
   next.textContent=data.next_action+(data.next_batch?' Next: items '+(data.next_batch.start+1)+'–'+data.next_batch.end+'.':'');
   pick.disabled=!data.can_pick_up;table.replaceChildren();nav.replaceChildren();
   const head=el('tr');for(const text of ['Source batch','Cultivation state','Read saved work'])head.append(el('th','',text));table.append(head);
   for(const item of data.items){const row=el('tr'),source=el('td'),status=el('td'),outputs=el('td');source.append(button('Items '+(item.start+1)+'–'+item.end,()=>openMediaReadingBatch(rid,item.start),true));status.append(badge(item.state==='attached'&&item.outputs.length?'Draft outputs · input unfinished':({authored:'Outputs saved',attached:'Reading attached',awaiting_inputs:'Awaiting pickup'})[item.state]));if(item.association==='explicit_output_metadata')status.append(el('p','muted','Earlier work linked by its exact acquisition identity.'));for(const output of item.outputs)outputs.append(button(output.kind+' · edition '+output.revision,()=>recordDetail(output,{returnTo:()=>openCultivationCoverage(rid,step,offset),returnLabel:'Back to cultivation'}),true));if(!item.outputs.length)outputs.append(el('span','muted','No authored output saved for this stage.'));row.append(source,status,outputs);table.append(row);}
   if(offset)nav.append(button('Previous batches',()=>openCultivationCoverage(rid,step,Math.max(0,offset-40)),true));if(data.next_offset!==null)nav.append(button('Next batches',()=>openCultivationCoverage(rid,step,data.next_offset),true));
   state.textContent='Checked '+date(data.checked_at)+'. Updates every 15 seconds while open.';
  }
  render();root.append(select,summary,next,pick,button('Open current agent work',()=>openAgentWork(rid,step),true),el('p','muted',data.meaning),table,nav,state,el('p','muted',data.scope),button('Back to acquisition',()=>openMediaBacklog(rid),true));
  showDetail('Media cultivation',[root],'Dreaming · inputs → authored outputs');
  // Reuse one read chain; closing/replacing the detail stops it. Never dispatch
  // authoring or reopen a window from a refresh.
  async function refresh(){if(!root.isConnected||!$('#detail').open)return;try{if(!document.hidden){const updated=await read();if(!root.isConnected||!$('#detail').open)return;data=updated;render();}}catch(e){if(root.isConnected)state.textContent='Update unavailable: '+e.message+' Last reading retained.';}finally{if(root.isConnected&&$('#detail').open)setTimeout(refresh,15000);}}
  setTimeout(refresh,15000);
 }catch(e){showDetail('Media cultivation',[el('p','attention',e.message),button('Back to dream',()=>runDetail(rid),true)]);}
}

async function openAgentHistory(runId,step,after=0,watermark=''){
 showDetail('Saved agent history',[el('p','loading','Reading preserved batches…')],'Dreaming');
 try{const d=await api('/v1/dreamer/agent-work?'+new URLSearchParams({run_id:runId,step,history:1,after,limit:8,watermark}));const nodes=[el('p','prose',d.input_count+' input batches · '+d.completed_count+' saved completions')];
 for(const b of d.input_batches)nodes.push(el('h3','','Reading batch · '+date(b.at)),markdown(b.scope),el('p','muted',b.reason),...b.source_refs.map(id=>button('Read source',()=>evidenceDetail({id}),true)));
 for(const b of d.completed_batches)nodes.push(el('h3','','Completion · '+date(b.at)),markdown(b.remaining_work||'Selected work complete'),...b.outputs.filter(o=>o.type==='record').map(o=>button('Read '+o.kind+' · edition '+o.revision,()=>recordDetail(o),true)));
 if(d.next_cursor!==null)nodes.push(button('Next history page',()=>openAgentHistory(runId,step,d.next_cursor,d.watermark)));
 nodes.push(button('Back to current work',()=>openAgentWork(runId,step),true));showDetail('Saved agent history',nodes,'Dreaming');
 }catch(e){showDetail('History unavailable',[el('p','attention',e.message),button('Read latest history',()=>openAgentHistory(runId,step),true)]);}
}
