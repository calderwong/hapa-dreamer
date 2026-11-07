// Pure renderer regression: no server, browser, timers, network or child processes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag,cls='',text=''){this.tag=tag;this.className=cls;this.text=text;this.dataset={};this.children=[];}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=nodes;}
 setAttribute(){}
 get textContent(){return this.text+this.children.map(x=>x.textContent??x).join(' ');}
}
const context=vm.createContext({el:(...a)=>new Element(...a),button:(text)=>new Element('button','',text),date:x=>x});
const source=fs.readFileSync(require('node:path').join(__dirname,'../web/node-status.js'),'utf8');
vm.runInContext(source.split('const nodeStatusObserver=')[0],context);
vm.runInContext(`
 const facets={github:{label:'On GitHub',state:'yes'},sync:{label:'Current',state:'current'},docs:{label:'13/15 checks',state:'partial'},protocol:{label:'Evidence gaps',state:'unverified'}};
 const original={path:'/nodes/subscriber',name:'hapa-subscriber-app',aliases:['hapa-subscriber-app'],board_ids:['subscriber-board'],facets,assessment:{sections:{Documentation:{found:13,total:15}}},probe:{},checked_at:'today'};
 const copy={...original,path:'/copies/subscriber',board_ids:[]};
 nodeStatusIndex([original,copy]);nodeStatusRegistry.enabled=true;nodeStatusRegistry.watermark='known';
 globalThis.aliasPaths=nodeStatusRegistry.aliases.get('subscriber app').map(n=>n.path);
 globalThis.genericAlias=nodeStatusRegistry.aliases.has('subscriber');
 globalThis.matches=[...'Resolve the Subscriber App roadmap'.matchAll(nodeStatusRegistry.matcher)].map(m=>m[0]);
 globalThis.board=nodeStatusForBoard('subscriber-board');
 globalThis.unmapped=nodeStatusForBoard('another-board');
 globalThis.strip=nodeStatusStrip([original]);strip.dataset.showNodeName='true';nodeStatusPaint(strip,[original]);nodeStatusPaint(strip,[original]);
 globalThis.docLabels=[nodeStatusDocsLabel(original),nodeStatusDocsLabel({...original,assessment:{sections:{Documentation:{found:15,total:15}}}}),nodeStatusDocsLabel({...original,assessment:{sections:{Documentation:{found:0,total:15}}}})];
`,context);
assert.deepEqual(Array.from(context.aliasPaths),['/nodes/subscriber','/copies/subscriber']);
assert.equal(context.genericAlias,false);
assert.deepEqual(Array.from(context.matches),['Subscriber App']);
assert.equal(context.board.children.length,1,'Board identity must exclude an unrelated same-name copy');
assert.equal(context.board.children[0].children[1].dataset.nodePaths,'["/nodes/subscriber"]');
assert.match(context.unmapped.textContent,/No repository mapping/);
assert.equal(context.strip.children[0].textContent,'hapa-subscriber-app','Subject survives status repaint');
assert.deepEqual(Array.from(context.docLabels),['Partial · 13/15','Coverage present · 15/15','Not established · 0/15']);
console.log('PASS: friendly aliases, ambiguous copies, exact board binding, persistent subject and documentation labels');
