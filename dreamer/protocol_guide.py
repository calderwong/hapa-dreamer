"""Read-only editorial protocol guide over the native registry; never changes source tags."""
import hashlib
import json
import re
from collections import Counter
from .metrics import dbread, path, metric, result
from .store import Refusal

VERSION='protocol-guide-v1'
CATEGORIES=[
 ('foundations','Shared foundations','◎','What Hapa is, how to begin and the standards shared across nodes.'),
 ('delivery','Delivery & coordination','↗','Choose useful work, onboard efficiently and hand off completed outcomes.'),
 ('safety','Reliable execution & storage','◇','Keep work through interruption; bound processes, retries and storage.'),
 ('memory','Memory & provenance','◈','Connect people, sources, knowledge and history without losing attribution.'),
 ('design','Interface & design','▦','Make capabilities readable, accessible and consistent for humans.'),
 ('interaction','Spatial & input tools','⌖','Work with spatial authoring, visual language and input palettes.'),
 ('cards','Cards & identities','✧','Create, review and transfer Cards, Avatars and character identities.'),
 ('media','Media & library','◉','Ingest, index, search and create with photos, video, music and source material.'),
 ('dreamer','Dreamer operations','☾','Run Dreamer’s review, research, narrative, queues and ecosystem views.'),
 ('writing','Writing & worldbuilding','⌘','Author stories, maintain continuity and distinguish drafts from canon.'),
 ('reference','Other operating references','▤','Supporting routes or material that does not fit a reviewed operating family.')]
KINDS={'standard':'Shared standard','guide':'Operating guide','teaching':'Teaching Card','report':'Dated evidence / review','story':'Story / creative reference','reference':'Navigation / reference'}
PRIORITIES=[('start','Start here','Establish shared intent and the operating baseline.'),('before','Before relevant work','Read when the activity below applies; these are not blanket startup tasks.'),('task','For this task or node','Use the owning guide when working in that capability.'),('reference','Reference & history','Consult for context, teaching or dated evidence; not a new instruction.')]
# Reviewed reading order, not a claim that every indexed article is a protocol.
CURATED={
 'hapa-shared-grounding-v1':('foundations','start',1,'Why Hapa exists','Connect intention, decisions and useful knowledge across people, agents and tools.','Beginning or resuming Hapa work.','Establish the purpose before choosing tools or procedures.'),
 'hapa-agent-start-v1':('foundations','start',2,'Start with the actual task','Find the owner, recover the intended outcome and load only the context needed to act.','Entering a new task or recovering context.','Keeps onboarding focused on completing the requested outcome.'),
 'hapa-protocol-standards-canonical-v1':('foundations','start',3,'The shared operating contract','One capability should have consistent UI, API and CLI behavior, clear ownership, usable documentation and honest completion evidence.','Building or materially changing a Hapa capability.','The canonical standard connects the ecosystem’s individual practices.'),
 'hapa-process-boundary-safety-v1':('safety','before',10,'Keep execution under control','Inspect child processes, inherited arguments and retries; bound fan-out and own cleanup so work cannot multiply uncontrollably.','Launching or changing processes, workers, launchers or repeating checks.','Prevents the process and repeated-window failures documented in Hapa history.'),
 'hapa-durable-work-v1':('safety','before',11,'Make work survive interruption','Estimate the complete workload, save accepted progress and resume idempotently instead of restarting completed work.','Running imports, scans, generation, indexing or other resumable work.','Protects the requested outcome when a session, process or drive is interrupted.'),
 'hapa-storage-placement-canonical-v1':('safety','before',12,'Keep originals in the right place','Retain full media on its registered external store; use bounded local catalogs, previews and scratch space, with content reuse.','Media, storage, backup, cache or indexing changes.','Prevents repeated payload copies and silent local-media mirrors.'),
 'hapa-agent-onboarding-v1':('delivery','before',13,'Load context that helps you finish','Build a purpose-shaped brief from existing decisions, owners and evidence; do not preload the entire archive.','New agents, handoffs, context loss or reviewing another agent’s work.','Reduces context waste while preserving the user’s objective.'),
 'hapa-front-door-docs-requirement-completion-batch-pilot-v1':('delivery','before',14,'Finish coherent requirements','Build a complete useful behavior, target checks at actual uncertainty and reuse verification that remains valid.','Planning implementation order and acceptance work.','Counters repetitive testing and partial milestones presented as completion; this remains a recorded pilot.'),
 'hapa-second-brain-continuity-v1':('memory','before',15,'Return knowledge to its owner','Update approved source documentation, index only changed articles and verify exact readback while preserving revision history.','Meaningful documentation or protocol changes and knowledge retrieval.','Keeps later agents’ context current without broad imports or mirrors.'),
 'hapa-neonblade-standard-observatory-v1':('design','before',16,'Make information legible','Use semantic color, readable hierarchy and immediately visible details so humans can understand and act on the information.','Designing or revising a Hapa interface.','Pairs Hapa visual identity with operator usefulness rather than decoration.'),
 'hapa-neonblade-observatory-v1':('design','before',17,'Show what changed and when','Separate current inventory, dated activity and observation history; expose source freshness and keep measurements updating.','Building dashboards and telemetry views.','Prevents snapshot counts and inspection dates from masquerading as activity.'),
 'hapa-dependency-start-v1':('delivery','before',18,'Recover the needed service','Find the exact local owner and use its verified safe launcher when the task needs an offline dependency.','A required local service is unavailable.','Avoids shadow replacements, unnecessary fleet startup and repeated launch attempts.'),
}

