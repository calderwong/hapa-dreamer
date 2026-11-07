"""Existing protocol Card/media relationships. Passive metadata reads; no copies or workers.

One in-memory edition (24 MiB serialized cap), refreshed at most every five minutes
while requested. Source stores are read sequentially, 4 MiB per record; Builder
arrays stream. Images stay with their owners: one <=16 MiB read per request,
no disk cache, no video prefetch, no network fetch or generation.
"""
from collections import defaultdict, Counter
from hashlib import sha256
import json
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit, quote
from . import protocol_inventory as inventory, protocol_sources as sources
from .store import Refusal, now

BUILDER, DEV, WIKI, SB = sources.ROOTS
FRONT = Path('/Users/calderwong/Desktop/hapa')
AG = sources.ATLAS.parent
DECK = Path(__file__).resolve().parents[2] / 'hapa-durable-work-cards-20261023'
LIBRARY = FRONT / 'site/generated/protocol-cards/protocol-card-library.json'
DECK_MANIFEST = WIKI / 'manifests/durable-work-cards-2026-10-23.json'
LINKS = Path(__file__).with_name('protocol_card_links.json')
MEDIA_ROOTS = [BUILDER/'data/media', FRONT/'site/generated', WIKI/'Assets', SB/'public', AG/'wormhole', Path('/Users/calderwong/comics'), DECK/'art', WIKI/'Operations/Generated Media', WIKI/'Cards/Node Icon Cards/Media', Path('/Users/calderwong/Desktop/hapa-skills-app/data/skill-images'), BUILDER/'data/mimi-card-shop-ingest/frames', Path('/Users/calderwong/Desktop/hapa-skills-app/data/protocol-foundation-images'), Path('/Users/calderwong/Desktop/hapa-media-snapshot-12-25-2025/HapaExports')]
EXT = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.gif':'image/gif','.svg':'image/svg+xml','.mp4':'video/mp4','.webm':'video/webm','.mov':'video/quicktime'}
MAX_IMAGE = 16*1024*1024
_cache = None
_next = 0
_error = ''
_last_errors = []


def json_read(path, limit=4*1024*1024):
    with Path(path).open('rb') as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError('Metadata exceeds its read budget: '+str(path))
    return json.loads(raw)


def cards(path):
    # Same bounded streaming layout as the existing full-source reader.
    if path.stat().st_size>128*1024*1024: raise ValueError('Builder store exceeds 128 MiB')
    with path.open() as f:
        buf=f.read(256*1024); m=re.search(r'"(?:cards|avatars)"\s*:\s*\[',buf)
        if not m: raise ValueError('Native Card array missing')
        buf=buf[m.end():]; decoder=json.JSONDecoder()
        while True:
            buf=buf.lstrip(' \n\r\t,')
            if buf.startswith(']'): return
            try: obj,end=decoder.raw_decode(buf)
            except ValueError:
                if len(buf)>4*1024*1024: raise ValueError('Native Card exceeds 4 MiB')
                more=f.read(256*1024)
                if not more: raise ValueError('Incomplete native Card array')
                buf+=more; continue
            if end>4*1024*1024: raise ValueError('Native Card exceeds 4 MiB')
            yield obj
            buf=buf[end:]


def paths(value, depth=0):
    """Only declared media paths/URLs, never search prompts for guessed filenames."""
    if depth>12: return
    if isinstance(value,dict):
        for k,v in value.items():
            if k.lower().endswith('json') and isinstance(v,str) and len(v)<4*1024*1024:
                try: yield from paths(json.loads(v),depth+1)
                except ValueError: pass
            elif isinstance(v,str) and (any(s in k.lower() for s in ('path','uri','url','thumbnail')) or k in ('image','poster')):
                if len(v)<4096 and Path(urlsplit(v).path).suffix.lower() in EXT: yield v,k
            elif isinstance(v,(dict,list)): yield from paths(v,depth+1)
    elif isinstance(value,list):
        for v in value: yield from paths(v,depth+1)


