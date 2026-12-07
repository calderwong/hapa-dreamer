'use strict';
async function loadMediaReview(container){
 await loadMediaIngest(container);
 const p=panel('Review new media analysis'),state=el('p','loading','Reading your saved review checkpoint…');state.setAttribute('role','status');p.append(state);container.append(p);
 try{const r=await api('/v1/dreamer/media/review/latest');state.className='muted';state.textContent=r.scope;
  if(r.route_error)p.append(el('p','feedback error',r.route_error));
  const run=r.run,controls=el('div','actions');p.append(controls);
  async function prepare(start){for(const b of controls.querySelectorAll('button'))b.disabled=true;state.className='loading';state.textContent='Saving a finite review window…';try{const result=await api('/v1/dreamer/media/review/prepare',start?{start}:{});if(result.no_new_observations){state.className='muted';state.textContent='No new catalog observations since the completed checkpoint. Saved reviews remain available.';}else await runDetail(result.run_id);}catch(e){state.className='feedback error';state.textContent=e.message+' Inspect saved reviews before retrying an uncertain save.';}finally{for(const b of controls.querySelectorAll('button'))b.disabled=false;}}
  if(!run){p.append(el('p','prose','Choose your starting scope once. Existing analysis stays searchable in either case. Each review contains at most 128 observations; later additions wait for the next batch.'));
   controls.append(button('Review existing and new analysis',()=>prepare('existing')),button('Start tracking new analysis from now',()=>prepare('from_now'),true));
  }else{p.append(el('p','prose',run.pending+' unfinished · '+run.selected+' selected for cultivation · '+run.no_candidate+' without a candidate in the latest review'),el('p','muted','Saved checkpoint '+run.checkpoint+' · window ends '+run.window_end+' · last decision/change '+date(run.updated_at)));
   if(run.baseline_excluded)p.append(el('p','attention',run.baseline_excluded.meaning+' Baseline boundary '+run.baseline_excluded.through_cursor+'.'));
   controls.append(button(run.pending?'Continue unfinished review':'Review next analysis batch',()=>run.pending?runDetail(run.id):prepare()),button('Open latest saved review',()=>runDetail(run.id),true));}
 }catch(e){state.className='feedback error';state.textContent=e.message;}
}

async function loadMediaIngest(container){
 const p=panel('Bring new Photos into Dreamer'),status=el('p','loading','Reading saved acquisition requests…');p.append(status);container.append(p);
 try{const r=await api('/v1/dreamer/media/ingest/latest');status.className='muted';status.textContent=r.scope;
  p.append(button('Prepare new Photos batch',()=>prepareMediaIngest()),button('Check next Photos changes',()=>prepareMediaDelta(),true));
  if(r.run){const t=r.run.media_ingest,observed=t.receipt?.window?Object.values(t.receipt.window.counts).reduce((a,b)=>a+b,0):t.receipt?.page?.items.length;p.append(el('p','prose',r.run.purpose+' · '+r.run.status.replaceAll('_',' ')),el('p','muted',(r.run.manifest.mode==='discovery'?'Metadata sweep · '+(observed===undefined?'not yet observed':observed.toLocaleString()+' observations'):t.verified_indexed_items+' items with verified catalog/search correspondence')+' · checked '+date(t.checked_at)),button('Open latest acquisition request',()=>runDetail(r.run.id),true));}
 }catch(e){status.className='feedback error';status.textContent=e.message;}
}

function prepareMediaIngest(){
 const form=el('form','editor'),purpose=field('purpose','Purpose','text','Bring new Photos into Dreamer'),count=field('max_items','Maximum new items','number','1'),duration=field('max_video_seconds','Maximum video length (seconds)','number','600'),status=el('p','muted'),save=button('Prepare Photos request',()=>form.requestSubmit());
 const laneLabel=el('label','','Media type'),lane=el('select');lane.name='lane';for(const [value,title] of [['stills','Still images'],['video','Videos']]){const option=el('option','',title);option.value=value;lane.append(option);}laneLabel.append(lane);
 const backupLabel=el('label','','Back up videos only — defer deep analysis'),backup=el('input');backup.type='checkbox';backup.checked=true;backupLabel.prepend(backup);backupLabel.hidden=true;
 const firstLabel=el('label','','Back up the full selected additions before image analysis'),first=el('input');first.type='checkbox';first.checked=true;firstLabel.prepend(first);
 const durationInput=duration.querySelector('input');durationInput.min='1';durationInput.max='3600';durationInput.step='1';duration.hidden=true;
 function modeChanged(){backupLabel.hidden=lane.value!=='video';firstLabel.hidden=lane.value!=='stills';duration.hidden=lane.value!=='video'||backup.checked;input.max=(lane.value==='video'?backup.checked:first.checked)?'10000':'8';input.value=Math.min(Number(input.value),Number(input.max));}
 lane.addEventListener('change',modeChanged);backup.addEventListener('change',modeChanged);first.addEventListener('change',modeChanged);
 purpose.querySelector('input').maxLength=500;
 const input=count.querySelector('input');input.min='1';input.max='10000';input.step='1';
 form.append(el('p','prose','Back up new originals to the registered external store and register them in the catalog. Video backup-only preserves a per-request analysis deferment and includes long videos. Frame identification is separate from deep motion/audio analysis. Starting prepared work is a separate action.'),purpose,laneLabel,backupLabel,firstLabel,count,duration,el('p','muted','Existing held jobs, Live Photo motion and edits to known Photos IDs remain separately tracked. Discovery reports any unadmitted additions; completing a batch does not mean whole-library completion.'),save,status);
 let key=crypto.randomUUID(),saved=null,packet=null;
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.className='loading';status.textContent='Saving the finite request and checking the native owner…';try{
  packet=packet||{purpose:new FormData(form).get('purpose'),max_items:Number(new FormData(form).get('max_items')),lane:lane.value,...(lane.value==='video'?{max_video_seconds:Number(durationInput.value),backup_only:backup.checked}:{backup_first:first.checked})};
  saved=saved||await api('/v1/dreamer/media/ingest/prepare',packet,key);
  await api('/v1/dreamer/media/ingest/advance',{run_id:saved.run_id,action:'prepare'},key+'-native');await runDetail(saved.run_id);
 }catch(err){status.className='feedback error';status.textContent=err.message+' Reuse this saved request after an uncertain response.';}finally{save.disabled=false;}});
 showDetail('Prepare a new Photos batch',[form],'Native media acquisition');
}

