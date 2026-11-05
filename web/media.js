'use strict';
async function loadMedia(container){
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
   for(const item of r.items){const b=el('button','hapa-card');b.type='button';b.dataset.cardType='media';b.dataset.granularity='standard';b.append(el('span','micro',item.media_kind+' · '+item.kind.replaceAll('_',' ')),el('h3','',item.rel.split('/').pop()),el('p','muted',item.excerpt.slice(0,220)),badge(item.revision===item.current_revision?'Current source revision':'Historical source revision'),el('p','muted','Analysis saved '+date(item.created)));b.addEventListener('click',()=>openMediaObservation(item.id));list.append(b);}
   if(!r.items.length&&!append)list.append(empty(r.next_cursor===null?'No observations in this selection':'No matching observations on this page',r.next_cursor===null?'Try another phrase or media type. Missing matches do not establish absence in Photos.':'Load older observations to continue through the bounded native index page.'));
   cursor=r.next_cursor;more.hidden=cursor===null;state.className='muted';state.textContent='Observation watermark '+watermark+' · '+r.sort+'. Use this watermark above on the next visit to see newly committed analysis. '+r.query_basis+'.';
  }catch(e){state.className='feedback error';state.textContent=e.message;more.hidden=true;}finally{busy=false;submit.disabled=false;more.disabled=false;}}
 form.addEventListener('submit',e=>{e.preventDefault();load();});p.append(form,state,list,more);container.append(p);await load();
}
async function openMediaObservation(id,offset=0){
 showDetail('Media evidence',[el('p','loading','Reading the exact analysis and its native provenance…')],'Native media · analysis is not scene truth');
 try{const r=await api('/v1/dreamer/media/observation?'+new URLSearchParams({id})),b=r.body,o=b.observation;
  // The server supplies its exact canonical text; selectors never depend on JS object key ordering.
  const text=r.text,limit=10000,passage=Array.from(text).slice(offset,offset+limit).join('');
  const state=el('p','muted');
  const pin=button('Save this evidence page',async()=>{pin.disabled=true;state.className='loading';state.textContent='Saving the selected source reference…';try{const saved=await api('/v1/dreamer/media/pin',{observation_id:id,digest:r.digest,offset,limit});await evidenceDetail(saved);}catch(e){state.className='feedback error';state.textContent=e.message;}finally{pin.disabled=false;}});
  const nodes=[badge(b.revision_state),el('p','muted',b.asset.kind+' · '+o.kind+' · '+date(o.created)),el('p','prose',b.scope),el('p','muted',b.protection),
   el('h3','','Recorded analysis'),el('div','prose',o.payload.text||o.payload.summary?.text||o.payload.analysis?.text||'Structured analysis; expand the original output below.'),jsonDetails('Original analysis output',o.payload),el('p','muted','Source interval: '+(o.start_us/1000000).toFixed(3)+'–'+(o.end_us/1000000).toFixed(3)+' seconds · '+o.stream),
   jsonDetails('Source identities, recipe, Photos occurrences & review history',b),el('h3','','Exact citation page'),el('p','muted','Unicode characters '+(offset+1)+'–'+Math.min(offset+limit,r.characters)+' of '+r.characters),jsonDetails('Exact selected citation text',passage),pin,state];
  if(offset>0)nodes.push(button('Previous evidence page',()=>openMediaObservation(id,Math.max(0,offset-limit)),true));
  if(offset+limit<r.characters)nodes.push(button('Next evidence page',()=>openMediaObservation(id,offset+limit),true));
  showDetail(b.asset.rel.split('/').pop(),nodes,'Native media · exact observation');
 }catch(e){showDetail('Media evidence unavailable',[el('p','feedback error',e.message)]);}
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
  for(const resource of r.resources||[])p.append(el('p','muted',resource.asset+' · '+resource.bytes+' bytes · '+resource.analysis.recipe),...mediaCoverageNodes(resource.analysis.coverage),button('Open exact media evidence',()=>openMediaObservation(resource.observation.id),true));
  if(!t.route_error)p.append(button('Read this item again',()=>check(u.id),true));nodes.push(p);
 }
 return nodes;
}

function mediaCoverageNodes(raw){
 let coverage;try{coverage=JSON.parse(raw);}catch{return [el('p','muted','Native coverage detail is incomplete in this bounded receipt. Open exact evidence for the full retained analysis.')];}
 if(!coverage||typeof coverage!=='object')return [el('p','muted','Coverage: '+String(coverage))];
 return Object.entries(coverage).map(([name,value])=>{const p=el('div','source-row');p.append(el('h3','',name.replaceAll('_',' ')));if(value&&typeof value==='object'){if(value.state)p.append(badge(value.state));if(value.limitations)p.append(el('p','prose',String(value.limitations)));if(value.quality_qualified===false)p.append(el('p','muted','Quality not yet qualified by the native owner.'));p.append(jsonDetails('Exact native coverage fields',value));}else p.append(el('p','muted',String(value)));return p;});
}
