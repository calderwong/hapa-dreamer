// One in-process native fixture; no descendants, network, credentials or media.
const fs=require('node:fs/promises'),path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 const [packet,profile,root]=process.argv.slice(2);
 if(process.env.HAPA_DREAMER_ROLE!=='control-fixture')throw Error('Fixture role required.');
 const {createHellWeekGeneration}=require(path.join(root,'electron/hell-week-generation.cjs'));
 const {control}=require('../scripts/builder_control.cjs');let paid=0;
 const refuse=async()=>{paid++;throw Error('No provider or registration allowed.');};
 const engine=createHellWeekGeneration({userDataPath:profile,credentialStore:{read:refuse},fetchImpl:refuse,registerCard:refuse,mediaStore:{root:path.join(profile,'external-fixture'),preflight:async()=>({ok:true})}});
 const raw=await fs.readFile(packet,'utf8'),run=await engine.importDesigns(raw);
 const before=await control({root,profile,packet,action:'check'});assert.equal(before.pauseRequested,false);
 const paused=await control({root,profile,packet,action:'pause'});assert.equal(paused.pauseRequested,true);assert.equal(paused.workerActive,false);
 const again=await control({root,profile,packet,action:'pause'});assert.deepEqual(again.previousControl,{pauseRequested:true});
 const after=await control({root,profile,packet,action:'check'});assert.equal(after.pauseRequested,true);assert.equal(after.attempts,0);assert.equal(paid,0);
 await assert.rejects(control({root,profile,packet,action:'resume'}));
 assert.equal((await engine.status({id:run.id,includeCards:false})).state,'designed');
 console.log(JSON.stringify({ok:true,pauseRequested:after.pauseRequested,providerCalls:paid,originalState:'designed'}));
})().catch(e=>{console.error(e);process.exitCode=1;});
