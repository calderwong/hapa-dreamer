// Real native engine with synthetic provider/storage/registration. No children/network.
const fs=require('node:fs/promises'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
(async()=>{
 if(process.env.HAPA_DREAMER_ROLE!=='execution-fixture')throw Error('Fixture role required.');
 const [packet,profile,root]=process.argv.slice(2),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
 const {execute}=require('../scripts/builder_execute.cjs');const {createHellWeekGeneration}=require(path.join(root,'electron/hell-week-generation.cjs'));
 const mediaStore={root:path.join(profile,'external-fixture'),access:async()=>{},preflight:async()=>({ok:true}),reserve:async()=>{},put:async(bytes)=>{const p=path.join(profile,'saved.png');await fs.writeFile(p,bytes);return{kind:'external-object',sha256:hash(bytes),path:p};},read:async s=>fs.readFile(s.path)};
 let fetches=0,permits=0,registrations=0,fail=true;
 const registerCard=async({card})=>{registrations++;if(fail)throw Error('Fixture interrupted registration');return{cardId:card.id,custody:{fixture:true}};};registerCard.preflight=async()=>{};
 const credentialStore={read:async()=> 'synthetic-key-never-log'};
 const engine=createHellWeekGeneration({userDataPath:profile,credentialStore,registerCard,mediaStore});await engine.importDesigns(await fs.readFile(packet,'utf8'));
 const bytes=Buffer.alloc(24);Buffer.from('89504e470d0a1a0a','hex').copy(bytes);bytes.writeUInt32BE(1024,16);bytes.writeUInt32BE(1536,20);
 const args={root,profile,packet,apiBase:'http://127.0.0.1:1',imageLimit:1,deadline:Date.now()/1000+600,resumePaused:false,credentialStore,registerCard,mediaStore,permit:async()=>{permits++;},authorizeRegistration:async()=>{},fetchImpl:async()=>{fetches++;return new Response(JSON.stringify({data:[{b64_json:bytes.toString('base64')}]}),{status:200,headers:{'x-request-id':'synthetic'}});}};
 for(let i=0;i<2;i++){const r=await execute(args);assert.equal(r.state,'blocked');assert.equal(fetches,1);assert.equal(permits,1);}
 fail=false;const result=await execute(args);assert.equal(fetches,1);assert.equal(result.savedCards,1);assert.equal(result.state,'complete');assert.equal(registrations,3);
 await engine.pause({id:result.id});await assert.rejects(execute(args),/paused/);assert.equal(fetches,1);
 const resumed=await execute({...args,resumePaused:true});assert.equal(resumed.state,'complete');assert.equal(fetches,1);
 console.log(JSON.stringify({ok:true,interruptions:2,fetches,permits,registrations}));
})().catch(e=>{console.error(e);process.exitCode=1;});
