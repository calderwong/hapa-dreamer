async function openEvidenceCycle(id,mine=false){
 showDetail('Prepare Lore + Cards',[el('p','loading','Checking the selected evidence…')],'Selected source');
 try{const ev=await api('/v1/dreamer/evidence/detail?id='+encodeURIComponent(id));await openCycleEditor({purpose:'Cultivate '+ev.title.slice(0,450),sources:[ev.source_id],evidence:[ev],cultivate:true,mine});}
 catch(e){showDetail('Selected evidence unavailable',[empty('Cycle was not prepared',e.message)],'Selected source');}
}

async function cycleEvidencePicker(selected=[]){
 const box=el('fieldset'),search=el('input'),choices=el('div','ordered-picker'),status=el('p','muted');
 for(const ev of selected){const label=el('label','check-row'),input=el('input');input.type='checkbox';input.name='cycle_evidence';input.value=ev.id;input.checked=true;label.append(input,document.createTextNode(ev.title+' · '+ev.source_id));choices.append(label);}
 box.append(el('legend','','Evidence for new Lore and Cards'));search.type='search';search.placeholder='Find saved evidence';search.setAttribute('aria-label','Find cycle evidence');
 async function find(){status.textContent='Reading saved evidence…';try{const kept=new Map([...choices.querySelectorAll('input:checked')].map(i=>[i.value,i.closest('label')])),data=await api('/v1/dreamer/evidence?limit=100&q='+encodeURIComponent(search.value));choices.replaceChildren(...kept.values());for(const ev of data.items){if(kept.has(ev.id))continue;const label=el('label','check-row'),input=el('input');input.type='checkbox';input.name='cycle_evidence';input.value=ev.id;label.append(input,document.createTextNode(ev.title+' · '+ev.source_id));choices.append(label);}status.textContent='Choose evidence from the saved sources selected above. Up to 100 matches are shown; refine the search to find others.';}catch(e){status.textContent=e.message;}}
 search.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();find();}});box.append(search,button('Find cycle evidence',find,true),status,choices);await find();return box;
}

function cultivationRows(title,fields,onChange=()=>{}){
 const box=panel(title),rows=el('div'),items=[];
 function add(values={}){if(values instanceof Event)values={};const row=el('fieldset'),entry={row};row.append(el('legend','',title+' item'));for(const [key,label,type] of fields){const f=type==='choice'?choiceField(key,label,[['string','Text'],['boolean','Boolean'],['integer','Integer'],['number','Number']]):field(key,label,type||'text');entry[key]=f.querySelector('input,textarea,select');if(values[key]!==undefined)entry[key].value=String(values[key]);row.append(f);}row.append(button('Remove '+title.toLowerCase()+' item',()=>{row.remove();items.splice(items.indexOf(entry),1);onChange();},true));items.push(entry);rows.append(row);onChange();}
 box.append(rows,button('Add '+title.toLowerCase()+' item',add,true));
 return {box,add,read:()=>items.map(item=>Object.fromEntries(fields.map(([key])=>[key,item[key].value])))};
}

