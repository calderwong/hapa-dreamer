"""Link Card occurrences by explicit self identity; never by title or lineage."""
import base64, hashlib, json
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlparse

OWNERS={'dev-proto':('hapa-dev-proto',''),'builder-items':('hapa-avatar-builder','item/'),'builder-avatars':('hapa-avatar-builder','avatar/'),'builder-tarot':('hapa-avatar-builder','tarot/'),'turn-cards':('hapa-second-brain','turn-card/'),'wisdom-cards':('hapa-second-brain','wisdom-card/'),'anvil':('hapa-anvil-node',''),'catalog':('hapa-catalog-node','governance-card/'),'dreamer':('hapa-dreamer','')}

def keys(source,nid,o,locator):
 out=set()
 def origin(owner,local):
  if owner and local:out.add('origin:'+str(owner)+':'+str(local))
 def global_id(value):
  if not isinstance(value,str) or not value.startswith('hapa-card:v1:'):return
  out.add('global:'+value)
  pieces=value.split(':')
  if len(pieces)==4:
   try:origin(*(base64.urlsafe_b64decode(p+'='*(-len(p)%4)).decode() for p in pieces[2:]))
   except (ValueError,UnicodeError):pass
 def path(value):
  if not isinstance(value,str):return
  value=unquote(urlparse(value).path) if value.startswith('file:') else value
  p=Path(value)
  if p.is_absolute() and '/Hapa_Worldbuilding_Wiki/Cards/' in str(p):out.add('wiki:'+str(p.resolve()))
 if source in OWNERS:
  owner,prefix=OWNERS[source];origin(owner,prefix+str(nid))
 global_id(nid)
 md=o.get('metadata') if isinstance(o.get('metadata'),dict) else {}
 doc=o.get('document') if isinstance(o.get('document'),dict) else {}
 for v in (o,doc):
  identity=v.get('identity')
  if isinstance(identity,dict):origin(identity.get('origin_node'),identity.get('origin_local_id'));global_id(identity.get('global_id'))
  global_id(v.get('card_id'));global_id(v.get('cardId'))
 if source=='atlas':
  cid=doc.get('cardId') or md.get('cardId')
  if cid:
   if str(cid).startswith('hapa-card:v1:'):global_id(cid)
   else:origin('hapa-dev-proto',cid)
  uri=o.get('uri','')
  if uri.startswith('hapa://card/'):
   cid=unquote(uri[len('hapa://card/'):]);global_id(cid)
   if not cid.startswith('hapa-card:v1:'):origin('hapa-dev-proto',cid)
  if o.get('source')=='hapa-skills-app':origin('hapa-skills-app',doc.get('id') or nid)
  path(o.get('path'))
 if source=='wiki':
  path(locator.get('path'))
  # Only frontmatter self-identifiers. source_card and body lineage are NOT aliases.
  if o.get('skill_id'):origin('hapa-skills-app',o['skill_id'])
  if o.get('card_id') and ('hapa_dev_proto' in str(o.get('type')) or str(o.get('retrieval_id','')).startswith('hapa-dev-proto:')):origin('hapa-dev-proto',o['card_id'])
 if source=='brain-index':path(md.get('path') or o.get('canonical_url'))
 # Skills App import preserves the skill ID as the Builder item ID.
 if source=='builder-items' and str(nid).startswith('hapa-skill-'):origin('hapa-skills-app',nid)
 return sorted(out)

def group(rows):
 parent=list(range(len(rows)));by_key={}
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,r in enumerate(rows):
  for key in r.get('_identity_keys',[]):
   if key in by_key:parent[root(i)]=root(by_key[key])
   else:by_key[key]=i
 clusters=defaultdict(list)
 for i,r in enumerate(rows):clusters[root(i)].append(r)
 groups=[];lookup={};duplicates=defaultdict(set)
 for members in clusters.values():
  aliases=sorted({k for r in members for k in r.get('_identity_keys',[])})
  gid=hashlib.sha256((aliases[0] if aliases else members[0]['id']).encode()).hexdigest()[:24]
  sources=sorted({r['source'] for r in members})
  g={'identity_id':gid,'members':members,'sources':sources,'keys':aliases}
  groups.append(g)
  for r in members:
   lookup[r['id']]=g
   if r.get('_duplicate_key'):duplicates[r['_duplicate_key']].add(gid)
 multi=[g for g in groups if len(g['sources'])>1]
 return groups,lookup,{'distinct_identities':len(groups),'multi_source_cards':len(multi),'linked_copies':len(rows)-len(groups),'unlinked_records':sum(len(g['members'])==1 for g in groups),'duplicate_candidate_groups':sum(len(v)>1 for v in duplicates.values()),'duplicate_candidate_extras':sum(len(v)-1 for v in duplicates.values()),'source_count':len({r['source'] for r in rows})}
