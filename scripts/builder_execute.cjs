// Main-only adapter for the existing Builder engine. No renderer or new generator.
const fs=require('node:fs/promises'),path=require('node:path'),crypto=require('node:crypto');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
async function bounded(file,max){const st=await fs.lstat(file);if(!st.isFile()||st.isSymbolicLink()||st.size>max)throw Error('Execution input redirected or oversized.');return fs.readFile(file,'utf8');}
async function execute({root,profile,packet,apiBase,imageLimit,deadline,resumePaused,credentialStore,registerCard,mediaStore,permit,authorizeRegistration=permit,fetchImpl=globalThis.fetch}){
 const raw=await bounded(packet,512*1024),spec=require(path.join(root,'electron/hell-week-reviewed-designs.cjs')).validate(raw),source=JSON.parse(raw);
 if(!Number.isSafeInteger(imageLimit)||imageLimit<1||imageLimit>source.cards.length||!Number.isFinite(deadline)||deadline-Date.now()/1000<330||deadline-Date.now()/1000>1801)throw Error('Invalid execution allocation.');
 const dir=path.join(profile,'Hell Week Runs',spec.id);if(await fs.realpath(dir)!==dir)throw Error('Native run redirected.');
 await bounded(path.join(dir,'run.json'),128*1024);await bounded(path.join(dir,'source.json'),1024*1024);
 const control=JSON.parse(await bounded(path.join(dir,'control.json'),4096).catch(e=>{if(e.code==='ENOENT')return '{}';throw e;}));
 if(control.pauseRequested&&!resumePaused)throw Error('Run is paused; continuing requires an explicit new allocation.');
 let sent=0;
 const guardedFetch=async(url,options)=>{
  if(url!=='https://api.openai.com/v1/images/generations'||options?.method!=='POST'||typeof options.body!=='string')throw Error('Only exact reviewed artwork requests are admitted.');
  const currentRun=JSON.parse(await bounded(path.join(dir,'run.json'),128*1024));
  if(Object.values(currentRun.calls||{}).some(c=>c.attempt>1))throw Error('Paid retry needs native review; this route never authorizes it.');
  const body=JSON.parse(options.body),expected={model:source.model,prompt:body.prompt,quality:source.settings.quality,size:source.settings.size,output_format:'png',n:1};
  if(JSON.stringify(body)!==JSON.stringify(expected)||!source.cards.some(c=>JSON.parse(c.record_json).body.image_prompt===body.prompt))throw Error('Request differs from frozen model, settings or prompt.');
  if(sent>=imageLimit||Date.now()/1000+330>deadline)throw Error('Image allocation exhausted.');
  const current=JSON.parse(await bounded(path.join(dir,'control.json'),4096));if(current.pauseRequested)throw Error('Native pause requested before dispatch.');
  const nonce=crypto.randomBytes(16).toString('hex');await permit({nonce,request_hash:hash(options.body)});sent++;
  return fetchImpl(url,options);
 };
 const guardedRegister=async input=>{const c=input.card;if(!source.cards.some(x=>x.record.digest===c.reviewedDesign?.source?.digest)||Date.now()/1000+60>deadline)throw Error('Registration scope or window changed.');await authorizeRegistration({type:'registration',nonce:crypto.randomBytes(16).toString('hex'),request_hash:hash(JSON.stringify({id:c.id,image:c.image.sha256}))});return registerCard(input);};guardedRegister.preflight=registerCard.preflight;
 const engine=require(path.join(root,'electron/hell-week-generation.cjs')).createHellWeekGeneration({userDataPath:profile,credentialStore,registerCard:guardedRegister,mediaStore,fetchImpl:guardedFetch,leaseMs:Math.max(0,(deadline-Date.now()/1000-30)*1000)});
 const before=await engine.status({id:spec.id,includeCards:false});
 if(before.schema!=='hapa.builder-hell-week.v2'||before.reviewedDesigns?.packetHash!==spec.packetHash||!before.analysisComplete||before.workerActive)throw Error('Exact native designs are not ready or already owned.');
 await registerCard.preflight?.();
 await engine.start({id:spec.id,mode:'images',imageLimit});await engine._active();
 const after=await engine.status({id:spec.id,includeCards:false});
 return {type:'result',id:spec.id,packetHash:spec.packetHash,state:after.state,stage:after.stage,workerActive:after.workerActive,imageCount:after.imageCount,savedCards:after.savedCards,totalCards:after.totalCards,attempts:after.attempts,requestsPermitted:sent,updatedAt:after.updatedAt,needsReview:after.state==='blocked',error:after.error||null};
}
function pipePermit(){
 let pending=null,buffer='',disconnected=false;
 process.stdin.setEncoding('utf8');process.stdin.on('data',chunk=>{buffer+=chunk;if(buffer.length>4096){pending?.reject(Error('Invalid permit response.'));return;}while(buffer.includes('\n')){const i=buffer.indexOf('\n'),line=buffer.slice(0,i);buffer=buffer.slice(i+1);try{const r=JSON.parse(line);if(!pending||r.ok!==true||r.nonce!==pending.nonce)throw Error('Invalid permit response.');const p=pending;pending=null;clearTimeout(p.timer);p.resolve();}catch(e){pending?.reject(e);}}});
 process.stdin.on('end',()=>{disconnected=true;pending?.reject(Error('Execution owner disconnected.'));});
 return async message=>new Promise((resolve,reject)=>{if(disconnected)return reject(Error('Execution owner disconnected.'));if(pending)return reject(Error('Permit already pending.'));pending={...message,resolve,reject,timer:setTimeout(()=>{pending=null;reject(Error('Permit timed out.'));},10000)};process.stdout.write(JSON.stringify({type:'permit',...message})+'\n');});
}
const electronEntry=Boolean(process.versions.electron)&&path.resolve(process.argv[1]||'')===__filename;
if(process.env.HAPA_DREAMER_ROLE==='card-owner-execution'&&process.argv[2]==='--probe')process.stdout.write(JSON.stringify({type:'entry',commonJsEntry:require.main===module,electronEntry})+'\n');
if(require.main===module||electronEntry){
 if(process.env.HAPA_DREAMER_ROLE!=='card-owner-execution')throw Error('Explicit native execution role required.');
 const probe=process.argv[2]==='--probe';
 const [root,profile,packet,apiBase,count,end,resume,...extra]=process.argv.slice(2);
 if(!probe&&(extra.length||!['true','false'].includes(resume)))throw Error('Unexpected execution arguments.');
 const {app,safeStorage}=require('electron');app.setName('hapa-avatar-builder');app.setPath('userData',profile);app.disableHardwareAcceleration();
 app.whenReady().then(async()=>{try{
  if(probe){process.stdout.write(JSON.stringify({ok:true,probe:true,paidRequests:0,pid:process.pid})+'\n',()=>app.exit(0));return;}
  const remaining=Number(end)*1000-Date.now();if(!Number.isFinite(remaining)||remaining<=0||remaining>1801000)throw Error('Invalid execution deadline.');
  setTimeout(()=>app.exit(2),remaining+1000); // Backstop if the owning server disappears.
  const credentialStore=require(path.join(root,'electron/provider-credential-store.cjs')).createProviderCredentialStore({userDataPath:profile,repositoryRoot:root,safeStorage});
  const registerCard=require(path.join(root,'electron/hell-week-registration.cjs')).createHellWeekRegistrar({repositoryRoot:root,apiBase,nativeSession:true});
  const mediaStore=require(path.join(root,'electron/hell-week-storage.cjs')).createHellWeekStorage({configFile:path.join(profile,'hell-week-storage.json')});
  const result=await execute({root,profile,packet,apiBase,imageLimit:Number(count),deadline:Number(end),resumePaused:resume==='true',credentialStore,registerCard,mediaStore,permit:pipePermit()});
  process.stdout.write(JSON.stringify(result)+'\n',()=>app.exit(0));
 }catch(error){const safeError=require(path.join(root,'electron/hell-week-generation.cjs')).safeError;process.stdout.write(JSON.stringify({type:'failure',message:safeError(error)})+'\n',()=>app.exit(1));}});
}
module.exports={execute};
