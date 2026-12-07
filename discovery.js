'use strict';
const discoveryNativeGroups=[['messages','turns-ledger','Captured discussion messages','exact'],['media','photos-catalog','Photo & video analysis','exact'],['volumes','turns-library','Native Library Volumes','exact'],['conversations','second-brain-chats','Captured conversation titles','exact'],['concepts','turns-ledger','Concepts & related sources','concepts']];
function discoveryRef(item){return {type:item.type,id:item.id,revision:item.revision,digest:item.digest};}
function discoveryOpen(item){
 if(item.type==='evidence')return evidenceDetail(item);
 if(item.type==='record')return recordDetail(item);
 return runDetail(item.run_id||item.id);
}
function discoveryCard(item){
 const row=el('div','hapa-card');
 row.append(badge(item.type+' · '+(item.kind||'saved reference')));
 if(item.visibility){row.append(el('h3','','Selected item unavailable or changed'),el('p','muted',item.id),el('p','',item.visibility.reason),jsonDetails('Visibility and frozen identity',item));}
 else row.append(el('h3','',item.title),badge(item.state),el('p','prose',item.excerpt),el('p','muted',item.source+' · Saved: '+date(item.saved_time)+' · Source: '+date(item.source_time)),button('Open exact result',()=>discoveryOpen(item),true));
 if(item.freshness_basis)row.append(el('p','muted','Freshness: '+date(item.freshness_time)+' · '+item.freshness_basis));
 if(item.capture_dates)row.append(el('p','muted','Capture: '+date(item.capture_time)+' · '+item.capture_dates.state),jsonDetails('Capture assertions and occurrence scope',item.capture_dates));
 if(item.facets)row.append(jsonDetails('Declared filter values',item.facets));
 return row;
}
async function loadDiscoveryAdvanced(container,initial={}){
 const form=el('form','toolbar');const controls={};
 for(const [key,label,type] of [['q','Literal phrase','search'],['kind','Record / evidence kind','text'],['source','Source owner','text'],['state','Recorded state','text'],['from','From UTC day','date'],['to','Through UTC day','date']]){
  const l=el('label','',label),input=el('input');input.type=type;input.value=initial[key]||'';input.name=key;l.append(input);controls[key]=input;form.append(l);
 }
 for(const [key,label,options] of [['type','Result type',[['','All saved types'],['evidence','Evidence'],['record','Authored records'],['run','Runs'],['queue','Card queue']]],['date_kind','Date meaning',[['saved_time','Saved / updated time'],['source_time','Original source time'],['discovery_time','Evidence discovery time'],['capture_time','Declared capture time'],['update_time','Record / run / queue update'],['freshness_time','Freshness · last successful read / saved update']]],['sort','Order',[['newest','Newest known date'],['oldest','Oldest known date'],['title','Title'],['priority','Priority P0–P3, then unknown'],['relevance','Literal relevance']]]]){
  const l=el('label','',label),select=el('select');select.name=key;for(const [value,text] of options){const o=el('option','',text);o.value=value;select.append(o);}if(initial[key])select.value=initial[key];l.append(select);controls[key]=select;form.append(l);
 }
 const extra=el('details'),extraFields=el('div','toolbar');extra.append(el('summary','','More saved-result filters'),el('p','muted','Exact declared values only. Choose __unknown__ for missing metadata; a missing association is not inferred from prose.'),extraFields);
 for(const [key,label] of [['family','Source family'],['project','Project ID'],['goal','Goal ID'],['actor','Declared actor'],['model','Declared model'],['run','Run ID'],['media_type','Media type'],['queue_state','Queue state'],['tag','Tag'],['priority','Declared priority']]){const l=el('label','',label),input=el('input');input.name=key;input.value=initial[key]||'';l.append(input);controls[key]=input;extraFields.append(l);}form.append(extra);
 const nativeFields=el('fieldset'),nativeChecks={};nativeFields.append(el('legend','','Native search coverage'),el('p','muted','Choose indexes to query with this phrase. These choices are saved with a reusable query; frozen selections contain only the saved identities you select.'));
 for(const [key,,label] of discoveryNativeGroups){const l=el('label','',label),input=el('input');input.type='checkbox';input.name='native_'+key;input.checked=true;nativeChecks[key]=input;l.prepend(input);nativeFields.append(l);}
 const mediaField=choiceField('native_media_kind','Native media type',[['','Photos & videos'],['image','Photos'],['video','Videos']]),levelField=choiceField('native_concept_level','Native concept level',[['topics','Topics'],['chapters','Chapters'],['bodies','Bodies'],['libraries','Libraries']]);
 const mediaSelect=mediaField.querySelector('select'),levelSelect=levelField.querySelector('select');nativeFields.append(mediaField,levelField);form.append(nativeFields);
 const nativeFilterControls={},nativeFilterBox=el('details');nativeFilterBox.append(el('summary','','Native metadata filters & order'),el('p','muted','Exact declared metadata; __unknown__ selects absent values. Filtering and custom ordering cover at most four owner pages (80 hits) per candidate window, not the full index. Later windows follow native order. Capture metadata, source time and recorded time are distinct. Uncertain or multiple-occurrence capture dates remain unknown.'));
 for(const [key,label,type] of [['family','Native source family','text'],['actor','Native declared actor','text'],['model','Native declared model','text'],['tag','Native tag','text'],['from','Native from UTC day','date'],['to','Native through UTC day','date']]){const f=field('native_filter_'+key,label,type);nativeFilterControls[key]=f.querySelector('input');nativeFilterControls[key].required=false;nativeFilterBox.append(f);}
 for(const [key,label,options] of [['date_kind','Native date meaning',[['source_time','Declared source event time'],['recorded_time','Native analysis / import / publication time'],['capture_time','Media capture metadata · precision interval']]],['sort','Native result order',[['native','Owner order'],['newest','Newest within candidate window'],['oldest','Oldest within candidate window'],['title','Title within candidate window'],['relevance','Literal relevance within candidate window']]]]){const f=choiceField('native_filter_'+key,label,options);nativeFilterControls[key]=f.querySelector('select');nativeFilterBox.append(f);}nativeFields.append(nativeFilterBox);
 const nativeQuery=()=>({groups:discoveryNativeGroups.filter(([k])=>nativeChecks[k].checked).map(([k])=>k),media_kind:mediaSelect.value,concept_level:levelSelect.value,filters:Object.fromEntries(Object.entries(nativeFilterControls).map(([k,input])=>[k,input.value]))});
 const restoreNative=value=>{const n=value||{groups:[],media_kind:'',concept_level:'topics'};for(const [k,input] of Object.entries(nativeChecks))input.checked=n.groups.includes(k);mediaSelect.value=n.media_kind;levelSelect.value=n.concept_level;for(const [k,input] of Object.entries(nativeFilterControls))input.value=n.filters?.[k]||(k==='sort'?'native':k==='date_kind'?'source_time':'');nativeFilterBox.open=Object.values(n.filters||{}).some(v=>v&&!['native','source_time'].includes(v));};
 const submit=el('button','hapa-btn','Search ecosystem');submit.type='submit';form.append(submit);
 const links=el('div','tags');links.append(button('Search full native discussions',()=>render('discussions'),true),button('Browse native Library',()=>render('library'),true));
 const nativeResults=el('section'),status=el('p','muted'),results=el('div','collection'),savedList=panel('Saved queries & frozen selections');status.setAttribute('role','status');
 const saveQuery=button('Save these criteria',()=>saveView('query'),true),freeze=button('Freeze selected results',()=>saveView('cohort'),true),more=button('Load next page',()=>search(true),true);more.hidden=true;
 const selectionCount=el('span','muted','0 selected'),actions=el('div','tags');actions.append(saveQuery,freeze,selectionCount);
 container.append(form,links,el('p','muted','The phrase searches saved items and selected native indexes. Saved-result filters and native metadata filters are separate. Each native group declares its scope and ordering; results are not globally ranked.'),nativeResults,el('h2','','Saved evidence, Lore, work, runs & Cards'),status,actions,results,more,savedList);
 let report=null,cursor=null,busy=false,serial=0,searchedNative=null;const selected=new Map();
 const query=()=>Object.fromEntries(Object.entries(controls).map(([key,input])=>[key,input.value]));
 const count=()=>{selectionCount.textContent=selected.size+' / 100 selected';freeze.disabled=busy||!selected.size;};
 function setBusy(value){busy=value;submit.disabled=value;saveQuery.disabled=value||!report;more.disabled=value;count();}
 async function search(append=false){
  if(busy)return;setBusy(true);const request=++serial,token=activeRequest;status.textContent='Reading current saved results and access rules…';
  if(!append){report=null;selected.clear();results.replaceChildren();cursor=null;more.hidden=true;searchedNative=nativeQuery();loadNativeDiscovery(nativeResults,controls.q.value,searchedNative);}
  try{
   const params=new URLSearchParams(query());params.set('limit','30');if(append){params.set('after',cursor);params.set('watermark',report.watermark);}
   const next=await api('/v1/dreamer/discovery?'+params);if(request!==serial||token!==activeRequest)return;
   report=next;cursor=next.next_cursor;more.hidden=cursor===null;
   status.textContent=next.total+' matching accessible results · '+next.coverage.inspected+' inspected · '+next.coverage.excluded.length+' unavailable/restricted · '+next.unknown_dates_before_date_filter+' unknown dates before date filtering';
   for(const item of next.items){const row=discoveryCard(item),label=el('label','','Include in frozen selection'),check=el('input');check.type='checkbox';check.setAttribute('aria-label','Select '+item.title);const key=JSON.stringify(discoveryRef(item));check.checked=selected.has(key);check.addEventListener('change',()=>{if(check.checked&&selected.size>=100){check.checked=false;note('A frozen selection holds at most 100 identities.',true);return;}if(check.checked)selected.set(key,discoveryRef(item));else selected.delete(key);count();});label.prepend(check);row.prepend(label);results.append(row);}
   if(!append){
    if(!next.items.length)results.append(empty('No matching accessible saved results','Change the criteria or use a native reader. An empty match does not mean the ecosystem has no source material.'));
    results.append(jsonDetails('Coverage, hidden-result reasons, facets and exact watermarks',{coverage:next.coverage,facets:next.facets,ranking:next.ranking,date_meaning:next.date_meaning,facet_meaning:next.facet_meaning,watermark:next.watermark}));
    for(const key of ['kind','source','state','family','project','goal','actor','model','run','media_type','queue_state','tag','priority']){const id='discovery-'+key;let list=document.getElementById(id);if(list)list.remove();list=el('datalist');list.id=id;for(const value of next.facets[key]){const o=el('option');o.value=value;if(value==='__unknown__')o.label='Unknown (not recorded)';list.append(o);}controls[key].setAttribute('list',id);form.append(list);}
   }
  }catch(e){status.textContent=e.message;more.hidden=true;if(!append)results.replaceChildren(empty('Search unavailable',e.message));}
  finally{setBusy(false);}
 }
 async function saveView(mode){
  if(!report||busy)return;
  if(mode==='query'&&JSON.stringify(nativeQuery())!==JSON.stringify(searchedNative)){note('Run the changed native settings before saving.',true);return;}
  if(JSON.stringify(query())!==JSON.stringify(report.criteria)){
   // Compare keys without relying on the server's canonical object order.
   if(Object.keys(query()).some(k=>query()[k]!==report.criteria[k])){note('Run the changed criteria before saving.',true);return;}
  }
  const titleField=field('title',mode==='query'?'Name this saved query':'Name this frozen selection'),authorField=field('author','Saved by','text','Calder');
  const feedback=el('p','muted');const key=crypto.randomUUID();let frozenPayload=null;
  const save=button('Save '+(mode==='query'?'query':'selection'),async()=>{
   save.disabled=true;feedback.textContent='Saving exact criteria and references…';
   if(!frozenPayload)frozenPayload={mode,title:titleField.querySelector('input').value,author:authorField.querySelector('input').value,criteria:report.criteria,...(mode==='cohort'?{watermark:report.watermark,members:[...selected.values()]}:{native:searchedNative})};
   try{const result=await api('/v1/dreamer/discovery/save',frozenPayload,key);feedback.textContent='Saved. '+(mode==='query'?'Reopening reruns these criteria on current observations.':'Membership is frozen; current access still applies.');save.remove();await listSaved();await openSaved(result.id);}
   catch(e){feedback.textContent=e.message+' The same saved request can be retried without creating a duplicate.';save.disabled=false;}
  });
  showDetail(mode==='query'?'Save a reusable query':'Freeze selected identities',[titleField,authorField,el('p','',mode==='query'?'Stores saved-result filters and chosen native source groups, media type, concept level and native metadata/date ordering. Reopening queries current sources; it does not freeze their results or guarantee availability.':'Stores '+selected.size+' exact identities and commitments. Later editions are not silently substituted.'),save,feedback],'Private discovery');
 }
 async function openSaved(id){
  try{const v=await api('/v1/dreamer/discovery/detail?id='+encodeURIComponent(id));
   const nodes=[badge(v.mode==='query'?'Reusable criteria':'Frozen membership'),el('p','muted',v.author+' · '+date(v.saved_at))];
   if(v.mode==='query'){
    nodes.push(el('p','muted',v.native?'Native coverage: '+(v.native.groups.map(k=>discoveryNativeGroups.find(g=>g[0]===k)?.[2]||k).join(', ')||'None (saved items only)')+'. Media: '+(v.native.media_kind||'photos & videos')+'. Concepts: '+v.native.concept_level+'. Sources are rechecked when run.':'Legacy query: saved items only. Native settings were not recorded; no native coverage is inferred.'));
    if(v.native?.filters)nodes.push(el('p','muted','Native ordering: '+v.native.filters.sort+' · Date meaning: '+v.native.filters.date_kind+'. Custom ordering covers each declared candidate window only.'),jsonDetails('Native metadata criteria',v.native.filters));
    nodes.push(button('Run against current observations',async()=>{$('#detail').close();for(const [k,input] of Object.entries(controls))input.value=v.criteria[k]||(k==='sort'?'newest':k==='date_kind'?'saved_time':'');restoreNative(v.native);await search();}));
   }
   else{nodes.push(button('Prepare context from this selection',()=>prepareContext(v.id,'Continue '+v.title),true));for(const item of v.items)nodes.push(discoveryCard(item));}
   nodes.push(jsonDetails('Saved criteria and exact commitments',v));showDetail(v.title,nodes,'Saved discovery');
  }catch(e){note(e.message,true);}
 }
 async function listSaved(before=null){
  try{const data=await api('/v1/dreamer/discovery/saved'+(before?'?before='+before:''));if(!before)savedList.replaceChildren(el('h2','','Saved queries & frozen selections'));
   for(const v of data.items)savedList.append(button(v.title+' · '+(v.mode==='query'?'query':'frozen selection'),()=>openSaved(v.id),true));
   if(data.next_cursor)savedList.append(button('More saved views',async e=>{await listSaved(data.next_cursor);e?.target?.remove();},true));
   if(!data.items.length&&!before)savedList.append(el('p','muted','Save useful criteria or freeze selected result identities after searching.'));
  }catch(e){savedList.append(el('p','',e.message));}
 }
 form.addEventListener('submit',e=>{e.preventDefault();search();});await search();await listSaved();
}


