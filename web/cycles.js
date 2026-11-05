const cycleStageNames=['Turns & mining','History & intentions','Repositories','Story & gaps','Research','Boards & priorities','Context handoff','Photos & cultivation','Ecosystem Truth','Narrative','Cards','Dashboard'];
const cycleKinds={0:['narrative_entry','card_design','finding'],1:['history_review'],2:['finding','truth_review'],3:['story_frame','gap','watch'],4:['research'],5:['board_proposal'],7:['finding','narrative_entry','card_design'],8:['truth_review','finding'],9:['narrative_entry','chapter','book','volume','synopsis'],10:['card_design','card_set']};
const cycleActionLabels={mine:'Mine useful candidates from selected evidence',owner_run:'Follow an existing owner outcome',lore_cards:'Author Lore and consider Cards together',not_requested:'Outside this cycle',author:'Add outputs during this cycle',reuse:'Reuse selected editions',native:'Native execution requested · held',card_queue:'Prepare saved Card set for illustration',context:'Compile cycle handoff',dashboard:'Link cycle dashboard'};
const cycleOwnerKinds={0:['capture_execution'],4:['research','knowledge_delivery'],5:['board_delivery'],7:['media_delivery'],10:['card_owner_delivery']};
async function openCycleEditor(seed={}){
 const form=el('form'),state=el('p','muted','Loading saved sources and editions…');state.setAttribute('role','status');
 form.append(field('purpose','What should this cycle accomplish?','text',seed.purpose||'Cultivate selected Hapa work'),field('minutes','Deadline in minutes','number','60'),el('p','muted','Preparation freezes this scope. It starts no worker, capture, media processing or model spending. Each advance commits one local action. Native execution requests remain held.'),state);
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
   if(cycleKinds[step])options.push(['author',cycleActionLabels.author],['reuse',cycleActionLabels.reuse]);
   if([0,4,7,10].includes(step))options.push(['native',cycleActionLabels.native]);
   if(step===0)options.push(['mine',cycleActionLabels.mine]);
   if(step===9)options.push(['lore_cards',cycleActionLabels.lore_cards]);
   if(step===10)options.push(['card_queue',cycleActionLabels.card_queue]);
   if(cycleOwnerKinds[step])options.push(['owner_run',cycleActionLabels.owner_run]);
   if(step===6)options.push(['context',cycleActionLabels.context]);if(step===11)options.push(['dashboard',cycleActionLabels.dashboard]);
   const action=choiceField('action_'+step,'Action',options,seed.ownerRun&&step===7?'owner_run':step===6?'context':step===11?'dashboard':seed.mine&&step===0?'mine':seed.cultivate&&step===9?'lore_cards':seed.cultivate&&step===10?'card_queue':'not_requested');box.append(action);
   const picker=el('div','ordered-picker'),items=records.items.filter(r=>(cycleKinds[step]||[]).includes(r.kind)&&!r.restricted_sources?.length);
   for(const r of items){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.value=r.id;label.append(input,document.createTextNode(r.title+' · '+r.kind+' · edition '+r.revision));picker.append(label);}box.append(picker);
   const cardOptions=el('div');if(step===10){const sets=records.items.filter(r=>r.kind==='card_set'&&!r.restricted_sources?.length);cardOptions.append(choiceField('card_set','Saved Card set',[['from_narrative','New set from this cycle’s Lore'],...sets.map(r=>[r.id,r.title+' · edition '+r.revision])]),field('model','Planned image model','text','Not yet selected'),choiceField('card_completion','Stage completes when',[['prepared','The queue is prepared'],['owner_registered','Artwork and custody receipts are recorded']]),el('p','muted','Artwork execution remains an explicit action in the linked Builder run. Waiting for receipts does not authorize spending or resume a paused run.'));box.append(cardOptions);}
   const ownerOptions=el('div');if(cycleOwnerKinds[step]){const eligible=runs.items.filter(r=>cycleOwnerKinds[step].includes(r.kind)&&!r.visibility);ownerOptions.append(choiceField('owner_'+step,'Existing run',[['','Choose an exact run'],...eligible.map(r=>[r.id,r.purpose+' · '+r.status])],step===7?seed.ownerRun||'':''),el('p','muted','First 100 saved runs in creation order. Stage 0 requires a completed frozen capture index; mining remains separate. Stage 4 follows either the cited local dossier or Second Brain acknowledgement; stage 5 requires a native board receipt; stage 7 follows exact selected media receipt/catalog correspondence (partial coverage remains labeled); stage 10 requires artwork and custody.'));box.append(ownerOptions);}
   function refresh(){const v=action.querySelector('select').value;picker.hidden=v!=='reuse';cardOptions.hidden=v!=='card_queue';ownerOptions.hidden=v!=='owner_run';}action.addEventListener('change',refresh);refresh();
   plans.push({step,action,picker,items});form.append(box);
  }
  form.append(el('p','muted','Edition pickers show up to 100 current authored heads. Older exact editions remain available through their existing readers and the cycle API. “Add outputs” leaves the stage pending for agent/operator authoring; it does not invent a synthesis.'));
  const save=button('Save prepared cycle',()=>form.requestSubmit());form.append(save);state.textContent='Choose 1–16 saved sources and the actions this cycle needs. '+(records.visibility?.excluded_count||0)+' unavailable editions are excluded from these pickers; see Hidden & Restricted for their recorded reasons.';
  form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;state.textContent='Saving selected scope and pending stages…';try{
   const f=new FormData(form),minutes=Number(f.get('minutes'));if(!Number.isFinite(minutes)||minutes<=0||minutes>1440)throw new Error('Choose a deadline between 1 and 1440 minutes.');
   const stages=plans.map(p=>{const action=p.action.querySelector('select').value,out={step:p.step,action};if(action==='owner_run')out.owner_run={id:f.get('owner_'+p.step)};if(action==='reuse')out.outputs=p.items.filter(r=>[...p.picker.querySelectorAll('input:checked')].some(i=>i.value===r.id)).map(r=>({id:r.id,revision:r.revision,digest:r.digest}));if(action==='card_queue'){out.completion=f.get('card_completion');out.settings={width:1024,height:1536};const set=records.items.find(r=>r.id===f.get('card_set'));if(f.get('card_set')==='from_narrative')Object.assign(out,{set_from_stage:9,model:f.get('model')});else{if(!set)throw new Error('Choose a saved Card set.');Object.assign(out,{set_id:set.id,set_revision:set.revision,model:f.get('model')});}}return out;});
   const result=await api('/v1/dreamer/cycles/prepare',{purpose:f.get('purpose'),deadline:new Date(Date.now()+minutes*60000).toISOString(),sources:f.getAll('source'),source_refs:f.getAll('cycle_evidence'),goals:goals.filter(g=>f.getAll('goal').includes(g.id)).map(g=>({id:g.id,revision:g.revision,digest:g.digest})),stages},crypto.randomUUID());await runDetail(result.run_id);
  }catch(err){state.textContent=err.message+' Inspect saved run history before retrying an uncertain response.';}finally{save.disabled=false;}});
 }catch(e){state.textContent=e.message;}
}
function cycleRunNodes(run){
 const m=run.manifest,t=run.cycle_telemetry,nodes=[el('p','prose',t.accepted+' local actions committed · '+t.pending+' pending · '+t.held+' held · '+t.output_count+' linked outputs'),el('p','muted',t.accepted_meaning+' Deadline: '+date(m.deadline)),el('p','muted','No native execution or model spending is dispatched by this cycle.')];
 const controls=el('div','actions'),status=el('p','muted');status.setAttribute('role','status');
 if(t.no_progress)nodes.push(el('p','attention',t.no_progress+' held stage(s) have no changed owner result. Repeated checks are not completed work.'));
 async function action(name,extra={}){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.textContent=name==='advance'?'Committing the selected stage and output links…':'Saving '+name+'…';try{await api('/v1/dreamer/cycles/'+(name==='advance'?'advance':'control'),{run_id:run.id,...(name==='advance'?extra:{action:name})},crypto.randomUUID());await runDetail(run.id);}catch(e){status.textContent=e.message+' No automatic retry was made.';controls.append(button('Inspect retained state',()=>runDetail(run.id),true));}}
 if(!['completed_for_scope','cancelled','deadline_expired'].includes(run.effective_state)){
  if(run.status==='paused')controls.append(button('Resume cycle',()=>action('resume')));else controls.append(button('Pause cycle',()=>action('pause')));
  controls.append(button('Cancel remaining work',()=>action('cancel'),true));
 }
 nodes.push(controls,status);if(run.visibility){nodes.push(el('p','attention',run.visibility.reason),button('Inspect source visibility',()=>render('visibility'),true));return nodes;}
 for(const u of run.units){const plan=m.stages.find(p=>String(p.step)===u.stage),p=panel(plan.step+' · '+plan.name),result=u.result;p.append(badge(u.status),el('p','',cycleActionLabels[plan.action]||plan.action));
  if(result.mined_candidates!==undefined)p.append(el('p','prose',result.mined_candidates+' mined candidates'+(result.no_candidate_reason?' · '+result.no_candidate_reason:'')));
  if(result.candidate_count!==undefined)p.append(el('p','prose',result.candidate_count+' Card candidates · '+result.new_designs+' new designs · '+result.reused_designs+' reused concepts'+(result.no_candidate_reason?' · '+result.no_candidate_reason:'')));
  if(result.no_progress)p.append(badge('No progress'),el('p','attention',result.reason));
  else if(result.reason&&!result.owner_progress)p.append(el('p','attention',result.reason));if(result.origin)p.append(el('p','muted',result.origin==='reused'?'Reused exact prior editions; no new synthesis claimed.':result.origin==='linked_owner'?'Existing owner outcome linked; observation saved.':'New local output committed.'));
  for(const o of result.outputs||[]){if(o.type==='record')p.append(button('Open '+o.kind+' · edition '+o.revision,()=>recordDetail(o),true));else if(o.type==='run')p.append(button(o.kind==='illustration'?'Open Card queue run & prompts':'Open linked owner run',()=>runDetail(o.id),true));else p.append(el('p','muted',o.scope));}
  const owner=run.owner_progress?.find(o=>String(o.step)===u.stage);if(owner)p.append(...cycleOwnerNodes(owner));
  if(plan.owner_run&&!(result.outputs||[]).length)p.append(button('Open linked owner run',()=>runDetail(plan.owner_run.id),true));
  if(plan.completion==='owner_registered')p.append(el('p','muted','Stage criterion: exact saved artwork and custody receipts.'));
  if(u.status==='held'&&result.owner_progress&&!['paused','cancelled','deadline_expired'].includes(run.effective_state)){
   const observe=button(owner?.changed_since_recorded?'Record changed owner result':result.no_progress?'No new owner result':'Check for a changed result',()=>action('advance',{step:plan.step}));
   observe.disabled=!!result.no_progress&&!owner?.changed_since_recorded;p.append(observe,button('Refresh saved owner view',()=>runDetail(run.id),true));
  }
  if(plan.depends_on.length)p.append(el('p','muted','Depends on stages '+plan.depends_on.join(', ')));
  if(u.status==='pending'&&!['paused','cancelled','deadline_expired'].includes(run.effective_state)){
   if(plan.action==='mine')p.append(button('Submit mined candidates',()=>openMiningEditor(run,plan)));
   else if(plan.action==='lore_cards')p.append(button('Author Lore + Cards',()=>openLoreCardsEditor(run,plan)));
   else if(plan.action==='author')p.append(button('Choose completed outputs',()=>linkCycleOutputs(run,plan)),el('p','muted','Author through the existing views or agent contract, then link exact editions.'));
   else p.append(button('Advance '+plan.name,()=>action('advance',{step:plan.step})));
  }
  nodes.push(p);
 }
 return nodes;
}
function cycleOwnerNodes(o){const nodes=[badge(o.satisfied?'Saved owner criterion met':'Owner outcome pending'),el('p','prose',o.reason),el('p','muted',o.basis+' Observed '+date(o.observed_at))];if(o.expected_cards!==undefined)nodes.push(el('p','',o.saved_images+'/'+o.expected_cards+' saved images · '+o.registered_cards+'/'+o.expected_cards+' custody receipts'));if(o.execution?.state)nodes.push(el('p','',o.execution.state+' · '+o.execution.permits_consumed+' / '+o.execution.image_limit+' request permits consumed'));if(o.checked_at)nodes.push(el('p','muted','Owner readback '+date(new Date(o.checked_at*1000).toISOString())));if(o.control?.pauseRequested)nodes.push(badge('Native run paused'));if(o.run)nodes.push(button('Inspect owner work & controls',()=>runDetail(o.run.id),true));if(o.dossier)nodes.push(button('Open cited dossier',()=>recordDetail(o.dossier),true));return nodes;}
async function linkCycleOutputs(run,plan){
 const form=el('form'),status=el('p','muted','Loading eligible outputs…');status.setAttribute('role','status');form.append(el('p','','Choose 1–8 exact saved editions. Linking preserves their earlier creation history.'),status);showDetail('Outputs for '+plan.name,[form],'Cycle stage · exact editions');
 try{const records=await api('/v1/dreamer/records?limit=100'),items=records.items.filter(r=>cycleKinds[plan.step].includes(r.kind)&&!r.restricted_sources?.length),picker=el('div','ordered-picker');for(const r of items){const label=el('label','check-row'),i=el('input');i.type='checkbox';i.name='record';i.value=r.id;label.append(i,document.createTextNode(r.title+' · '+r.kind+' · edition '+r.revision));picker.append(label);}const save=button('Link selected outputs',()=>form.requestSubmit());form.append(picker,save,button('Back to cycle',()=>runDetail(run.id),true));status.textContent=items.length+' eligible outputs among the latest 100 authored records.';form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Validating exact editions and committing links…';try{const f=new FormData(form),outputs=items.filter(r=>f.getAll('record').includes(r.id)).map(r=>({id:r.id,revision:r.revision,digest:r.digest}));await api('/v1/dreamer/cycles/advance',{run_id:run.id,step:plan.step,outputs},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' Inspect the cycle before retrying an uncertain response.';}finally{save.disabled=false;}});}catch(e){status.textContent=e.message;}
}

function cycleContextNodes(b){const nodes=[el('p','muted','Snapshot of work completed before this handoff was saved. Open the originating cycle for current progress.'),el('p','prose',b.text),el('h3','','Next action'),el('p','prose',b.next_action),button('Open originating cycle',()=>runDetail(b.cycle_id),true)];for(const s of b.stages){const p=panel(s.step+' · '+s.name);p.append(badge(s.state==='being_compiled'?'this saved handoff':s.state),el('p','muted',cycleActionLabels[s.action]||s.action));if(s.reason&&!s.owner_progress)p.append(el('p','attention',s.reason));if(s.owner_progress)p.append(...cycleOwnerNodes(s.owner_progress));for(const o of s.outputs){if(o.type==='record')p.append(button('Open '+o.kind+' · edition '+o.revision,()=>recordDetail(o),true));else if(o.type==='run')p.append(button('Open linked run',()=>runDetail(o.id),true));}nodes.push(p);}nodes.push(jsonDetails('Frozen sources and exact editions',b));return nodes;}
