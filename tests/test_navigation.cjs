// In-process behavioral proof; no browser, network, child or persistent writes.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
(async()=>{
 const dialog={scrollTop:1600,buttons:[],contains(n){return this.buttons.includes(n);},querySelectorAll(){return this.buttons;}};
 let active=null,shown=[],lastEvidence=null,fail=false;
 function focusable(text){return {tagName:'BUTTON',textContent:text,focus(options){active=this;assert.equal(options.preventScroll,true);}};}
 const sourceLabel='Read source 2: Same title · owner';
 const initial=[focusable(sourceLabel),focusable(sourceLabel)];dialog.buttons=initial;active=initial[1];
 const context=vm.createContext({URLSearchParams,document:{querySelector:()=>dialog,get activeElement(){return active;}},
  button:(label,action)=>({label,action}),el:(tag,cls,text)=>({textContent:text}),badge:state=>({badge:state}),
  empty:(title,text)=>({title,text}),evidenceDetail:async(item,nav)=>{lastEvidence={item,nav};},
  api:async()=>{if(fail)throw Error('Original drive unavailable');return {verification:'exact saved digest',offset:0,limit:100,characters:100,previous_offset:null,next_offset:null,text:'Exact source.'};},
  showDetail:(title,nodes)=>{shown=nodes;dialog.scrollTop=0;dialog.buttons=[];active=null;},
  panel:()=>({append(){}})});
 for(const name of ['navigation','reading','lineage'])vm.runInContext(fs.readFileSync('web/'+name+'.js','utf8'),context);
 const back=context.detailReturn(async()=>{dialog.buttons=[focusable(sourceLabel),focusable(sourceLabel)];dialog.scrollTop=0;},'Back to selected edition');
 dialog.scrollTop=0;await back.returnTo();assert.equal(dialog.scrollTop,1600);assert.equal(active,dialog.buttons[1]);
 const c=context.citationLink({id:'exact-old-source',title:'Same title',source_id:'owner'},1,()=>back);
 assert.equal(c.label,sourceLabel);await c.action();assert.equal(lastEvidence.item.id,'exact-old-source');assert.equal(lastEvidence.nav,back);
 for(const unavailable of [false,true]){
  fail=unavailable;await context.expandEvidence({id:'exact-old-source',title:'Same title'},0,back);
  const returnButton=shown.find(n=>n.label==='Back to selected edition');assert.ok(returnButton);
  await returnButton.action();assert.equal(dialog.scrollTop,1600);assert.equal(active,dialog.buttons[1]);
 }
 const notices=[];context.el=(tag,cls,text)=>({textContent:text,append(...nodes){notices.push(...nodes);}});
 context.lineageNotice({state:'unknown',target:{kind:'record',id:'r',revision:1}});
 assert.ok(notices.some(n=>n.textContent?.includes('not established')));
 assert.ok(!notices.some(n=>n.textContent?.includes('Observed changes affect')));
 assert.deepEqual(Array.from(context.lineageNotice({state:'no_observed_change'})),[]);
 console.log(JSON.stringify({ok:true,scope:'Exact citation destination, duplicate-label focus/scroll return, successful and unavailable expansion, unknown versus observed changes.'}));
})().catch(e=>{console.error(e);process.exitCode=1;});
