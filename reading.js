'use strict';
// Exact owner readers. Source text is rendered through textContent only.
let readerRequest=0;
async function loadSourceCoverage(container){
 await loadCaptureStatus(container);
 const p=panel('What conversation history is covered?');p.append(el('p','loading','Reading saved source coverage…'));container.append(p);
 try{const data=await api('/v1/dreamer/coverage');p.replaceChildren(el('h2','','What conversation history is covered?'),el('p','muted',`${data.denominators.families_with_saved_index} of ${data.denominators.known_families} known families have saved index observations. Remote and live-window totals remain unknown.`));
  const details=el('details');details.append(el('summary','','Source coverage and acquisition gaps'));
  for(const row of data.items){const item=el('div','source-row');item.append(el('h3','',row.label),badge(row.disposition),el('p','muted',row.owner+' · '+row.adapter_route));
   for(const o of row.observations)item.append(el('p','',`${o.indexed_messages?.toLocaleString()??'Unknown'} indexed messages · ${o.unknown_time?.toLocaleString()??'Unknown'} without exact source time · ${o.unresolved_origin?.toLocaleString()??'Unknown'} with unresolved origin`),badge(o.snapshot_status),el('p','muted','Reading edition created: '+date(o.reading_edition_created_at)+' · Dreamer read: '+date(o.dreamer_read_at)));
   item.append(el('p','',row.limitations),el('p','muted','Next: '+row.next_action),jsonDetails('Scope, capture uncertainty and observation watermarks',row));details.append(item);}
  p.append(details,el('p','muted',data.count_rule+' Last capture is unknown unless its native receipt supplies it. Opening this inventory starts no acquisition.'));
 }catch(e){p.replaceChildren(empty('Coverage inventory unavailable',e.message));}
}
async function loadCaptureStatus(container){
 const p=panel('Turn Miner · native capture');container.append(p);p.append(el('p','loading','Reading native capture receipts and controls…'));
 try{const r=await api('/v1/dreamer/capture');p.replaceChildren(el('h2','','Turn Miner · native capture'));
  const refresh=r.refresh,bulk=r.bulk,grid=el('div','grid');
  grid.append(readout('Capture control',refresh.control,'Separate from worker and schedule activity'),readout('Last source sweep',refresh.status||'No receipt',date(refresh.terminal_at||refresh.started_at)),readout('Bulk file gaps',bulk?bulk.files-(bulk.file_states.complete||0):'Unknown','Within the latest frozen native run'));
  p.append(grid,el('p','muted',r.scope),el('p','muted','Checked '+date(r.observed_at)+' · Worker and schedule activity: unprobed.'));
  if(bulk){p.append(badge(bulk.status),el('p','',`${bulk.processed_bytes.toLocaleString()} / ${bulk.captured_bytes.toLocaleString()} captured bytes committed · ${bulk.consumed_file_attempts} consumed file attempts.`),el('p','muted','Last committed batch: '+date(bulk.last_committed_batch?.recorded_at)),el('p','muted',bulk.rate_basis),button('Inspect native capture history',()=>openCaptureEvents(r.source_id,bulk.run_id),true),jsonDetails('Frozen scope, gaps and pause state',bulk));}
  if(bulk?.reading_publication){const pub=bulk.reading_publication;p.append(el('h3','','Reading-edition publication'),badge(pub.receipt.status||pub.kind),el('p','muted',date(pub.recorded_at)+' · Capture progress and reading freshness are separate.'),el('p','',pub.receipt.reason||pub.receipt.error_type||'Inspect the saved publication receipt.'),jsonDetails('Exact publication receipt and omissions',pub));}
  else p.append(el('p','muted','Reading-publication receipt: not recorded by this historical capture. This does not establish current reading freshness.'));
  if(r.recovery)p.append(captureRecoveryPanel(r.recovery,r.source_id));
  for(const source of refresh.sources||[])p.append(el('p','',source.source_id+' · '+source.status+(source.error_code?' · '+source.error_code:'')));
  if(r.chatgpt_connector){const c=r.chatgpt_connector,i=c.import||{},g=el('div','grid');
   p.append(el('h3','','Connected ChatGPT history'));
   for(const [label,value] of [['Known conversations',c.known_threads],['Unchanged conversations reused',c.unchanged_threads],['Changed conversations captured',c.captured_threads],['Still awaiting capture',c.pending_threads],['Clipped messages still needing full text',Math.max(0,(i.clipped_messages||0)-(i.clipped_recovered_from_existing||0))],['Attachment placeholders, contents not captured',i.attachment_placeholders]])g.append(readout(label,Number.isInteger(value)?value.toLocaleString():'Unknown'));
   p.append(g,badge(c.acquisition_state.replaceAll('_',' ')),el('p','muted',c.scope+' Checked '+date(c.observed_at)));
  }
  if(r.unavailable_tables.length)p.append(el('p','', 'Unavailable telemetry: '+r.unavailable_tables.join(', ')));
  p.append(el('p','muted','Opening this view reads saved receipts. Preview new scope explicitly checks the native planner; it does not start capture.'),jsonDetails('Exact capture receipts and coverage',r));
  await loadCapturePreview(p);
  await loadCaptureExecution(p);
 }catch(e){p.replaceChildren(el('h2','','Native capture telemetry unavailable'),el('p','',e.message));}
}
function captureRecoveryPanel(value,source){
 const box=panel('Native rollback protection');
 function show(v){box.replaceChildren(el('h2','','Native rollback protection'),badge(v.status),el('p','muted',v.scope));
  if(v.files!==undefined)box.append(el('p','',`${v.cloned_files.toLocaleString()} / ${v.files.toLocaleString()} files cloned · ${v.verified_bytes.toLocaleString()} / ${v.logical_bytes.toLocaleString()} bytes verified.`),el('p','muted',`${v.verified_files.toLocaleString()} files fully verified · ${v.attempt_count} retained work sessions.`));
  if(v.reason)box.append(el('p','attention',v.reason));
  box.append(el('p','attention','Full restore proof: '+v.full_restore_proof.replaceAll('_',' ')+'. Independent disk-failure backup: not established.'),el('p','muted',v.verification_basis||v.control),el('p','muted','Checked '+date(v.observed_at)),jsonDetails('Recovery scope, limits and attempt history',v));
  const refresh=button('Refresh rollback progress',async()=>{refresh.disabled=true;const state=el('p','loading','Reading native recovery progress…');box.append(state);try{show(await api('/v1/dreamer/capture/recovery?source='+encodeURIComponent(source)));}catch(e){state.className='attention';state.textContent=e.message;refresh.disabled=false;}},true);box.append(refresh);
 }
 show(value);return box;
}