def plain(text):
    text=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',text)
    return re.sub(r'[`*]','',text).strip()

def excerpt(body,summary):
    text=re.sub(r'\A---\n.*?\n---\s*','',body,flags=re.S)
    text=re.sub(r'```.*?```','',text,flags=re.S)
    chunks=[]
    for part in re.split(r'\n\s*\n',text):
        if part.startswith(('#','|','- ','1.','Status:','Source:','Protocol:','Owner:','Version ','Private authored draft reference','Type:')):continue
        value=plain(re.sub(r'\s+',' ',part))
        if len(value)>65 and not value.startswith(('October ','November ','September ')):
            chunks.append(value)
    if summary and not summary.startswith('Source-owned protocol;'):chunks.insert(0,plain(summary))
    value=next(iter(chunks),'Open the source article for its operating instructions and scope.')
    return value[:420].rsplit(' ',1)[0]+'…' if len(value)>420 else value

def analyze(row):
    r=dict(row);body=r.get('body_md') or '';slug=r['slug'];title=r['title']
    try:meta=json.loads(r.get('related_json') or '{}')
    except (ValueError,TypeError):meta={}
    if not isinstance(meta,dict):meta={}
    owner=meta.get('owner') or 'Owner not recorded';source_path=meta.get('source_path') or ''
    declared_type=(re.search(r'^type:\s*(.+)$',body,re.M) or [None,''])[1]
    headings=re.findall(r'^#{1,3}\s+(.+)$',body,re.M)
    corpus=(slug+' '+title+' '+source_path).lower()
    is_story=slug.startswith('hapa-story-book') or 'private authored draft reference' in body[:1000].lower() or slug=='cairn-campfire-nameless-seed-context'
    report=bool(re.search(r'checkpoint|postmortem|acceptance|verification|audit|release.review|implementation.status|census-20|repair-baseline|incremental-intake-20',corpus))
    teaching=slug.startswith('hapa-durable-work-card-')
    shared=(slug in CURATED or slug in ('codex-global-agent-rules-v1','actor-attribution-and-avatar-memory-protocol','content-lifecycle-timeline-protocol','continuous-sharpening-loop-protocol','hapa-front-door-docs-hapa-protocol-standards-v1','hapa-design-system-protocol','hapa-nodes-capabilities-skills-protocol','hapa-storage-placement-v1','hapa-durable-work-gate-v1','hapa-protocol-awareness-v1','hapa-prototype-lifecycle-v1','hapa-protocol-skill-v1') or declared_type=='operations-protocol')
    kind='story' if is_story else 'teaching' if teaching else 'standard' if shared else 'report' if report else 'reference' if re.search(r'readme|owner-route|local-node-map|entrypoints|knowledge-map|draft-editions',corpus) else 'guide'
    category='reference';reason='Supporting source record; no specific operating-family match.'
    if is_story:category='writing';reason='Source identifies an authored story/draft record, not operating instructions.'
    elif slug in CURATED:category=CURATED[slug][0];reason='Reviewed source and applicability; curated reading-path entry.'
    else:
        families=[('safety',r'durable|storage|backup-retention|process-boundary'),('design',r'neonblade|neoblade|design-system'),('delivery',r'onboarding|requirement-completion|dependency-start|prototype-lifecycle|prototype-census|node-development|sharpening'),('foundations',r'global-agent|front-door-agents|front-door-readme|new-agent-quickstart|agent-entrypoints|local-node-map|protocol-standards|protocol-skill|shared-grounding|agent-start|nodes-capabilities'),('interaction',r'emoji-keyboard|worldweaver'),('memory',r'worldbuilding-wiki-(agents|readme)|memory-owner|actor-attribution|character-memory|content-lifecycle|second-brain|protocol-awareness|pilot-sources|creator-crm'),('dreamer',r'hapa-dreamer'),('media',r'raw-library|rawlib-|audio-atlas|echo-|living-light|song-audio'),('cards',r'avatar-builder|builder-reviewed|avatar-character'),('writing',r'wisdom-studio|writers-|story-')]
        for key,pattern in families:
            if re.search(pattern,corpus):category=key;reason='Source title, document route and capability family identify '+dict((x[0],x[1]) for x in CATEGORIES)[key]+'.';break
    priority='reference' if kind in ('story','report','reference','teaching') else 'before' if kind=='standard' else 'task'
    trigger={'foundations':'Establishing common Hapa context.','delivery':'Planning, implementing or handing off work.','safety':'Changing execution, storage or recovery behavior.','memory':'Reading or updating identity, memory and source records.','design':'Building a human-facing interface or dashboard.','interaction':'Using spatial authoring or an input palette.','cards':'Creating or transferring Cards and identities.','media':'Working with this media or Library capability.','dreamer':'Using or changing this Dreamer capability.','writing':'Working in this story or authoring system.','reference':'Looking up the recorded owner and scope.'}[category]
    order=50;description=excerpt(body,r.get('summary',''));display_title=title
    why='Consult the source for this capability when your task uses it.' if priority=='task' else 'Use as supporting context; its recorded scope and date do not authorize new work.' if priority=='reference' else 'Read before the relevant activity; applicability comes from the source contract.'
    if slug in CURATED:
        category,priority,order,display_title,description,trigger,why=CURATED[slug]
    if kind=='report':trigger='Reviewing what was observed or verified on the recorded date.'
    if kind=='story':trigger='Researching the story, characters or draft continuity.'
    return {'id':slug,'name':title,'display_title':display_title,'category':category,'kind':kind,'kind_label':KINDS[kind],'priority':priority,'rank':order,'summary':description,'when':trigger,'why':why,'classification_reason':reason,'classification_basis':'Dreamer editorial reading aid; source tags unchanged','owner':owner,'source_path':source_path,'source_root':meta.get('source_root',''),'updated_at':r['updated_at'],'words':len(body.split()),'headings':headings[:12],'digest':hashlib.sha256(body.encode()).hexdigest(),'curated':slug in CURATED}

