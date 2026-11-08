// In-process token-to-DOM proof: no children, browser, network or persistent data.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Node {
 constructor(tag,text=''){this.tagName=tag.toUpperCase();this.childNodes=[];this._text=text;this.dataset={};this.style={};this.events={};}
 set textContent(text){this._text=String(text);this.childNodes=[];}get textContent(){return this._text+this.childNodes.map(n=>n.textContent).join('');}
 append(...nodes){this.childNodes.push(...nodes.map(n=>typeof n==='string'?new Node('#text',n):n));}
 setAttribute(k,v){this[k]=v;}addEventListener(k,f){this.events[k]=f;}
}
const c=vm.createContext({URL,location:{origin:'http://127.0.0.1:8824'},document:{createElement:tag=>new Node(tag),createTextNode:s=>new Node('#text',s)}});
for(const path of ['web/vendor/marked.umd.js','web/markdown.js'])vm.runInContext(fs.readFileSync(path,'utf8'),c);
const all=(n,tag)=>[...(n.tagName===tag.toUpperCase()?[n]:[]),...n.childNodes.flatMap(ch=>all(ch,tag))];
const source='# Example\n\n**Bold**, *italic*, ~~removed~~, `a_b`, and &amp;.\n\n3. First\n   - Nested\n\n- [x] Finished\n- [ ] Pending\n\n> A quote\n>\n> - A nested point\n\n| Name | Value |\n| :--- | ---: |\n| **One** | `2` |\n\n```js\nif (a < b) run();\n```\n\n[Example](https://example.com)';
const n=c.markdown(source,{source:true});
for(const tag of ['h2','strong','em','del','code','ol','ul','blockquote','table','thead','th','td','pre','a'])assert.ok(all(n,tag).length,tag);
assert.equal(all(n,'ol')[0].start,3);assert.equal(all(n,'input')[0].checked,true);assert.equal(all(n,'input')[1].checked,false);assert.equal(all(n,'input')[0].disabled,true);
assert.equal(all(n,'td')[1].style.textAlign,'right');assert.equal(all(n,'pre')[0].textContent,'if (a < b) run();');assert.equal(all(n,'pre').at(-1).textContent,source);assert.ok(n.textContent.includes('and &.'));
const x=c.markdown('<script>alert(1)</script>\n\n<img src=x onerror=evil()>\n\n[x](javascript:alert(1)) [x](data:text/html,bad) [x](file:///private) [safe](https://example.com)');
assert.equal(all(x,'script').length,0);assert.equal(all(x,'img').length,0);assert.equal(all(x,'a').length,1);assert.ok(x.textContent.includes('<script>'));
for(const href of ['javascript:evil','java&#x73;cript:evil','java\nscript:evil','data:image/svg+xml,x','//example.com','/Users/calder/file','https://user:pass@example.com'])assert.equal(c.mdHref(href),null,href);
const ref=c.markdown('[**Read**][r]\n\n[r]: https://example.com');assert.equal(all(ref,'a')[0].href,'https://example.com/');assert.equal(all(ref,'strong').length,1);
const preview=c.markdownElement('p','muted','**Summary** [read](https://example.com)');assert.equal(all(preview,'strong').length,1);assert.equal(all(preview,'a').length,0);assert.equal(all(preview,'details').length,0);
for(const tag of ['pre','code','input','textarea','button'])assert.equal(c.markdownElement(tag,'prose','**literal**'),null);
const meta=c.markdown('---\ntitle: Example\n---\n\n# Body');assert.equal(all(meta,'summary')[0].textContent,'Document metadata');assert.equal(all(meta,'h2')[0].textContent,'Body');
const image=c.markdown('![Example](https://example.com/image.png)');assert.equal(all(image,'img').length,0);assert.equal(all(image,'button').length,0);assert.equal(all(image,'a')[0].textContent,'Open image: Example');
const big=c.markdown(Array(600).fill('## Heading\n\n- **item**\n  - nested\n').join('\n'));assert.equal(all(big,'h3').length,600);
assert.equal(all(c.markdown('`&amp; <x>`'),'code')[0].textContent,'&amp; <x>');
assert.equal(c.mdDocumentPath('MEDIA.md#scope','docs/README.md').name,'docs/MEDIA.md');
assert.equal(c.mdDocumentPath('/Users/test.md','README.md'),null);
assert.equal(all(c.markdownElement('dd','prose','**Card text**'),'strong').length,1);
console.log(JSON.stringify({ok:true,checks:['GFM structure','nested lists and tasks','aligned tables','literal code and exact source','HTML and URL safety','reference links','noninteractive previews','raw controls retained','frontmatter','no unsolicited image fetch','long source']}));