function capturePreviewNodes(run){
 const m=run.manifest,rows=[badge(run.status),el('p','muted','Preview observed '+date(m.observed_at)+' · '+m.duration_seconds+' seconds')];
 if(m.inventory){const i=m.inventory;rows.push(el('p','',`${i.files.toLocaleString()} registered files · ${i.pending_bytes.toLocaleString()} bytes beyond saved cursors · ${i.previous_cursor_bytes.toLocaleString()} prior cursor bytes.`),el('p','muted',i.basis),el('p','muted','Inventory fingerprint: '+i.inventory_digest));}
 if(m.error)rows.push(el('p','attention',m.error.code+' · '+m.error.message));
 rows.push(el('p','',m.scope),el('h3','','Capture scope and next action'));
 for(const hold of m.execution_holds)rows.push(el('p','attention',hold));
 return rows;
}
async function loadCapturePreview(container){
 const p=panel('New capture scope'),result=el('div'),state=el('p','muted','Reading the last saved preview…');let pendingKey=null;
 const inspect=button('Preview new Codex scope',async()=>{
  inspect.disabled=true;state.className='loading';state.textContent='Inspecting registered native files and prior cursors…';pendingKey=pendingKey||crypto.randomUUID();
  try{const r=await api('/v1/dreamer/capture/preview',{source:'turns-ledger'},pendingKey);pendingKey=null;show({id:r.run_id,status:r.status,manifest:r.manifest});state.textContent='Preview saved. Native capture was not started.';}
  catch(e){state.textContent=e.message+' Retry reuses this preview request key.';}finally{state.className='muted';inspect.disabled=false;}
 });
 function show(r){result.replaceChildren(...capturePreviewNodes(r),button('Inspect saved preview history',()=>runDetail(r.id),true));if(r.status==='preview_observed')result.append(button('Start capture · 10 minute window',()=>captureAction('execute',{preview_id:r.id,seconds:600})));}
 p.append(el('p','muted','Start admits the same file identities and up to 16 MiB additional growth, then freezes the actual scope. New files or changed cursors require a new preview.'),inspect,state,result);container.append(p);
 try{const r=await api('/v1/dreamer/capture/preview');if(r.latest)show(r.latest);state.textContent=r.latest?'Last saved scope shown below.':'No preview saved yet.';}
 catch(e){state.textContent=e.message;}
}
async function openCaptureEvents(source,run){
 const list=el('div'),state=el('p','loading','Reading native event history…');let after=0,watermark=null;
 const more=button('Load next capture events',load,true);showDetail('Native capture history',[el('p','muted',run),state,list,more],'Recorded operations · no dispatch');
 async function load(){more.disabled=true;state.textContent='Reading the frozen event page…';try{const q={source,run,after:String(after)};if(watermark!==null)q.watermark=String(watermark);const r=await api('/v1/dreamer/capture/events?'+new URLSearchParams(q));watermark=r.watermark;
  for(const event of r.items){const row=el('div','source-row');row.append(el('h3','',event.kind+' · event '+event.seq),el('p','muted',date(event.recorded_at)),jsonDetails('Progress, error and omission metadata',event));list.append(row);}
  state.className='muted';state.textContent=r.scope;after=r.next_cursor;more.hidden=after===null;
 }catch(e){state.textContent=e.message;}finally{more.disabled=false;}}
 await load();
}
function pageControls(result,go){
 const row=el('div','tags');
 if(!result.characters){row.append(el('span','muted','No text recorded for this native message. Its placement and neighboring context remain available.'));return row;}
 if(result.previous_offset!==null)row.append(button('Previous passage',()=>go(result.previous_offset),true));
 row.append(el('span','muted',`Characters ${result.offset+1}–${Math.min(result.offset+result.limit,result.characters)} of ${result.characters.toLocaleString()} · Unicode offsets`));
 if(result.next_offset!==null)row.append(button('Next passage',()=>go(result.next_offset),true));
 return row;
}
async function expandEvidence(item,offset=0,navigation=null){
 const back=navigation||{returnTo:()=>evidenceDetail(item),returnLabel:"Back to saved observation"};
 const token=++readerRequest;showDetail(item.title||'Exact source',[el('p','loading','Verifying the pinned source and reading its passage…')],'Exact source expansion');
 try{
  const r=await api('/v1/dreamer/evidence/expand?'+new URLSearchParams({id:item.id,offset:String(offset)}));if(token!==readerRequest)return;
  const nodes=[el('p','muted',r.verification),pageControls(r,n=>expandEvidence(item,n,back)),el('div','prose',r.text),pageControls(r,n=>expandEvidence(item,n,back)),button(back.returnLabel,back.returnTo,true)];
  if(r.message_id)nodes.push(button('Read native placement and neighboring context',()=>readNativeMessage(r.message_id,r.offset),true));
  showDetail(item.title||'Exact source',nodes,'Exact source expansion');
 }catch(e){if(token===readerRequest)showDetail('Exact source unavailable',[empty('Saved observation retained',e.message),button(back.returnLabel,back.returnTo,true)],'Source revision check');}
}
async function readNativeMessage(id,offset=0,placement=null,back=null){
 const token=++readerRequest;showDetail('Native message',[el('p','loading','Reading this exact message and its placement context…')],'Native Ledger reader');
 try{
  const params={id,offset:String(offset)};if(placement){params.conversation=placement.conversation_key;params.edition=placement.edition;}
  const r=await api('/v1/dreamer/ledger/reader?'+new URLSearchParams(params));if(token!==readerRequest)return;
  const go=n=>readNativeMessage(id,n,r.selected_placement,back);
  const nodes=[attributionPanel(r.attribution_profile),badge(r.role),el('p','muted',[r.source,r.actor||'Actor unknown',r.model||'Model unknown',date(r.source_time)].join(' · ')),pageControls(r,go),el('div','prose',r.text),pageControls(r,go)];
  nodes.push(button('Inspect branches, revisions & execution',()=>sourceStructure(id,r.selected_placement,()=>readNativeMessage(id,offset,r.selected_placement,back)),true));
  if(r.characters){const jump=el('form','toolbar'),label=el('label','','Jump to character offset (starts at zero)'),input=el('input');input.type='number';input.min='0';input.max=String(r.characters-1);input.value=String(r.offset);input.required=true;label.append(input);jump.append(label,button('Read from offset',()=>{if(jump.reportValidity())go(Number(input.value));},true));jump.addEventListener('submit',e=>{e.preventDefault();if(jump.reportValidity())go(Number(input.value));});nodes.push(jump);}
  const feedback=el('p','muted',r.text?'Pin this displayed page as evidence. The exact character range and native placement will be saved.':'This empty message has no text passage to pin.');feedback.setAttribute('role','status');
  const pin=button('Pin this passage as evidence',async()=>{pin.disabled=true;feedback.textContent='Saving this exact passage and source selector…';try{
   const payload={source_id:'turns-ledger',native_id:id,offset:r.offset,limit:r.limit,native_digest:r.native_digest};if(r.selected_placement){payload.conversation=r.selected_placement.conversation_key;payload.edition=r.selected_placement.edition;}
   const saved=await api('/v1/dreamer/evidence/pin',payload,crypto.randomUUID());feedback.textContent='Passage saved. It is available in the authoring evidence picker.';feedback.append(button('Inspect saved evidence',()=>evidenceDetail({id:saved.id,title:r.title}),true));feedback.append(button('Prepare Lore + Cards from this passage',()=>openEvidenceCycle(saved.id),true));
  }catch(e){feedback.textContent=e.message+' Inspect saved state before retrying an uncertain write.';}finally{pin.disabled=false;}},true);if(!r.text)pin.disabled=true;nodes.push(pin,feedback);
  if(r.placements.length){
   const group=el('div','source-row');group.append(el('h3','','Native placements'),el('p','muted','The same message can appear in more than one captured conversation or edition. Branch membership is preserved.'));
   for(const p of r.placements){const selected=p.conversation_key===r.selected_placement?.conversation_key&&p.edition===r.selected_placement?.edition;
    group.append(button((selected?'Selected · ':'')+p.conversation_key+' · '+p.edition+' · position '+p.ordinal,()=>readNativeMessage(id,offset,p,back),true));}
   if(r.placements_truncated)group.append(el('p','muted','First 20 placements shown; this is not a complete occurrence listing.'));nodes.push(group);
  }
  const context=el('div','source-row');context.append(el('h3','','Neighboring source context'),el('p','muted',r.context_basis));
  for(const m of r.context){const b=button((m.message_id===id?'Current · ':'')+m.role+' · '+date(m.source_time)+' · '+m.excerpt,()=>readNativeMessage(m.message_id,0,r.selected_placement,back),true);b.classList.add('context-message');context.append(b);}
  if(!r.context.length)context.append(el('p','muted','No native placement context was recorded for this message.'));nodes.push(context,jsonDetails('Native pointer, attribution and branch evidence',{pointer:r.pointer,attribution:r.attribution,selected_placement:r.selected_placement,evidence:r.evidence}));if(back)nodes.push(button('Back to reading unit',back,true));showDetail(r.title||'Untitled native message',nodes,'Native message · exact role retained');
 }catch(e){if(token===readerRequest)showDetail('Native message unavailable',[empty('Owner read did not complete',e.message),...(back?[button('Back to reading unit',back,true)]:[])],'Native Ledger reader');}
}
async function nativeUnitDetail(edition,ordinal,after=0,back=null){
 const token=++readerRequest;showDetail('Native reading unit',[el('p','loading','Loading the exact edition membership…')],'Captured history');
 try{
  const r=await api('/v1/dreamer/history/unit?'+new URLSearchParams({edition,ordinal:String(ordinal),after:String(after)}));if(token!==readerRequest)return;
  const u=r.unit,nodes=[badge(u.kind==='T'?'Turn candidate · provisional':'Execution segment'),el('p','muted',u.source+' · '+date(u.source_time)+' · '+u.message_count+' native message placements'),el('p','muted','Time basis: '+u.time_basis+' · Attribution: '+u.attribution+' · Pairing: '+u.pairing)];
  for(const m of r.members){const b=button(`${m.position} · ${m.role} · ${m.actor||'Actor unknown'} · ${m.excerpt}`,()=>readNativeMessage(m.message_id,0,{conversation_key:u.conversation,edition:u.source_edition},()=>nativeUnitDetail(edition,ordinal,after,back)),true);b.classList.add('context-message');nodes.push(b);}
  if(after)nodes.push(button('First members',()=>nativeUnitDetail(edition,ordinal,0,back),true));if(r.next_cursor)nodes.push(button('Next members',()=>nativeUnitDetail(edition,ordinal,r.next_cursor,back),true));
  if(back)nodes.push(button('Back to Chapter input',back,true));nodes.push(jsonDetails('Exact native unit and edition',u),el('p','muted',r.scope));showDetail(u.title||'Native reading unit',nodes,'Captured history · immutable membership');
 }catch(e){if(token===readerRequest)showDetail('Reading unit unavailable',[empty('Owner read did not complete',e.message)],'Captured history');}
}
async function loadNativeHistory(container){
 const form=el('form','toolbar'),editionLabel=el('label','','Captured reading edition'),edition=el('select');const latest=el('option','','Latest captured edition');latest.value='latest';edition.append(latest);editionLabel.append(edition);
 const kindLabel=el('label','','Native unit type'),kind=el('select');for(const [value,title] of [['','All units'],['T','Turn candidates'],['E','Execution segments']]){const o=el('option','',title);o.value=value;kind.append(o);}kindLabel.append(kind);
 const sourceLabel=el('label','','Source family (optional)'),source=el('input');source.placeholder='Exact native family, e.g. Codex';sourceLabel.append(source);
 const queryLabel=el('label','','Find a title'),query=el('input');query.type='search';query.placeholder='Literal title phrase';queryLabel.append(query);form.append(editionLabel,kindLabel,sourceLabel,queryLabel,button('Browse history',()=>search()));
 const state=el('p','muted');state.setAttribute('role','status');const results=el('div','collection'),more=button('Load more reading units',()=>search(true),true);more.hidden=true;let cursor=0,pinnedEdition='latest',pinnedFilters={};
 const editionMore=button('More captured edition choices',()=>loadEditions(),true);let editionCursor=0;
 async function loadEditions(){editionMore.disabled=true;state.textContent='Loading captured edition choices…';try{const data=await api('/v1/dreamer/history/editions?after='+editionCursor);for(const e of data.items){if([...edition.options].some(o=>o.value===e.edition))continue;const o=el('option','',date(e.created_at)+' · '+e.turns+' T / '+e.segments+' E');o.value=e.edition;edition.append(o);}editionCursor=data.next_cursor;editionMore.hidden=!editionCursor;state.textContent=data.mapping;}catch(e){state.textContent=e.message;}finally{editionMore.disabled=false;}}
 async function search(append=false){const token=activeRequest;if(!append)results.replaceChildren(el('p','loading','Reading captured history…'));more.disabled=true;try{
  if(!append)pinnedFilters={kind:kind.value,source:source.value.trim(),q:query.value};const r=await api('/v1/dreamer/history/units?'+new URLSearchParams({...pinnedFilters,edition:append?pinnedEdition:edition.value,after:append?String(cursor):'0'}));if(token!==activeRequest)return;
  pinnedEdition=r.edition.edition;if(!append)results.replaceChildren();state.textContent=`Pinned ${pinnedEdition} · ${date(r.edition.created_at)} · ${r.edition.messages.toLocaleString()} reading placements, ${r.edition.turns.toLocaleString()} Turn candidates, ${r.edition.segments.toLocaleString()} execution segments. This is captured coverage, not live acquisition.`;
  for(const u of r.items){const b=el('button','hapa-card');b.type='button';b.dataset.cardType='lore';b.dataset.granularity='standard';b.append(el('span','micro',u.source+' · '+(u.kind==='T'?'Provisional Turn':'Execution segment')),el('h3','',u.title||'Untitled unit'),el('p','muted',u.message_count+' native placements · '+date(u.source_time)),el('div','card-foot',u.pointer));b.addEventListener('click',()=>nativeUnitDetail(u.edition,u.ordinal));results.append(b);}
  if(!r.items.length&&!append)results.append(empty('No matching reading units','Change the title or source filter. Unknown source times and attribution remain represented.'));cursor=r.next_cursor;more.hidden=!cursor;
 }catch(e){if(!append)results.replaceChildren(empty('Captured history unavailable',e.message));else state.textContent=e.message;}finally{more.disabled=false;}}
 form.addEventListener('submit',e=>{e.preventDefault();search();});container.append(form,editionMore,state,results,more);await loadEditions();await search();
}