def collect(app):
    with dbread(path(app,'second-brain-chats')) as db:
        size=db.execute("SELECT coalesce(sum(length(CAST(body_md AS BLOB))),0) FROM wiki_articles WHERE article_type='protocol'").fetchone()[0]
        if size>12*1024*1024:raise Refusal('protocol_read_budget','Protocol analysis exceeds its 12 MiB read allowance; previous guide retained.')
        rows=[analyze(r) for r in db.execute("SELECT slug,title,summary,body_md,related_json,updated_at FROM wiki_articles WHERE article_type='protocol' ORDER BY slug")]
    priorities={p[0]:i for i,p in enumerate(PRIORITIES)}
    rows.sort(key=lambda r:(priorities[r['priority']],r['rank'],r['name'].casefold()))
    kinds=Counter(r['kind'] for r in rows);cats=Counter(r['category'] for r in rows);ps=Counter(r['priority'] for r in rows)
    guide={'version':VERSION,'categories':[{'id':k,'label':l,'icon':i,'description':d,'count':cats[k]} for k,l,i,d in CATEGORIES],
           'priorities':[{'id':k,'label':l,'description':d,'count':ps[k]} for k,l,d in PRIORITIES],
           'kinds':[{'id':k,'label':l,'count':kinds[k]} for k,l in KINDS.items()],
           'featured':[r['id'] for r in rows if r['curated']],
           'analysis':'Reading order considers cross-ecosystem applicability first, then activity-specific prerequisites, then node guidance. Story records, teaching Cards and dated reports remain discoverable as reference. Editorial categories and priorities do not change native authority, tags or compliance.'}
    return result([metric('count','Protocol-tagged catalog articles',len(rows))],rows,scope='Current Second Brain articles tagged protocol. The guide separates shared standards, task guides, teaching material, dated reports and creative references; catalog membership is not proof of a unique operating protocol.',columns=['name','kind_label','category','priority','owner','updated_at'],guide=guide)

def article(app,slug,offset=0):
    if not isinstance(slug,str) or len(slug)>300 or offset<0:raise Refusal('protocol_query','Invalid article or offset.',400)
    with dbread(path(app,'second-brain-chats')) as db:
        r=db.execute("SELECT slug,title,summary,related_json,updated_at,substr(body_md,1,262145) body_md,length(body_md) size FROM wiki_articles WHERE slug=? AND article_type='protocol'",(slug,)).fetchone()
        if not r:raise Refusal('protocol_missing','This indexed protocol article is no longer available.',404)
        if r['size']>262144:raise Refusal('protocol_article_budget','Article exceeds the reader allowance; open its source owner.',413)
        row=analyze(r);text=r['body_md'] or ''
    return {**row,'text':text[offset:offset+24000],'offset':offset,'total_characters':len(text),'next_offset':offset+24000 if offset+24000<len(text) else None,'source':'Second Brain indexed article; check the source owner for later edits.'}
