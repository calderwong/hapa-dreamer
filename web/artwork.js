/* Images stay at Builder; display reads use the authenticated exact-receipt route. */
function artworkImage(d){
 const box=el('figure','artwork-frame'),status=el('figcaption','muted','Loading saved artwork…'),img=el('img');img.alt=d.draft?.name||d.title||'Saved native Card artwork';img.loading='lazy';img.decoding='async';img.width=d.artwork.width;img.height=d.artwork.height;
 img.src='/v1/dreamer/native-cards/artwork?'+new URLSearchParams({run_id:d.run_id,ordinal:d.ordinal,revision:d.artwork_revision});
 img.addEventListener('load',()=>{status.textContent='Saved owner artwork · '+d.artwork.width+' × '+d.artwork.height;});
 img.addEventListener('error',()=>{img.remove();status.textContent='Artwork unavailable. Open its details to inspect the receipt and external-store state. No generation or automatic retry occurred.';});box.append(img,status);return box;
}
function artworkNodes(d){
 if(!d.artwork)return [el('p','muted','No saved artwork for this native design.')];
 const models=d.raw?.models||d.models||{},nodes=[artworkImage(d),el('p','muted','Native image model: '+(models.imageModel||'not recorded')+' · quality '+(models.quality||'not recorded')+' · saved '+date(d.artwork.receivedAt)),jsonDetails('Artwork, usage and exact digest',d.artwork)];
 nodes.push(el('p','muted','Recorded cost: unavailable in this native receipt. Token usage remains available above.'));
 if(d.native_registration)nodes.push(el('p','muted','Native custody: '+(d.native_registration.custody?.custodyState||'not recorded')+' · replication '+(d.native_registration.custody?.replicationState||'not recorded')),jsonDetails('Native registration and custody receipt · owner-reported',d.native_registration));
 return nodes;
}
async function artworkRuns(){
 showDetail('Saved Card artwork',[el('p','loading','Reading existing native run choices…')]);
 try{const r=await api('/v1/dreamer/native-cards/runs'),nodes=[el('p','muted','Choose a saved run. Images remain in Builder’s external store; missing files are never regenerated.')];
 for(const run of r.items){const p=panel(run.name);p.append(badge(run.state),el('p','muted',run.error||run.designs+' planned designs'),button('Open artwork gallery',()=>artworkGallery(run.id),true));nodes.push(p);}if(r.next_cursor)nodes.push(el('p','muted','More native runs are available through the paged native-design browser.'));showDetail('Saved Card artwork',nodes,'Owner artifacts · source-linked');
 }catch(e){showDetail('Artwork catalog unavailable',[el('p','attention',e.message)]);}
}
async function artworkGallery(run_id,after=0){
 showDetail('Card artwork',[el('p','loading','Reading saved output receipts…')]);
 try{const d=await api('/v1/dreamer/native-cards/designs?'+new URLSearchParams({run_id,after,limit:6})),grid=el('div','artwork-grid'),nodes=[button('Choose another run',()=>artworkRuns(),true),el('p','muted','Each image belongs to its saved native design. Model, prompt and custody details remain linked; a different Card is not a model variant.'),grid];
 for(const item of d.items){const p=el('article','hapa-card');p.append(el('h3','',item.title));if(item.artwork)p.append(artworkImage({...item,run_id}));else p.append(el('p','muted',item.error||'Artwork pending'));p.append(badge(item.native_state||'unavailable'),el('p','muted',item.models?.imageModel||'Image model not recorded'));if(!item.error)p.append(button('Read design, prompt & receipts',()=>nativeCardDetail(run_id,item.ordinal),true));grid.append(p);}
 if(!d.items.length)grid.append(empty('No saved designs in this run','Prepared runs can legitimately have no artwork.'));
 if(after)nodes.push(button('Previous artwork',()=>artworkGallery(run_id,Math.max(0,after-6)),true));if(d.next_offset!==null)nodes.push(button('Next artwork',()=>artworkGallery(run_id,d.next_offset),true));showDetail(d.name,nodes,'Saved artwork gallery');
 }catch(e){showDetail('Artwork unavailable',[el('p','attention',e.message)]);}
}
