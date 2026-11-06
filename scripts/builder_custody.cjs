// One exact design -> native origin API. No artwork, Item publication or pause changes.
const fs=require('node:fs/promises'),path=require('node:path'),{pathToFileURL}=require('node:url'),{createHash}=require('node:crypto');
const hash=x=>createHash('sha256').update(x).digest('hex');
const canonical=x=>JSON.stringify(sort(x));
function sort(x){return Array.isArray(x)?x.map(sort):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sort(x[k])])):x;}
async function bounded(file,max){const s=await fs.lstat(file);if(s.isSymbolicLink()||!s.isFile()||s.size>max)throw Error('Exact design file unavailable or oversized.');return fs.readFile(file,'utf8');}
function semanticCard(native,spec,author){
 const d=native.design,s=native.reviewedDesign.source;
 return {id:native.id,title:d.title,summary:d.summary,revision:`${s.id}/${s.revision}/${s.digest}`,cardType:'lore',sourceKind:'reviewed_design',
  attribution:{creator:author,source:'Hapa Dreamer reviewed design',tool:'hapa-dreamer'},
  sourceRefs:[{kind:'hapa-dreamer-design',id:s.id,revisionId:String(s.revision),recordDigest:s.digest},
   {kind:'hapa-dreamer-set',id:spec.packet.set.id,revisionId:String(spec.packet.set.revision),recordDigest:spec.packet.set.digest}]};
}
function verifyReceipt(r,id,revision,snapshot){
 if(!r||r.schemaVersion!=='hapa.card-custody-receipt.v1'||r.cardId!==id||r.cardRevisionId!==revision||r.originNodeId!=='hapa-avatar-builder'||
  !['cardCoreKey','cardRecordDigest','originPublicKey','headEventDigest'].every(k=>/^[a-f0-9]{64}$/.test(r[k]||''))||r.historyLength!==1||r.lifecycleStatus!=='draft'||r.custodyState!=='origin_appended'||
  r.minted!==false||r.catalogPublished!==false||r.commerceEligible!==false||r.canonical!==false)throw Error('Native origin does not bind this exact design. Inspect the existing Card; no replacement is permitted.');
 if(snapshot){const record={schemaVersion:'hapa.card-origin-record.v1',cardId:id,revisionId:revision,parentRevisionId:null,lifecycleStatus:'draft',originNodeId:r.originNodeId,originPublicKey:r.originPublicKey,cardCoreKey:r.cardCoreKey,semanticSnapshot:snapshot,authorityState:{custodyCreated:true,minted:false,catalogPublished:false,commerceEligible:false,canonical:false}};
  if(hash(canonical(record))!==r.cardRecordDigest)throw Error('Native record digest does not commit to the exact semantic snapshot.');}
 return r;
}
function client(base,root,fetchImpl=fetch){
 const url=new URL(base);if(url.origin!==base||url.hostname!=='127.0.0.1'||url.protocol!=='http:'||!url.port)throw Error('Exact registered loopback API required.');
 let cookie='';
 async function request(route,body){
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5000);
  try{
   const res=await fetchImpl(base+route,{method:body===undefined?'GET':'POST',redirect:'error',signal:controller.signal,
    headers:{'Content-Type':'application/json',Origin:base,'Sec-Fetch-Site':'same-origin','X-Hapa-Intent':'hell-week-native',...(cookie?{Cookie:cookie}:{})},body:body===undefined?undefined:body===null?'':JSON.stringify(body)});
   let size=0,chunks=[];for await(const chunk of res.body){size+=chunk.length;if(size>32768){controller.abort();throw Error('Native response exceeds32KiB.');}chunks.push(chunk);}
   const data=JSON.parse(Buffer.concat(chunks).toString('utf8'));
   if(res.status===404&&route.startsWith('/api/cards/custody?')&&data.ok===false&&data.receipt===null)return null;
   if(!res.ok||data.ok!==true)throw Error('Native API did not confirm this action. Reconcile before retrying.');
   if(route==='/api/local-ui-session'){cookie=(res.headers.get('set-cookie')||'').split(';')[0];if(!cookie)throw Error('Native session unavailable.');}
   return data;
  }finally{clearTimeout(timer);}
 }
 return {async health(){const h=await request('/api/health');if(h.service!=='hapa-avatar-builder'||h.store!==path.join(root,'data/avatar-store.json'))throw Error('Native API belongs to a different owner.');},
  async get(id){const r=await request('/api/cards/custody?cardId='+encodeURIComponent(id));if(r&&r.cardId!==id)throw Error('Wrong native Card returned.');return r?.receipt||null;},
  async create(card,author,evidenceRef){await request('/api/local-ui-session',null);return request('/api/cards/custody/ensure',{card,actorId:author,evidenceRef});}};
}
async function custody({root,profile,packet,ordinal,action,apiBase,author},dependencies={}){
 const started=Date.now();if(!['check','create'].includes(action)||!Number.isInteger(ordinal)||ordinal<0||typeof author!=='string'||!author.trim()||author.length>200)throw Error('Invalid exact custody action.');
 const raw=await bounded(packet,512*1024),{validate}=require(path.join(root,'electron/hell-week-reviewed-designs.cjs')),spec=validate(raw);
 if(ordinal>=spec.cards.length)throw Error('Design ordinal outside frozen set.');
 const dir=path.join(profile,'Hell Week Runs',spec.id);if(await fs.realpath(dir)!==dir)throw Error('Native run directory redirected.');
 await bounded(path.join(dir,'run.json'),128*1024);
 const refuse=async()=>{throw Error('Custody cannot execute providers or artwork.');};
 const engine=dependencies.engine||require(path.join(root,'electron/hell-week-generation.cjs')).createHellWeekGeneration({userDataPath:profile,credentialStore:{read:refuse},fetchImpl:refuse,registerCard:refuse,
  mediaStore:require(path.join(root,'electron/hell-week-storage.cjs')).createHellWeekStorage({configFile:path.join(profile,'hell-week-storage.json')})});
 const run=await engine.status({id:spec.id,offset:ordinal,limit:1});const native=run.cards?.[0],expected=spec.cards[ordinal];
 if(run.storageError)throw Error('Native design storage unavailable: '+run.storageError);
 if(run.reviewedDesigns?.packetHash!==spec.packetHash||run.phase==='reviewed-design-import'||run.cards?.length!==1||!native||
  canonical(native.reviewedDesign?.source)!==canonical(expected.source)||native.reviewedDesign?.promptSha256!==expected.promptSha256||
  native.reviewedDesign?.recordJson!==expected.recordJson||native.reviewedDesign?.packetHash!==spec.packetHash||canonical(native.design)!==canonical(expected.design)||native.id!==spec.id+'-card-'+hash(expected.source.id+':'+expected.source.revision).slice(0,20))throw Error('Saved native design differs from the frozen source.');
 const card=semanticCard(native,spec,author),{createCardSemanticSnapshot}=await import(pathToFileURL(path.join(root,'server/card-custody-service.mjs')).href);
 const snapshot=createCardSemanticSnapshot(card),snapshotDigest=hash(canonical(snapshot)),revision='created-'+snapshotDigest.slice(0,16),api=dependencies.api||client(apiBase,root);
 await api.health();let receipt=await api.get(card.id),created=false;
 if(receipt)verifyReceipt(receipt,card.id,revision,snapshot);
 if(action==='create'&&!receipt){
  if(Date.now()-started>30000)throw Error('Insufficient creation/readback reserve; check again before creating.');
  const saved=await api.create(card,author,`dreamer:${spec.packet.request_id}:${expected.source.id}/${expected.source.revision}:${expected.source.digest}`);
  verifyReceipt(saved.receipt,card.id,revision,snapshot);created=saved.created===true;
  receipt=verifyReceipt(await api.get(card.id),card.id,revision,snapshot);
  if(canonical(receipt)!==canonical(saved.receipt))throw Error('Native creation and readback disagree; reconcile without another write.');
 }
 return {ok:true,owner:'hapa-avatar-builder',id:spec.id,packetHash:spec.packetHash,action,source:expected.source,nativeCardId:card.id,
  promptSha256:expected.promptSha256,semanticSnapshotDigest:snapshotDigest,created,exists:!!receipt,receipt,
  artworkState:native.image?'saved':'not_saved',publication:{state:'not_checked',durableAcknowledgement:false},nativeDispatch:false};
}
if(require.main===module){
 if(process.env.HAPA_DREAMER_ROLE!=='card-custody')throw Error('Explicit custody worker role required.');
 const [root,profile,packet,index,action,apiBase,author,...extra]=process.argv.slice(2);if(extra.length)throw Error('Unexpected arguments.');
 custody({root,profile,packet,ordinal:Number(index),action,apiBase,author}).then(r=>console.log(JSON.stringify(r))).catch(e=>{const {safeError}=require(path.join(root,'electron/hell-week-generation.cjs'));console.error(JSON.stringify({ok:false,error:safeError(e),nextAction:'Inspect the exact saved design and reconcile; do not replay creation.'}));process.exitCode=1;});
}
module.exports={custody,semanticCard,verifyReceipt,client};
