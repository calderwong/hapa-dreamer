// File-based, single Node process, real owner import + Hypercore in disposable fixture.
const fs=require('node:fs/promises'),path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
(async()=>{
 if(process.env.HAPA_DREAMER_ROLE!=='custody-fixture')throw Error('Fixture role required.');
 const [packet,profile,root]=process.argv.slice(2),{custody,publicationState}=require('../scripts/builder_custody.cjs');
 const {AvatarCardCustodyService}=await import(pathToFileURL(path.join(root,'server/card-custody-service.mjs')).href);
 let paid=0,creates=0;const refuse=async()=>{paid++;throw Error('No provider allowed.');};
 const engine=require(path.join(root,'electron/hell-week-generation.cjs')).createHellWeekGeneration({userDataPath:profile,credentialStore:{read:refuse},fetchImpl:refuse,registerCard:refuse,mediaStore:{root:path.join(profile,'external-fixture'),preflight:async()=>({ok:true}),access:async()=>({ok:true})}});
 const raw=await fs.readFile(packet,'utf8'),run=await engine.importDesigns(raw);await engine.pause({id:run.id});
 const control=path.join(profile,'Hell Week Runs',run.id,'control.json'),before=await fs.readFile(control,'utf8');
 const service=new AvatarCardCustodyService({root:path.join(profile,'custody')}),api={health:async()=>{},get:id=>service.get(id),create:async(card,actorId,evidenceRef)=>{creates++;return service.ensure({card,actorId,evidenceRef});}};
 const opts={root,profile,packet,ordinal:0,apiBase:'http://127.0.0.1:8797',author:'Fixture',action:'check'};
 await assert.rejects(custody({...opts,action:'create'},{engine:{status:async()=>({storageError:'External identity probe unavailable'})},api}),/Native design storage unavailable: External identity probe unavailable/);
 const empty=await custody(opts,{engine,api});assert.equal(empty.exists,false);
 // Lost mutation response, then a second lost read response: no new origin is born.
 await assert.rejects(custody({...opts,action:'create'},{engine,api:{...api,create:async(...args)=>{await api.create(...args);throw Error('lost response');}}}));
 await assert.rejects(custody(opts,{engine,api:{...api,get:async id=>{await api.get(id);throw Error('second interruption');}}}));
 const recovered=await custody(opts,{engine:{status:async()=>{throw Error('Existing origin read must not touch external storage');}},api});assert.equal(recovered.exists,true);assert.equal(recovered.publication.durableAcknowledgement,false);
 const again=await custody({...opts,action:'create'},{engine,api});assert.deepEqual(again.receipt,recovered.receipt);assert.equal(again.created,false);assert.equal(creates,1);
 // Same identity with different semantics must be rejected before any owner write.
 await assert.rejects(custody({...opts,author:'Different author',action:'create'},{engine,api}));assert.equal(creates,1);
 const alteredEngine={status:async args=>{const r=await engine.status(args);r.cards[0].design.summary='Changed behind the exact source';return r;}};
 await assert.rejects(custody({...opts,action:'create'},{engine:alteredEngine,api}));assert.equal(creates,1);
 const corrupt={...api,get:async id=>({...await api.get(id),cardRecordDigest:'f'.repeat(64)})};
 await assert.rejects(custody(opts,{engine,api:corrupt}));
 const {AvatarOverwindOrigin}=await import(pathToFileURL(path.join(root,'server/avatar-overwind-origin.mjs')).href);
 const outboxPath=path.join(profile,'data/overwind/origin-outbox.sqlite3'),origin=new AvatarOverwindOrigin({dbPath:outboxPath,token:'fixture'});
 try{
  const readApi={origin:async()=>({ok:true,outboxPath})};
  const absent=await publicationState(profile,readApi,recovered.receipt,recovered.source);assert.equal(absent.state,'not_staged');
  const deps={engine,api:{...api,...readApi},publicationRoot:profile,origin};
  const staged=await custody({...opts,action:'stage'},deps);
  assert.equal(staged.publication.state,'pending');assert.equal(staged.publication.delivery.sent,0);
  const selection={eventId:staged.publication.eventId,eventDigest:staged.publication.eventDigest};
  await assert.rejects(custody({...opts,action:'stage'},deps),/already has a native event/);
  await assert.rejects(custody({...opts,action:'send',selection:{...selection,eventDigest:'wrong'}},deps),/event changed/);
  const health=origin.health(),pending=await publicationState(profile,readApi,recovered.receipt,recovered.source);assert.equal(pending.state,'pending');assert.equal(pending.durableAcknowledgement,false);assert.deepEqual(origin.health(),health);
  for(let i=0;i<2;i++){
   const lost=await custody({...opts,action:'send',selection},{...deps,fetchImpl:async()=>{throw Error('Lost exact acknowledgement');}});
   assert.equal(lost.publication.durableAcknowledgement,false);assert.equal(lost.publication.delivery.status.attempts,i+1);
  }
  const sent=await custody({...opts,action:'send',selection},{...deps,fetchImpl:async(url,options)=>{
   const events=JSON.parse(options.body).events;assert.equal(events.length,1);assert.equal(events[0].event_id,selection.eventId);assert.equal(events[0].visibility,'private');
   return new Response(JSON.stringify({results:[{event_id:selection.eventId,durable:true,outcome:'idempotent_duplicate',ledger_position:31}]}));
  }});assert.equal(sent.publication.durableAcknowledgement,true);
  const replay=await custody({...opts,action:'send',selection},{...deps,fetchImpl:async()=>{throw Error('Acknowledged event must not dispatch');}});assert.equal(replay.publication.delivery.sent,0);
  const ack=await publicationState(profile,readApi,recovered.receipt,recovered.source);assert.equal(ack.durableAcknowledgement,true);assert.equal(ack.ledgerPosition,31);assert.equal(ack.visibility,'private');
  await assert.rejects(publicationState(profile,readApi,recovered.receipt,{...recovered.source,digest:'f'.repeat(64)}));
  await assert.rejects(publicationState(profile,{origin:async()=>({outboxPath:'/wrong-owner'})},recovered.receipt,recovered.source));
 }finally{origin.close();}
 assert.equal(await fs.readFile(control,'utf8'),before);assert.equal(paid,0);
 const final=await engine.status({id:run.id,includeCards:false});assert.equal(final.imageCount,0);assert.equal(final.attempts,0);
 console.log(JSON.stringify({ok:true,nativeCoreCreates:creates,providerCalls:paid,interruptions:2,pauseUnchanged:true,receipt:recovered.receipt}));
})().catch(e=>{console.error(e);process.exitCode=1;});
