"""Read-only federation of native Card collections. No media or corpus disk mirror.

One incremental in-memory edition; 256 MiB serialized aggregate across retained
and building sources. One native record (96 MiB max) is transient. Reads advance
in the existing server loop; no new process/thread/timer, no origin mutations.
"""
from collections import Counter
from pathlib import Path
import json, re, sqlite3, time, hashlib, zlib
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.parse import urlencode, quote
from .store import Refusal, now
from .metrics import dbread, day
from . import protocol_sources as ps, protocol_media as pm, native_cards, card_identity

MAX_CACHE=256*1024*1024
SPECS={
 'builder-items':('Builder · Items','Native designs','Objects, tools, protocols and reusable mechanics.'),
 'builder-avatars':('Builder · Avatars','Native designs','Characters, identities, skills and equipment.'),
 'builder-tarot':('Builder · Tarot','Native designs','Symbolic teaching Cards and saved scene context.'),
 'turn-cards':('Second Brain · Turn Cards','Native designs','Ideas extracted from specific conversations, with their original objective.'),
 'wisdom-cards':('Second Brain · Wisdom','Native designs','Reusable lessons: a principle, why it matters and where it came from.'),
 'dev-proto':('Dev Proto · Card Library','Native catalog','Concepts, rules, sets and media Cards retained by Dev Proto.'),
 'atlas':('Atlas · Card index','Index / projection','Searchable Card documents from connected producers; may overlap Dev Proto.'),
 'wiki':('Wiki · Card pages','Teaching pages','Written explanations, mechanics and source context. Includes exported Card copies.'),
 'brain-index':('Second Brain · Library index','Index / projection','Indexed Wiki and Card-library records. Often copies of the teaching pages.'),
 'hell-week':('Builder · Hell Week','Generation output','Saved designs with prompts and generation provenance, before or after import.'),
 'dreamer':('Dreamer · Designs','Native designs','Lore-inspired designs with abilities, parameters and illustration prompts.'),
 'anvil':('Anvil · Forged Cards','Native designs','Forged Card records and reusable quality/ship prototypes.'),
 'catalog':('Catalog · Governance Cards','Native designs','Operator Avatars and protocols for inventory, rights and commerce decisions.'),
 'overwind':('Overwind · Acknowledged fleet','Acknowledged catalog','Card identities acknowledged by the shared subscriber ledger; not every local draft.')}
FILES={'builder-items':('item-manager-store.json','cards'),'builder-avatars':('avatar-store.json','avatars'),'builder-tarot':('tarot-store.json','cards')}
SQL={
 'turn-cards':('hapa_turn_cards','card_id','1'),
 'wisdom-cards':('turn_wisdom_cards','wisdom_card_id','1'),
 'brain-index':('content_items','item_id',"source_system='hapa_cards'"),
 'dev-proto':('cards','id','1'),
 'atlas':('atlas_entities','id',"kind='card'"),
 'anvil':('cards','id','1'),
 'catalog':('hapa_cards','id','1')}
_cache={}

class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kw):return None

def fleet(route):
 token=(Path.home()/'.hapa-overwind/.node_token').read_text().strip()
 req=Request('http://127.0.0.1:8788'+route,headers={'Authorization':'Bearer '+token})
 with build_opener(NoRedirect).open(req,timeout=8) as r:
  raw=r.read(8*1024*1024+1)
  if len(raw)>8*1024*1024:raise ValueError('Fleet response exceeds 8 MiB')
  return json.loads(raw)

def clean(v):
 return re.sub(r'data:(?:image|video|audio)/[^;, )]+;base64,[A-Za-z0-9+/=\r\n]+','[embedded media remains in the native source]',str(v or ''))

def text(v):
 if v is None:return ''
 if isinstance(v,str):return clean(v)
 return clean(json.dumps(v,ensure_ascii=False))

def unpack(o):
 out=dict(o)
 for key in ('metadata_json','document_json','card_json','body'):
  if isinstance(out.get(key),str):
   try:out[key.removesuffix('_json')]=json.loads(out[key])
   except ValueError:pass
 return out