function mediaIngestRunNodes(run){
 const t=run.media_ingest,m=run.manifest,r=t.receipt||{},job=r.launch||{},controls=el('div','actions'),status=el('p','muted');status.setAttribute('role','status');
 if(m.backup_only)r.analysis_disposition=r.analysis_disposition||{state:'deferred_by_user',reason:'Deep video analysis deferred; backup and catalog import proceed. Frame identification remains separate.'};
 const nodes=[el('p','prose',t.scope),el('p','muted',(m.mode==='discovery'?m.max_items+' identities per page'+(m.max_pages?' · up to '+m.max_pages+' committed pages per execution window':''):m.mode==='revisions'?m.max_items+' selected known Photos items':'Maximum '+m.max_items+' new '+(m.lane==='video'?(m.backup_only?'videos · all durations':'videos · at most '+m.max_video_seconds+' seconds each'):'still-image identities'))+' · last checked '+date(t.checked_at)),el('p','prose',m.mode==='discovery'?'Metadata discovery only; original-byte verification and indexing use a separate selected revision request.':t.verified_indexed_items+' items have exact original/catalog/search correspondence.'),controls,status];
 if(r.analysis_disposition)nodes.push(el('p','feedback warning','Deep video analysis: deferred by your request. '+(r.analysis_disposition.items??m.max_items)+' admitted identities retain this disposition. Frame identification: '+(r.analysis_disposition.frame_analysis||'pending')+'.'));
 if(m.backup_first)nodes.push(el('p','prose','Backups run first across this full discovery. Image analysis follows; imported originals are protected and cataloged but are not yet analyzed.'));
 if(r.manifest)nodes.push(el('p','muted','Request deadline '+date(new Date(r.manifest.deadline*1000).toISOString())+' · '+r.execution.attempts.length+' / 3 execution leases consumed.'));
 if(r.execution?.reconciled_at)nodes.push(el('p','prose','Interrupted execution reconciled '+date(new Date(r.execution.reconciled_at*1000).toISOString())+'. Saved results and consumed attempts are retained. Continuing still requires an unexpired request and current owner controls.'),jsonDetails('Retained interruption and verified call history',r.execution));
 if(job.registered)nodes.push(el('p','prose','Native launcher: '+job.state+' · '+(job.runs==null?'start count not yet reported':job.runs+' starts')+'. Closing this page does not stop an active finite batch.'));
 for(const message of [t.error,t.route_error,r.cycle?.error,r.last_launch_exit?.error,...(r.execution_holds||[])].filter(Boolean))nodes.push(el('p','feedback error',message));
 if(r.video_progress)nodes.push(el('p','prose',(r.video_progress.processed_us/1e6).toFixed(1)+' / '+(r.video_progress.planned_us/1e6).toFixed(1)+' source seconds processed'),el('p','muted',r.coverage),jsonDetails('Frozen discovery and exclusions',r.cycle?.inventory||{}),jsonDetails('Video budget and forecast',r.manifest?.forecast||{}));
 nodes.push(jsonDetails('Native states and counts',r.counts||{}));
 if(m.discovered_in)nodes.push(button('Open the discovery page that found this change',()=>runDetail(m.discovered_in.run_id),true));
 async function action(name){for(const b of controls.querySelectorAll('button'))b.disabled=true;status.className='loading';status.textContent=name==='dispatch'?'Starting this finite native batch…':name==='stop'?'Persisting the stop and signalling this request…':'Reading and saving the native request outcome…';try{await api('/v1/dreamer/media/ingest/advance',{run_id:run.id,action:name},crypto.randomUUID());await runDetail(run.id);}catch(e){status.className='feedback error';status.textContent=e.message+' Inspect this request before another start.';}finally{for(const b of controls.querySelectorAll('button'))b.disabled=false;}}
 if(!t.receipt)controls.append(button('Prepare native request',()=>action('prepare')),button('Inspect uncertain preparation',()=>action('inspect'),true));
 else{
  const finished=['complete','complete_with_exceptions','needs_review'].includes(r.cycle?.state);
  const unresolved=(r.execution?.attempts||[]).some(a=>a.state==='started');
  if(!job.running&&unresolved)nodes.push(el('p','prose','The launcher is idle but this execution has no final receipt. Reconcile this request before continuing saved work.'));
  if(!job.running&&!unresolved&&!finished&&!r.stop_requested&&!r.deadline_expired&&!(r.execution_holds||[]).length)controls.append(button(r.execution?.state==='yielded'&&r.execution?.reconciled_at?'Continue this Photos request':'Start this Photos batch',()=>action('dispatch')));
  controls.append(button('Refresh native outcome',()=>action('inspect'),true),button(m.mode==='revisions'||m.mode==='discovery'?'Reconcile interrupted request':'Reconcile uncertain launch',()=>action('reconcile'),true));
  if(!finished&&!r.stop_requested)controls.append(button('Stop this request',()=>action('stop'),true));
  if(job.registered&&!job.running&&!unresolved)controls.append(button('Release finished launcher',()=>action('release'),true));
 }
 for(const item of t.resources||[]){const p=panel(item.metadata?.original_filename||item.uuid);p.classList.add('media-delivery-result');p.append(el('p','prose',item.reason));if(item.error)p.append(el('p','feedback error',item.error));if(item.edition)p.append(el('p','muted','Occurrence edition '+item.edition),jsonDetails('Saved Photos metadata for this edition',item.metadata));if(item.original_receipt)p.append(el('p','muted',item.original_receipt.recorded?'Original backup receipt recorded · '+(item.original_receipt.bytes??'unknown')+' bytes. Indexing remains '+item.state+'.':'No original backup receipt yet.'));for(const resource of item.resources||[])p.append(button('Open indexed evidence · '+resource.observation.id,()=>openMediaObservation(resource.observation.id,0,null,()=>runDetail(run.id)),true));nodes.push(p);}
 if(r.cycle&&m.mode!=='discovery')nodes.push(button('Use this outcome in a dreaming cycle',()=>openCycleEditor({sources:['photos-catalog'],ownerRun:run.id,purpose:m.mode==='revisions'?'Review checked Photos editions, reuse unchanged work and preserve the revision outcome':'Cultivate newly indexed Photos and preserve the acquisition outcome'}),true));
 if(m.mode==='discovery'&&r.page){for(const item of t.resources||[])if(item.metadata)nodes.push(jsonDetails('Observed metadata · '+item.uuid,item.metadata));nodes.push(...mediaDeltaNodes(run));}
 if(m.mode==='discovery'&&r.window){
  const w=r.window,p=panel('Continuing the known-media population'),feedback=el('p','muted');
  p.append(el('p','prose',w.cursor.toLocaleString()+' / '+w.frozen_upper.toLocaleString()+' identities reached in this round'),el('p','muted',Object.values(w.counts).reduce((a,b)=>a+b,0).toLocaleString()+' observations committed in this window · '+w.pages.length+' pages. '+(w.round_complete?'Metadata round complete.':'The remaining population stays open.')));
  for(const [name,count] of Object.entries(w.counts))p.append(el('p','',count.toLocaleString()+' '+name.replaceAll('_',' ')));
  const select=el('select');select.setAttribute('aria-label','Committed discovery page');w.pages.forEach((page,i)=>{const o=el('option','','Page '+(i+1));o.value=i;select.append(o);});
  if(w.pages.length)p.append(select,button('Read page and changed items',async()=>{feedback.textContent='Loading committed metadata…';try{const data=await api('/v1/dreamer/media/delta-page?run_id='+encodeURIComponent(run.id)+'&index='+select.value);showDetail('Committed discovery page',mediaDeltaNodes({...run,discoveredPageIndex:data.page_index,media_ingest:{...t,receipt:{...r,page:data.page}}}),'Native saved metadata');}catch(e){feedback.textContent=e.message;}} ,true));
  if(!w.round_complete&&!job.running&&!r.stop_requested)p.append(button('Continue this saved round',()=>prepareMediaDelta(m.lane,w.round),true));
  p.append(feedback,el('p','muted','These are metadata observations. Original backup, search indexing and cultivation each retain their own completion state.'),jsonDetails('Committed window and page references',w));nodes.push(p);
 }
 nodes.push(button('Open media review and cultivation',()=>{$('#detail').close();render('media');},true));return nodes;
}

