'use strict';
async function loadSecondBrainChats(container){
 const p=panel('Second Brain captured conversations'),form=el('form','search-form');
 const platform=choiceField('chat_platform','Source family',[['notebooklm','NotebookLM'],['antigravity','Antigravity'],['gemini','Gemini']]),query=field('chat_title','Find a conversation title','search','');
 query.querySelector('input').required=false;
 const status=el('p','muted'),rows=el('div','card-grid'),submit=button('Find captured conversations',()=>form.requestSubmit()),more=button('More captured conversations',()=>load(true),true);let cursor='',filters={},busy=false;
 status.setAttribute('role','status');
 async function load(append=false){if(busy)return;busy=true;submit.disabled=true;more.disabled=true;status.className='loading';status.textContent='Reading captured conversation titles…';if(!append){cursor='';filters={platform:platform.querySelector('select').value,q:query.querySelector('input').value};rows.replaceChildren();}
  try{const r=await api('/v1/dreamer/secondbrain/threads?'+new URLSearchParams({...filters,after:cursor}));for(const t of r.items){const b=button(t.title+' · '+t.message_count+' recorded messages',()=>openSecondBrainConversation(t.thread_id),true);b.classList.add('context-message');rows.append(b);}cursor=r.next_cursor;more.hidden=cursor===null;status.className='muted';status.textContent=r.sort+' '+r.scope;if(!r.items.length&&!append)rows.append(empty('No matching captured conversations','This is the registered local owner selection, not proof the source has no conversations.'));
  }catch(e){status.className='feedback error';status.textContent=e.message;more.hidden=true;}finally{busy=false;submit.disabled=false;more.disabled=false;}}
 form.append(platform,query,submit);form.addEventListener('submit',e=>{e.preventDefault();load();});p.append(el('p','prose','Read existing NotebookLM exports and Antigravity task artifacts, then cite and cultivate them alongside Ledger discussions. Task artifacts do not establish missing exact prompts.'),form,status,rows,more);container.append(p);await load();
}
async function openSecondBrainConversation(id,after=-1){
 showDetail('Captured conversation',[el('p','loading','Reading native messages…')],'Second Brain · retained source');
 try{const r=await api('/v1/dreamer/secondbrain/conversation?'+new URLSearchParams({id,after:String(after)})),t=r.thread;
  const nodes=[el('p','prose',r.scope),el('p','muted',r.order),el('p','attention',t.time_basis),el('p','muted',t.message_count+' declared messages · '+t.turn_count+' native derived Turns · '+t.platform),jsonDetails('Native conversation provenance',t)];
  for(const m of r.items){const p=panel(m.role+' · '+(m.author_name||'Unknown author'));p.append(el('p','muted','Export position '+m.message_index+' · Native recorded time '+date(m.created_at_source)+' · '+m.content_type),el('p','prose',m.excerpt),button('Read exact message',()=>openSecondBrainMessage(m.message_id),true));nodes.push(p);}
  if(!r.items.length)nodes.push(empty('No captured messages on this page','A registered thread or trajectory may contain metadata without readable messages.'));
  if(r.next_cursor!==null)nodes.push(button('Next captured messages',()=>openSecondBrainConversation(id,r.next_cursor)));if(after>=0)nodes.push(button('Back to first messages',()=>openSecondBrainConversation(id),true));
  showDetail(t.title,nodes,'Second Brain · captured conversation');
 }catch(e){showDetail('Conversation unavailable',[el('p','feedback error',e.message)]);}
}
async function openSecondBrainMessage(id,offset=0){
 showDetail('Captured message',[el('p','loading','Reading exact source text and attribution…')],'Second Brain · source evidence');
 try{const r=await api('/v1/dreamer/secondbrain/message?'+new URLSearchParams({id,offset:String(offset)})),b=r.body,m=b.message,status=el('p','muted');
  const pin=button('Save this source passage',async()=>{pin.disabled=true;status.className='loading';status.textContent='Saving the exact inspected passage…';try{const saved=await api('/v1/dreamer/secondbrain/pin',{message_id:id,offset,limit:10000,digest:r.digest});await evidenceDetail(saved);}catch(e){status.className='feedback error';status.textContent=e.message+' Inspect saved evidence before retrying an uncertain response.';}finally{pin.disabled=false;}});
  const nodes=[attributionPanel(r.attribution_profile),badge(b.evidence_class),el('p','prose',b.attribution),el('p','attention',b.time_basis),el('p','muted',m.role+' · '+(m.author_name||'Unknown author')+' · '+(m.model_slug||'Unknown model')+' · Native recorded time '+date(m.created_at_source)),el('p','muted','Unicode characters '+(offset+1)+'–'+Math.min(offset+10000,m.characters)+' of '+m.characters),el('div','prose',m.text),jsonDetails('Exact native source, author and parent fields',b),pin,status,button('Open surrounding conversation',()=>openSecondBrainConversation(m.thread_id),true)];
  if(r.previous_offset!==null)nodes.push(button('Previous source passage',()=>openSecondBrainMessage(id,r.previous_offset),true));if(r.next_offset!==null)nodes.push(button('Next source passage',()=>openSecondBrainMessage(id,r.next_offset),true));
  showDetail(b.thread.title,nodes,'Second Brain · exact message');
 }catch(e){showDetail('Message unavailable',[el('p','feedback error',e.message)]);}
}
