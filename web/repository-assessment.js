'use strict';
function assessmentEvidence(items){return (items||[]).map(e=>e.file+':'+(e.line||1)+' — '+e.signal).join('\n')||'No supporting source found in the inspection scope.';}
function repositoryAssessmentPanel(nodes){
 const p=panel('Protocol readiness, origin & documentation'),eligible=nodes.filter(n=>n.measure_source!==false),assessed=eligible.filter(n=>n.assessment),counts=new Map();
 for(const n of assessed){const k=n.assessment.origin.category;counts.set(k,(counts.get(k)||0)+1);}
 p.append(el('p','ecosystem-total',assessed.length+' of '+eligible.length+' source locations assessed'),el('p','muted','These classifications come from current source files and declared provenance. Source indicators establish what to review; they do not certify runtime behavior or feature parity. Reference stores are separate from application compliance.'),el('h3','','Hapa Brewed, Forked & upstream relationships'));
 p.append(ecosystemBars([...counts].map(([name,count])=>({name,count})).sort((a,b)=>b.count-a.count),'Repository origin categories','count',r=>repositoryAssessmentReader({origin:r.name}),'locations'));
 p.append(el('h3','','UI · CLI · API source coverage'),dataTable(['Surface','Source found','Partial','Not established','Waiting'],['UI','CLI','API'].map(s=>[s,assessed.filter(n=>n.assessment.entrypoints?.[s]==='Source found').length,assessed.filter(n=>n.assessment.entrypoints?.[s]==='Partial source').length,assessed.filter(n=>n.assessment.entrypoints?.[s]==='Not established').length,eligible.length-assessed.length])));
 const ready=assessed.filter(n=>n.assessment.documentation_state.startsWith('Documented coverage')).length;
 p.append(el('p','',ready+' locations have all documentation indicators; '+(assessed.length-ready)+' have documentation gaps. Open a repository for the checklist, exact reasons and next steps.'),el('p','muted','Brewed means original/Owned work; declared ownership remains labeled. Forked means an adaptation. Integrated means a wrapper or adapter around upstream work. Unresolved and conflicting origins remain visible.'),button('Browse all repository assessments',()=>repositoryAssessmentReader(),true));return p;
}
async function repositoryAssessmentDetail(path){
 showDetail('Repository assessment',[el('p','metric-notice','Reading protocol, origin and documentation evidence…')],'Source assessment');
 try{const v=await api('/v1/dreamer/repository-assessments?'+new URLSearchParams({path}));
 const content=[el('p','ecosystem-path',v.path),el('p','ecosystem-total',v.origin.category),el('p','',v.origin.basis),el('p','muted',assessmentEvidence(v.origin.evidence)),el('p','',v.protocol_state+' · '+v.documentation_state),el('p','muted','Assessed '+date(v.checked_at)+' · '+(v.revision?'Revision '+v.revision:'No Git revision recorded')+' · '+v.runtime)];
 for(const section of ['UI','CLI','API','Shared contract','Documentation']){content.push(el('h3','',section),dataTable(['Requirement','Finding','Source evidence','Next step'],v.checks.filter(c=>c.section===section).map(c=>[c.label,c.state,assessmentEvidence(c.evidence),c.next_action])));}
 content.push(el('h3','','Inspection coverage'),el('p','',v.coverage.files_read+' files read · '+v.coverage.code_files+' code files · '+v.coverage.documents+' documents'),el('p','muted',v.coverage.scope));
 if(v.coverage.truncated_files.length)content.push(fold('Files read only in part ('+v.coverage.truncated_files.length+')',dataTable(['File'],v.coverage.truncated_files.map(f=>[f]))));
 if(v.coverage.errors.length)content.push(fold('Access errors',dataTable(['Reason'],v.coverage.errors.map(e=>[e]))));
 content.push(el('p','muted','Standard: '+v.standard.path+' · '+v.standard.sha256),button('Browse repository assessments',()=>repositoryAssessmentReader(),true));showDetail(v.name,content,'Protocol · origin · documentation');
 }catch(e){showDetail('Assessment unavailable',[el('p','feedback error',e.message)]);}
}
async function repositoryAssessmentReader(initial={}){
 const search=el('input'),origin=el('select'),protocol=el('select'),docs=el('select'),status=el('p','metric-notice'),table=el('div'),controls=el('div','ecosystem-filters');let after=0,request=0;
 search.type='search';search.placeholder='Find a repository, path or origin';search.setAttribute('aria-label','Search repository assessments');origin.setAttribute('aria-label','Repository origin');protocol.setAttribute('aria-label','Protocol evidence');docs.setAttribute('aria-label','Documentation evidence');controls.append(search,origin,protocol,docs);
 const first=button('First assessment page',()=>load(false),true),next=button('Next assessment page',()=>load(true),true);
 showDetail('Repository assessments',[controls,status,table,first,next],'Current source categorization');
 function options(select,values,label,value){if(select.options.length)return;const a=el('option','',label);a.value='';select.append(a);for(const item of values){const o=el('option','',item);o.value=item;select.append(o);}select.value=value||'';}
 async function load(more){const version=++request,start=more?after:0;status.textContent='Reading repository assessments…';next.disabled=true;
 try{const r=await api('/v1/dreamer/repository-assessments?'+new URLSearchParams({q:search.value,origin:origin.options.length?origin.value:initial.origin||'',protocol:protocol.value,documentation:docs.value,after:start,limit:25}));if(version!==request)return;options(origin,Object.keys(r.counts.origin||{}),'All origins',initial.origin);options(protocol,Object.keys(r.counts.protocol_state||{}),'All protocol findings');options(docs,Object.keys(r.counts.documentation_state||{}),'All documentation findings');status.textContent=r.matching+' matching of '+r.total+' assessed locations · Showing '+(r.items.length?start+1:0)+'–'+(start+r.items.length)+'. '+r.basis;after=r.next_after;next.hidden=after===null;next.disabled=false;
 table.replaceChildren(dataTable(['Repository / location','Origin','UI','CLI','API','Protocol assessment','Documentation','Checked'],r.items.map(v=>{const name=el('div');name.append(button(v.name,()=>repositoryAssessmentDetail(v.path),true),el('p','ecosystem-table-purpose',v.path));return[name,v.origin.category,v.entrypoints?.UI||'Not established',v.entrypoints?.CLI||'Not established',v.entrypoints?.API||'Not established',v.protocol_state,v.documentation_state,date(v.checked_at)];})));
 }catch(e){status.textContent=e.message;}}
 let timer;search.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>load(false),250);};for(const s of [origin,protocol,docs])s.onchange=()=>load(false);await load(false);
}