function prepareMediaRevisions(lane,uuids,title,discoveredIn=null,discoveredPageIndex=null){
 const form=el('form','editor'),purpose=field('purpose','Purpose','text','Recheck '+title+' and preserve its versions'),state=el('p','muted'),save=button('Prepare revision check',()=>form.requestSubmit());
 const backupLabel=el('label','','Back up current video originals — defer deep analysis'),backup=el('input');backup.type='checkbox';backup.checked=true;backupLabel.prepend(backup);backupLabel.hidden=lane!=='video';
 purpose.querySelector('input').maxLength=500;state.setAttribute('role','status');
 form.append(el('p','prose','Recheck these '+uuids.length+' saved Photos items. The native owner reads current metadata, preserves original resources and earlier versions, and reuses matching media. Video backup-only registers the current edition without deep analysis. Starting prepared work is a separate action.'),el('p','muted','Edited renditions and Live Photo motion are outside this original-resource check. Missing items remain visible; nothing is deleted from Photos or its saved history.'),purpose,backupLabel,save,state);
 let key=crypto.randomUUID(),saved=null,packet=null;
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;state.className='loading';state.textContent='Saving selected Photos identities and preparing the native revision check…';try{
  packet=packet||{purpose:new FormData(form).get('purpose'),lane,mode:'revisions',uuids,...(lane==='video'?{backup_only:backup.checked}:{}),...(discoveredIn?{discovered_in:discoveredIn}:{}),...(discoveredPageIndex!==null?{discovered_page_index:discoveredPageIndex}:{})};
  saved=saved||await api('/v1/dreamer/media/ingest/prepare',packet,key);
  await api('/v1/dreamer/media/ingest/advance',{run_id:saved.run_id,action:'prepare'},key+'-native');await runDetail(saved.run_id);
 }catch(err){state.className='feedback error';state.textContent=err.message+' Inspect this saved request before repeating an uncertain action.';}finally{save.disabled=false;}});
 showDetail('Check this Photos item for changes',[form],'Native media · preserved editions');
}

function mediaReviewDecisionNodes(r,id,offset,limit){
 const box=panel('Record this review decision');
 if(r.unit.status!=='pending'){box.append(badge(r.unit.status),el('p','prose',r.unit.result.reason),button('Return to saved review',()=>runDetail(r.review_run),true));return [box];}
 const form=el('form'),actor=field('actor','Reviewer','text',''),reason=field('reason','Why select this evidence, or why no candidate?','textarea',''),state=el('p','muted');
 actor.querySelector('input').required=true;reason.querySelector('textarea').required=true;state.setAttribute('role','status');
 const controls=el('div','actions');let busy=false;
 async function decide(disposition){if(busy||!form.reportValidity())return;busy=true;for(const b of controls.querySelectorAll('button'))b.disabled=true;state.className='loading';state.textContent='Saving the exact citation and decision together…';
  try{await api('/v1/dreamer/media/review/decide',{run_id:r.review_run,observation_id:id,digest:r.digest,offset,limit,disposition,actor:new FormData(form).get('actor'),reason:new FormData(form).get('reason')});await runDetail(r.review_run);}
  catch(e){state.className='feedback error';state.textContent=e.message+' Inspect the saved review before retrying an uncertain response.';}
  finally{busy=false;for(const b of controls.querySelectorAll('button'))b.disabled=false;}}
 controls.append(button('Select for cultivation',()=>decide('selected')),button('Record no candidate',()=>decide('no_candidate'),true));
 form.addEventListener('submit',e=>e.preventDefault());form.append(el('p','muted','Both decisions retain this exact citation page and your reason. Leaving without a decision keeps the item unfinished. Selection does not claim that Lore or Cards have been produced.'),actor,reason,controls,state);box.append(form);return [box];
}

function mediaReviewRunNodes(run){
 const t=run.media_review_progress,m=run.manifest,selected=new Set(),nodes=[el('p','prose',t.pending+' unfinished · '+t.selected+' selected for cultivation · '+t.no_candidate+' without a candidate'),el('p','muted',t.scope),el('p','muted','Checkpoint '+t.checkpoint+' · frozen window '+m.since+'–'+m.upper+'. The checkpoint advances only when all items have a decision.')];
 if(t.baseline_excluded)nodes.push(el('p','attention',t.baseline_excluded.meaning+' Through boundary '+t.baseline_excluded.through_cursor+'.'));
 if(t.more_at_prepare)nodes.push(el('p','muted','Additional observations were already waiting outside this 128-item batch. Finish it, then prepare the next batch.'));
 if(m.prior_run)nodes.push(button('Open previous review',()=>runDetail(m.prior_run),true));
 nodes.push(mediaCultivationHistory(run.id));
 const pending=run.units.find(u=>u.status==='pending');if(pending){const spec=m.items.find(x=>String(x.cursor)===pending.id);nodes.push(button('Inspect next unfinished observation',()=>openMediaObservation(spec.id,0,run.id)));}
 if(!run.units.length)nodes.push(empty('Starting checkpoint saved','No existing observations were marked reviewed by a from-now baseline. Return to Media to look for later analysis.'));
 const state=el('p','muted'),cultivate=button('Cultivate selected citations · 0',async()=>{cultivate.disabled=true;state.className='loading';state.textContent='Reading the exact saved citations…';try{const evidence=await Promise.all([...selected].map(id=>api('/v1/dreamer/evidence/detail?id='+encodeURIComponent(id))));await openCycleEditor({sources:['photos-catalog'],evidence,mine:true,cultivate:true,mediaReview:run.id,purpose:'Cultivate cited media from review '+run.id});}catch(e){state.className='feedback error';state.textContent=e.message;}finally{cultivate.disabled=!selected.size;}});cultivate.disabled=true;nodes.push(cultivate,state);
 const list=el('div','card-grid'),paging=el('div','actions'),pageLabel=el('p','muted');let page=Math.max(0,Math.floor(run.units.findIndex(u=>u.status==='pending')/16));
 function draw(){list.replaceChildren();paging.replaceChildren();const start=page*16;
  for(const u of run.units.slice(start,start+16)){const spec=m.items.find(x=>String(x.cursor)===u.id),p=panel('Observation '+spec.cursor),r=u.result;p.append(badge(u.status.replaceAll('_',' ')),el('p','muted',spec.id+' · '+spec.asset+' · analysis '+spec.analysis));
   if(r.reason)p.append(el('p','prose',r.reason),el('p','muted','Reviewed by '+r.actor+' · '+date(r.decided_at)));
   p.append(button(u.status==='pending'?'Inspect & decide':'Inspect current native evidence',()=>openMediaObservation(spec.id,0,run.id),true));
   if(r.evidence_id)p.append(button('Open saved citation & cultivation tools',()=>evidenceDetail({id:r.evidence_id},{returnTo:()=>runDetail(run.id),returnLabel:'Back to saved media review'}),true));
   if(u.status==='selected'){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.checked=selected.has(r.evidence_id);input.addEventListener('change',()=>{if(input.checked&&selected.size>=16){input.checked=false;state.textContent='Choose at most 16 citations for one cycle. Other selected items remain in this review.';return;}if(input.checked)selected.add(r.evidence_id);else selected.delete(r.evidence_id);cultivate.disabled=!selected.size;cultivate.textContent='Cultivate selected citations · '+selected.size;});label.append(input,document.createTextNode('Include in cultivation cycle'));p.append(label);}
   list.append(p);}
  pageLabel.textContent=run.units.length?'Items '+(start+1)+'–'+Math.min(start+16,run.units.length)+' of '+run.units.length:'';
  if(page>0)paging.append(button('Previous review page',()=>{page--;draw();},true));if(start+16<run.units.length)paging.append(button('Next review page',()=>{page++;draw();},true));}
 draw();nodes.push(pageLabel,list,paging,button('Return to Media',()=>{document.querySelector('dialog[open]')?.close();render('media');},true));return nodes;
}