def resolve(value, ref):
    value=unquote(value.strip().strip('<>'))
    if value.startswith('/media/'): return BUILDER/'data/media'/value[7:]
    if value.startswith('/mimi-card-shop-ingest/frames/'): return BUILDER/'data'/value.lstrip('/')
    if value.startswith('/generated/'): return SB/'public'/value.lstrip('/')
    if value.startswith('file:'): value=urlsplit(value).path
    elif urlsplit(value).scheme: return None
    if value.startswith('//Users/'): value=value[1:]
    if value.startswith('/'):
        return Path(value)
    base=Path(ref.partition('#')[0])
    return base.parent/value if base.suffix.lower() in ('.md','.mdx','.txt','.rst') else None


def permitted(path):
    # Symlinks into registered media locations are allowed, arbitrary redirects are not.
    p=path.resolve()
    return any(p.is_relative_to(r.resolve()) for r in MEDIA_ROOTS)


def build(doc):
    by_ref=defaultdict(list); by_title=defaultdict(set); rows={r['catalog_id']:r for r in doc['rows']}
    for r in rows.values():
        for title in [r['title'],*r.get('aliases',[])]: by_title[title.casefold()].add(r['catalog_id'])
        for ordinal,record in enumerate(r['record_details']):
            for ref in set(filter(None,[record['ref'],record.get('native_ref')])):
                by_ref[ref].append((r['catalog_id'],ordinal,ref!=record['ref']))
    assets={}; attachments=defaultdict(dict); card_refs=defaultdict(list); errors=[]; checked=Counter()
    def add(ref, value, label='', relationship='Source-attached media', targets=None):
        p=resolve(value,ref)
        if p is None: return
        ext=p.suffix.lower()
        if ext not in EXT: return
        target=targets or by_ref.get(ref,[])
        if not target: return
        resolved=str(p.resolve()); aid=sha256(resolved.encode()).hexdigest()[:24]
        if aid not in assets:
            state='unavailable'; size=None; revision=''; reason='The source references this file, but it is not currently accessible.'
            try:
                if not permitted(p): state='outside-media-roots'; reason='Source media is outside registered display roots.'
                else:
                    st=p.stat();size=st.st_size;revision=sha256(f'{resolved}:{st.st_ino}:{st.st_mtime_ns}:{size}'.encode()).hexdigest()[:20]
                    if not p.is_file(): reason='Source is not a regular media file.'
                    elif size>MAX_IMAGE and ext not in ('.mp4','.mov','.webm'): state='oversize';reason='Image exceeds the 16 MiB display allowance; original retained.'
                    else:state='available';reason=''
            except OSError:pass
            assets[aid]={'id':aid,'path':resolved,'source_path':str(p),'mime':EXT[ext], 'kind':'video' if EXT[ext].startswith('video') else 'image','bytes':size,'state':state,'reason':reason,'revision':revision}
        for family,ordinal,resolved_source in target:
            key=(aid,ref)
            attachments[family][key]={'asset_id':aid,'title':label or Path(unquote(value)).stem,'source_ref':ref,'source_family':family,'ordinal':ordinal,'resolved_source':resolved_source,'relationship':relationship}
    def read_object(ref,obj):
        checked['native_records']+=1
        for value,label in paths(obj):add(ref,value,label)
        # Textual Card existence is separate from image availability.
        native=obj
        if isinstance(obj.get('document_json'),str):
            try:native=json.loads(obj['document_json'])
            except ValueError:pass
        for fid,n,res in by_ref.get(ref,[]):
            r=rows[fid]['record_details'][n]
            if 'Card' in r['source'] or ('Atlas' in r['source'] and any(k in native for k in ('cardRecord','card_id','cardId'))):
                card_refs[fid].append({'title':r.get('source_title') or r['title'],'source_ref':ref,'source_family':fid,'ordinal':n,'summary':r.get('summary',''),'resolved_source':res,'relationship':'Native Card record'})
    # Read each native owner once, only selecting registered IDs.
    groups=defaultdict(list)
    for ref in by_ref:
        p,sep,selector=ref.partition('#')
        if sep:groups[p].append((ref,selector))
        elif Path(p).suffix.lower() in ('.md','.mdx','.txt','.rst'):
            try:
                with Path(p).open() as f:text=f.read(4*1024*1024+1)
                if len(text)>4*1024*1024:raise ValueError('Text exceeds 4 MiB')
                checked['documents']+=1
                for alt,value in re.findall(r'!\[([^\]]*)\]\(([^)]+)\)',text): add(ref,value,alt,'Image embedded in source')
                for value in re.findall(r'!\[\[([^]|]+)(?:\|[^]]*)?\]\]',text):add(ref,value,'','Image embedded in source')
                for fid,n,res in by_ref[ref]:
                    if '/Cards/Protocol Cards/' in p:card_refs[fid].append({'title':rows[fid]['record_details'][n]['title'],'source_ref':ref,'source_family':fid,'ordinal':n,'summary':rows[fid]['record_details'][n].get('summary',''),'resolved_source':res,'relationship':'Wiki teaching Card'})
            except (OSError,ValueError) as e:errors.append({'source':ref,'reason':str(e)[:200]})
    for raw,refs in groups.items():
        p=Path(raw)
        try:
            if p.name in ('item-manager-store.json','tarot-store.json','avatar-store.json') and p.parent.resolve()==(BUILDER/'data').resolve():
                wanted={selector:ref for ref,selector in refs}
                for obj in cards(p):
                    if str(obj.get('id')) in wanted:read_object(wanted[str(obj['id'])],obj)
            elif p in (sources.ATLAS,sources.PERSIST,SB/'hapa_second_brain.db'):
                with sqlite3.connect('file:'+quote(str(p))+'?mode=ro',uri=True,timeout=2) as db:
                    db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON')
                    for ref,selector in refs:
                        table,_,key=selector.partition('/')
                        spec={'atlas_entities':('id','document_json,metadata_json,path,uri'), 'cards':('id','thumbnail,media_local_path,metadata_json'), 'wiki_articles':('slug','body_md'), 'hapa_turn_cards':('card_id','metadata_json'),'turn_wisdom_cards':('wisdom_card_id','title')}.get(table)
                        if not spec:continue
                        idcol,cols=spec
                        found=db.execute('select '+cols+' from '+table+' where '+idcol+'=?',(key,)).fetchone()
                        if found:
                            obj=dict(found)
                            if len(json.dumps(obj))>4*1024*1024:raise ValueError('Record exceeds 4 MiB: '+key)
                            read_object(ref,obj)
                            if 'body_md' in obj:
                                for alt,value in re.findall(r'!\[([^\]]*)\]\(([^)]+)\)',obj['body_md'] or ''):add(ref,value,alt,'Image embedded in indexed article')
                        if p==SB/'hapa_second_brain.db' and table in ('hapa_turn_cards','turn_wisdom_cards'):
                            for asset in db.execute('select local_path,image_url,thumbnail_url,label from hapa_visual_assets where target_id=? or parent_id=?',(key,key)):read_object(ref,dict(asset))
            else:errors.append({'source':raw,'reason':'No native media metadata reader registered'})
        except (OSError,ValueError,sqlite3.Error) as e: errors.append({'source':raw,'reason':str(e)[:200]})
    # Preserve explicit card-to-protocol relationships (different titles are expected).
    relations=[]
    def link(card_ref,protocol_ref,reason):
        for target,_,_ in by_ref.get(protocol_ref,[]):
            for source,_,_ in by_ref.get(card_ref,[]):
                if target!=source: relations.append((target,source,reason))
    try:
        for card in json_read(LIBRARY)['cards']:
            link(card['cardPath'],card['protocolPath'],'Teaching Card linked by the native protocol library')
            # Original front-door card art is independent of Builder variants.
            for fid,n,res in by_ref.get(card['cardPath'],[]):
                p=LIBRARY.parent/(card['id']+'.png')
                if p.exists():add(card['cardPath'],str(p),card['title'],'Original protocol library art')
    except (OSError,ValueError,KeyError) as e:errors.append({'source':str(LIBRARY),'reason':str(e)[:200]})
    try:
        deck=json_read(DECK_MANIFEST); protocol=str(WIKI/'Operations/Durable and Resumable Work.md')
        for card in deck['cards']:
            ref=str(WIKI/card['wiki_page']);link(ref,protocol,'Teaching Card in the native Work That Survives protocol deck')
            add(ref,str(WIKI/card['media_alias']),card['title'],'Native illustrated teaching Card')
    except (OSError,ValueError,KeyError) as e:errors.append({'source':str(DECK_MANIFEST),'reason':str(e)[:200]})
    # Explicit, individually reviewed teaching associations; never title fuzzy matching.
    if LINKS.exists():
        for item in json_read(LINKS):
            if item['protocol'] in rows and item['card'] in rows:relations.append((item['protocol'],item['card'],'Related teaching Card — '+item['reason']))
    originals={k:list(v.values()) for k,v in attachments.items()}; native_cards={k:list(v) for k,v in card_refs.items()}
    for target,source,reason in relations:
        for a in originals.get(source,[]):attachments[target][(a['asset_id'],a['source_ref'])]={**a,'relationship':reason,'source_family':source}
        for c in native_cards.get(source,[]):card_refs[target].append({**c,'relationship':reason,'source_family':source})
    families={}
    for fid in rows:
        # One displayed asset can have several source occurrences, retained in details.
        refs=list(attachments[fid].values()); unique={}
        for a in refs:
            aid=a['asset_id'];asset=assets[aid]
            if aid not in unique:unique[aid]={**asset,'title':rows[a['source_family']]['title'],'occurrences':[]}
            unique[aid]['occurrences'].append(a)
        media=sorted(unique.values(),key=lambda a:(a['state']!='available',all(o['relationship'].startswith('Related teaching Card') for o in a['occurrences']),a['kind']!='image',a['mime']=='image/svg+xml', 'hapa_tarot_card' not in a['path'],a['path']))
        cs={c['source_ref']:c for c in card_refs[fid]}
        families[fid]={'media':media,'cards':list(cs.values())}
    result={'checked_at':now(),'families':families,'assets':assets,'coverage':dict(checked),'errors':errors,'inventory_watermark':doc['watermark']}
    raw=json.dumps(result)
    if len(raw.encode())>24*1024*1024:raise ValueError('Protocol media metadata exceeds 24 MiB; previous edition retained')
    result['watermark']=sha256(raw.encode()).hexdigest()
    return result


