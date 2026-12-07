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
async function artworkRuns(after='',previous=[]){
 showDetail('Saved Card artwork',[el('p','loading','Reading existing native run choices…')]);
 try{
  const r=await api('/v1/dreamer/native-cards/runs?'+new URLSearchParams({after}));
  const nodes=[el('p','muted','Choose a saved run. Images remain in Builder’s external store; missing files are never regenerated.')];
  for(const run of r.items){const p=panel(run.name);p.append(badge(run.state),el('p','muted',run.error||run.designs+' planned designs'));if(!run.error)p.append(button('Open artwork gallery',()=>artworkGallery(run.id),true));nodes.push(p);}
  if(!r.items.length)nodes.push(empty('No saved runs in this page','No capture or model was started.'));
  if(previous.length)nodes.push(button('Previous artwork runs',()=>artworkRuns(previous.at(-1),previous.slice(0,-1)),true));
  if(r.next_cursor)nodes.push(button('Next artwork runs',()=>artworkRuns(r.next_cursor,[...previous,after]),true));
  showDetail('Saved Card artwork',nodes,'Owner artifacts · source-linked');
 }catch(e){showDetail('Artwork catalog unavailable',[el('p','attention',e.message)]);}
}
async function artworkGallery(run_id,selection={},after=0,watermark='',previous=[]){
 showDetail('Card artwork',[el('p','loading','Reading saved output receipts…')]);
 try{
  const params={run_id,after,limit:6,...selection};if(watermark)params.watermark=watermark;
  const d=await api('/v1/dreamer/native-cards/gallery?'+new URLSearchParams(params));
  const form=el('form','inline-form'),query=field('q','Search Card text and prompts','text',selection.q||''),state=field('state','Exact native state (optional)','text',selection.state||'');
  query.querySelector('input').required=false;state.querySelector('input').required=false;
  const filters=[choiceField('artwork','Artwork receipt',[['','All'],['saved','Saved receipt'],['pending','No saved receipt']]),choiceField('custody','Custody receipt',[['','All'],['recorded','Recorded'],['not_recorded','Not recorded']]),choiceField('order','Native design order',[['forward','First to last'],['reverse','Last to first']])];
  for(const f of filters)f.querySelector('select').value=selection[f.querySelector('select').name]|| (f.querySelector('select').name==='order'?'forward':'');
  const submit=el('button','hapa-btn','Search this run');submit.type='submit';form.append(query,...filters,state,submit);
  form.addEventListener('submit',e=>{e.preventDefault();submit.disabled=true;artworkGallery(run_id,Object.fromEntries(new FormData(form)));});
  const grid=el('div','artwork-grid'),c=d.coverage;
  const nodes=[button('Choose another run',()=>artworkRuns(),true),form,
   el('p','muted',d.scope),el('p','prose',d.items.length+' matches in '+c.inspected+' inspected designs · '+c.end+' of '+d.saved_designs+' positions visited in this direction.'),
   el('p','muted',c.remaining?c.remaining+' positions remain. Continue the search to inspect them.':'Reached the end of this run.'),grid];
  const back=()=>artworkGallery(run_id,selection,after,d.watermark,previous);
  for(const item of d.items){const p=el('article','hapa-card');p.append(el('h3','',item.title));if(item.artwork)p.append(artworkImage(item));else p.append(el('p','muted','No saved artwork receipt'));p.append(badge(item.native_state||'not recorded'),el('p','muted',item.models?.imageModel||'Image model not recorded'),button('Read design, prompt & receipts',()=>nativeCardDetail(run_id,item.ordinal,back),true));grid.append(p);}
  if(!d.items.length)grid.append(empty('No matching designs in this inspected range',c.remaining?'Continue the search or change the filters.':'Try a different phrase or filter.'));
  if(d.unavailable.length){const issues=panel('Designs that could not be inspected');for(const item of d.unavailable)issues.append(el('p','attention','Native position '+(item.ordinal+1)+': '+item.reason));nodes.push(issues);}
  if(previous.length)nodes.push(button('Previous gallery results',()=>artworkGallery(run_id,selection,previous.at(-1),d.watermark,previous.slice(0,-1)),true));
  if(d.next_offset!==null)nodes.push(button('Continue gallery search',()=>artworkGallery(run_id,selection,d.next_offset,d.watermark,[...previous,after]),true));
  nodes.push(button('Refresh this search',()=>artworkGallery(run_id,selection),true));
  showDetail(d.name,nodes,'Saved artwork gallery');
 }catch(e){showDetail('Artwork search unavailable',[el('p','attention',e.message),button('Refresh this search',()=>artworkGallery(run_id,selection),true),button('Choose another run',()=>artworkRuns(),true)]);}
}
