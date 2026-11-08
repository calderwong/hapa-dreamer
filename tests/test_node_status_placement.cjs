// In-process regression: annotations must not become extra Card grid cells.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(tag,cls=''){this.tag=tag;this.cls=cls;this.children=[];this.dataset={};this.classList={contains:c=>this.cls.split(' ').includes(c)};}
 matches(selectors){return selectors.split(',').some(s=>{const [tag,cls]=s.split('.');return this.tag===tag&&(!cls||this.classList.contains(cls));});}
 append(n){if(n.parentElement)n.parentElement.children.splice(n.parentElement.children.indexOf(n),1);this.children.push(n);n.parentElement=this;}
 before(n){const p=this.parentElement;p.children.splice(p.children.indexOf(this),0,n);n.parentElement=p;}
 after(n){const p=this.parentElement;p.children.splice(p.children.indexOf(this)+1,0,n);n.parentElement=p;}
 get lastElementChild(){return this.children.at(-1);}
}
const source=fs.readFileSync('web/node-status.js','utf8'),start=source.indexOf('function nodeStatusMount('),end=source.indexOf('let nodeAnnotationTimer',start),c=vm.createContext({el:(tag,cls)=>new Element(tag,cls)});vm.runInContext(source.slice(start,end),c);
for(const tag of ['button','a']){
 const grid=new Element('div','collection'),card=new Element(tag,'hapa-card'),other=new Element('button','hapa-card'),one=new Element('span','node-status-strip'),two=new Element('span','node-status-strip');grid.append(card);grid.append(other);
 c.nodeStatusMount(card,one);c.nodeStatusMount(card,two);
 assert.equal(grid.children.length,2);const group=grid.children[0];assert.equal(group.classList.contains('node-status-card'),true);assert.equal(group.children[0],card);assert.equal(group.children.length,2);assert.equal(group.lastElementChild.children.length,3);assert.equal(card.children.length,0);assert.equal(one.parentElement,group.lastElementChild);assert.equal(group.lastElementChild.dataset.nodeStatusIgnore,'true');
}
const row=new Element('div'),link=new Element('a'),strip=new Element('span');row.append(link);c.nodeStatusMount(link,strip);assert.equal(row.children[1],strip);
const prose=new Element('p');c.nodeStatusMount(prose,new Element('span'));assert.equal(prose.children.length,1);
console.log(JSON.stringify({ok:true,scope:'Button/link Cards retain one grid cell, multiple annotations reuse footer, no nested controls, inline prose/link placement preserved.'}));
