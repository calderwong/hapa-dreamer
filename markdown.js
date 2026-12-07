'use strict';
// Marked supplies GFM tokens only. Never insert source HTML or parser HTML output.
// This renderer owns its DOM and deliberately does not use the app's el() helper.
const mdNode=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
function mdDecode(text){return String(text??'').replace(/&(#x[\da-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi,(whole,v)=>{if(v[0]==='#'){const cp=v[1].toLowerCase()==='x'?parseInt(v.slice(2),16):parseInt(v.slice(1),10);return cp>0&&cp<=0x10ffff&&!(cp>=0xd800&&cp<=0xdfff)?String.fromCodePoint(cp):'�';}return {amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:'\u00a0'}[v.toLowerCase()]||whole;});}
function mdHref(value){
 const href=mdDecode(value).trim();
 // Local document paths have no general-purpose file dispatcher in Dreamer.
 // Preserve them visibly rather than navigate to a broken /Users/... app route.
 if(/[\u0000-\u0020\u007f]/.test(href)||! /^(https?:\/\/|mailto:|#)/i.test(href))return null;
 if(href.startsWith('#'))return href;
 try{const u=new URL(href);return ['http:','https:','mailto:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null;}catch{return null;}
}
let mdSequence=0;
function mdTokens(parent,tokens,ctx,depth=0){
 if(depth>64){for(const t of tokens||[])parent.append(document.createTextNode(t.raw||t.text||''));return;}
 for(const t of tokens||[]){
  const children=(n,ts=t.tokens)=>mdTokens(n,ts,ctx,depth+1);let n;
  switch(t.type){
   case 'space':continue;
   case 'heading':n=mdNode('h'+Math.min(6,t.depth+1));children(n);{const slug=mdDecode(t.text).toLowerCase().replace(/[^\p{L}\p{N}_\-\s]/gu,'').trim().replace(/\s+/g,'-');const occurrence=ctx.slugs.get(slug)||0;ctx.slugs.set(slug,occurrence+1);const key=slug+(occurrence?'-'+occurrence:'');n.id=ctx.id+'-'+key;ctx.headings.set('#'+key,n);}break;
   case 'paragraph':n=mdNode('p');children(n);break;
   case 'text':if(t.tokens){children(parent);continue;}parent.append(document.createTextNode(mdDecode(t.text)));continue;
   case 'escape':parent.append(document.createTextNode(t.text));continue;
   case 'html':parent.append(document.createTextNode(t.raw||t.text));continue;
   case 'strong':case 'em':case 'del':n=mdNode(t.type);children(n);break;
   case 'codespan':n=mdNode('code',t.text);break;
   case 'br':n=mdNode('br');break;
   case 'hr':n=mdNode('hr');break;
   case 'code':n=mdNode('figure');n.className='md-code';if(t.lang)n.append(mdNode('figcaption',t.lang.split(/\s/)[0]));{const pre=mdNode('pre');pre.append(mdNode('code',t.text));n.append(pre);}break;
   case 'blockquote':n=mdNode('blockquote');children(n);break;
   case 'list':n=mdNode(t.ordered?'ol':'ul');if(t.ordered)n.start=t.start;for(const item of t.items){const li=mdNode('li');if(item.task){const box=mdNode('input');box.type='checkbox';box.disabled=true;box.checked=item.checked;box.setAttribute('aria-label',item.checked?'Completed':'Not completed');li.className='md-task';li.append(box);}children(li,item.tokens);n.append(li);}break;
   case 'table':{n=mdNode('div');n.className='md-table-scroll';n.tabIndex=0;n.setAttribute('role','region');n.setAttribute('aria-label','Markdown table; scroll horizontally if needed');const table=mdNode('table');table.className='hapa-table';const head=mdNode('thead'),body=mdNode('tbody');const row=(cells,header)=>{const tr=mdNode('tr');cells.forEach((cell,i)=>{const td=mdNode(header?'th':'td');if(header)td.scope='col';if(['left','right','center'].includes(t.align[i]))td.style.textAlign=t.align[i];children(td,cell.tokens);tr.append(td);});return tr;};head.append(row(t.header,true));for(const cells of t.rows)body.append(row(cells,false));table.append(head,body);n.append(table);break;}
   case 'link':case 'image':{const href=mdHref(t.href);n=mdNode('span');if(t.type==='image')n.append(document.createTextNode('Open image: '));children(n,t.tokens||[{type:'text',text:t.text}]);if(href&&ctx.interactive){const a=mdNode('a');a.append(...n.childNodes);a.href=href;a.title=t.title||mdDecode(t.href);if(href.startsWith('#')){ctx.links.push([a,href]);}else{a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';}n=a;if(t.type==='image'&&/^https?:/.test(href)&&new URL(href).origin===location.origin){const wrap=mdNode('span');wrap.className='md-image';const load=mdNode('button','Show image');load.type='button';load.className='hapa-btn secondary';load.addEventListener('click',()=>{load.disabled=true;load.textContent='Loading image…';const img=mdNode('img');img.alt=t.text||'Source image';img.referrerPolicy='no-referrer';img.addEventListener('load',()=>load.remove(),{once:true});img.addEventListener('error',()=>{load.textContent='Image unavailable; open original link';img.remove();},{once:true});img.src=href;wrap.append(img);},{once:true});wrap.append(a,load);n=wrap;}}else if(ctx.interactive&&ctx.documentName&&mdDocumentPath(t.href,ctx.documentName)){const target=mdDocumentPath(t.href,ctx.documentName),a=mdNode('a');a.append(...n.childNodes);a.href='#'+target.name;a.title=target.name;a.addEventListener('click',e=>{e.preventDefault();openDreamerDocument(target.name,target.anchor,ctx.documentName);});n=a;}else if(t.href){const destination=mdNode('code',' ('+mdDecode(t.href)+')');destination.className='md-destination';n.append(destination);}break;}
   default:parent.append(document.createTextNode(t.raw||t.text||''));continue;
  }
  parent.append(n);
 }
}
function markdown(text,{className='',source=false,interactive=true,inline=false,documentName=null}={}){
 const original=String(text??''),root=mdNode(inline?'span':'div');root.className='markdown-body '+className;
 const ctx={id:'md-'+(++mdSequence),interactive,documentName,headings:new Map(),slugs:new Map(),links:[]};let body=original,formatted=original.includes('\n');
 // Keep frontmatter available, instead of silently discarding source metadata.
 if(!inline){const meta=body.match(/^---\r?\n[\s\S]*?\r?\n---(?:\r?\n|$)/);if(meta){const d=mdNode('details');d.append(mdNode('summary','Document metadata'),mdNode('pre',meta[0]));root.append(d);body=body.slice(meta[0].length);}}
 try{const tokens=inline?marked.Lexer.lexInline(body,{gfm:true}):marked.lexer(body,{gfm:true});formatted ||= tokens.some(t=>!['space','text','paragraph'].includes(t.type)||t.tokens?.some(c=>c.type!=='text'));mdTokens(root,tokens,ctx);}catch{root.append(mdNode('pre',body));}
 for(const [a,target]of ctx.links){const heading=ctx.headings.get(target);if(heading){a.href='#'+heading.id;a.addEventListener('click',e=>{e.preventDefault();heading.tabIndex=-1;heading.scrollIntoView({block:'start'});heading.focus({preventScroll:true});});}else{a.replaceWith(mdNode('span',a.textContent+' ('+target+')'));}}
 if(source&&original&&formatted){const d=mdNode('details');d.className='md-original';d.append(mdNode('summary','Original Markdown'),mdNode('pre',original));root.append(d);}
 return root;
}
// Route existing prose components through one formatter. Labels, IDs, controls,
// editable values and pre/code/JSON remain literal. Compact previews have no
// nested interactive links, so they remain valid inside existing Card buttons.
function markdownElement(tag,cls,text){
 if(text===undefined||text===null)return null;
 const prose=/(^|\s)prose(\s|$)/.test(cls||'')&&['p','div','dd','li','blockquote'].includes(tag);
 const content=['p','blockquote','li','td','th'].includes(tag);
 const syntax=/(?:[*_`~]|\[[^\n]*\]|^\s{0,3}(?:#{1,6}\s|>|[-+]\s|\d+[.)]\s)|\n|https?:\/\/)/m.test(String(text));
 if(!prose&&(!content||!syntax))return null;
 if(prose){const body=markdown(text,{className:cls,source:true});if(['dd','li','blockquote'].includes(tag)){const n=mdNode(tag);n.append(body);return n;}return body;}
 if(tag==='p')return markdown(text,{className:cls,interactive:false});
 const n=mdNode(tag);if(cls)n.className=cls;n.append(markdown(text,{inline:['td','th'].includes(tag),interactive:false}));return n;
}

// Relative app-document links stay inside the existing allowlisted docs reader.
function mdDocumentPath(href,base){
 if(!href||/^[a-z][a-z\d+.-]*:|^\/|[\\\u0000-\u001f]/i.test(href))return null;
 try{const url=new URL(href,'https://dreamer.invalid/'+base);const name=decodeURIComponent(url.pathname.slice(1));return /^(?:docs\/[A-Za-z0-9_./-]+|README|AGENTS)\.md$/.test(name)?{name,anchor:url.hash}:null;}catch{return null;}
}
async function openDreamerDocument(name,anchor='',back=null){
 const box=mdNode('div','Reading the document…');showDetail(name,[box],'Source documentation');
 try{const d=await api('/v1/dreamer/docs?name='+encodeURIComponent(name));if(!box.isConnected)return;box.replaceChildren(button('Back to Guide',openGuide,true));if(back)box.append(button('Back to '+back,()=>openDreamerDocument(back),true));const body=markdown(d.text,{className:'prose',source:true,documentName:d.name});box.append(body);if(anchor){const heading=[...body.querySelectorAll('h2,h3,h4,h5,h6')].find(h=>h.id.endsWith('-'+anchor.slice(1)));if(heading)heading.scrollIntoView({block:'start'});}}
 catch(e){box.replaceChildren(mdNode('p',e.message),button('Back to Guide',openGuide,true));}
}