def load(doc=None, force=False):
    global _cache,_next,_error,_last_errors
    doc=doc or inventory._load()
    if not force and _cache and time.monotonic()<_next and (_cache['inventory_watermark']==doc['watermark'] or _error):return _cache
    _next=time.monotonic()+300
    try:
        candidate=build(doc);_last_errors=candidate['errors']
        if _last_errors:
            _error=str(len(_last_errors))+' source reads failed; '+('last complete media edition retained.' if _cache else 'initial coverage is partial, not an absence claim.')
            if not _cache:_cache=candidate
        else:_cache=candidate;_error=''
    except (OSError,ValueError,KeyError,sqlite3.Error) as e:
        _error=str(e)
        if not _cache:raise Refusal('protocol_media_unavailable',str(e),503)
    return _cache


def brief(fid, data=None):
    data=data or load(); f=data['families'].get(fid,{'media':[],'cards':[]})
    images=[m for m in f['media'] if m['kind']=='image']; ready=[m for m in images if m['state']=='available']
    return {'images':len(images),'available_images':len(ready),'videos':sum(m['kind']=='video' for m in f['media']),'cards':len(f['cards']),
            'source_images':sum(any(not o['relationship'].startswith('Related teaching Card') for o in a['occurrences']) for a in ready),
            'cover':{k:v for k,v in public_asset(ready[0]).items() if k in ('id','title','url','revision','mime')} if ready else None, 'card_preview':f['cards'][0] if f['cards'] else None,'state':'illustrated' if ready else 'card-text' if f['cards'] else 'unknown' if _error else 'unlinked', 'checked_at':data['checked_at']}