async function captureAction(action,payload){
 const state=el('p','loading','Contacting the native capture owner…');let key=crypto.randomUUID();
 const retry=button('Reconcile this request',send,true);retry.hidden=true;
 showDetail('Turn Miner capture',[state,retry],'Explicit finite capture · native source custody');
 async function send(){retry.disabled=true;try{const r=await api('/v1/dreamer/capture/'+action,payload,key);state.className='muted';state.textContent='Saved '+r.state+'.';retry.hidden=true;await runDetail(r.run_id);}catch(e){state.className='attention';state.textContent=e.message+' The request key is retained; no automatic retry.';retry.hidden=false;}finally{retry.disabled=false;}}
 await send();
}
function captureExecutionNodes(run){
 const m=run.manifest,u=run.units.find(x=>x.id==='capture')?.result||{},r=u.receipt||{},live=run.native_progress||{},native=live.latest||r.latest||{};
 const rows=[el('p','',m.scope),el('p','muted',`Window ${u.attempts||0} of 32 · ${u.state||run.status} · deadline ${date(new Date(u.deadline*1000).toISOString())}`),el('p','',`${(live.processed_bytes??u.committed_bytes??0).toLocaleString()} / ${(live.captured_bytes||u.admitted_scope?.captured_bytes||m.inventory.captured_bytes).toLocaleString()} bytes committed at this readback.`),el('p','muted','Native state: '+(native.status||'No terminal readback yet')+'. New captured messages are searchable. Reading-history editions update separately.'),button('Refresh capture run',()=>runDetail(run.id),true),button('Inspect native capture events',()=>openCaptureEvents(m.source,m.native_run),true)];
 if(live.unavailable)rows.push(el('p','attention',live.unavailable));
 if(m.preview_id)rows.push(button('Read original capture preview',()=>runDetail(m.preview_id),true));
 if(u.reason)rows.push(el('p','attention',u.reason));
 if(u.admitted_scope)rows.push(el('p','muted','Frozen admitted scope: '+u.admitted_scope.files+' files · '+u.admitted_scope.captured_bytes.toLocaleString()+' bytes.'));
 if(['starting','running'].includes(u.state))rows.push(button('Stop this capture window',()=>captureAction('stop',{run_id:run.id}),true));
 if(['awaiting_receipt','starting','running'].includes(u.state))rows.push(button('Read back after worker exit',()=>captureAction('reconcile',{run_id:run.id}),true));
 if(u.state==='observed'&&!['complete','complete_with_gaps'].includes(native.status))rows.push(button('Continue capture · 10 minute window',()=>captureAction('execute',{run_id:run.id,seconds:600})));
 if(native.status==='complete_with_gaps')rows.push(el('p','attention','Frozen scope finished with source gaps. Inspect the native issues; attempts are retained.'));
 const publication=u.reading||{},edition=publication.receipt;
 if(native.status==='complete'){
  const section=panel('Reading edition · captured messages into Turns');
  section.append(el('p','prose','This organizes the captured conversation messages into navigable human/AI Turn candidates and execution segments. It preserves earlier editions; semantic Chapters and Lore are a later step.'));
  if(edition&&publication.state==='observed'){
   const counts=el('div','grid');counts.append(readout('Turn candidates',edition.turns.toLocaleString()),readout('Conversations',edition.conversations.toLocaleString()),readout('Message placements',edition.messages.toLocaleString()),readout('Execution segments',edition.segments.toLocaleString()));
   section.append(counts,el('p','muted','Published '+date(edition.created_at)+' · source watermark '+edition.source_watermark),button('Open this edition’s first reading unit',()=>nativeUnitDetail(edition.edition,1),true));
  }else{
   section.append(badge(publication.state||'Pending publication'),el('p','muted',publication.reason||'Captured messages are searchable; their reading edition is not yet verified here.'));
   if(['starting','running'].includes(publication.state))section.append(button('Stop publication',()=>captureAction('stop',{run_id:run.id}),true));
   if(['starting','running','awaiting_receipt'].includes(publication.state))section.append(button('Read back publication after worker exit',()=>captureAction('publication-reconcile',{run_id:run.id}),true));
   else section.append(button('Publish reading edition',()=>captureAction('publish',{run_id:run.id,seconds:180})));
  }
  rows.push(section);
 }
 const sources=u.source_refresh||{},sr=sources.receipt||{},sourcePanel=panel('Registered chat sources');
 sourcePanel.append(el('p','prose','Refresh every registered local source through its existing importer: Codex, ChatGPT exports, Pi, Bionic, Hermes, Grok and Windsurf. Finished source checkpoints are reused on continuation. Remote-only chats still need their acquisition route.'),badge(sources.state||'Not run'));
 const list=el('div','collection');for(const item of sr.sources||[]){const row=el('div','card-foot');row.append(el('strong','',item.source_id.replace('source:','')),el('span','',item.status.replaceAll('_',' ')),el('p','muted',item.error_code|| (item.reused?'Reused completed source checkpoint':'')));list.append(row);}sourcePanel.append(list);
 if(Number.isInteger(sr.added_messages))sourcePanel.append(readout('New messages in this execution window',sr.added_messages.toLocaleString()));
 if(sources.reason)sourcePanel.append(el('p','attention',sources.reason));
 if(['starting','running'].includes(sources.state))sourcePanel.append(button('Stop source refresh',()=>captureAction('stop',{run_id:run.id}),true));
 if(['starting','running','awaiting_receipt'].includes(sources.state))sourcePanel.append(button('Read back source refresh after worker exit',()=>captureAction('sources-reconcile',{run_id:run.id}),true));
 else if(sr.status!=='complete')sourcePanel.append(button('Refresh registered sources',()=>captureAction('sources',{run_id:run.id,seconds:900})));
 rows.push(sourcePanel);
 rows.push(jsonDetails('Capture allocation and exact native receipt',u));return rows;
}
async function loadCaptureExecution(container){
 const p=panel('Current capture execution');container.append(p);p.append(el('p','loading','Reading the saved capture run…'));
 try{const r=await api('/v1/dreamer/capture/execution');p.replaceChildren(el('h2','','Current capture execution'));if(r.latest)p.append(...captureExecutionNodes(r.latest));else p.append(el('p','muted','No Dreamer capture has been started. Preview new scope above.'));}catch(e){p.replaceChildren(el('p','attention',e.message));}
}

