// Capture the view at departure, then restore it after the exact edition reloads.
function detailReturn(action,returnLabel='Back to previous view'){
 const dialog=document.querySelector('#detail'),position=dialog.scrollTop;
 const active=document.activeElement;
 const label=dialog.contains(active)&&active.tagName==='BUTTON'?active.textContent:null;
 const matches=label?[...dialog.querySelectorAll('button')].filter(b=>b.textContent===label):[];
 const ordinal=matches.indexOf(active);
 return {returnLabel,returnTo:async()=>{
  await action();
  const button=label?[...dialog.querySelectorAll('button')].filter(b=>b.textContent===label)[ordinal]:null;
  if(button)button.focus({preventScroll:true});
  dialog.scrollTop=position;
 }};
}

function citationLink(citation,index,navigation){
 const title=citation.title||'Saved citation';
 const source=citation.source_id?' · '+citation.source_id:'';
 return button('Read source '+(index+1)+': '+title+source,
  ()=>evidenceDetail({id:citation.id},navigation()),true);
}