async function openLoreCardsEditor(run,plan){
 const form=el('form'),status=el('p','muted','Loading existing concepts…');status.setAttribute('role','status');
 form.append(field('actor','Attributed author / agent'),field('lore_title','Lore title'),field('lore_text','Lore · authored interpretation, not a source quotation','textarea'),el('p','muted','The Lore and every new design cite the same evidence frozen in this cycle. Existing concepts keep their original design; this set records their new occurrence.'),status);
 const evidence=el('div','tags');for(const id of run.manifest.source_refs)evidence.append(button('Read selected evidence',()=>evidenceDetail({id}),true));form.append(evidence);
 const candidates=el('div'),entries=[],emptyReason=field('no_candidate_reason','If no Card is useful, explain why','textarea'),setTitle=field('set_title','Card set title');form.append(setTitle,candidates,emptyReason);
 const save=button('Save Lore and Card consideration',()=>form.requestSubmit());form.append(save,button('Back to cycle',()=>runDetail(run.id),true));showDetail('Author Lore + Cards',[form],'One evidence selection · complete designs');
 try{
  const data=await api('/v1/dreamer/records?kind=card_design&limit=100'),designs=data.items.filter(r=>!r.restricted_sources?.length);
  function counts(){const has=entries.length>0;setTitle.hidden=!has;setTitle.querySelector('input').required=has;emptyReason.hidden=has;emptyReason.querySelector('textarea').required=!has;status.textContent=entries.length+' candidates in this selection. Zero is valid; no model has been dispatched.';}
  let miningReview=null,mined=[];
  if(run.manifest.stages.some(p=>p.action==='mine')){const ref=run.units.find(u=>u.stage==='0')?.result.outputs?.[0];if(!ref)throw new Error('Complete mining and review its candidates before authoring Lore.');const finding=await api('/v1/dreamer/records/detail?id='+encodeURIComponent(ref.id));if(!finding.body.review)throw new Error('Review the mined candidates before authoring Lore.');miningReview={id:finding.id,revision:finding.revision,digest:finding.digest};mined=finding.body.candidates.filter(c=>finding.body.review.decisions.some(d=>d.concept_id===c.concept_id&&d.disposition==='accepted'));form.prepend(el('p','prose','Using mined review edition '+finding.revision+' · '+mined.length+' accepted concepts.'),button('Read mined review',()=>recordDetail(miningReview),true));}
  function add(seed=null){if(seed instanceof Event)seed=null;
   if(entries.length>=128){status.textContent='This selection has reached its 128-candidate bound. Split larger evidence selections explicitly.';return;}
   const box=el('fieldset'),entry={box};box.append(el('legend','','Card candidate'));
   const mode=choiceField('mode','Use a new or existing concept',[['new','New six-field design'],['reuse','Reuse an exact saved design']]),reuse=choiceField('reuse','Existing design',designs.map(r=>[r.id,r.title+' · '+(r.body.concept_id||r.id)+' · edition '+r.revision])),fresh=el('div');
   const inputs={};for(const [key,label,type] of [['concept_id','Stable concept key · e.g. memory.source-lantern'],['name','A · Card name'],['description','B · Description','textarea'],['flavor_text','C · Flavor text · authored lore','textarea'],['image_prompt','F · Image prompt · subject, composition, symbolism, palette, style, orientation and exclusions','textarea']]){const f=field(key,label,type);inputs[key]=f.querySelector('input,textarea');fresh.append(f);}
   if(seed){inputs.concept_id.value=seed.concept_id;inputs.name.value=seed.title;inputs.description.value=seed.text;}
   const existing=seed&&designs.find(r=>r.body.concept_id===seed.concept_id);if(existing){mode.querySelector('select').value='reuse';reuse.querySelector('select').value=existing.id;}
   const abilities=cultivationRows('Abilities',[['name','Name'],['purpose','Purpose'],['trigger','Trigger / preconditions'],['effect','Effect'],['limits','Limits'],['implementation_status','Implementation status · distinguish lore and executable work']]);
   const parameters=cultivationRows('Parameters',[['name','Name'],['type','Type','choice'],['value','Value'],['domain','Unit or domain'],['constraints','Constraints'],['purpose','Purpose']],()=>{reason.querySelector('input').required=parameters.read().length===0;});
   const reason=field('no_parameters_reason','E · Reason if no parameters apply','text','Narrative concept; no operational or game parameters.');fresh.append(abilities.box,parameters.box,reason);box.append(mode,reuse,fresh);
   function display(){const isNew=mode.querySelector('select').value==='new';fresh.hidden=!isNew;reuse.hidden=isNew;for(const i of fresh.querySelectorAll('input,textarea,select'))i.disabled=!isNew;}
   mode.addEventListener('change',display);display();entry.read=()=>{if(mode.querySelector('select').value==='reuse'){const r=designs.find(r=>r.id===reuse.querySelector('select').value);if(!r)throw new Error('Choose an existing design.');return {record:{id:r.id,revision:r.revision,digest:r.digest}};}
    const typed=parameters.read().map(p=>{if(p.type==='boolean'){if(!['true','false'].includes(p.value))throw new Error('Boolean parameters use true or false.');p.value=p.value==='true';}else if(p.type!=='string'){if(!p.value.trim())throw new Error('Supply a numeric parameter value.');p.value=Number(p.value);if(!Number.isFinite(p.value)||(p.type==='integer'&&!Number.isInteger(p.value)))throw new Error('Parameter does not match its number type.');}return p;});
    return {design:{...Object.fromEntries(Object.entries(inputs).map(([k,i])=>[k,i.value])),abilities:abilities.read(),parameters:typed,no_parameters_reason:reason.querySelector('input').value}};};
   box.append(button('Remove candidate',()=>{box.remove();entries.splice(entries.indexOf(entry),1);counts();},true));entries.push(entry);candidates.append(box);counts();
  }
  form.insertBefore(button('Add Card candidate',add,true),emptyReason);for(const c of mined.filter(c=>c.category==='card'))add(c);counts();
  if(!run.manifest.source_refs.length){status.textContent='This cycle has no frozen evidence. Prepare a new cycle with the selected evidence before authoring.';save.disabled=true;return;}
  form.addEventListener('submit',async e=>{e.preventDefault();if(!form.reportValidity())return;save.disabled=true;status.textContent='Saving Lore, complete designs and exact set membership together…';try{const f=new FormData(form),bundle={...(miningReview?{mining_review:miningReview}:{}),actor:f.get('actor'),narrative:{kind:'narrative_entry',title:f.get('lore_title'),source_refs:run.manifest.source_refs,body:{text:f.get('lore_text'),layer:'lore',author:f.get('actor')}},cards:entries.map(e=>e.read()),set_title:f.get('set_title'),no_candidate_reason:f.get('no_candidate_reason')};await api('/v1/dreamer/cycles/advance',{run_id:run.id,step:plan.step,bundle},crypto.randomUUID());await runDetail(run.id);}catch(err){status.textContent=err.message+' Inspect the cycle before retrying an uncertain response.';}finally{save.disabled=false;}});
 }catch(e){status.textContent=e.message;save.disabled=true;}
}
