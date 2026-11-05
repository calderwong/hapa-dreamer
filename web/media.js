'use strict';
async function loadMedia(container){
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