function attributionPanel(a){
 const p=el('details','source-row');p.append(el('summary','','Who said it · source attribution'));
 if(!a){p.append(el('p','muted','This older citation has no complete attribution profile. Its original recorded fields remain in the source locator. Unknown identities are not filled from current source data.'));return p;}
 const names={source_author:'Declared source author',human_identity:'Human identity',agent_identity:'Agent identity',agent_instance:'Agent instance',harness:'Source / harness label',provider:'Provider',model:'Model',native_role:'Native role'};
 for(const [key,label] of Object.entries(names))p.append(el('p','muted',label+': '+(a[key]??'Unknown')));
 p.append(el('p','muted','Observer: '+a.observer.software+'; observer agent identity and instance: unknown.'),el('p','muted','Transforming record owner: '+a.transforming_process.record_owner+'; exact process identity: unknown.'),el('p','prose',a.meaning),el('p','muted',a.time_basis),jsonDetails('Exact attribution declarations and unknowns',a));return p;
}

async function sourceStructure(id,placement,back,after='',watermark=null){
 const token=++readerRequest;showDetail('Source structure',[el('p','loading','Reading native relationships and captured event types…')],'Exact source context');
 try{
  const args={id,after};if(placement){args.conversation=placement.conversation_key;args.edition=placement.edition;}if(watermark!==null)args.watermark=String(watermark);
  const r=await api('/v1/dreamer/ledger/structure?'+new URLSearchParams(args));if(token!==readerRequest)return;
  const nodes=[badge(r.event_type.replaceAll('_',' ')),el('p','prose',r.meaning),el('p','muted','Native role: '+r.native_role+' · Text: '+(r.empty_text?'empty':'present')+' · Completion status: '+(r.native_status??'unknown')+' · Finish reason: '+(r.finish_reason??'unknown'))];
  const again=()=>sourceStructure(id,placement,back,after,r.execution.watermark??null);
  for(const [name,group] of Object.entries(r.relations)){
   const section=el('div','source-row');section.append(el('h3','',name==='siblings'?'Alternate responses / siblings':name==='children'?'Direct children':'Native parent'));
   for(const m of group.items)section.append(button(m.role+' · '+(m.characters===0?'Empty message · ':'')+(m.current_path===0?'Alternate path · ':'')+m.native_id,()=>readNativeMessage(m.message_id,0,m,again),true));
   if(!group.items.length)section.append(el('p','muted','No matching captured reference in this edition.'));if(group.truncated)section.append(el('p','attention','First 20 references shown.'));nodes.push(section);
  }
  const versions=el('div','source-row');versions.append(el('h3','','Saved revisions of this native identity'));
  for(const m of r.revisions.items)versions.append(button((m.message_id===id?'Current selection · ':'')+m.role+' · Captured '+date(m.recorded_at)+' · '+m.message_id,()=>readNativeMessage(m.message_id,0,null,again),true));
  if(r.revisions.truncated)versions.append(el('p','attention','First 20 revisions shown.'));nodes.push(versions);
  const events=el('div','source-row');events.append(el('h3','','Captured execution events'));
  if(r.execution.available){events.append(el('p','muted',r.execution.scope));for(const e of r.execution.items)events.append(button('Line '+e.first_line_number+' · '+e.event_type.replaceAll('_',' ')+' · '+(e.role||'No message role'),()=>readExecutionEvent(id,e.occurrence_id,0,again),true));
   if(r.execution.next_cursor)events.append(button('Next captured events',()=>sourceStructure(id,placement,back,r.execution.next_cursor,r.execution.watermark),true));if(after)events.append(button('First captured events',()=>sourceStructure(id,placement,back,'',r.execution.watermark),true));
  }else events.append(el('p','muted',r.execution.reason));
  nodes.push(events,jsonDetails('Exact identities, declarations and inspected scope',r),button('Back to message',back,true));showDetail('Source structure',nodes,'Relationships · no inferred pairing');
 }catch(e){if(token===readerRequest)showDetail('Source structure unavailable',[el('p','attention',e.message),button('Back to message',back,true)]);}
}

async function readExecutionEvent(id,occurrence,offset,back){
 const token=++readerRequest;showDetail('Captured execution event',[el('p','loading','Reading the selected stored event…')],'Native event · inert evidence');
 try{const r=await api('/v1/dreamer/ledger/execution-event?'+new URLSearchParams({id,occurrence,offset:String(offset)}));if(token!==readerRequest)return;
  const go=n=>readExecutionEvent(id,occurrence,n,back),nodes=[badge(r.payload_type||r.record_type),el('p','muted','Captured line '+r.first_line_number+' · '+date(r.source_timestamp)),el('p','prose',r.scope),pageControls(r,go),el('pre','prose',r.text),pageControls(r,go),jsonDetails('Exact event reference',{occurrence:r.occurrence_id,source:r.source_id,session:r.native_session_id,line:r.first_line_number,capture_digest:r.line_sha}),button('Back to source structure',back,true)];showDetail('Captured execution event',nodes,'Native event · inert evidence');
 }catch(e){if(token===readerRequest)showDetail('Event unavailable',[el('p','attention',e.message),button('Back to source structure',back,true)]);}
}