function mediaCultivationHistory(reviewId){
 const box=panel('Cultivation from this review'),list=el('div'),status=el('p','loading','Looking for saved work using these selected citations…'),controls=el('div','actions');status.setAttribute('role','status');
 let cursor=0,watermark=null,busy=false;
 const more=button('Load more cultivation cycles',()=>load(false),true),refresh=button('Refresh saved cultivation',()=>load(true),true);more.hidden=true;controls.append(refresh,more);box.append(status,list,controls);
 async function load(reset){if(busy)return;busy=true;more.disabled=refresh.disabled=true;status.className='loading';status.textContent='Reading saved cycles and their committed stages…';
  try{if(reset){cursor=0;watermark=null;list.replaceChildren();}
   const q=new URLSearchParams({run_id:reviewId,after:String(cursor),limit:'16'});if(watermark!==null)q.set('watermark',String(watermark));
   const r=await api('/v1/dreamer/media/review/cycles?'+q);watermark=r.watermark;
   for(const c of r.items){const p=panel(c.purpose||c.id);p.append(badge((c.effective_state||c.status).replaceAll('_',' ')),el('p','muted',c.association==='originating_review'?'Started from this review.':'Uses the same exact selected citation; original cycle history is unchanged.'));
    if(c.visibility)p.append(el('p','attention',c.visibility.reason));
    else{p.append(el('p','muted',c.evidence_ids.length+' selected citation(s) · updated '+date(c.updated_at)));
     for(const s of c.stages)p.append(el('p','prose',cycleStageNames[s.step]+': '+s.state.replaceAll('_',' ')+' · '+s.output_count+' output link(s)'+(s.no_candidate_reason?' · '+s.no_candidate_reason:'')));
     p.append(button('Open saved cultivation & outputs',()=>runDetail(c.id,{returnTo:()=>runDetail(reviewId),returnLabel:'Back to saved media review'}),true));}
    list.append(p);}
   cursor=r.next_cursor;more.hidden=cursor===null;status.className='muted';status.textContent=(list.children.length?'':'No saved cycle matches these exact selected citations yet. ')+r.scope;
  }catch(e){status.className='feedback error';status.textContent=e.message;}finally{busy=false;more.disabled=refresh.disabled=false;}}
 load(true);return box;
}