def prose(o):
 keys=set(ps.FIELDS+['objective','primaryName','three_paragraph_background_narrative','promptNotes','prompt','mediaPrompts','tags','tags_json','keywords','quality','quality_grade','rank','card_type','cardType','type_name','type','source_ref','sourceRefs','why_read'])
 parts=[]
 def visit(x,depth=0):
  if not isinstance(x,dict) or depth>5:return
  for k,v in x.items():
   if k in keys and v:parts.append(text(v))
   elif k in ('metadata','document','card','record','cardRecord','cardData','data','design','body','enrichment'):visit(v,depth+1)
 visit(o)
 return '\n'.join(dict.fromkeys(parts))

def decoded(v):
 if isinstance(v,str) and v[:1] in ('[','{'):
  try:return json.loads(v)
  except ValueError:pass
 return v

def summary_text(v):
 v=decoded(v)
 if isinstance(v,list):return ' · '.join(text(x.get('name') or x.get('description') or x) if isinstance(x,dict) else text(x) for x in v)
 if isinstance(v,dict):return text(v.get('voice') or v.get('description') or v)
 return text(v)

def normalized(source,nid,o,locator):
 o=unpack(o);md=o.get('metadata') or {};doc=o.get('document') or {};body=o.get('body') or {};design=o.get('design') or o.get('card') or {}
 if not isinstance(md,dict):md={}
 if not isinstance(doc,dict):doc={}
 if not isinstance(body,dict):body={}
 d={**md,**doc,**design,**body,**o}
 title=d.get('title') or d.get('name') or d.get('primaryName') or nid
 typ=d.get('card_type') or d.get('cardType') or d.get('type_name') or d.get('card_kind') or d.get('subtype') or d.get('type') or ('avatar' if source=='builder-avatars' else 'design' if source=='dreamer' else 'unspecified')
 typ=str(typ)
 title=clean(title)
 if title.lstrip().startswith('!['):title='Media Card · '+str(nid)[:60]
 title=title[:240]
 summary=d.get('summary') or d.get('description') or d.get('teaching_summary') or d.get('meaning') or d.get('objective') or d.get('lore') or d.get('content_text') or d.get('context') or ''
 utility=d.get('utility') or d.get('why_it_matters') or d.get('applications') or d.get('whenToUse') or ''
 prompt=d.get('image_prompt') or d.get('imagePrompt') or d.get('prompt_text') or d.get('mediaPrompts') or d.get('promptNotes')
 abilities=decoded(d.get('abilities')) or decoded(d.get('skills')) or decoded(d.get('mechanics')) or decoded(d.get('broadGameMechanics'))
 media=[]
 for value,label in pm.paths(o):
  if (value,label) not in media:media.append((value,label))
 if d.get('image_url') and not any(v==d['image_url'] for v,l in media):media.append((d['image_url'],'image'))
 images=bool(d.get('image_count') or any(Path(v.split('?')[0]).suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif','.avif','.svg') for v,l in media))
 videos=bool(d.get('video_count') or d.get('medium')=='video' or any(Path(v.split('?')[0]).suffix.lower() in ('.mp4','.mov','.webm','.m4v') for v,l in media))
 searchable=prose(o)
 row={'id':hashlib.sha256((source+'\0'+str(nid)).encode()).hexdigest()[:24],'native_id':str(nid),'source':source,'title':str(title),'type':typ,'summary':summary_text(summary)[:650],'utility':summary_text(utility)[:600],
  'status':str(d.get('status') or d.get('validation_state') or ('deleted' if d.get('is_deleted') else 'not stated')),
  'created_at':d.get('createdAt') or d.get('created_at'),'updated_at':d.get('updatedAt') or d.get('updated_at'),
  'images':images,'videos':videos,'media_known':source!='overwind','has_prompt':bool(prompt),'has_abilities':bool(abilities),'has_description':bool(summary),
  'quality':text(d.get('quality_grade') or d.get('rank') or (d.get('quality',{}).get('rank') if isinstance(d.get('quality',{}),dict) else '')),
  '_identity_keys':card_identity.keys(source,nid,o,locator),'_duplicate_key':o.get('_duplicate_key'),'_locator':locator,'_media':media,'_text':zlib.compress(searchable.casefold().encode())}
 row['thumbnail_ordinal']=None
 for i,(v,label) in enumerate(media):
  p=pm.resolve(v,locator.get('path',''))
  try:
   if p and pm.permitted(p) and p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif') and p.stat().st_size<=2*1024*1024:
    row['thumbnail_ordinal']=i;break
  except OSError:pass
 return row

def dbpath(app,source):
 if source=='anvil':return Path('/Users/calderwong/Desktop/hapa-anvil-node/data/hapa_anvil_node.sqlite3')
 if source=='catalog':return Path.home()/'Library/Application Support/HapaCatalog/data/hapa-catalog.db'
 if source=='atlas':return ps.ATLAS
 if source=='dev-proto':return ps.PERSIST
 return Path(app.sources.config['second-brain-chats']['path'])

def fingerprint(app,source):
 if source in SQL:
  p=dbpath(app,source);paths=[p,p.with_name(p.name+'-wal')]
 elif source in FILES:paths=[ps.ROOTS[0]/'data'/FILES[source][0]]
 elif source=='wiki':paths=sorted((ps.ROOTS[2]/'Cards').rglob('*.md'))
 elif source=='hell-week':paths=sorted(native_cards.config(app.sources)[1].glob('hw-*/run.json'))
 elif source=='dreamer':
  with app.store.connect() as db:return str(db.execute("SELECT count(*),max(rowid) FROM records").fetchone()[:])
 else:return str(int(time.time()//300))
 return hashlib.sha256('\n'.join(str(p)+':'+str(p.stat().st_mtime_ns)+':'+str(p.stat().st_size) for p in paths if p.exists()).encode()).hexdigest()

def stream_json(p,field):
 # Exact byte offsets make selected reads cheap without retaining a source copy.
 from .metrics_cards import array_records
 offset=0
 while True:
  advanced=False
  for record,end,done in array_records(p,field,offset):
   if done:return
   yield record,offset
   offset=end;advanced=True
  if not advanced:raise ValueError('Native Card reader made no progress')

def read_offset(p,field,offset):
 return next(stream_json_from(p,field,offset))

def stream_json_from(p,field,offset):
 from .metrics_cards import array_records
 for record,end,done in array_records(p,field,offset):
  if done:return
  yield record

def wiki_object(p):
 raw=p.read_text();front={}
 if raw.startswith('---\n'):
  for k,v in re.findall(r'^([\w_]+):\s*([^\n]+)',raw.split('---',2)[1],re.M):front[k]=v.strip(' "\'')
 body=raw.split('---',2)[2].strip() if raw.startswith('---\n') else raw
 sections={m.group(1).strip().casefold():m.group(2).strip() for m in re.finditer(r'^#{1,6} ([^\n]+)\n(.*?)(?=^#{1,6} |\Z)',body,re.M|re.S)}
 description=next((sections[k] for k in ('description','summary','meaning','overview','what it is') if sections.get(k)),'')
 paragraphs=[x.strip() for x in body.split('\n\n') if x.strip() and not x.lstrip().startswith(('#','Type:','Canon status:','Retrieval ID:','Truth label:','Linked node/page:','Open image:','Image path:','Generated by','|','- ','```'))]
 utility=next((sections[k] for k in ('example use case','applications','when to use','uses') if sections.get(k)),'')
 return {**front,'title':front.get('title') or p.stem,'description':description or (paragraphs[0] if paragraphs else ''),'utility':utility, 'content':raw,'source_ref':str(p)}

def generate(app,source):
 if source in FILES:
  name,field=FILES[source];p=ps.ROOTS[0]/'data'/name
  for o,offset in stream_json(p,field):yield normalized(source,o['id'],o,{'path':str(p),'offset':offset,'field':field})
 elif source in SQL:
  table,key,where=SQL[source];p=dbpath(app,source)
  with dbread(p) as db:
   # The iterator is bounded per record; no entire native table in memory.
   db.set_progress_handler(None,0)
   visual={}
   if source in ('turn-cards','wisdom-cards','brain-index'):
    for a in db.execute("SELECT target_id,image_url,local_path,thumbnail_url FROM hapa_visual_assets WHERE generation_status='generated'"):
     visual.setdefault(a['target_id'],[]).append(dict(a))
   sql='SELECT * FROM '+table+' WHERE '+where
   if source=='turn-cards':sql='SELECT c.*,t.user_text AS _human,t.assistant_text AS _assistant FROM hapa_turn_cards c LEFT JOIN ai_chat_turns t ON t.turn_id=c.turn_id'
   for raw in db.execute(sql):
    o=dict(raw)
    if source=='turn-cards':
     human=o.pop('_human',None);assistant=o.pop('_assistant',None)
     if human and assistant:o['_duplicate_key']=hashlib.sha256(json.dumps([human,assistant,o.get('title'),o.get('image_prompt')],ensure_ascii=False).encode()).hexdigest()
    if str(o[key]) in visual:o['visual_assets']=visual[str(o[key])]
    if source=='brain-index':o['content']='\n'.join(x[0] or '' for x in db.execute('SELECT text FROM content_chunks WHERE item_id=? ORDER BY seq',(o[key],)))
    yield normalized(source,o[key],o,{'path':str(p),'table':table,'key':key,'value':o[key]})
 elif source=='wiki':
  for p in sorted((ps.ROOTS[2]/'Cards').rglob('*.md')):
   if p.stat().st_size>4*1024*1024:raise ValueError('Card page exceeds 4 MiB: '+p.name)
   o=wiki_object(p);row=normalized(source,str(p.relative_to(ps.ROOTS[2])),o,{'path':str(p)})
   for alt,v in re.findall(r'!\[([^\]]*)\]\(([^)]+)\)',o['content']):row['_media'].append((v,alt));row['images']=True
   yield row
 elif source=='dreamer':
  with app.store.connect() as db:
   for raw in db.execute("SELECT r.* FROM records r JOIN heads h ON r.id=h.id AND r.revision=h.revision WHERE r.kind='card_design'"):
    o=dict(raw)
    try:app.permitted_record(db,o['id'],o['revision'])
    except Refusal:continue
    yield normalized(source,o['id'],o,{'id':o['id'],'revision':o['revision']})
 elif source=='hell-week':
  root=native_cards.config(app.sources)[1]
  for p in sorted(root.glob('hw-*/run.json')):
   r,sha=native_cards.run(app.sources,p.parent.name)
   if r['schema'].endswith('.v1'):
    for n,c in enumerate(r.get('cards',[])):
     if c.get('design'):yield normalized(source,r['id']+':'+c['id'],c,{'run':r['id'],'ordinal':n})
   else:
    if r.get('savedCards')==0:continue
    # Native v2 saved records, never planned totalCards.
    storage=json.loads(Path(app.sources.config['builder-cards']['storage_config']).read_text());base=Path(storage['mount'])/storage.get('directory','Hapa-Avatar-Builder/HellWeek')/'runs-v2'/r['id']/'cards'
    if not base.is_dir():raise ValueError('External Hell Week design store unavailable')
    for f in sorted(base.glob('*.json')):
     d=native_cards.selected(app.sources,r['id'],int(f.stem));yield normalized(source,r['id']+':'+d['card_id'],d['raw'],{'run':r['id'],'ordinal':int(f.stem)})
 elif source=='overwind':
  cursor='';seen=set()
  for page in range(500):
   d=fleet('/v1/cards/search?'+urlencode({'limit':200,'cursor':cursor}))
   for o in d['items']:yield normalized(source,o['card_id'],o,{'card_id':o['card_id'],'watermark':d['as_of_watermark'],'consistency':d['consistency_state']})
   cursor=d.get('next_cursor')
   if not cursor:return
   if cursor in seen:raise ValueError('Fleet cursor repeated; retained last good edition')
   seen.add(cursor)
  raise ValueError('Fleet enumeration reached 100,000 records; source remains incomplete')

class Catalog:
 def __init__(self,app):
  self.app=app;self.sources={k:{'id':k,'name':v[0],'role':v[1],'purpose':v[2],'state':'pending','count':None,'next':0,'rows':[],'bytes':0} for k,v in SPECS.items()};self.job=None;self.version=0;self.active=True
 def poll(self):
  if not self.active:return
  if self.job is None:
   source=next((k for k,s in self.sources.items() if s['next']<=time.monotonic()),None)
   if source is None:return
   s=self.sources[source];s['next']=time.monotonic()+300
   try:
    fp=fingerprint(self.app,source)
    if fp==s.get('fingerprint') and s['count'] is not None:s['checked_at']=now();s['state']='ready';return
    self.job={'source':source,'iterator':generate(self.app,source),'rows':[],'bytes':0,'fp':fp};s['state']='reading'
   except Exception as e:s['error']=str(e);s['state']='stale' if s['count'] is not None else 'unavailable';return
  j=self.job;s=self.sources[j['source']];until=time.monotonic()+0.25
  try:
   while time.monotonic()<until:
    row=next(j['iterator']);size=len(row['_text'])+len(json.dumps({k:v for k,v in row.items() if k!='_text'},ensure_ascii=False).encode());j['bytes']+=size
    if j['bytes']+sum(v['bytes'] for v in self.sources.values())>MAX_CACHE:raise ValueError('Shared 256 MiB Card metadata allowance reached; last good edition retained')
    j['rows'].append(row)
   s['reading_count']=len(j['rows'])
  except StopIteration:
   if j['source'] in FILES and fingerprint(self.app,j['source'])!=j['fp']:
    s.update(state='stale' if s['count'] is not None else 'unavailable',error='Source changed while being read; retained previous edition.');self.job=None;return
   s.update(rows=j['rows'],bytes=j['bytes'],count=len(j['rows']),state='ready',checked_at=now(),fingerprint=j['fp'],error='');s.pop('reading_count',None);self.job=None;self.version+=1
   if all(v['count'] is not None for v in self.sources.values()):
    with self.app.store.connect(write=True) as db:db.execute("UPDATE metric_current SET next_at=0 WHERE name='cards'")
  except Exception as e:
   j['iterator'].close();s.update(state='stale' if s['count'] is not None else 'unavailable',error=str(e));self.job=None
 def rows(self):return [r for s in self.sources.values() for r in s['rows']]

def catalog(app):
 key=str(app.store.root)
 if key not in _cache:_cache[key]=Catalog(app)
 return _cache[key]

def poll(app):
 c=_cache.get(str(app.store.root))
 if c:
  from .metrics import enabled
  if enabled(app):c.poll()

def public(r):return {k:v for k,v in r.items() if not k.startswith('_')}

def identities(c):
 signature=tuple((k,id(s['rows']),len(s['rows'])) for k,s in c.sources.items())
 if getattr(c,'identity_signature',None)!=signature:
  c.identity_groups,c.identity_lookup,c.identity_stats=card_identity.group(c.rows());c.identity_signature=signature
 return c.identity_groups,c.identity_lookup,c.identity_stats

def query(app,q='',source='',type='',media='',value='',order='content',after=0,limit=24,view='cards'):
 if media not in ('','image','video','none') or value not in ('','prompt','abilities','description'):raise Refusal('card_filter','Unknown Card filter',400)
 if order not in ('content','name','newest','oldest','source','type'):raise Refusal('card_sort','Unknown Card sort',400)
 if not 1<=limit<=100 or after<0 or len(q)>500:raise Refusal('card_query','Invalid Card page or query',400)
 if view not in ('cards','records','multi'):raise Refusal('card_view','Unknown Card grouping',400)
 c=catalog(app);allrows=c.rows();rows=allrows
 groups,lookup,identity_stats=identities(c)
 identity_stats={**identity_stats,'source_count':sum(s['count'] is not None for s in c.sources.values())}
 for key,val in [('source',source),('type',type)]:
  if val:rows=[r for r in rows if r[key]==val]
 if media:rows=[r for r in rows if (r['images'] if media=='image' else r['videos'] if media=='video' else r.get('media_known',True) and not r['images'] and not r['videos'])]
 if value:rows=[r for r in rows if r.get({'prompt':'has_prompt','abilities':'has_abilities','description':'has_description'}.get(value,value))]
 if q:
  words=q.casefold().split()
  def matches(r):
   hay=zlib.decompress(r['_text']).decode()+' '+r['native_id'].casefold()
   return all(w in hay for w in words)
  rows=[r for r in rows if matches(r)]
 if order=='content':
  rows.sort(key=lambda r:(-(int(r['has_description'])+int(r['has_abilities'])+int(r['has_prompt'])+int(r['images'])+int(bool(r['utility']))),bool(re.match(r'^[0-9a-f]{8}[ -][0-9a-f]{4}',r['title'],re.I)),SPECS[r['source']][1] in ('Index / projection','Acknowledged catalog'),r['title'].casefold(),r['id']))
 elif order in ('newest','oldest'):
  rows.sort(key=lambda r:(str(r['updated_at'] or r['created_at'] or ''),r['id']),reverse=order=='newest')
 else:rows.sort(key=lambda r:(r[{'name':'title','source':'source','type':'type'}[order]].casefold(),r['title'].casefold(),r['id']))
 timeline_rows=rows
 matched_records=len(rows)
 if view!='records':
  seen=set();grouped=[]
  for r in rows:
   g=lookup[r['id']]
   if g['identity_id'] in seen or (view=='multi' and len(g['sources'])<2):continue
   seen.add(g['identity_id']);grouped.append(r)
  rows=grouped
 sources=[]
 for s in c.sources.values():
  v={k:v for k,v in s.items() if k not in ('rows','bytes','next','fingerprint')};rr=s['rows']
  if s['count'] is not None:v.update(images=sum(r['images'] for r in rr) if all(r.get('media_known',True) for r in rr) else None,videos=sum(r['videos'] for r in rr) if all(r.get('media_known',True) for r in rr) else None,descriptions=sum(r['has_description'] for r in rr),prompts=sum(r['has_prompt'] for r in rr),abilities=sum(r['has_abilities'] for r in rr))
  v['distinct_identities']=len({lookup[r['id']]['identity_id'] for r in rr}) if s['count'] is not None else None
  sources.append(v)
 counts=lambda key:dict(Counter(r[key] for r in allrows))
 days=Counter(day(r['created_at']) for r in timeline_rows if r['created_at'] and r['source'] not in ('brain-index','atlas','overwind','wiki'))
 def item(r):
  g=lookup[r['id']];return {**public(r),'identity_id':g['identity_id'],'source_count':len(g['sources']),'record_count':len(g['members']),'source_ids':g['sources']}
 return {'items':[item(r) for r in rows[after:after+limit]],'identity':identity_stats,'view':view,'matched_records':matched_records,'registered_sources':len(SPECS),'total':len(allrows),'matching':len(rows),'after':after,'next':after+limit if after+limit<len(rows) else None,'sources':sources,'types':counts('type'),'version':c.version,'cache_bytes':sum(s['bytes'] for s in c.sources.values()),'largest_source_bytes':max((s['bytes'] for s in c.sources.values()),default=0),'cache_limit_bytes':MAX_CACHE,'read_at':now(),'pending':any(s['state'] in ('pending','reading') for s in sources),'images':sum(r['images'] for r in allrows),'videos':sum(r['videos'] for r in allrows),'media_unassessed':sum(not r.get('media_known',True) for r in allrows),'prompts':sum(r['has_prompt'] for r in allrows),'abilities':sum(r['has_abilities'] for r in allrows),'timeline':[{'day':d,'cards':n} for d,n in sorted(days.items(),key=lambda x:x[0] or '') if d], 'counting':'Distinct identities link exact origin IDs and source-file references across collections. Names and derived-from links never merge Cards. Unlinked identities may still overlap; identical Turn-derived content is reported separately for review. All source records remain accessible.'}

def selected(app,id):
 c=catalog(app)
 for s in c.sources.values():
  for r in s['rows']:
   if r['id']==id:return r
 raise Refusal('card_missing','Card not in the current catalog. Refresh the library.',404)

def detail(app,id):
 r=selected(app,id);loc=r['_locator'];s=r['source'];obj=None
 if s in SQL:
  with dbread(Path(loc['path'])) as db:
   raw=db.execute('SELECT * FROM '+loc['table']+' WHERE '+loc['key']+'=?',(loc['value'],)).fetchone()
   if raw:
    obj=unpack(dict(raw))
    if s=='brain-index':obj['content']='\n'.join(x[0] or '' for x in db.execute('SELECT text FROM content_chunks WHERE item_id=? ORDER BY seq',(loc['value'],)))
 elif s in FILES:
  if fingerprint(app,s)!=catalog(app).sources[s].get('fingerprint'):raise Refusal('card_changed','The native collection changed. Its catalog is refreshing; reopen this Card after the next check.',409)
  obj=read_offset(Path(loc['path']),loc['field'],loc['offset'])
  if str(obj.get('id'))!=r['native_id']:raise Refusal('card_changed','The native Card moved; refresh the catalog.',409)
 elif s=='wiki':obj=wiki_object(Path(loc['path']))
 elif s=='dreamer':obj=app.record(loc['id'],loc['revision'])
 elif s=='hell-week':obj=native_cards.selected(app.sources,loc['run'],loc['ordinal'])['raw']
 elif s=='overwind':obj=fleet('/v1/cards/'+quote(loc['card_id'],safe=''))
 if obj is None:raise Refusal('card_missing','The native Card is unavailable.',404)
 # Preserve complete meaningful fields, not raw binary/media or internal audit logs.
 body=obj.get('content') if s=='wiki' else ps._card_text(unpack(obj))
 if s!='wiki':
  chunks=[]
  def visit(value,depth=0):
   if not isinstance(value,dict) or depth>5:return
   part=ps._card_text(value)
   if part and part not in chunks:chunks.append(part)
   for k in ('body','design','document','metadata','cardRecord','data','card','envelope'):
    visit(value.get(k),depth+1)
   for k in ('utility','meaning','promptNotes','mediaPrompts','sourceRefs','source_ref','source_turn_ids_json','turn_id','canonical_url','primaryName','three_paragraph_background_narrative'):
    if value.get(k):
     part='## '+k+'\n\n'+text(value[k])
     if part not in chunks:chunks.append(part)
  visit(unpack(obj));body='\n\n'.join(chunks)
 if not body:body=prose(unpack(obj))
 assets=[]
 for i,(v,label) in enumerate(r['_media']):
  p=pm.resolve(v,loc.get('path',''))
  state='remote reference' if p is None else 'available' if pm.permitted(p) and p.is_file() else 'unavailable'
  assets.append({'ordinal':i,'label':label,'reference':v,'state':state,'image':bool(p and p.suffix.lower() in pm.EXT and pm.EXT[p.suffix.lower()].startswith('image/'))})
 g=identities(catalog(app))[1][r['id']]
 copies=[{'id':x['id'],'source':x['source'],'source_name':SPECS[x['source']][0],'native_id':x['native_id'],'title':x['title']} for x in g['members']]
 return {**public(r),'identity_id':g['identity_id'],'copies':copies,'identity_keys':g['keys'],'source_count':len(g['sources']),'body':clean(body),'source_name':SPECS[s][0],'source_role':SPECS[s][1],'source_purpose':SPECS[s][2],'locator':loc,'assets':assets,'read_at':now()}

def image(app,id,ordinal):
 r=selected(app,id)
 if ordinal<0 or ordinal>=len(r['_media']):raise Refusal('card_image','Unknown image',404)
 p=pm.resolve(r['_media'][ordinal][0],r['_locator'].get('path',''))
 if not p or not pm.permitted(p) or p.suffix.lower() not in pm.EXT or not pm.EXT[p.suffix.lower()].startswith('image/'):raise Refusal('card_image','Image is not in a registered media store',404)
 with p.open('rb') as f:raw=f.read(pm.MAX_IMAGE+1)
 if len(raw)>pm.MAX_IMAGE:raise Refusal('card_image','Image exceeds the 16 MiB display allowance',413)
 return raw,pm.EXT[p.suffix.lower()]