async function loadNativeDiscovery(container,query,settings){
 const token=activeRequest,epoch=Symbol();container.discoveryEpoch=epoch;
 container.replaceChildren(el('h2','','Native source indexes'),el('p','muted','Open a source result, save an exact passage, then find that evidence in saved results to include it in a frozen selection. No native capture or generation is started.'));
 const current=()=>token===activeRequest&&container.discoveryEpoch===epoch;
 const groups=discoveryNativeGroups.filter(([key])=>settings.groups.includes(key));
 if(!groups.length){container.append(el('p','muted','Native source searches are not selected. Only saved Dreamer items are queried.'));return;}
 const omitted=discoveryNativeGroups.filter(([key])=>!settings.groups.includes(key)).map(([, ,title])=>title);
 if(omitted.length)container.append(el('p','muted','Not queried by this view: '+omitted.join(', ')+'.'));
 await Promise.all(groups.map(async([key,source,title,mode])=>{
  const p=el('details','hapa-panel'),heading=el('summary','',title+' · Searching…'),status=el('p','loading','Searching the native owner…'),rows=el('div','collection'),meta=el('div');p.append(heading);status.setAttribute('role','status');
  let cursor=null,watermark=null,busy=false;const kind=source==='photos-catalog'?settings.media_kind:'',level=settings.concept_level;
  const more=button('More '+title.toLowerCase(),()=>load(true),true);more.hidden=true;
  const restart=button('Search this source again',()=>load(false),true);restart.hidden=true;
  p.append(status);container.append(p);
  p.append(rows,meta,more,restart);
  async function load(append=false){
   if(busy||!current())return;busy=true;more.disabled=true;restart.disabled=true;
   const filter=p.querySelector('select');if(filter)filter.disabled=true;
   status.className='loading';status.textContent='Searching '+title.toLowerCase()+'…';heading.textContent=title+' · Searching…';
   if(!append){rows.replaceChildren();meta.replaceChildren();cursor=null;watermark=null;more.hidden=true;}
   try{
    const params=new URLSearchParams({source,q:query,limit:'12',media_kind:kind,mode,level,...settings.filters});
    if(append){params.set('after',cursor);params.set('watermark',watermark);}
    const r=await api('/v1/dreamer/discovery/native?'+params);if(!current())return;
    cursor=r.next_cursor;watermark=r.watermark;status.className='muted';heading.textContent=title+' · '+r.items.length+' matches on latest page'+(cursor!==null?' · More available':'')+(r.visibility.excluded.length?' · '+r.visibility.excluded.length+' source notices':'');
    status.textContent=r.mode+' · '+r.sort+'. '+r.items.length+' results on this page; '+r.visibility.excluded.length+' source notices on this page. '+r.scope;
    if(r.candidate_window)status.textContent+=' Candidate window: '+r.candidate_window.admitted_hits+' admitted hits, '+r.candidate_window.matching_hits+' match filters; '+r.candidate_window.unknown_dates_before_date_filter+' unknown selected dates. '+(r.candidate_window.has_later_native_candidates?'Later native candidates remain.':'End of native candidate stream.')+' '+r.date_meaning;
    for(const item of r.items){
     const row=el('div','hapa-card');row.append(badge(item.family),el('h3','',item.title),el('p','prose',item.excerpt),el('p','muted',item.time_basis),el('p','muted','Source time: '+date(item.source_time)+(item.recorded_time?' · Recorded: '+date(item.recorded_time):'')));
     if(item.capture_dates)row.append(el('p','muted','Capture: '+date(item.capture_time)+' · '+item.capture_dates.state),jsonDetails('Capture assertions and occurrence scope',item.capture_dates));
     row.append(button('Open source result',()=>{if(item.type==='native_concept')return semanticDetail(item.id);if(item.type==='native_message')return readNativeMessage(item.id);if(item.type==='native_media')return openMediaObservation(item.id);if(item.type==='native_volume')return nativeVolume(item.id);return openSecondBrainConversation(item.id);},true),jsonDetails('Exact identity and native attribution',item));rows.append(row);
    }
    if(!r.items.length)rows.append(el('p','muted',cursor!==null?'No accessible matches on this bounded page. Continue to inspect remaining candidates.':'No accessible matches on this page. This does not establish complete account or Photos coverage.'));
    meta.replaceChildren(jsonDetails('Source scope, watermarks and exclusions',{source:r.source,owner:r.owner,mode:r.mode,scope:r.scope,sort:r.sort,watermark:r.watermark,native_watermark:r.native_watermark,pagination:r.pagination,selection:r.selection,visibility:r.visibility,criteria:r.criteria,candidate_window:r.candidate_window,facets:r.facets,filter_meaning:r.filter_meaning,date_meaning:r.date_meaning}));
    more.hidden=cursor===null;restart.hidden=false;
   }catch(e){if(!current())return;heading.textContent=title+' · Unavailable';status.className='feedback error';status.textContent=title+' unavailable: '+e.message+' This is a source gap, not zero results. Earlier displayed results remain dated observations.';more.hidden=true;restart.hidden=false;}
   finally{busy=false;more.disabled=false;restart.disabled=false;if(filter)filter.disabled=false;}
  }
  await load();
 }));
}
