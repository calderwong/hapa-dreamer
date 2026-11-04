// File-based, in-process VM proof of the exact browser transport. No children/network.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../web/transport.js'),'utf8');
const response=(status,body)=>({status,ok:status>=200&&status<300,json:async()=>body});
function client(fetch){const c=vm.createContext({fetch,crypto:{randomUUID:()=> 'stable-fixture-key'}});vm.runInContext(source,c);return c;}
(async()=>{
 const results=[];
 let calls=[];let step=0;
 const recovered=client(async(path,options)=>{calls.push({path,options});step++;return step===1?response(401,{pre_dispatch_auth_rejection:true}):response(200,{ok:true});});
 await recovered.api('/write',{value:'one'},'original-stable-key');
 assert.equal(calls.length,3);assert.equal(calls[1].path,'/v1/session');
 assert.equal(calls[0].options.body,calls[2].options.body);assert.equal(calls[0].options.headers['Idempotency-Key'],calls[2].options.headers['Idempotency-Key']);
 results.push({name:'typed-recovery-preserves-exact-mutation-and-key',ok:true});
 for(const scenario of ['second-rejection','ambiguous-transport','server-error','untyped-rejection']){
  let count=0;const c=client(async(path)=>{count++;if(path==='/v1/session')return response(200,{ok:true});if(scenario==='ambiguous-transport')throw Error('Connection lost after possible dispatch');return response(scenario==='server-error'?503:401,{message:scenario,...(scenario==='second-rejection'?{pre_dispatch_auth_rejection:true}:{})});});
  await assert.rejects(c.api('/write',{value:'one'},'exact-write-key'));
  assert.equal(count,scenario==='second-rejection'?3:1);results.push({name:scenario+'-no-extra-replay',ok:true});
 }
 let sessions=0,attempts=new Map(),release;
 const gate=new Promise(resolve=>release=resolve);
 const c=client(async(path)=>{if(path==='/v1/session'){sessions++;await gate;return response(200,{ok:true});}const n=(attempts.get(path)||0)+1;attempts.set(path,n);return n===1?response(401,{pre_dispatch_auth_rejection:true}):response(200,{ok:true});});
 const a=c.api('/a'),b=c.api('/b');
 for(let i=0;i<8;i++)await Promise.resolve();
 assert.equal(sessions,1);release();await Promise.all([a,b]);assert.equal(sessions,1);
 results.push({name:'concurrent-recovery-coalesces-one-session',ok:true});
 console.log(JSON.stringify({ok:true,run_id:'transport-contract-v1',steps_results:results,children:0,network_requests:0}));
})().catch(error=>{console.error(error);process.exitCode=1;});