async function loadMediaAdvanced(container){
 await loadMediaReview(container);
 await loadMediaCoverage(container);
 const delivery=panel('Native media selections & results');delivery.append(el('p','','Freeze exact Photos identities and follow their saved original, index and evidence receipts inside a dreaming cycle.'),button('Track native media delivery',openMediaDelivery));container.append(delivery);
 const p=panel('Explore indexed photos & videos');
 p.append(el('p','muted','Search saved analysis and inspect exact media references, then cultivate selected evidence with turns. Browsing does not start backup or indexing.'));
 const form=el('form','search-form'),input=el('input'),kind=el('select'),since=el('input');
 input.type='search';input.placeholder='Search indexed text (3+ characters)';input.setAttribute('aria-label','Search media observations');
 kind.setAttribute('aria-label','Media type');for(const [value,label] of [['','Photos & videos'],['image','Photos'],['video','Videos']]){const o=el('option','',label);o.value=value;kind.append(o);}
 since.type='number';since.min='0';since.value='0';since.placeholder='After observation watermark';since.setAttribute('aria-label','New observations after watermark');
 const sinceLabel=el('label','muted','New analysis after watermark');sinceLabel.append(since);
 const submit=el('button','hapa-btn','Search media');submit.type='submit';form.append(input,kind,sinceLabel,submit);
 const state=el('p','muted'),list=el('div','card-grid');let cursor=0,watermark=null,filters=null,busy=false;
 const more=button('Load older observations',()=>load(true),true);
 async function load(append=false){if(busy)return;busy=true;submit.disabled=true;more.disabled=true;state.className='loading';state.textContent='Reading the native media catalog…';
  if(!append){cursor=0;watermark=null;filters={q:input.value,kind:kind.value,since:since.value||'0'};list.replaceChildren();}
  try{const q={...filters,after:String(cursor)};if(watermark!==null)q.watermark=String(watermark);
   const r=await api('/v1/dreamer/media/search?'+new URLSearchParams(q));watermark=r.watermark;
   const groups=new Map();for(const item of r.items){const key=item.rel+'|'+item.revision;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(item);}for(const items of groups.values()){const item=items[0],b=el('article','hapa-card');b.dataset.cardType='media';b.dataset.granularity='standard';b.append(el('span','micro',item.media_kind==='image'?'Photo analysis':'Video analysis'),el('h3','',item.rel.split('/').pop()),badge(item.revision===item.current_revision?'Current source revision':'Historical source revision'),el('p','muted',items.length+' saved observations on this page · '+date(item.created)));const content=el('div');for(const observation of items){const entry=el('section','media-reading-item');entry.append(el('strong','',observation.kind.replaceAll('_',' ')),el('p','',mediaReadableExcerpt(observation.excerpt,observation.kind)),button('Read this observation',()=>openMediaObservation(observation.id),true));content.append(entry);}b.append(items.length>3?fold('Read '+items.length+' observations together',content):content);list.append(b);}
   if(!r.items.length&&!append)list.append(empty(r.next_cursor===null?'No observations in this selection':'No matching observations on this page',r.next_cursor===null?'Try another phrase or media type. Missing matches do not establish absence in Photos.':'Load older observations to continue through the bounded native index page.'));
   cursor=r.next_cursor;more.hidden=cursor===null;state.className='muted';state.textContent='Observation watermark '+watermark+' · '+r.sort+'. Saved media reviews remember progress automatically; this search filter is optional. '+r.query_basis+'.';
  }catch(e){state.className='feedback error';state.textContent=e.message;more.hidden=true;}finally{busy=false;submit.disabled=false;more.disabled=false;}}
 form.addEventListener('submit',e=>{e.preventDefault();load();});p.append(form,state,list,more);container.append(p);await load();
}
async function openMediaEdition(id,after=0,watermark=null,returnTo=null){
 showDetail('Read a photo or video',[el('p','loading','Gathering the saved analysis for this exact edition…')],'Media · reading');
 try{
  const query={id,after};if(watermark!==null)query.watermark=watermark;
  const r=await api('/v1/dreamer/media/edition?'+new URLSearchParams(query)),b=r.body,state=el('p','muted');state.setAttribute('role','status');
  const nodes=[...(returnTo?[button('Back to acquisition batch',returnTo,true)]:[]),
   el('p','muted','Captured '+date(b.metadata.creation_date)+' · analysis edition saved '+date(b.recorded_at)),
   el('p','prose',b.observations.length+' observations on this page · '+b.total_observations+' in the saved reading window'),
   el('p','muted',b.scope)];
  const textGroup=el('section'),labels=[],structured=[],reviews=[];let textCount=0;
  textGroup.append(el('h3','','Text found in this image or video'));
  for(const obs of b.observations){
   const p=obs.payload||{},text=p.text||p.summary?.text||p.analysis?.text;
   if(obs.kind==='object_symbol_candidate')labels.push(String(p.label||text||obs.kind));
   else if(text&&obs.kind!=='image_metadata'){textCount++;textGroup.append(el('span','',String(text)),el('br'));}
   else if(p.label&&obs.kind!=='image_metadata')labels.push(String(p.label));
   else structured.push(obs);
   for(const review of obs.reviews||[])reviews.push(el('p','prose',review.state+' · '+review.actor+': '+(review.text||review.note||'')));
  }
  if(textCount)nodes.push(textGroup);else nodes.push(el('p','prose','No literal text on this page. Visual descriptors and structured analysis remain below.'));
  if(labels.length)nodes.push(el('h3','','Suggested visual subjects'),el('p','prose',labels.join(' · ')),el('p','muted','Machine suggestions, not verified identities or intentions.'));
  if(reviews.length)nodes.push(el('h3','','Source review notes'),...reviews);
  if(structured.length)nodes.push(jsonDetails(structured.length+' structured observations · palette, metadata and other analysis',structured));
  const save=button('Save this reading as a citation',async()=>{save.disabled=true;state.textContent='Saving the reading reference…';try{const ev=await api('/v1/dreamer/media/pin-edition',{edition:id,after,limit:b.limit,watermark:b.watermark,digest:r.digest},crypto.randomUUID());await evidenceDetail(ev,{returnTo:()=>openMediaEdition(id,after,b.watermark,returnTo),returnLabel:'Back to media reading'});}catch(e){state.textContent=e.message;}finally{save.disabled=false;}});
  if(b.observations.length)nodes.push(save,state);
  if(b.next_cursor!==null)nodes.push(button('Continue reading this edition',()=>openMediaEdition(id,b.next_cursor,b.watermark,returnTo)));
  if(after)nodes.push(button('Return to first reading page',()=>openMediaEdition(id,0,b.watermark,returnTo),true));
  const details=el('div');for(const obs of b.observations)details.append(button(obs.kind.replaceAll('_',' ')+' · original observation',()=>openMediaObservation(obs.id,0,null,()=>openMediaEdition(id,after,b.watermark,returnTo)),true));
  nodes.push(fold('Inspect individual observations',details),jsonDetails('Exact citation text and source IDs',r.text),jsonDetails('Exact edition, analysis, confidence and review data',b));
  showDetail(r.title,nodes,'Media · complete edition, continued in pages');
 }catch(e){showDetail('Media reading unavailable',[el('p','attention',e.message),...(returnTo?[button('Back to acquisition batch',returnTo,true)]:[])]);}
}

async function openMediaReadingBatch(runId,start){
 showDetail('Read acquired media',[el('p','loading','Resolving the completed acquisition batch…')],'Dreaming · source material');
 try{
  const r=await api('/v1/dreamer/cycles/media-reading?'+new URLSearchParams({run_id:runId,start})),nodes=[el('p','prose',r.items.length+' photos/videos indexed in this batch'),el('p','muted',r.scope)];
  for(let i=0;i<r.items.length;i++){const item=r.items[i];nodes.push(button('Read '+item.title+' · captured '+date(item.captured_at),()=>openMediaEdition(item.edition,0,null,()=>openMediaReadingBatch(runId,start)),true));}
  const form=el('form'),select=el('select'),state=el('p','muted');select.setAttribute('aria-label','Stage receiving this reading batch');state.setAttribute('role','status');
  for(const [value,label] of [[9,'Narrative and Lore'],[1,'History'],[3,'Story and knowledge gaps'],[4,'Research'],[10,'Cards']]){const option=el('option','',label);option.value=value;select.append(option);}
  const attach=button('Add complete batch to agent work',async()=>{attach.disabled=true;state.textContent='Saving reading references for every edition and continuation page…';try{await api('/v1/dreamer/agent-work/media-inputs',{run_id:runId,step:Number(select.value),start},crypto.randomUUID());await openAgentWork(runId,Number(select.value));}catch(e){state.textContent=e.message+' No partial batch is attached.';}finally{attach.disabled=false;}});
  form.append(el('h3','','Continue cultivation'),el('p','prose','Attach all saved analysis to an unfinished stage. An agent must then read it and save useful results; this action does not create Lore or mark the batch cultivated.'),select,attach,state);nodes.push(form,button('Inspect acquisition receipts',()=>runDetail(r.batch.child_id),true),button('Back to acquisition population',()=>openMediaBacklog(runId,start),true));
  showDetail('Acquired media · '+(r.batch.start+1)+'–'+r.batch.end,nodes,'Dreaming · reading handoff');
 }catch(e){showDetail('Acquisition reading unavailable',[el('p','attention',e.message),button('Back to dream',()=>runDetail(runId),true)]);}
}