def public_asset(a):
    return {**a,'url':'/v1/dreamer/protocols/media/image?'+__import__('urllib.parse',fromlist=['urlencode']).urlencode({'asset':a['id'],'revision':a['revision']}) if a['state']=='available' and a['kind']=='image' else None}


def overview(doc=None):
    doc=doc or inventory._load();d=load(doc);bs={r['catalog_id']:brief(r['catalog_id'],d) for r in doc['rows']}
    reviewed=[r for r in doc['rows'] if r['review']=='Reviewed synthesis']
    return {'checked_at':d['checked_at'],'watermark':sha256((d['watermark']+'|'+_error).encode()).hexdigest(),'last_error':_error,'coverage':d['coverage'],'source_errors':_last_errors or d['errors'],
            'families_with_images':sum(b['available_images']>0 for b in bs.values()),'families_with_cards':sum(b['cards']>0 for b in bs.values()),
            'reviewed_source_images':sum(bs[r['catalog_id']]['source_images']>0 for r in reviewed),
            'reviewed_with_images':sum(bs[r['catalog_id']]['available_images']>0 for r in reviewed),'reviewed_total':len(reviewed),
            'reviewed_unlinked':[{'id':r['catalog_id'],'title':r['title']} for r in reviewed if bs[r['catalog_id']]['state']=='unlinked'],
            'unique_images':sum(a['kind']=='image' and a['state']=='available' for a in d['assets'].values()),'referenced_unavailable':sum(a['state']!='available' for a in d['assets'].values()),
            'refresh':'Native Card metadata and source image links re-read every five minutes while requested. Files checked again at display. No media is generated, copied or fetched remotely.'}


