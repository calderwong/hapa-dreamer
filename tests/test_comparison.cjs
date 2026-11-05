// Exact UI artwork association, in-process VM only: no browser, network or child.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('web/comparison.js','utf8');
(async()=>{
 let calls=0,shown=[];
 let native={card_id:'native-card',artwork:{sha256:'exact-image'},existing_design:{id:'design',revision:1,digest:'exact-design'}};
 const context=vm.createContext({URLSearchParams,api:async()=>{calls++;return native;},el:(tag,cls,text)=>({tag,textContent:text,remove(){this.removed=true;}}),artworkImage:d=>{shown.push(d.artwork.sha256);return {image:d.artwork.sha256};},button:()=>({button:true}),nativeCardDetail:()=>{}});
 vm.runInContext(source,context);
 const side={id:'design',revision:1,design_digest:'exact-design',owner_ordinal:0,owner_receipt:{run_id:'native-run',id:'native-card',image:{sha256:'exact-image'}}};
 function box(){return {children:[],append(...xs){this.children.push(...xs);}};}
 await context.comparisonArtwork(box(),side,{});assert.deepEqual(shown,['exact-image']);assert.equal(calls,1);
 for(const replacement of [{card_id:'other-card'},{artwork:{sha256:'other-image'}},{existing_design:{id:'other-design',revision:1,digest:'exact-design'}},{existing_design:{id:'design',revision:2,digest:'exact-design'}},{existing_design:{id:'design',revision:1,digest:'changed-design'}}]){
  const original=native;native={...native,...replacement};const target=box();await context.comparisonArtwork(target,side,{});assert.match(target.children[0].textContent,/no longer matches/);assert.equal(shown.length,1);native=original;
 }
 const before=calls,target=box();await context.comparisonArtwork(target,{...side,owner_receipt:null},{});assert.equal(calls,before);assert.equal(shown.length,1);assert.match(target.children[0].textContent,/No artwork recorded/);
 console.log(JSON.stringify({ok:true,checks:7,scope:'Exact UI receipt association; unmatched and absent artwork never uses another run image.'}));
})().catch(e=>{console.error(e);process.exitCode=1;});