async function openMediaObservation(id,offset=0,reviewRun=null,returnTo=null){
 showDetail('Media evidence',[el('p','loading','Reading the exact analysis and its native provenance…')],'Native media · analysis is not scene truth');
 try{const r=await api((reviewRun?'/v1/dreamer/media/review/inspect?':'/v1/dreamer/media/observation?')+new URLSearchParams({id,...(reviewRun?{run_id:reviewRun}:{})})),b=r.body,o=b.observation;
  // The server supplies its exact canonical text; selectors never depend on JS object key ordering.
  const text=r.text,limit=10000,passage=Array.from(text).slice(offset,offset+limit).join('');
  const state=el('p','muted');
  const pin=button('Save this evidence page',async()=>{pin.disabled=true;state.className='loading';state.textContent='Saving the selected source reference…';try{const saved=await api('/v1/dreamer/media/pin',{observation_id:id,digest:r.digest,offset,limit});await evidenceDetail(saved,returnTo?{returnTo,returnLabel:'Back to acquisition request'}:{});}catch(e){state.className='feedback error';state.textContent=e.message;}finally{pin.disabled=false;}});
  const nodes=[...(returnTo?[button('Back to acquisition request',returnTo,true)]:[]),badge(b.revision_state),el('p','muted',b.asset.kind+' · '+o.kind+' · '+date(o.created)),el('p','prose',b.scope),el('p','muted',b.protection),
   el('h3','','Recorded analysis'),el('div','prose',o.payload.text||o.payload.summary?.text||o.payload.analysis?.text||'Structured analysis; expand the original output below.'),jsonDetails('Original analysis output',o.payload),el('p','muted','Source interval: '+(o.start_us/1000000).toFixed(3)+'–'+(o.end_us/1000000).toFixed(3)+' seconds · '+o.stream),
   jsonDetails('Source identities, recipe, Photos occurrences & review history',b),el('h3','','Exact citation page'),el('p','muted','Unicode characters '+(offset+1)+'–'+Math.min(offset+limit,r.characters)+' of '+r.characters),jsonDetails('Exact selected citation text',passage),pin,state];
  if(offset>0)nodes.push(button('Previous evidence page',()=>openMediaObservation(id,Math.max(0,offset-limit),reviewRun,returnTo),true));
  if(b.photos_editions?.length){nodes.push(el('h3','','Saved Photos editions'));for(const edition of b.photos_editions)nodes.push(el('p','muted','Recorded '+date(new Date(edition.recorded_at*1000).toISOString())+' · source modification '+(edition.metadata.modification_date||'unknown')),jsonDetails('Edition metadata · '+edition.id,edition),button('Read all analysis for this edition',()=>openMediaEdition(edition.id),true));if(b.more_photos_editions)nodes.push(el('p','muted','Showing the latest 16 editions for this source revision; older editions remain with the native owner.'));}
  const known=[...new Set((b.photos_occurrences||[]).map(x=>x.uuid))];
  if(known.length)nodes.push(button('Check this item for Photos changes',()=>prepareMediaRevisions(b.asset.kind==='video'?'video':'stills',known.slice(0,8),b.asset.rel.split('/').pop()),true));
  if(known.length>8)nodes.push(el('p','muted','This check includes the first eight displayed Photos occurrences. Additional occurrences remain outside this finite request.'));
  if(offset+limit<r.characters)nodes.push(button('Next evidence page',()=>openMediaObservation(id,offset+limit,reviewRun,returnTo),true));
  if(reviewRun){nodes.unshift(button('Back to saved review',()=>runDetail(reviewRun),true));nodes.push(...mediaReviewDecisionNodes(r,id,offset,limit));}
  showDetail(b.asset.rel.split('/').pop(),nodes,'Native media · exact observation');
 }catch(e){showDetail('Media evidence unavailable',[el('p','feedback error',e.message),...(returnTo?[button('Back to acquisition request',returnTo,true)]:[]),...(reviewRun?[button('Back to saved review',()=>runDetail(reviewRun),true)]:[])]);}
}

async function openMediaDelivery(){
 const form=el('form'),lane=choiceField('lane','Native media lane',[['stills','Photos'],['video','Videos']]),stateFilter=field('native_state','Native item state (optional)','text','indexed'),purpose=field('purpose','Why track this selection?','text','Track selected native media outcomes');
 const state=el('p','muted'),items=el('div','ordered-picker'),selected=new Map();let page=null,cursor='',busy=false;
 state.setAttribute('role','status');
 const next=button('Next native page',()=>load(true),true),loadButton=button('Read native items',()=>load(false)),save=button('Save exact selection',()=>form.requestSubmit());
 form.append(lane,stateFilter,purpose,el('p','muted','Select up to 16 exact Photos identities. This saves references and reads existing owner outcomes; it does not start backup/indexing or renew native limits.'),loadButton,state,items,next,save);next.hidden=true;save.disabled=true;
 function count(){save.disabled=!selected.size;save.textContent='Save exact selection · '+selected.size;}
 async function load(append){if(busy)return;busy=true;lane.querySelector('select').disabled=true;stateFilter.querySelector('input').disabled=true;loadButton.disabled=true;next.disabled=true;save.disabled=true;state.className='loading';state.textContent='Reading the native delivery journal…';
  if(!append){selected.clear();cursor='';items.replaceChildren();page=null;}
  try{const f=new FormData(form),r=await api('/v1/dreamer/media/delivery/items?'+new URLSearchParams({lane:lane.querySelector('select').value,state:stateFilter.querySelector('input').value,after:cursor}));
   if(page&&r.cycle.id!==page.cycle.id)throw new Error('The native cycle changed. Read a new selection.');page=r;
   for(const x of r.items){const label=el('label','check-row'),check=el('input');check.type='checkbox';check.addEventListener('change',()=>{if(check.checked&&selected.size>=16){check.checked=false;state.textContent='Select at most 16 items.';return;}if(check.checked)selected.set(x.uuid,x);else selected.delete(x.uuid);count();});label.append(check,el('span','',x.title+' · '+x.state+' · '+x.uuid));items.append(label);}
   cursor=r.next_cursor;next.hidden=cursor===null;state.className='muted';state.textContent='Native cycle '+r.cycle.state+' · Deadline '+date(new Date(r.cycle.deadline*1000).toISOString())+(r.cycle.deadline_expired?' (expired)':'')+' · '+(r.cycle.error||'No cycle error recorded')+'. '+Object.entries(r.counts).map(([k,v])=>v+' '+k).join(' · ');
   if(!r.items.length)items.append(empty('No items on this page','Clear the state filter to inspect other native states.'));
  }catch(e){state.className='feedback error';state.textContent=e.message;next.hidden=true;}finally{busy=false;lane.querySelector('select').disabled=false;stateFilter.querySelector('input').disabled=false;loadButton.disabled=false;next.disabled=false;count();}}
 for(const input of [lane.querySelector('select'),stateFilter.querySelector('input')])input.addEventListener('change',()=>{selected.clear();items.replaceChildren();page=null;cursor='';next.hidden=true;count();state.textContent='Read the newly selected lane/filter before saving.';});
 form.addEventListener('submit',async e=>{e.preventDefault();if(busy||!page||!selected.size)return;busy=true;save.disabled=true;state.className='loading';state.textContent='Freezing inspected native identities…';try{const r=await api('/v1/dreamer/media/delivery/prepare',{lane:page.lane,cycle_id:page.cycle.id,purpose:new FormData(form).get('purpose'),items:[...selected.values()].map(x=>({uuid:x.uuid,digest:x.digest}))});await runDetail(r.run_id);}catch(err){state.className='feedback error';state.textContent=err.message+' Inspect run history before retrying an uncertain save.';}finally{busy=false;count();}});
 showDetail('Track native media delivery',[form],'Exact selection · existing owner results');await load(false);
}
function mediaDeliveryRunNodes(run){
 const m=run.manifest,t=run.media_progress,status=el('p','muted');status.setAttribute('role','status');
 let checking=false;
 const nodes=[el('p','prose',t.accepted+' / '+t.selected+' selected outcomes recorded · '+t.held+' held'),el('p','muted',t.scope),el('p','muted','This is dated saved receipt evidence. Originals were not fetched or rehashed; native coverage may be partial.'),status];
 if(t.route_error)nodes.push(el('p','attention',t.route_error));
 async function check(item){if(checking)return;checking=true;status.className='loading';status.textContent='Checking exact native item, original receipt and catalog correspondence…';try{await api('/v1/dreamer/media/delivery/advance',{run_id:run.id,...(item?{item_id:item}:{})});await runDetail(run.id);}catch(e){status.className='feedback error';status.textContent=e.message+' Saved observations remain in history; no native operation was started.';}finally{checking=false;}}
 if(!t.route_error)nodes.push(button('Read next native outcome',()=>check()),button('Use selection in a dreaming cycle',()=>openCycleEditor({ownerRun:run.id,sources:['photos-delivery'],purpose:'Cultivate and review selected native media outcomes'}),true));
 for(const u of run.units){const spec=m.items.find(x=>x.uuid===u.id),r=u.result,p=panel(spec.title);p.classList.add('media-delivery-result');p.append(badge(u.status==='accepted'?'Saved native outcome':u.status),el('p','muted',u.id+' · '+r.checks+' saved checks'),el('p','prose',r.reason||'No owner outcome readback saved yet.'));
  if(r.checked_at)p.append(el('p','muted','Checked '+date(r.checked_at)+' · Native item '+r.item_state+' · Cycle '+r.native_cycle.state+(r.native_cycle.deadline_expired?' · native deadline expired':'')),el('p','attention',r.native_error||r.native_cycle.error||''));
  for(const resource of r.resources||[])p.append(el('p','muted',resource.asset+' · '+resource.bytes+' bytes · '+resource.analysis.recipe),...mediaCoverageNodes(resource.analysis.coverage),button('Open exact media evidence',()=>openMediaObservation(resource.observation.id,0,null,()=>runDetail(run.id)),true));
  if(!t.route_error)p.append(button('Read this item again',()=>check(u.id),true));nodes.push(p);
 }
 return nodes;
}

