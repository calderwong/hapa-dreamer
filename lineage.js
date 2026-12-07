function lineageParams(t){return new URLSearchParams({kind:t.kind,id:t.id,...(t.kind==='record'?{revision:t.revision}:{})}).toString();}
function openLineageTarget(t){return t.kind==='record'?recordDetail(t):t.kind==='evidence'?evidenceDetail(t):t.kind==='run'?runDetail(t.id):render('cards');}
function lineageNotice(value){
 if(!value||value.state==='no_observed_change')return [];
 const meanings={unknown:'The available source check is incomplete. Whether this edition is affected by a change is not established.',unavailable:'A source needed to assess this edition is unavailable.',restricted:'A cited source has an access restriction. Inspect the owner rule and affected references.',needs_review:'Observed source or membership changes need review against this frozen edition.',reviewed_frozen_scope:'An attributed review found this edition valid for its frozen scope; it does not establish current source state.'};
 const n=el('div','attention');n.append(badge(value.state),el('p','',value.reason||meanings[value.state]||'Inspect the recorded source assessment for this edition.'),el('p','muted','The original edition and its citations remain unchanged.'));
 if(value.target)n.append(button('Inspect changes and exact lineage',()=>lineageDetail(value.target),true));
 else n.append(button('Open Changes & Lineage',()=>render('lineage'),true));return [n];
}
async function lineageSummary(container){
 try{const r=await api('/v1/dreamer/lineage?limit=1'),c=r.current_output_counts,p=panel('Changes that may affect existing work');
 p.append(el('p','',`${c.needs_review||0} current outputs need review · ${c.reviewed_frozen_scope||0} reviewed for their frozen scope · ${(c.unknown||0)+(c.unavailable||0)+(c.restricted||0)} need source reconciliation`),el('p','muted','Current authored heads, runs and queue items; shared evidence is not independent support. Newer material does not make historical content false.'),button('Inspect changes & lineage',()=>render('lineage'),true));container.append(p);
 }catch(e){container.append(empty('Change-impact audit unavailable',e.message));}
}
async function loadLineage(container){
 const r=await api('/v1/dreamer/lineage'),p=panel('Keep history. Make consequences visible.');
 p.append(el('p','prose','Compare saved source observations and exact authored editions. Changes propagate through narrative membership, Card sets, research, deliveries and queues. Review a frozen result, follow both versions, or create a corrected edition without rewriting its history.'),el('p','muted',r.coverage.basis),jsonDetails('Audit coverage and limits',r.coverage));container.append(p);
 const grid=el('div','grid');for(const [label,state] of [['Current outputs needing review','needs_review'],['Reviewed for frozen scope','reviewed_frozen_scope'],['Unavailable source observations','unavailable'],['Unknown coverage','unknown']])grid.append(readout(label,r.current_output_counts[state]||0,'Current authored heads, runs and queue items'));container.append(grid);
 const status=el('p','muted');status.setAttribute('role','status');const observe=button('Record impact observation',async()=>{observe.disabled=true;status.textContent='Recording the exact change-impact metadata…';try{const result=await api('/v1/dreamer/lineage/observe',{},crypto.randomUUID());status.textContent=result.state==='unchanged'?'The same impact is already recorded; no duplicate event was appended.':'Impact observation saved with exact output identities.';}catch(e){status.textContent=e.message;}finally{observe.disabled=false;}});container.append(observe,status);
 const list=panel('Affected outputs and evidence'),rows=el('div');list.append(rows);container.append(list);let cursor=r.next_cursor,mark=r.watermark;
 function append(items){for(const item of items){const row=el('article','source-row');row.append(badge(item.state),el('h3','',item.label),el('p','muted',item.target.kind+' · '+item.target.id+(item.target.revision?' · edition '+item.target.revision:'')+' · '+item.causes.length+' distinct causes'),button('Inspect impact & sources',()=>lineageDetail(item.target),true));if(item.visibility)row.append(el('p','attention',item.visibility.reason));rows.append(row);}}
 append(r.items);if(!r.items.length)rows.append(empty('No observed impact in this scope','This does not prove that unrefreshed or unregistered native sources have not changed.'));
 const more=button('Load more affected identities',async()=>{more.disabled=true;status.textContent='Loading the next page from the same observed scope…';try{const next=await api('/v1/dreamer/lineage?'+new URLSearchParams({after:cursor,watermark:mark}));append(next.items);cursor=next.next_cursor;more.hidden=cursor===null;status.textContent='Page loaded.';}catch(e){status.textContent=e.message+' Refresh this view to start a new consistent audit.';}finally{more.disabled=false;}},true);more.hidden=cursor===null;list.append(more);
 const history=await api('/v1/dreamer/lineage/history'),h=panel('Observation & review history'),events=el('div');let before=history.next_before;
 function appendHistory(items){for(const item of items)events.append(el('p','',date(item.at)+' · '+(item.decision?item.decision.replaceAll('_',' '):'Impact observation · '+item.affected_outputs+' affected outputs')),button('Inspect saved event '+item.seq,()=>lineageEvent(item.seq),true));}
 appendHistory(history.items);if(!history.items.length)events.append(el('p','','No observations or reviews have been recorded.'));
 const older=button('Load earlier history',async()=>{older.disabled=true;try{const next=await api('/v1/dreamer/lineage/history?before='+before);appendHistory(next.items);before=next.next_before;older.hidden=before===null;}catch(e){status.textContent=e.message;}finally{older.disabled=false;}},true);older.hidden=before===null;h.append(events,older,el('p','muted',history.scope));container.append(h);
}
async function lineageEvent(seq){
 try{const event=await api('/v1/dreamer/lineage/event?seq='+seq),p=event.payload,nodes=[el('p','muted',date(event.at)+' · event '+seq+' · '+event.type)];
 if(event.visibility)nodes.push(el('p','attention',event.visibility.reason));
 if(p.target){nodes.push(badge(p.decision));if(p.author)nodes.push(el('p','','Reviewer: '+p.author));if(p.reason)nodes.push(el('p','prose',p.reason));nodes.push(button('Inspect current impact for the exact historical target',()=>lineageDetail(p.target),true));}
 else{nodes.push(el('p','',p.affected.length+' affected output identities in this saved observation.'));for(const item of p.affected)nodes.push(button(item.target.id+' · '+item.state,()=>lineageDetail(item.target),true));}
 nodes.push(jsonDetails('Exact saved event',event));showDetail('Saved lineage history',nodes,'Append-only event');
 }catch(e){note(e.message,true);}
}
async function lineageDetail(t){
 try{const n=await api('/v1/dreamer/lineage/detail?'+lineageParams(t)),nodes=[badge(n.state),el('p','muted','The original payload is retained. This audit compares observed revisions; it does not declare historical claims false.')];
 if(n.visibility)nodes.push(el('p','attention',n.visibility.reason),button('Inspect restriction rules',()=>render('visibility'),true));else nodes.push(button(t.kind==='queue'?'Open Card queue':'Open exact frozen content',()=>openLineageTarget(t),true));
 for(const c of n.causes){const p=panel(c.code.replaceAll('_',' '));p.append(el('p','prose',c.reason));if(c.origin)p.append(button('Inspect original change source',()=>lineageDetail(c.origin),true));for(const current of c.replacement||[])p.append(button('Open newer '+current.kind+(current.revision?' · edition '+current.revision:''),()=>openLineageTarget(current),true));nodes.push(p);}
 if(!n.causes.length)nodes.push(el('p','','No observed change in the inspected dependency graph.'));
 if(n.review)nodes.push(jsonDetails('Review for this exact impact',n.review));
 if(n.causes.length&&!n.visibility)nodes.push(button('Record review or defer',()=>lineageReviewForm(n)));
 const deps=panel('Frozen dependencies');for(const dep of n.dependencies)if(dep.target)deps.append(button(dep.target.kind+' · '+dep.target.id+(dep.target.revision?' · '+dep.target.revision:''),()=>lineageDetail(dep.target),true));nodes.push(deps);
 const descendants=panel('Downstream dependencies');for(const dep of n.affected_descendants)descendants.append(button(dep.target.kind+' · '+dep.target.id+' · '+dep.state,()=>lineageDetail(dep.target),true));descendants.append(jsonDetails('Descendant coverage',n.descendant_scope));nodes.push(descendants,jsonDetails('Exact impact, review and coverage',n));showDetail(n.label,nodes,'Changes & lineage');
 }catch(e){note(e.message,true);}
}
function lineageReviewForm(n){
 const form=el('form'),author=field('author','Reviewer'),reason=field('reason','Why this assessment applies to the frozen scope','textarea'),label=el('label','','Review decision'),select=el('select');select.name='decision';
 for(const [value,text] of [['needs_revision','Needs a new edition'],['deferred','Defer with explanation'],['valid_for_frozen_scope','Still valid for its frozen historical scope']]){const o=el('option','',text);o.value=value;select.append(o);}label.append(select);
 const status=el('p','muted','This review cannot remove source restrictions, replace evidence, change native owner records or automatically clear descendants.');status.setAttribute('role','status');const save=el('button','hapa-btn','Save attributed review');save.type='submit';form.append(author,label,reason,status,save);showDetail('Review this exact observed change',[form],n.label);
 form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;status.textContent='Checking the impact revision and saving your review…';try{const f=new FormData(form);await api('/v1/dreamer/lineage/review',{target:n.target,impact_digest:n.impact_digest,author:f.get('author'),decision:f.get('decision'),reason:f.get('reason')},crypto.randomUUID());await lineageDetail(n.target);}catch(err){status.textContent=err.message+' Your assessment remains in this form.';}finally{save.disabled=false;}});
}