def gallery(id,after=0,limit=12,force=False):
    doc=inventory._load();d=load(doc,force=force)
    if id not in d['families']:raise Refusal('protocol_family_missing','Unknown protocol family',404)
    f=d['families'][id];after=max(0,int(after));limit=min(24,max(1,int(limit)))
    return {'id':id,'title':next(r['title'] for r in doc['rows'] if r['catalog_id']==id),'summary':brief(id,d),'items':[public_asset(a) for a in f['media'][after:after+limit]],'total':len(f['media']),'next':after+limit if after+limit<len(f['media']) else None,'cards':f['cards'],'checked_at':d['checked_at'],'last_error':_error,'inventory_watermark':doc['watermark']}


def image(asset,revision):
    d=load();a=d['assets'].get(asset)
    if not a or a['kind']!='image':raise Refusal('protocol_image_missing','This image is not in the protocol media inventory.',404)
    p=Path(a['source_path'])
    if not permitted(p) or str(p.resolve())!=a['path']:raise Refusal('protocol_image_scope','The source media location changed.',409)
    try:
        with p.open('rb') as f:
            st=__import__('os').fstat(f.fileno());rev=sha256(f'{a["path"]}:{st.st_ino}:{st.st_mtime_ns}:{st.st_size}'.encode()).hexdigest()[:20]
            if revision!=rev:raise Refusal('protocol_image_changed','Artwork changed. Refresh the Card gallery.',409)
            if st.st_size>MAX_IMAGE:raise Refusal('protocol_image_limit','Artwork exceeds 16 MiB display budget.',413)
            raw=f.read(MAX_IMAGE+1)
    except OSError:raise Refusal('protocol_image_unavailable','The owner artwork is currently unavailable; no local copy was made.',404)
    if len(raw)>MAX_IMAGE:raise Refusal('protocol_image_limit','Artwork grew beyond display budget.',413)
    if a['mime']=='image/svg+xml':
        # SVG is served only as an inert image; strip active/external content as well.
        import xml.etree.ElementTree as ET
        try:root=ET.fromstring(raw)
        except ET.ParseError:raise Refusal('protocol_image_invalid','Invalid SVG source',415)
        for parent in root.iter():
            for child in list(parent):
                if child.tag.split('}')[-1] in ('script','foreignObject','image','use','style','animate','set'):parent.remove(child)
            for key in list(parent.attrib):
                if key.lower().startswith('on') or key.split('}')[-1] in ('href','src') or 'url(' in parent.attrib[key]:del parent.attrib[key]
        raw=ET.tostring(root)
    elif not (raw.startswith(b'\x89PNG\r\n\x1a\n') or raw.startswith(b'\xff\xd8\xff') or raw.startswith((b'GIF87a',b'GIF89a')) or raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'):
        raise Refusal('protocol_image_invalid','Owner file is not a supported image.',415)
    return raw,a['mime']
