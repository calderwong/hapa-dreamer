'use strict';
// One shared renderer for node references in every page and reader. Original
// source prose stays intact; current observations are separate, labeled controls.
const nodeStatusRegistry={items:[],paths:new Map(),aliases:new Map(),matcher:null,watermark:'',error:null,enabled:false,pausedReason:null};
function nodeStatusFor(n){
 const row=nodeStatusRegistry.paths.get(n.path)||{...n,facets:{github:{label:'Not checked',state:'unknown'},sync:{label:'Not compared',state:'unknown'},docs:{label:'Loading',state:'unknown'},protocol:{label:'Loading',state:'unknown'}}};return nodeStatusStrip([row]);
}
function nodeStatusForBoard(board){
 const host=el('span','node-board-status');host.dataset.nodeBoard=board;host.dataset.nodeStatusIgnore='true';nodeStatusPaintBoard(host);return host;
}
function nodeStatusPaintBoard(host){
 const items=nodeStatusRegistry.items.filter(n=>(n.board_ids||[]).includes(host.dataset.nodeBoard));
 if(!items.length){host.replaceChildren(el('span','muted',nodeStatusRegistry.watermark?'No repository mapping recorded':'Loading linked repositories…'));return;}
 host.replaceChildren(...items.map(n=>{const row=el('span','node-board-status-row');row.append(el('strong','node-status-name',n.name),nodeStatusStrip([n]));return row;}));
}
function nodeStatusDocsLabel(n){
 const d=n.assessment?.sections?.Documentation;
 if(!d)return n.facets.docs.label;
 return (d.found===d.total?'Coverage present':d.found?'Partial':'Not established')+' · '+d.found+'/'+d.total;
}
function nodeStatusStrip(items){
 const host=el('span','node-status-strip');host.dataset.nodePaths=JSON.stringify(items.map(n=>n.path));host.dataset.nodeStatusIgnore='true';nodeStatusPaint(host,items);return host;
}
function nodeStatusPaint(host,items){
 const current=items.map(n=>nodeStatusRegistry.paths.get(n.path)||n),n=current[0];
 const b=button('',()=>nodeStatusDetail(current),true);b.className='node-status-button';
 b.setAttribute('aria-label','Node status for '+n.name+(current.length>1?' · choose among '+current.length+' locations':''));
 if(current.length>1){b.append(el('span','node-status-chip','◈ '+n.name+' · '+current.length+' locations · choose'));}
 else{
  const p=n.probe||{},f=n.facets;
  const sync=p.dirty?(p.sync==='current'?'Uncommitted changes':f.sync.label+' + local edits'):f.sync.label;
  for(const [key,label,icon] of [['github','GitHub','⑂'],['sync','Sync','⇅'],['docs','Docs','▤'],['protocol','Protocol','◇']]){
   const chip=el('span','node-status-chip');chip.dataset.state=key==='sync'&&p.dirty?'behind':f[key].state;chip.append(el('span','node-status-key',icon+' '+label),el('strong','',key==='sync'?sync:key==='docs'?nodeStatusDocsLabel(n):f[key].label));b.append(chip);
  }
  if(!nodeStatusRegistry.enabled||n.stale||nodeStatusRegistry.error)b.append(el('span','node-status-stale',!nodeStatusRegistry.enabled?'Checks paused':nodeStatusRegistry.error?'Status refresh failed':'Check due'));
 }
 b.title=n.name+' · '+(n.checked_at?'Repository checked '+date(n.checked_at):'Repository check queued')+' · Open for branch, local edits, documentation and compliance details';host.replaceChildren(...(host.dataset.showNodeName&&current.length===1?[el('span','node-status-name',n.name),b]:[b]));
}
function nodeStatusDetail(items){
 if(items.length>1){const choice=el('div');choice.dataset.nodeStatusIgnore='true';choice.append(el('p','','This name refers to several inventoried checkouts. Choose the location you mean; their GitHub and local changes can differ.'),dataTable(['Node','Exact location','Open status'],items.map(n=>[n.name,n.path||'Unresolved',button('Inspect this location',()=>nodeStatusDetail([n]),true)])));showDetail('Choose the exact node location',[choice],'Separate checkouts · separate status');return;}
 const content=[],info=el('p','muted',nodeStatusRegistry.enabled?'Current node status · updates every 15 seconds here. GitHub/local checks rotate through every inventoried location; each is due again after 30 minutes. Documentation and protocol checks refresh on the existing six-hour source scan.':'Repository checks are paused. '+(nodeStatusRegistry.pausedReason||'Measurements are paused.')+' Saved results remain readable; their dates are shown below.');content.push(info);
 for(const n of items){
  const section=panel(n.name);section.dataset.nodeStatusIgnore='true';const body=el('div');body.dataset.nodeStatusDetail=n.path||'';section.append(body);content.push(section);
 }
 showDetail(items.length>1?'Choose the exact node location':items[0].name+' · status',content,'Repository · documentation · protocol');
 nodeStatusUpdateDetails();
}
function nodeStatusUpdateDetails(){
 for(const box of document.querySelectorAll('[data-node-status-detail]')){
  const n=nodeStatusRegistry.paths.get(box.dataset.nodeStatusDetail);if(!n)continue;
  const p=n.probe||{},a=n.assessment,parts=[el('p','ecosystem-path',n.path),nodeStatusStrip([n])];
  const gh=p.selected_remote;
  parts.push(dataTable(['Question','What we know'],[
   ['Is this repository on GitHub?',p.github==='yes'?'Yes — directly read from GitHub.':p.github==='unlinked'?'No GitHub remote is configured for this exact location. This does not rule out an unlinked copy elsewhere.':p.error||'Waiting for its repository check.'],
   ['Is GitHub current?',p.sync_label||'Not compared yet.'],
   ['Which branch?',(p.branch||'No current branch established')+(p.remote_branch?' → '+p.remote_branch:'')+(gh?' on '+gh.name:'')+(p.comparison_basis?' · '+p.comparison_basis:'')],
   ['Local files still to publish',p.dirty===true?'Yes · '+p.changed_entries+' changed file/directory entries, including untracked directories. Submodule internals are excluded.':p.dirty===false?'No working-tree changes found (submodule internals excluded).':'Not established.'],
   ['Documentation',a?.documentation_state|| (n.readme?'README present; documentation completeness not assessed.':'Not yet assessed.')],
   ['Documentation size',(n.documents==null?'Not measured':n.documents.toLocaleString()+' files')+' · '+(n.documentation_words==null?'word count unknown':n.documentation_words.toLocaleString()+' words')],
   ['Hapa protocol compliance',a?a.protocol_state+'. These are implementation indicators; a complete behavioral compliance pass has not been established.':'Unassessed. No compliance result is available.'],
   ['Code / GitHub checked',date(n.checked_at)+(n.stale?' · due for a new check':'')],
   ['Documentation / protocol checked',date(a?.checked_at)]
  ]));
  const check=button(nodeStatusRegistry.enabled?'Check this node now':'Repository checks paused',async()=>{check.disabled=true;check.textContent='Queuing a fresh repository check…';try{await api('/v1/dreamer/node-status/check',{path:n.path},crypto.randomUUID());check.textContent='Queued · status updates automatically';}catch(e){check.textContent=e.message;check.disabled=false;}},true);check.disabled=!nodeStatusRegistry.enabled;parts.push(check);
  if(gh){const link=el('a','hapa-btn secondary','Open '+gh.repo+' on GitHub');link.href=gh.url;link.target='_blank';link.rel='noopener noreferrer';parts.push(link);}
  if((p.remotes||[]).length>1)parts.push(dataTable(['Configured remote','GitHub repository'],p.remotes.map(r=>[r.name,r.repo])),el('p','muted','Sync compares the selected tracked remote, then origin, then a sole GitHub remote. Other remotes are listed, not silently treated as synchronized.'));
  if(a?.sections)parts.push(dataTable(['Assessment','Indicators found','Meaning'],Object.entries(a.sections).map(([s,v])=>[s,v.found+' / '+v.total,v.state])),button('Read documentation & protocol findings',()=>repositoryAssessmentDetail(n.path),true));
  if(p.error)parts.push(el('p','metric-notice',p.error));
  if(p.last_good)parts.push(fold('Previous successful repository check · '+date(p.last_good.checked_at),dataTable(['State','Value'],[['GitHub',p.last_good.github],['Sync',p.last_good.sync_label],['Local edits',String(p.last_good.dirty)]])));
  if(p.revision||p.remote_revision)parts.push(fold('Compared revisions',dataTable(['Location','Commit'],[['Local',p.revision||'Unknown'],['GitHub',p.remote_revision||'Unknown']])));
  box.replaceChildren(...parts);
 }
}
function nodeStatusIndex(items){
 nodeStatusRegistry.items=items;nodeStatusRegistry.paths=new Map(items.filter(n=>n.path).map(n=>[n.path,n]));const aliases=new Map();
 const generic=new Set(['source','sources','core','node','nodes','work','app','apps','application','build','server','client','frontend','backend','docs','documentation','website','index','public','private','scripts','outputs','examples','test','tests','main','assets','library']);
 for(const n of items){const names=[n.name,...n.aliases||[]];for(const name of [...names]){if(/^hapa[-_ ]/i.test(name)){const plain=name.replace(/[-_]/g,' '),bare=plain.replace(/^hapa /i,'');names.push(plain);if(bare.includes(' '))names.push(bare);const short=bare.replace(/ (node|app)$/i,'');if(short.includes(' '))names.push(short);}}for(const alias of [n.path,...names].filter(Boolean)){const key=alias.toLowerCase();if(key.length<5||generic.has(key))continue;const values=aliases.get(key)||[];if(!values.some(v=>v.path===n.path))values.push(n);aliases.set(key,values);}}
 nodeStatusRegistry.aliases=aliases;const escape=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 const keys=[...aliases.keys()].sort((a,b)=>b.length-a.length);
 nodeStatusRegistry.matcher=keys.length?new RegExp('(?<![\\w/-])('+keys.map(escape).join('|')+')(?![\\w/-])','gi'):null;
}
// A full-card button occupies one grid cell. Keep its status controls in that
// same cell, as siblings of the button (never nested interactive controls).
function nodeStatusMount(owner,strip){
 if(owner.matches('button.hapa-card,a.hapa-card')){
  let group=owner.parentElement;
  if(!group?.classList.contains('node-status-card')){
   group=el('article','node-status-card');owner.before(group);group.append(owner);
   const footer=el('div','node-status-card-footer');footer.dataset.nodeStatusIgnore='true';
   footer.append(el('span','micro','Nodes mentioned in this item'));group.append(footer);
  }
  group.lastElementChild.append(strip);
 }else if(owner.matches('button,a'))owner.after(strip);
 else owner.append(strip);
}
let nodeAnnotationTimer;
function nodeStatusAnnotate(){
 if(!nodeStatusRegistry.matcher)return;
 for(const root of [document.querySelector('#content'),document.querySelector('#detail-content')].filter(Boolean)){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),pending=[];let text;
  while((text=walker.nextNode())){
   const parent=text.parentElement;
   if(!parent||parent.closest('[data-node-status-ignore],.node-status-strip,pre,code,script,style,select,textarea,svg')||!text.textContent.trim())continue;
   const owner=parent.closest('button,a')||parent;
   const matches=[...text.textContent.matchAll(nodeStatusRegistry.matcher)];
   for(const match of matches){const items=nodeStatusRegistry.aliases.get(match[0].toLowerCase());if(!items)continue;
    if(!/[\s/_-]|hapa/i.test(match[0]) && match[0]!==text.textContent.trim() && !/^(Overwatch|Overwind|Overcard|Graphify|Trellis|OmniVoice|Cymatica)$/i.test(match[0]))continue;
    // Ambiguous names show a chooser; exact paths resolve the physical checkout.
    const key=items.map(n=>n.path||n.id).join('|');
    if(!owner._nodeStatusKeys)owner._nodeStatusKeys=new Set();if(owner._nodeStatusKeys.has(key))continue;
    owner._nodeStatusKeys.add(key);pending.push({owner,items});
   }
  }
  for(const {owner,items} of pending){const strip=nodeStatusStrip(items);if(items.length===1){strip.dataset.showNodeName='true';nodeStatusPaint(strip,items);}nodeStatusMount(owner,strip);}
 }
}
async function nodeStatusRefresh(){
 try{const r=await api('/v1/dreamer/node-status?'+new URLSearchParams({watermark:nodeStatusRegistry.watermark}));nodeStatusRegistry.error=null;
  if(!r.unchanged){nodeStatusRegistry.watermark=r.watermark;nodeStatusIndex(r.items);nodeStatusRegistry.error=r.observer_error;nodeStatusRegistry.enabled=r.enabled;nodeStatusRegistry.pausedReason=r.paused_reason;
   for(const host of document.querySelectorAll('.node-status-strip')){const items=JSON.parse(host.dataset.nodePaths).map(p=>nodeStatusRegistry.paths.get(p)).filter(Boolean);if(items.length)nodeStatusPaint(host,items);}
   nodeStatusUpdateDetails();nodeStatusAnnotate();
   for(const host of document.querySelectorAll('[data-node-board]'))nodeStatusPaintBoard(host);
  }
 }catch(e){nodeStatusRegistry.error=e.message;for(const host of document.querySelectorAll('.node-status-strip')){const items=JSON.parse(host.dataset.nodePaths).map(p=>nodeStatusRegistry.paths.get(p)).filter(Boolean);if(items.length)nodeStatusPaint(host,items);}}
}
const nodeStatusObserver=new MutationObserver(records=>{if(records.every(r=>r.target.nodeType===1&&r.target.closest?.('[data-node-status-ignore],.node-status-strip')))return;clearTimeout(nodeAnnotationTimer);nodeAnnotationTimer=setTimeout(nodeStatusAnnotate,100);});
nodeStatusObserver.observe(document.querySelector('.workspace'),{childList:true,subtree:true});nodeStatusObserver.observe(document.querySelector('#detail'),{childList:true,subtree:true});
nodeStatusRefresh();setInterval(nodeStatusRefresh,15000);