function mediaCoverageNodes(raw){
 let coverage;try{coverage=JSON.parse(raw);}catch{return [el('p','muted','Native coverage detail is incomplete in this bounded receipt. Open exact evidence for the full retained analysis.')];}
 if(!coverage||typeof coverage!=='object')return [el('p','muted','Coverage: '+String(coverage))];
 return Object.entries(coverage).map(([name,value])=>{const p=el('div','source-row');p.append(el('h3','',name.replaceAll('_',' ')));if(value&&typeof value==='object'){if(value.state)p.append(badge(value.state));if(value.limitations)p.append(el('p','prose',String(value.limitations)));if(value.quality_qualified===false)p.append(el('p','muted','Quality not yet qualified by the native owner.'));p.append(jsonDetails('Exact native coverage fields',value));}else p.append(el('p','muted',String(value)));return p;});
}


async function loadMediaCoverage(container){
 const section=panel('Photo & video coverage');const state=el('p','loading','Reading saved native census and controls…');state.setAttribute('role','status');section.append(state);container.append(section);
 try{const result=await api('/v1/dreamer/media/coverage');state.className='muted';state.textContent='Saved owner records checked '+date(result.observed_at)+'. '+result.scope;
  for(const lane of result.lanes){const p=panel(lane.lane==='stills'?'Photos · original stills':'Videos · original movies');p.append(badge(lane.state));
   if(lane.state==='unavailable'){p.append(el('p','feedback error',lane.reason),jsonDetails('Unavailable source reason',lane));section.append(p);continue;}
   const task=lane.continuation;
   if(task){
    p.append(el('h3','','Continuing the saved video library'),el('p','prose',task.frozen_items.toLocaleString()+' videos in this task · '+task.state.replaceAll('_',' ')),el('p','muted',task.scope),el('p','muted','Last owner heartbeat '+date(task.heartbeat)+'. '+(task.observation_current?'Recent saved observation.':'Observation is stale or the owner has exited.')));
    if(task.dependency_wait)p.append(el('p','attention',task.dependency_wait));
    p.append(el('p','prose','Completed analysis is reused. '+task.isolated_failed_items+' reviewed video failures remain isolated; other videos can use those worker slots.'));
    const rows=Object.entries(lane.progress.lanes||{}).map(([name,work])=>[name.replace('index','Analysis '),work.waiting||work.kind||'Unknown',work.uid||'—']);
    if(rows.length)p.append(dataTable(['Worker','Current work / wait','Video identity'],rows));
    p.append(el('p','muted','The task has no automatic expiry. Each processing unit and execution start remains bounded; pause and stop controls still apply.'),jsonDetails('Continuation scope, allocation and historical deadline',task));
   }
   const c=lane.initial_census,suffix=lane.lane==='stills'?'photos':'videos',whole=lane.extended_census;
   p.append(el('h3','','Initial frozen census'),el('p','prose',c['visible_'+suffix].toLocaleString()+' visible identities · '+c['admitted_'+suffix].toLocaleString()+' admitted additions · '+c['unadmitted_'+suffix].toLocaleString()+' additions left outside that selection'),el('p','muted','Frozen '+date(c.frozen_at)+'. '+c.count_basis));
   if(lane.lane==='stills')p.append(el('p','muted',(c.legacy_verified_visible??'Unknown')+' previously verified visible · '+(c.legacy_unverified_visible??'Unknown')+' previously unverified visible. These are historical census categories, not this cycle’s new index results.'));
   if(whole){p.append(el('h3','','Extended frozen video census'),badge(whole.state));
    if(whole.summary){p.append(el('p','prose',whole.membership_count.toLocaleString()+' frozen identities · '+whole.journal_members_matched.toLocaleString()+' matched in the census’s owning cycle · '+whole.summary.unadmitted_videos.toLocaleString()+' not yet admitted'),el('p','muted','Membership frozen '+date(whole.membership_frozen_at)+'; final accepted page '+date(whole.last_page_at)+'. '+whole.accepted_pages+' pages acknowledged. '+(whole.is_latest_cycle===false?'This retained census predates the latest acquisition cycle. ':'')+'This is admission coverage, not completed backup or analysis.'));}
    else p.append(el('p','muted',whole.reason||'No acknowledged extension receipt is available; the initial census is retained.'));
    p.append(jsonDetails('Extended census receipts and reconciliation',whole));}
   p.append(el('h3','','Current cycle outcomes'),el('p','prose',Object.entries(lane.current_cycle_counts).map(([k,v])=>v.toLocaleString()+' '+k.replaceAll('_',' ')).join(' · ')),el('p','muted',lane.current_cycle_items.toLocaleString()+' journal identities · event watermark '+lane.event_watermark+' · original deadline '+date(lane.cycle.deadline)));
   for(const hold of lane.holds)p.append(el('p','feedback error',hold.reason));
   p.append(el('h3','','Resource exclusions & unknown coverage'));
   const list=el('ul');for(const x of lane.excluded_resources)list.append(el('li','prose',x.resource+': '+x.reason+' Excluded count: unknown.'));p.append(list);
   p.append(el('h3','','Analysis and protection'));
   for(const [key,label] of [['semantic_progress','Semantic analysis'],['video_progress','Legacy window analysis']]){const v=lane.progress[key];if(v)p.append(el('p','muted',label+': '+v.assets+' planned assets; '+(v.processed_us/3600000000).toFixed(2)+' / '+(v.planned_us/3600000000).toFixed(2)+' planned source hours processed. This does not establish full understanding.'));}
   p.append(el('p','muted',lane.progress.index_recovery||'Independent index protection is not established by these journal counts.'));
   const recovery=lane.receipts.recovery;p.append(el('p','muted',recovery.data?'Historical recovery receipt: '+recovery.data.state+' at '+date(recovery.data.verified_at)+'. Its recorded cutoff does not cover all current results.':'No readable historical recovery receipt at this route.'));
   const control=lane.receipts.controls.data;p.append(el('p','muted','Native controls: '+(control?['pause','index_paused','stop_now'].map(k=>k.replaceAll('_',' ')+': '+(typeof control[k]==='boolean'?String(control[k]):'unknown')).join(' · '):'unknown')+'. No start or resume action is performed here.'));
   p.append(jsonDetails('Exact census, controls, permission and recovery receipts',lane),jsonDetails('Native owner routes',lane.route));for(const gap of lane.gaps)p.append(el('p','muted',gap));section.append(p);
  }
 }catch(e){state.className='feedback error';state.textContent=e.message+' Other media discovery remains available.';}
}

