'use strict';
let flowRefreshTimer;
const flowStateLabel=s=>({accepted:'Saved for scope',pending:'Pending',held:'Held',not_requested:'Outside this cycle'}[s]||s);
const flowCategory=s=>({0:['protocol','Turns'],7:['media','Media'],1:['lore','History'],2:['node','Repositories'],8:['node','Truth'],3:['knowledge','Knowledge'],4:['knowledge','Research'],5:['work','Work'],9:['lore','Lore'],10:['lore','Cards'],11:['protocol','Dashboard'],6:['protocol','Context']}[s]);
// Local line illustrations: paired text supplies meaning and accessible names.
const dreamerIconPaths={
 turns:'M4 3h16v12H9l-5 5V3 M8 7h8 M8 11h5',
 media:'M3 4h18v16H3V4 M3 16l6-6 5 5 3-3 4 4 M16 8h.01',
 history:'M3 5c3-1 6-1 9 1 3-2 6-2 9-1v15c-3-1-6-1-9 1-3-2-6-2-9-1V5 M12 6v15',
 repository:'M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 3l-4 18',
 truth:'M12 3l8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3 M8 12l3 3 5-6',
 story:'M10 4a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M2 19a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M18 19a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M11 6L5 17 M13 6l6 11 M6 19h12',
 research:'M17 10a7 7 0 1 0-14 0 7 7 0 1 0 14 0 M15 15l6 6 M7 10h6 M10 7v6',
 work:'M3 4h18v17H3V4 M9 4v17 M15 4v17 M5 8h2 M11 8h2 M17 8h2 M5 12h2 M11 12h2',
 lore:'M4 3h16v18H4V3 M8 3v18 M11 7h5 M11 11h5 M11 15h3',
 cards:'M6 3h15v17H6V3 M3 7v15h14 M13.5 7l3 4-3 4-3-4 3-4',
 dashboard:'M3 3h18v14H3V3 M8 21h8 M12 17v4 M7 13V9 M12 13V6 M17 13v-3',
 context:'M4 3h10l5 5v6 M14 3v5h5 M4 3v18h7 M8 8h2 M8 12h5 M13 18h8 M18 15l3 3-3 3',
 input:'M4 4h16v16H4V4 M12 3v11 M8 10l4 4 4-4 M7 17h10',
 output:'M4 10v10h16V10 M12 15V3 M8 7l4-4 4 4',
 person:'M16 7a4 4 0 1 0-8 0 4 4 0 1 0 8 0 M4 21v-2a8 8 0 0 1 16 0v2',
 limit:'M12 3L2 21h20L12 3 M12 9v5 M12 17h.01',
 purpose:'M21 12a9 9 0 1 0-18 0 9 9 0 1 0 18 0 M17 12a5 5 0 1 0-10 0 5 5 0 1 0 10 0 M12 12h.01',
 steps:'M3 5h2v2H3V5 M9 6h12 M3 11h2v2H3v-2 M9 12h12 M3 17h2v2H3v-2 M9 18h12',
 example:'M8 16c0-3-3-3-3-7a7 7 0 0 1 14 0c0 4-3 4-3 7H8 M8 19h8 M10 22h4',
 complete:'M4 3h16v18H4V3 M8 12l3 3 5-6',
 arrow:'M3 12h18 M15 6l6 6-6 6',
 cycle:'M20 8a8 8 0 0 0-14-3L3 8 M3 3v5h5 M4 16a8 8 0 0 0 14 3l3-3 M21 21v-5h-5'
};
const dreamerStepIcon=s=>({0:'turns',7:'media',1:'history',2:'repository',8:'truth',3:'story',4:'research',5:'work',9:'lore',10:'cards',11:'dashboard',6:'context'}[s]);
function dreamerFlowIcon(name){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
 for(const [k,v] of Object.entries({viewBox:'0 0 24 24',class:'dreamer-flow-icon','aria-hidden':'true',focusable:'false',fill:'none',stroke:'currentColor','stroke-width':'1.6','stroke-linecap':'round','stroke-linejoin':'round'}))svg.setAttribute(k,v);
 path.setAttribute('d',dreamerIconPaths[name]||dreamerIconPaths.steps);svg.append(path);return svg;
}
function dreamerFlowHeading(text,icon){const h=el('h3','flow-illustrated-heading');h.append(dreamerFlowIcon(icon),el('span','',text));return h;}
const dreamerTransformLabels={
 0:['Captured chats','Find useful ideas','Reviewed candidates'],7:['Photos & videos','Preserve & index','Searchable media'],
 1:['Turns & Chapters','Compare with goals','History review'],2:['Code & documentation','Inspect implementation','Repository findings'],
 8:['Prior views & findings','Compare claims','Updated Truth view'],3:['History & Truth','Connect ideas','Questions & story graph'],
 4:['Open questions','Investigate evidence','Research findings'],5:['Boards & findings','Review priorities','Proposed next work'],
 9:['Turns, media & lessons','Write & organize','Narrative & Lore'],10:['Reviewed designs','Queue → generate','Artwork & run history'],
 11:['Saved results & counts','Update & explain','Searchable dashboard'],6:['Cycle results','Summarize & link','Next-reader briefing']
};
function dreamerTransformation(step){
 const figure=el('figure','capability-transformation');figure.append(el('figcaption','','At a glance · what this capability connects'));
 const stages=el('ol','transformation-stages'),labels=dreamerTransformLabels[step.step];
 labels.forEach((text,i)=>{const item=el('li','transformation-stage');item.append(dreamerFlowIcon(['input',dreamerStepIcon(step.step),'output'][i]),el('span','micro',['Source material','Work to perform','Intended result'][i]),el('strong','',text));stages.append(item);});
 figure.append(stages);return figure;
}
function dreamerCounterValue(m){return m?.value===null||m?.value===undefined?'Unknown':mNumber(m.value,m.unit);}
function dreamerCounterDate(m){return 'Read '+date(m.observed_at)+(m.source_at?' · Source dated '+date(m.source_at):'');}
function dreamerMetricCards(step){
 const section=el('section','flow-step-metrics');section.dataset.flowStep=step.step;section.dataset.counterSignature=JSON.stringify((step.metrics||[]).map(({observed_at,...m})=>m));
 section.append(dreamerFlowHeading('Known inventory · all dates','dashboard'),el('p','muted','These counts describe the named collections, not work created by this step or this selected cycle. Source scope and measurement dates are shown below.'));
 const grid=el('div','flow-counter-grid');
 for(const m of step.metrics||[]){const box=el('article','flow-counter');box.dataset.counterKey=m.key;box.append(el('strong','flow-counter-value',dreamerCounterValue(m)),el('h4','',m.label));
 if(m.state!=='measured')box.append(badge(({last_good:'Refresh failed · last good value',partial:'Partial measurement',older:'Older measurement',unavailable:'Not measured'}[m.state]||m.state)));
 box.append(el('p','muted',m.source),el('p','flow-counter-date',dreamerCounterDate(m)));
 const scope=el('div');scope.append(el('p','',m.scope));if(m.error)scope.append(el('p','attention',m.error));box.append(fold('What this counts',scope));
 if(m.group)box.append(button('Explore '+m.label.toLowerCase(),()=>{metricSelection=m.group;$('#detail').close();render('overview');},true));grid.append(box);}
 section.append(grid);return section;
}
function flowDetail(step,data){
 const [tone,category]=flowCategory(step.step),hero=el('div','capability-lead');
 hero.append(dreamerFlowIcon(dreamerStepIcon(step.step)),el('p','micro',category+' · Execution '+step.order+' of 12 · Requirement R'+step.step),el('p','capability-summary',step.work));
 const grid=el('div','capability-grid');
 for(const [label,text,kind] of [['01 · Inputs',step.inputs,'input'],['02 · Outputs',step.outputs,'output'],['03 · Who starts the work',step.notes.actor,'mode'],['04 · Current limits',step.limits,'boundary']]){
  const section=el('section','capability-block '+kind);section.append(dreamerFlowHeading(label,{input:'input',output:'output',mode:'person',boundary:'limit'}[kind]),el('p','',text));grid.append(section);
 }
 const explanation=el('section','capability-explanation');explanation.append(dreamerFlowHeading('Why this step exists','purpose'),el('p','',step.notes.why));
 const walkthrough=el('section','capability-explanation');walkthrough.append(dreamerFlowHeading('What happens, step by step','steps'));const steps=el('ol','capability-walkthrough');for(const text of step.notes.walkthrough)steps.append(el('li','',text));walkthrough.append(steps);
 const example=el('section','capability-example');example.append(dreamerFlowHeading('Illustrative example · not a report of this cycle','example'),el('p','',step.notes.example));
 const result=el('section','capability-explanation');result.append(dreamerFlowHeading('How to tell what was actually completed','complete'),el('p','',step.notes.complete),dreamerFlowHeading('Where the result goes next','arrow'),el('p','',step.notes.next));
 const items=[hero,dreamerMetricCards(step),dreamerTransformation(step),explanation,grid,walkthrough,example,result],x=step.execution;
 if(x){const execution=el('section','capability-run');execution.append(dreamerFlowHeading('Selected cycle','cycle'),badge(flowStateLabel(x.state)),el('p','',cycleActionLabels[x.action]||x.action),el('p','muted','Last stage change: '+date(x.updated_at)),el('p','','Depends on: '+(x.depends_on.map(s=>'R'+s+' '+data.steps.find(n=>n.step===s).title).join('; ')||'No explicit stage dependencies.')));
 if(x.state==='pending')execution.append(el('p','',x.dependencies_ready?'Dependencies satisfied. Advancing still requires the cycle’s current controls and any authored inputs.':'Waiting for the listed dependencies.'));
 if(x.reason)execution.append(el('p','attention',typeof x.reason==='string'?x.reason:JSON.stringify(x.reason)));
 if(x.no_progress)execution.append(el('p','attention','The owner result has not advanced. Existing outputs are retained.'));
 execution.append(el('h3','',x.outputs.length+' linked outputs'));
 const outputs=el('div','capability-output-links');for(const o of x.outputs){if(o.type==='record')outputs.append(button('Read '+(o.kind||'output')+' · '+o.id,()=>recordDetail(o),true));else if(o.type==='run')outputs.append(button('Open linked run · '+o.id,()=>runDetail(o.id),true));}
 execution.append(outputs,button('Open cycle, controls & full history',()=>runDetail(data.run.id),true));items.push(execution);}
 if(!x)items.push(el('p','muted','You are reading a capability explanation. Select a saved cycle on the flow page to inspect its actual actions, outputs and unfinished work.'));
 const actions=el('div','capability-actions');actions.append(button('Open '+step.title,()=>{$('#detail').close();render(step.route);}));items.push(actions);showDetail(step.title,items,'Dreamer capability · '+category);$('#detail').dataset.tone=tone;
}
function dreamerExecutionDiagram(data,dependencies){
 const NS='http://www.w3.org/2000/svg',svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 1050 1050');svg.setAttribute('role','group');svg.setAttribute('aria-label',dependencies?'Saved cycle dependencies':'Dreamer execution order');
 const make=(name,attrs,text)=>{const n=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n;};
 const defs=make('defs',{}),marker=make('marker',{id:'flow-arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:7,markerHeight:7,orient:'auto-start-reverse'});marker.append(make('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'currentColor'}));defs.append(marker);svg.append(defs);
 const coords=new Map(data.steps.map((s,i)=>{const row=Math.floor(i/3),col=row%2?2-i%3:i%3;return [s.step,{x:25+col*350,y:20+row*260}];}));
 const edges=dependencies?data.edges:data.steps.slice(1).map((s,i)=>({from:data.steps[i].step,to:s.step,kind:'order'}));
 for(const e of edges){const a=coords.get(e.from),b=coords.get(e.to);let d;if(a.y===b.y){const right=b.x>a.x;d=`M ${a.x+(right?300:0)} ${a.y+115} L ${b.x+(right?0:300)} ${b.y+115}`;}else if(a.x===b.x){d=`M ${a.x+150} ${a.y+230} L ${b.x+150} ${b.y}`;}else{d=`M ${a.x+150} ${a.y+230} C ${a.x+150} ${a.y+245}, ${b.x+150} ${b.y-25}, ${b.x+150} ${b.y}`;}
 svg.append(make('path',{d,class:'flow-edge '+(e.kind==='handoff'?'handoff':''),'marker-end':'url(#flow-arrow)'}));}
 for(const s of data.steps){const [tone,category]=flowCategory(s.step),pos=coords.get(s.step),state=s.execution?.state||'capability',g=make('g',{transform:`translate(${pos.x} ${pos.y})`,class:'execution-node '+state,'data-tone':tone,role:'button',tabindex:0,'aria-label':s.order+'. '+s.title+' · '+(s.execution?flowStateLabel(state):s.mode)});g.append(make('rect',{width:300,height:230,rx:8}),make('text',{x:16,y:25,class:'flow-number'},String(s.order).padStart(2,'0')+'  /  R'+s.step+' · '+category),make('text',{x:16,y:53,class:'flow-title'},s.title),make('text',{x:16,y:81,class:'flow-label'},s.execution?flowStateLabel(state):s.notes.chart),make('text',{x:16,y:104,class:'flow-label'},s.execution?(cycleActionLabels[s.execution.action]||s.execution.action).slice(0,39):s.notes.actor));
 const icon=dreamerFlowIcon(dreamerStepIcon(s.step));icon.setAttribute('x',264);icon.setAttribute('y',10);icon.setAttribute('width',26);icon.setAttribute('height',26);g.append(icon);
 const metrics=s.metrics||[],primary=metrics[0];
 g.append(make('line',{x1:16,x2:284,y1:115,y2:115,class:'flow-counter-rule'}),make('text',{x:16,y:143,class:'flow-counter-main'},dreamerCounterValue(primary)),make('text',{x:16,y:161,class:'flow-counter-label'},primary?.label||'Not measured'));
 metrics.slice(1,3).forEach((m,i)=>{const x=16+i*144;g.append(make('text',{x,y:190,class:'flow-counter-secondary'},dreamerCounterValue(m)));const words=m.label.split(' ');let lines=[''];for(const word of words){if((lines.at(-1)+' '+word).trim().length>21&&lines.at(-1))lines.push(word);else lines[lines.length-1]=(lines.at(-1)+' '+word).trim();}lines.forEach((line,j)=>g.append(make('text',{x,y:207+j*14,class:'flow-counter-label'},line)));});
 if(primary&&primary.state!=='measured')g.append(make('text',{x:284,y:140,'text-anchor':'end',class:'flow-counter-label'},({last_good:'Last good',partial:'Partial',older:'Older',unavailable:'Not measured'}[primary.state]||primary.state)));
 const tip=make('title',{},metrics.map(m=>m.label+': '+dreamerCounterValue(m)+' · '+m.state+' · '+m.source).join('\n'));g.append(tip);
 g.setAttribute('aria-label',g.getAttribute('aria-label')+' · '+metrics.slice(0,3).map(m=>dreamerCounterValue(m)+' '+m.label).join('; '));
 g.addEventListener('click',()=>flowDetail(s,data));g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();flowDetail(s,data);}});svg.append(g);}
 const wrap=el('div','execution-diagram');wrap.append(svg);return wrap;
}
async function loadExecutionFlow(container){
 const token=activeRequest,top=panel('Start here · what is Dreamer?'),orientation=el('div','flow-orientation');top.append(orientation);
 const controls=el('div','flow-controls'),selector=el('select'),label=el('label','','Cycle to inspect'),state=el('p','muted'),body=el('div');selector.setAttribute('aria-label','Cycle to inspect');const defaultOption=el('option','','Capability map · no cycle selected');defaultOption.value='';selector.append(defaultOption);label.append(selector);
 let after=0,selected='',data=null,dependencyMode=false,loading=false,lastPaint='';
 const more=button('Load more saved cycles',()=>refresh(true),true),reload=button('Refresh flow',()=>refresh(),true),mode=button('Show saved dependencies',()=>{dependencyMode=!dependencyMode;paint();},true);mode.disabled=true;
 controls.append(label,reload,more,mode,button('Prepare a dreaming cycle',openCycleEditor));top.append(controls,state);container.append(top,body);
 function backupCoveragePanel(pipelines){
  const box=panel('Source inventory & backup coverage');
  box.append(el('p','','How many Photos identities were found, how many have accepted backups, and what remains. Backup is separate from indexing, analysis and dreaming.'));
  const wrap=el('div','human-table-wrap'),table=el('table','hapa-table'),head=el('thead'),header=el('tr'),body=el('tbody');
  for(const label of ['Source','Known identities','Backed up','Backup gap','Source counted','Backups checked'])header.append(el('th','',label));
  head.append(header);table.append(head,body);wrap.append(table);
  const number=value=>value===null||value===undefined?'Unknown':value.toLocaleString();
  const date=value=>value?new Date(typeof value==='number'?value*1000:value).toLocaleString():'Not measured';
  for(const source of pipelines.backup_coverage){
   const row=el('tr'),name=el('td','',source.name);
   if(source.state!=='measured')name.append(el('p','muted',source.state==='stale'?'Last good reading · refresh unavailable':'Reading unavailable'));
   row.append(name,el('td','',number(source.known)),el('td','',number(source.backed_up)),el('td','',number(source.backup_gap)),el('td','',date(source.inventory_at)),el('td','',date(source.checked_at)));body.append(row);
   if(source.error)box.append(el('p','muted',source.name+': '+source.error));
  }
  box.append(wrap,el('p','muted','Backup receipts refresh every '+(pipelines.backup_coverage_refresh_seconds||60)+' seconds while viewed. Source totals change after a completed native census; later arrivals remain unknown until then. These counts are distinct Photos identities, not file copies or queue requests.'));
  return box;
 }
 function paint(){if(!data)return;orientation.replaceChildren(el('p','',data.introduction.about),el('p','',data.introduction.cycle),el('p','muted',data.introduction.reading));if(data.pipelines){if(data.pipelines.backup_coverage?.length)orientation.append(backupCoveragePanel(data.pipelines));const lanes=panel('Three independent processes');lanes.append(el('p','',data.pipelines.dream));for(const lane of data.pipelines.lanes){const counts=Object.entries(lane.counts).map(([k,v])=>k+': '+v.toLocaleString()).join(' · ');lanes.append(el('h3','',lane.id==='backup'?'1 · Backup originals':'2 · Local analysis'),el('p','',lane.purpose),el('p','muted',lane.state+' · '+(lane.total===null?'Queue not initialized':lane.total.toLocaleString()+(lane.id==='backup'?' native requests · ':' media items · ')+counts)));}lanes.append(el('h3','','3 · Dream from available results'),el('p','muted',data.pipelines.scope));orientation.append(lanes);}const detail=$('#detail .flow-step-metrics');if($('#detail').open&&detail){const step=data.steps.find(s=>String(s.step)===detail.dataset.flowStep);if(step){const signature=JSON.stringify(step.metrics.map(({observed_at,...m})=>m));if(signature===detail.dataset.counterSignature){[...detail.querySelectorAll('.flow-counter-date')].forEach((n,i)=>n.textContent=dreamerCounterDate(step.metrics[i]));}else{const focused=document.activeElement.closest('.flow-counter'),focusKey=focused?.dataset.counterKey,focusIndex=focused?[...focused.querySelectorAll('button,summary')].indexOf(document.activeElement):-1;const replacement=dreamerMetricCards(step),open=new Set([...detail.querySelectorAll('.flow-counter')].filter(n=>n.querySelector('details')?.open).map(n=>n.dataset.counterKey));for(const card of replacement.querySelectorAll('.flow-counter'))if(open.has(card.dataset.counterKey))card.querySelector('details').open=true;detail.replaceWith(replacement);if(focusKey&&focusIndex>=0){const card=[...replacement.querySelectorAll('.flow-counter')].find(n=>n.dataset.counterKey===focusKey);card?.querySelectorAll('button,summary')[focusIndex]?.focus({preventScroll:true});}}}}const signature=JSON.stringify([data.steps.map(s=>({...s,metrics:s.metrics?.map(({observed_at,...m})=>m)})),data.edges,data.run,dependencyMode]);if(signature===lastPaint)return;lastPaint=signature;mode.disabled=!data.run;mode.textContent=dependencyMode?'Show execution order':'Show saved dependencies';body.replaceChildren();
 const map=panel(dependencyMode?'Dependencies in this saved cycle':'Execution order · all twelve capabilities');map.append(el('p','muted',dependencyMode?'Arrows show saved prerequisites. Dashed arrows into Context mean pending actions must finish; held work can be described in the handoff. No arrow means no explicit dependency.':'Arrows show the default traversal order, not mandatory prerequisites or automatic execution. Independent selected steps can advance when their own dependencies are satisfied.'));
 if(data.run){map.append(el('p','execution-intro',data.run.purpose),badge(data.run.effective_state||data.run.status),el('p','muted','Cycle last changed '+date(data.run.updated_at)),button('Open this cycle and its outputs',()=>runDetail(data.run.id),true));if(data.run.visibility)map.append(el('p','attention',data.run.visibility.reason));if(data.run.stop_reason)map.append(el('p','attention',data.run.stop_reason));}
 const legend=el('div','flow-category-legend');for(const [tone,label] of [['protocol','Capture & coordination'],['media','Media'],['lore','History, Lore & Cards'],['node','Repositories & Truth'],['knowledge','Story & research'],['work','Work & priorities']]){const tag=el('span','category-key',label);tag.dataset.tone=tone;legend.append(tag);}map.append(el('p','flow-count-basis','Counters show known inventory across all dates. Dreamer-owned counts are labeled separately. Open a step for every counter, source scope and measurement date; these are not new items produced by the selected cycle.'),legend,dreamerExecutionDiagram(data,dependencyMode),el('p','muted',data.meaning));body.append(map);
 const guide=panel('What runs automatically — and what needs someone to act');guide.append(el('p','',data.introduction.automation),el('p','muted','Saved for scope = this cycle recorded its selected action; it may have reused an older result. Pending = the action is not finished. Held = work is waiting on a condition or another app. Outside this cycle = the capability was not selected. None of these labels alone is a claim of full ecosystem completion.'),fold('An example journey through the workflow',el('p','reading-text',data.introduction.example)),fold('Hapa terms in plain language',dataTable(['Term','Meaning'],data.glossary)));body.append(guide);
 const table=panel('Step-by-step reading guide');table.append(dataTable(['Order / requirement','Capability & work','Inputs → outputs','Execution'],data.steps.map(s=>{const a=el('div');a.append(button(s.title,()=>flowDetail(s,data),true),el('p','',s.notes.why),el('p','muted',s.work));const io=el('div');io.append(el('p','',s.inputs),el('p','','→ '+s.outputs));const status=el('div');status.append(el('p','',s.execution?flowStateLabel(s.execution.state):s.notes.actor),el('p','muted',s.limits));return[s.order+' / R'+s.step,a,io,status];})));body.append(table);
 const loop=panel('What continues between cycles');loop.append(el('p','','Enabled metadata measurements update the overview while Dreamer runs. Source checks run every five minutes; repository/file assessments use their six-hour cadence. New findings, research and work outcomes become evidence for the next selected cycle.'),el('p','muted','This flow view reads saved state every 15 seconds while open. It does not start capture, media processing, research, artwork or a new cycle. Those actions retain their existing controls.'),button('Open Dreaming controls & run history',()=>render('dreaming'),true));body.append(loop);}
 async function refresh(morePage=false){if(loading)return;loading=true;clearTimeout(flowRefreshTimer);state.textContent=data?'Checking for updated cycle results…':'Reading capability order and saved cycles…';reload.disabled=true;selector.disabled=true;try{
 const r=await api('/v1/dreamer/execution-flow?'+new URLSearchParams({run:selected,after:morePage?after:0,limit:30}));if(token!==activeRequest)return;data=r;for(const c of r.cycles){if([...selector.options].some(o=>o.value===c.id))continue;const o=el('option','',c.purpose+' · '+date(c.updated_at));o.value=c.id;selector.append(o);}if(morePage||selector.options.length<=31)after=r.next_after;more.hidden=after===null;state.textContent='Checked '+date(r.checked_at)+' · '+(selector.options.length-1)+' of '+r.total_cycles+' saved cycles listed · Updates every 15 seconds while open.';paint();
 }catch(e){state.textContent=(data?'Showing the last successful reading. ':'')+'Refresh failed: '+e.message;}finally{loading=false;reload.disabled=false;selector.disabled=false;if(token===activeRequest)flowRefreshTimer=setTimeout(()=>{if(page==='execution'&&!document.hidden)refresh();else if(page==='execution')flowRefreshTimer=setTimeout(()=>refresh(),15000);},15000);}}
 selector.onchange=()=>{selected=selector.value;dependencyMode=false;refresh();};await refresh();
}
