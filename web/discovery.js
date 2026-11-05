'use strict';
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
 return row;
}
async function loadDiscovery(container,initial={}){
 const form=el('form','toolbar');const controls={};
 for(const [key,label,type] of [['q','Literal phrase','search'],['kind','Record / evidence kind','text'],['source','Source owner','text'],['state','Recorded state','text'],['from','From UTC day','date'],['to','Through UTC day','date']]){
  const l=el('label','',label),input=el('input');input.type=type;input.value=initial[key]||'';input.name=key;l.append(input);controls[key]=input;form.append(l);
 }
 for(const [key,label,options] of [['type','Result type',[['','All saved types'],['evidence','Evidence'],['record','Authored records'],['run','Runs'],['queue','Card queue']]],['date_kind','Date meaning',[['saved_time','Saved / updated time'],['source_time','Original source time']]],['sort','Order',[['newest','Newest known date'],['oldest','Oldest known date'],['title','Title']]]]){
  const l=el('label','',label),select=el('select');select.name=key;for(const [value,text] of options){const o=el('option','',text);o.value=value;select.append(o);}if(initial[key])select.value=initial[key];l.append(select);controls[key]=select;form.append(l);
 }
 const submit=el('button','hapa-btn','Search saved ecosystem');submit.type='submit';form.append(submit);
 const links=el('div','tags');links.append(button('Search full native discussions',()=>render('discussions'),true),button('Browse native Library',()=>render('library'),true));
 const status=el('p','muted'),results=el('div','collection'),savedList=panel('Saved queries & frozen selections');
 const saveQuery=button('Save these criteria',()=>saveView('query'),true),freeze=button('Freeze selected results',()=>saveView('cohort'),true),more=button('Load next page',()=>search(true),true);more.hidden=true;
 const selectionCount=el('span','muted','0 selected'),actions=el('div','tags');actions.append(saveQuery,freeze,selectionCount);
 container.append(form,links,el('p','muted','Searches current saved projections and authored outputs. Full native indexes use the linked readers. Unknown dates stay unknown; source time applies only to evidence.'),status,actions,results,more,savedList);
 let report=null,cursor=null,busy=false,serial=0;const selected=new Map();
 const query=()=>Object.fromEntries(Object.entries(controls).map(([key,input])=>[key,input.value]));
 const count=()=>{selectionCount.textContent=selected.size+' / 100 selected';freeze.disabled=busy||!selected.size;};
 function setBusy(value){busy=value;submit.disabled=value;saveQuery.disabled=value||!report;more.disabled=value;count();}
 async function search(append=false){
  if(busy)return;setBusy(true);const request=++serial,token=activeRequest;status.textContent='Reading current saved results and access rules…';
  if(!append){report=null;selected.clear();results.replaceChildren();cursor=null;more.hidden=true;}
  try{
   const params=new URLSearchParams(query());params.set('limit','30');if(append){params.set('after',cursor);params.set('watermark',report.watermark);}
   const next=await api('/v1/dreamer/discovery?'+params);if(request!==serial||token!==activeRequest)return;
   report=next;cursor=next.next_cursor;more.hidden=cursor===null;
   status.textContent=next.total+' matching accessible results · '+next.coverage.inspected+' inspected · '+next.coverage.excluded.length+' unavailable/restricted · '+next.unknown_dates_before_date_filter+' unknown dates before date filtering';
   for(const item of next.items){const row=discoveryCard(item),label=el('label','','Include in frozen selection'),check=el('input');check.type='checkbox';check.setAttribute('aria-label','Select '+item.title);const key=JSON.stringify(discoveryRef(item));check.checked=selected.has(key);check.addEventListener('change',()=>{if(check.checked&&selected.size>=100){check.checked=false;note('A frozen selection holds at most 100 identities.',true);return;}if(check.checked)selected.set(key,discoveryRef(item));else selected.delete(key);count();});label.prepend(check);row.prepend(label);results.append(row);}
   if(!append){
    if(!next.items.length)results.append(empty('No matching accessible saved results','Change the criteria or use a native reader. An empty match does not mean the ecosystem has no source material.'));
    results.append(jsonDetails('Coverage, hidden-result reasons, facets and exact watermarks',{coverage:next.coverage,facets:next.facets,ranking:next.ranking,date_meaning:next.date_meaning,watermark:next.watermark}));
    for(const key of ['kind','source','state']){const id='discovery-'+key;let list=document.getElementById(id);if(list)list.remove();list=el('datalist');list.id=id;for(const value of next.facets[key]){const o=el('option');o.value=value;list.append(o);}controls[key].setAttribute('list',id);form.append(list);}
   }
  }catch(e){status.textContent=e.message;more.hidden=true;if(!append)results.replaceChildren(empty('Search unavailable',e.message));}
  finally{setBusy(false);}
 }
 async function saveView(mode){
  if(!report||busy)return;
  if(JSON.stringify(query())!==JSON.stringify(report.criteria)){
   // Compare keys without relying on the server's canonical object order.
   if(Object.keys(query()).some(k=>query()[k]!==report.criteria[k])){note('Run the changed criteria before saving.',true);return;}
  }
  const titleField=field('title',mode==='query'?'Name this saved query':'Name this frozen selection'),authorField=field('author','Saved by','text','Calder');
  const feedback=el('p','muted');const key=crypto.randomUUID();let frozenPayload=null;
  const save=button('Save '+(mode==='query'?'query':'selection'),async()=>{
   save.disabled=true;feedback.textContent='Saving exact criteria and references…';
   if(!frozenPayload)frozenPayload={mode,title:titleField.querySelector('input').value,author:authorField.querySelector('input').value,criteria:report.criteria,...(mode==='cohort'?{watermark:report.watermark,members:[...selected.values()]}:{})};
   try{const result=await api('/v1/dreamer/discovery/save',frozenPayload,key);feedback.textContent='Saved. '+(mode==='query'?'Reopening reruns these criteria on current observations.':'Membership is frozen; current access still applies.');save.remove();await listSaved();await openSaved(result.id);}
   catch(e){feedback.textContent=e.message+' The same saved request can be retried without creating a duplicate.';save.disabled=false;}
  });
  showDetail(mode==='query'?'Save a reusable query':'Freeze selected identities',[titleField,authorField,el('p','',mode==='query'?'Stores filters, not today’s results.':'Stores '+selected.size+' exact identities and commitments. Later editions are not silently substituted.'),save,feedback],'Private discovery');
 }
 async function openSaved(id){
  try{const v=await api('/v1/dreamer/discovery/detail?id='+encodeURIComponent(id));
   const nodes=[badge(v.mode==='query'?'Reusable criteria':'Frozen membership'),el('p','muted',v.author+' · '+date(v.saved_at))];
   if(v.mode==='query')nodes.push(button('Run against current observations',async()=>{$('#detail').close();for(const [k,value] of Object.entries(v.criteria))controls[k].value=value;await search();}));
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