function prepareMediaDelta(laneValue='stills',roundId=null){
 const form=el('form','editor'),purpose=field('purpose','Purpose','text','Find changed known Photos items without repeating accepted media work'),size=field('page_size','Known items to inspect','number','128'),status=el('p','muted'),save=button('Prepare change discovery',()=>form.requestSubmit());
 const laneLabel=el('label','','Media type'),lane=el('select');lane.name='lane';for(const [value,title] of [['stills','Still images'],['video','Videos']]){const option=el('option','',title);option.value=value;lane.append(option);}lane.value=laneValue;laneLabel.append(lane);
 const input=size.querySelector('input');input.min='1';input.max='512';input.step='1';purpose.querySelector('input').maxLength=500;
 if(roundId){input.value='512';lane.disabled=true;form.append(el('p','prose','Continue the same saved population, up to 128 pages in one reader. Each page commits before the next begins. The reader yields when its execution window is nearly used; the remaining work does not expire.'));}
 form.append(el('p','prose','Inspect the next page of known Photos identities using the native saved cursor. The first page of a round refreshes identity bindings; later pages continue the frozen range. Capture dates do not exclude older or backdated items. New known identities wait for the next round. This reads metadata only and starts no download or indexing.'),el('p','muted','Older records without comparable Photos metadata establish an explicitly unverified baseline. Missing items remain visible. A metadata match does not prove original bytes are unchanged. Preparation and start remain separate.'),purpose,laneLabel,size,save,status);
 let key=crypto.randomUUID(),saved=null,packet=null;
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.className='loading';status.textContent='Saving the native change-discovery request…';try{packet=packet||{purpose:new FormData(form).get('purpose'),mode:'discovery',lane:lane.value,max_items:Number(input.value),...(roundId?{round_id:roundId,max_pages:128}:{})};saved=saved||await api('/v1/dreamer/media/ingest/prepare',packet,key);await api('/v1/dreamer/media/ingest/advance',{run_id:saved.run_id,action:'prepare'},key+'-native');await runDetail(saved.run_id);}catch(err){status.className='feedback error';status.textContent=err.message+' Inspect the saved request before repeating an uncertain action.';}finally{save.disabled=false;}});
 showDetail('Check the next Photos changes',[form],'Native incremental discovery');
}
function mediaDeltaNodes(run){
 const page=run.media_ingest.receipt.page,box=panel('Saved discovery page'),form=el('form','editor'),feedback=el('p','muted');
 box.classList.add('media-delivery-result');box.append(el('p','prose',page.cursor+' / '+page.frozen_upper+' known identities inspected in this round · '+(page.round_complete?'round complete':'more pages remain')),el('p','muted',page.scope),jsonDetails('Exact native cursor and dispositions',page));
 for(const [state,count] of Object.entries(page.counts))box.append(el('p','muted',count+' '+state.replaceAll('_',' ')));
 const changed=page.items.filter(x=>x.state==='metadata_changed');
 if(changed.length){form.append(el('p','prose','Choose 1–8 changed items to verify their current originals. The discovery page stays linked to the new revision request.'));
  for(const item of changed){const label=el('label'),input=el('input');input.type='checkbox';input.name='uuid';input.value=item.uuid;label.append(input,document.createTextNode(item.title+' · '+item.uuid));form.append(label);}
  form.append(button('Prepare selected revision checks',()=>form.requestSubmit()),feedback);
  form.addEventListener('submit',e=>{e.preventDefault();const uuids=new FormData(form).getAll('uuid');if(!uuids.length||uuids.length>8){feedback.textContent='Choose 1–8 changed items.';return;}prepareMediaRevisions(run.manifest.lane,uuids,'discovered Photos changes',run.id,run.discoveredPageIndex??null);});box.append(form);
 }
 box.append(button(page.round_complete?'Prepare next discovery round':'Continue this saved population',()=>prepareMediaDelta(run.manifest.lane,page.round_complete?null:page.round),true));return [box];
}

function mediaReadableExcerpt(text,kind){
 const value=String(text||'').trim();
 if(String(kind).includes('metadata')||value.startsWith('{')||value.startsWith('['))return 'Saved file properties and analysis data. Open to read the details.';
 return value.slice(0,300)||('Saved '+String(kind).replaceAll('_',' ')+'. Open to read.');
}
