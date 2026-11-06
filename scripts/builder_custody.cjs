// One exact design -> native custody API / native selected outbox methods.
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
   if(!res.ok||(data.ok!==true&&!(route==='/api/overwind/card-origin/status'&&data.ok===false)))throw Error('Native API did not confirm this action. Reconcile before retrying.');
   if(route==='/api/local-ui-session'){cookie=(res.headers.get('set-cookie')||'').split(';')[0];if(!cookie)throw Error('Native session unavailable.');}
   return data;
  }finally{clearTimeout(timer);}
 }
 return {async health(){const h=await request('/api/health');if(h.service!=='hapa-avatar-builder'||h.store!==path.join(root,'data/avatar-store.json'))throw Error('Native API belongs to a different owner.');},
  async origin(){return request('/api/overwind/card-origin/status');},
  async get(id){const r=await request('/api/cards/custody?cardId='+encodeURIComponent(id));if(r&&r.cardId!==id)throw Error('Wrong native Card returned.');return r?.receipt||null;},
  async create(card,author,evidenceRef){await request('/api/local-ui-session',null);return request('/api/cards/custody/ensure',{card,actorId:author,evidenceRef});}};
}
async function publicationState(root,api,receipt,source){
 // Exact read-only native projection. Never open a writer or a replacement DB.
 const status=await api.origin(),file=path.join(root,'data/overwind/origin-outbox.sqlite3');
 if(status.outboxPath!==file||await fs.realpath(file)!==file)throw Error('Native outbox identity differs from its registered owner.');
 const {DatabaseSync}=require('node:sqlite'),db=new DatabaseSync(file,{readOnly:true});
 try{
  const globalId='hapa-card:v1:'+Buffer.from(receipt.originNodeId).toString('base64url')+':'+Buffer.from(receipt.cardId).toString('base64url');
  const row=db.prepare('SELECT event_id,event_digest,origin_sequence,revision,state,length(CAST(receipt_json AS BLOB)) receipt_bytes,length(CAST(event_json AS BLOB)) bytes FROM outbox WHERE card_id=? ORDER BY origin_sequence DESC LIMIT 1').get(globalId);
  const prior=db.prepare("SELECT count(*) n,min(origin_sequence) first FROM outbox WHERE state!='acknowledged' AND origin_sequence<?").get(row?row.origin_sequence:Number.MAX_SAFE_INTEGER);
  const base={state:row?.state||'not_staged',durableAcknowledgement:false,globalCardId:globalId,precedingUnacknowledged:Number(prior.n),firstUnacknowledgedSequence:prior.first===null?null:Number(prior.first),scope:'Exact selected Card; earlier events are not uploaded by this read'};
  if(!row)return base;
  if(row.bytes>512*1024||Number(row.receipt_bytes||0)>32768)throw Error('Selected publication metadata exceeds its read bound.');
  const event=JSON.parse(db.prepare('SELECT event_json FROM outbox WHERE event_id=?').get(row.event_id).event_json),card=event.payload?.card?.content?.authoritative;
  const custody=card?.custody,reviewed=card?.reviewedDesign||card?.cardRecord?.hellWeek?.reviewedDesign;
  if(event.card_id!==globalId||custody?.cardCoreKey!==receipt.cardCoreKey||custody?.cardRecordDigest!==receipt.cardRecordDigest||canonical(reviewed?.source)!==canonical(source))throw Error('Native publication does not match this exact design and origin.');
  const unsigned=JSON.parse(JSON.stringify(event));delete unsigned.digests.event;
  if('sha256:'+hash(canonical(unsigned))!==row.event_digest||event.digests.event!==row.event_digest||event.digests.content!=='sha256:'+hash(canonical(event.payload)))throw Error('Native publication digest verification failed.');
  const ackRaw=db.prepare('SELECT receipt_json FROM outbox WHERE event_id=?').get(row.event_id).receipt_json;
  const ack=ackRaw?JSON.parse(ackRaw):null,cursor=Number(ack?.overwind_watermark||ack?.ledger_position||ack?.cursor||0);
  const acknowledged=row.state==='acknowledged'&&ack?.event_id===row.event_id&&ack?.durable===true&&Number.isSafeInteger(cursor)&&cursor>0&&['accepted','idempotent_duplicate'].includes(ack?.outcome);
  return {...base,eventId:row.event_id,eventDigest:row.event_digest,originSequence:Number(row.origin_sequence),revision:Number(row.revision),visibility:event.visibility,durableAcknowledgement:acknowledged,ledgerPosition:acknowledged?cursor:null};
 }finally{db.close();}
}
async function custody({root,profile,packet,ordinal,action,apiBase,author,selection={}},dependencies={}){
 const started=Date.now();if(!['check','create','stage','send'].includes(action)||!Number.isInteger(ordinal)||ordinal<0||typeof author!=='string'||!author.trim()||author.length>200)throw Error('Invalid exact custody action.');
 const raw=await bounded(packet,512*1024),{validate}=require(path.join(root,'electron/hell-week-reviewed-designs.cjs')),spec=validate(raw);
 if(ordinal>=spec.cards.length)throw Error('Design ordinal outside frozen set.');
 const dir=path.join(profile,'Hell Week Runs',spec.id);if(await fs.realpath(dir)!==dir)throw Error('Native run directory redirected.');
 const control=JSON.parse(await bounded(path.join(dir,'run.json'),128*1024)),expected=spec.cards[ordinal];
 if(control.reviewedDesigns?.packetHash!==spec.packetHash||control.phase==='reviewed-design-import'||control.totalCards!==spec.cards.length)throw Error('Native import differs from the frozen packet.');
 let native={id:spec.id+'-card-'+hash(expected.source.id+':'+expected.source.revision).slice(0,20),design:expected.design,reviewedDesign:{source:expected.source}},artworkState='not_inspected';
 if(action==='create'){
  const refuse=async()=>{throw Error('Custody cannot execute providers or artwork.');};
  const engine=dependencies.engine||require(path.join(root,'electron/hell-week-generation.cjs')).createHellWeekGeneration({userDataPath:profile,credentialStore:{read:refuse},fetchImpl:refuse,registerCard:refuse,
   mediaStore:require(path.join(root,'electron/hell-week-storage.cjs')).createHellWeekStorage({configFile:path.join(profile,'hell-week-storage.json')})});
  const run=await engine.status({id:spec.id,offset:ordinal,limit:1}),saved=run.cards?.[0];
  if(run.storageError)throw Error('Native design storage unavailable: '+run.storageError);
  if(run.reviewedDesigns?.packetHash!==spec.packetHash||run.phase==='reviewed-design-import'||run.cards?.length!==1||!saved||
   canonical(saved.reviewedDesign?.source)!==canonical(expected.source)||saved.reviewedDesign?.promptSha256!==expected.promptSha256||
   saved.reviewedDesign?.recordJson!==expected.recordJson||saved.reviewedDesign?.packetHash!==spec.packetHash||canonical(saved.design)!==canonical(expected.design)||saved.id!==native.id)throw Error('Saved native design differs from the frozen source.');
  native=saved;artworkState=native.image?'saved':'not_saved';
 }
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
 const publicationRoot=dependencies.publicationRoot||root;
 let publication={state:'origin_required',durableAcknowledgement:false};
 if(receipt)try{publication=await publicationState(publicationRoot,api,receipt,expected.source);}catch(e){publication={state:'unavailable',durableAcknowledgement:false,reason:require(path.join(root,'electron/hell-week-generation.cjs')).safeError(e)};}
 if(['stage','send'].includes(action)){
  if(!receipt||publication.state==='unavailable'||Date.now()-started>30000)throw Error('Verified origin/publication and sufficient commit/readback reserve required.');
  if(action==='send'&&(publication.eventId!==selection.eventId||publication.eventDigest!==selection.eventDigest||!selection.eventId||!selection.eventDigest))throw Error('Selected native publication event changed; inspect before sending.');
  if(action==='stage'&&publication.state!=='not_staged')throw Error('This design already has a native event; inspect it instead of restaging.');
  // Reuse the canonical owner core, never SQL writes or the global sync route.
  const {AvatarOverwindOrigin}=await import(pathToFileURL(path.join(root,'server/avatar-overwind-origin.mjs')).href);
  const {resolveOverwindToken}=await import(pathToFileURL(path.join(root,'server/avatar-overwind-subscriber.mjs')).href);
  const file=path.join(publicationRoot,'data/overwind/origin-outbox.sqlite3'),status=await api.origin();
  if(status.outboxPath!==file||await fs.realpath(file)!==file)throw Error('Exact native outbox identity required.');
  const origin=dependencies.origin||new AvatarOverwindOrigin({dbPath:file,token:action==='send'?resolveOverwindToken({}):''});
  let delivery;
  try{
   if(action==='stage'){
    const staged=origin.stageCustodiedDesign({...card,createdAt:receipt.createdAt,visibility:'private',custody:receipt,design:native.design,
     reviewedDesign:{source:expected.source,promptSha256:expected.promptSha256,packetHash:spec.packetHash}});
    delivery={created:staged.created,sent:0};
   }else delivery=await origin.uploadExact(selection.eventId,selection.eventDigest,dependencies.fetchImpl);
  }finally{if(!dependencies.origin)origin.close();}
  publication={...await publicationState(publicationRoot,api,receipt,expected.source),delivery};
 }
 return {ok:true,owner:'hapa-avatar-builder',id:spec.id,packetHash:spec.packetHash,action,source:expected.source,nativeCardId:card.id,
  promptSha256:expected.promptSha256,semanticSnapshotDigest:snapshotDigest,created,exists:!!receipt,receipt,
  artworkState,publication,nativeDispatch:false};
}
if(require.main===module){
 if(process.env.HAPA_DREAMER_ROLE!=='card-custody')throw Error('Explicit custody worker role required.');
 const [root,profile,packet,index,action,apiBase,author,selected,...extra]=process.argv.slice(2);if(extra.length||selected?.length>2048)throw Error('Unexpected arguments.');
 custody({root,profile,packet,ordinal:Number(index),action,apiBase,author,selection:selected?JSON.parse(selected):{}}).then(r=>console.log(JSON.stringify(r))).catch(e=>{const {safeError}=require(path.join(root,'electron/hell-week-generation.cjs'));console.error(JSON.stringify({ok:false,error:safeError(e),nextAction:'Inspect the exact saved design and reconcile; do not replay writes.'}));process.exitCode=1;});
}
module.exports={custody,semanticCard,verifyReceipt,client,publicationState};
