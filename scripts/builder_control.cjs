// Narrow native stop boundary. No credentials, providers, media or execution.
const fs=require('node:fs/promises'),path=require('node:path');
async function bounded(file,max,optional=false){
 try{const st=await fs.lstat(file);if(st.isSymbolicLink()||!st.isFile()||st.size>max)throw Error('Owner control file exceeds its bound or is redirected.');return await fs.readFile(file,'utf8');}
 catch(e){if(optional&&e.code==='ENOENT')return null;throw e;}
}
async function control({root,profile,packet,action}){
 if(!['check','pause'].includes(action))throw Error('Only check and pause are supported.');
 const raw=await bounded(packet,512*1024),{validate}=require(path.join(root,'electron/hell-week-reviewed-designs.cjs')),spec=validate(raw);
 const dir=path.join(profile,'Hell Week Runs',spec.id);if(await fs.realpath(dir)!==dir)throw Error('Run control directory redirected.');
 await bounded(path.join(dir,'run.json'),128*1024);await bounded(path.join(dir,'source.json'),1024*1024);await bounded(path.join(profile,'Hell Week Runs/worker.lock'),4096,true);
 const controlFile=path.join(dir,'control.json'),previous=JSON.parse(await bounded(controlFile,4096,true)||'{}');
 const refuse=async()=>{throw Error('This control route cannot execute providers or register Cards.');};
 const {createHellWeekGeneration}=require(path.join(root,'electron/hell-week-generation.cjs'));
 const engine=createHellWeekGeneration({userDataPath:profile,credentialStore:{read:refuse},fetchImpl:refuse,registerCard:refuse});
 const before=await engine.status({id:spec.id,includeCards:false});
 if(before.schema!=='hapa.builder-hell-week.v2'||before.reviewedDesigns?.packetHash!==spec.packetHash)throw Error('Native run differs from the exact reviewed-design packet.');
 if(action==='pause'&&previous.pauseRequested!==true)await engine.pause({id:spec.id});
 const saved=JSON.parse(await bounded(controlFile,4096,true)||'{}');
 if(action==='pause'&&saved.pauseRequested!==true)throw Error('Pause was not confirmed by owner readback.');
 const run=await engine.status({id:spec.id,includeCards:false});
 const result={ok:true,owner:'hapa-avatar-builder',id:spec.id,packetHash:spec.packetHash,action,pauseRequested:saved.pauseRequested===true,previousControl:previous,workerActive:run.workerActive,state:run.state,stage:run.stage,updatedAt:run.updatedAt,attempts:run.attempts,imageCount:run.imageCount,savedCards:run.savedCards,totalCards:run.totalCards,pendingCalls:Object.entries(run.calls||{}).map(([id,c])=>({id,state:c.state,attempt:c.attempt})),nativeDispatch:false};
 if(Buffer.byteLength(JSON.stringify(result))>16384)throw Error('Control receipt exceeds16KiB; inspect native state.');return result;
}
if(require.main===module){
 if(process.env.HAPA_DREAMER_ROLE!=='card-owner-control')throw Error('Explicit control worker role required.');
 const [root,profile,packet,action,...extra]=process.argv.slice(2);if(extra.length)throw Error('Unexpected control arguments.');
 control({root,profile,packet,action}).then(r=>console.log(JSON.stringify(r))).catch(()=>{console.error(JSON.stringify({ok:false,error:'Owner control unavailable or changed. Inspect the exact saved handoff.'}));process.exitCode=1;});
}
module.exports={control};
