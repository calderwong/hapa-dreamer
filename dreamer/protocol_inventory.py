"""Read the completed four-owner protocol census without copying or dispatching it."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from .store import Refusal

ROOT = Path(__file__).resolve().parents[2] / 'outputs/hapa-protocol-master'
MAX_BYTES = 24 * 1024 * 1024
_cache = None
OWNER = {'Builder':'Avatar Builder', 'Builder Card':'Avatar Builder',
         'Dev Proto':'Dev Proto', 'Dev Proto Card':'Dev Proto', 'Dev Proto Atlas':'Dev Proto',
         'Second Brain':'Second Brain', 'Second Brain Card':'Second Brain',
         'Second Brain source':'Second Brain', 'Wiki':'Wiki'}


def _load():
    global _cache
    path = ROOT / 'master.json'
    try:
        stat = path.stat()
        guide_path = ROOT / 'guides.json'
        guide_stat = guide_path.stat() if guide_path.exists() else None
        stamp = (str(path), stat.st_mtime_ns, stat.st_size, stat.st_ino,
                 (guide_stat.st_mtime_ns, guide_stat.st_size, guide_stat.st_ino) if guide_stat else None)
        if _cache and _cache[0] == stamp:
            return _cache[1]
        if stat.st_size > MAX_BYTES:
            raise ValueError('Completed inventory exceeds its 24 MiB read budget.')
        with path.open('rb') as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Inventory changed beyond its read budget.')
        doc = json.loads(raw)
        rows = doc['rows']
        ids, occurrences = set(), set()
        for row in rows:
            if row['catalog_id'] in ids:
                raise ValueError('Duplicate family identity.')
            ids.add(row['catalog_id'])
            indices = row['record_indices']
            if len(indices) != len(row['record_details']) or len(indices) != row['source_count']:
                raise ValueError('Source membership count does not reconcile.')
            if occurrences.intersection(indices) or len(set(indices)) != len(indices):
                raise ValueError('Source observation is assigned more than once.')
            occurrences.update(indices)
        if len(rows) != doc['stats']['catalog_families'] or len(occurrences) != doc['stats']['source_observations']:
            raise ValueError('Edition totals do not reconcile.')
        guide_raw = b''
        guidebook = {'guides': [], 'authored_at': None, 'scope': 'Expanded guides have not been loaded.'}
        if guide_stat:
            if guide_stat.st_size > 2*1024*1024:
                raise ValueError('Expanded guides exceed the 2 MiB read budget.')
            with guide_path.open('rb') as stream:
                guide_raw = stream.read(2*1024*1024+1)
            if len(guide_raw) > 2*1024*1024:
                raise ValueError('Expanded guides changed beyond the read budget.')
            guidebook = json.loads(guide_raw)
            if guidebook.get('schema') != 'hapa.protocol-guides/v1':
                raise ValueError('Unsupported guide edition.')
        guides = {}
        for guide in guidebook['guides']:
            key = guide['catalog_id']
            if key not in ids or key in guides or not isinstance(guide['body_md'], str):
                raise ValueError('Guide identity or body is invalid.')
            guides[key] = {**guide, 'words': len(guide['body_md'].split())}
        doc['guides'] = guides
        doc['guide_edition'] = {k:v for k,v in guidebook.items() if k != 'guides'}
        doc['guide_edition']['inventory_changed_since_authoring'] = bool(guide_raw and guidebook.get('master_sha256') != sha256(raw).hexdigest())
        doc['watermark'] = sha256(raw + b'\0' + guide_raw).hexdigest()
        _cache = (stamp, doc)
        return doc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Refusal('protocol_inventory_unavailable', 'Cannot read the completed protocol inventory: '+str(exc), 503)


def overview(watermark='', media_watermark=''):
    doc = _load()
    from . import protocol_media
    media = protocol_media.overview(doc)
    if watermark == doc['watermark'] and (not media_watermark or media_watermark == media['watermark']):
        return {'unchanged': True, 'watermark': watermark, 'media_watermark':media_watermark}
    rows = doc['rows']
    roles, categories, sources, owners, owner_families = Counter(), Counter(), Counter(), Counter(), Counter()
    for row in rows:
        roles[row['role']] += 1
        categories[row['category']] += 1
        seen = set()
        for record in row['record_details']:
            source = record['source']
            owner = OWNER.get(source, source)
            sources[source] += 1
            owners[owner] += 1
            seen.add(owner)
        owner_families.update(seen)
    stats = dict(doc['stats'])
    stats.update(catalog_families=len(rows), source_observations=sum(sources.values()),
                 reviewed_syntheses=sum(r['review']=='Reviewed synthesis' for r in rows),
                 expanded_guides=len(doc['guides']), guide_words=sum(g['words'] for g in doc['guides'].values()),
                 role_counts=dict(roles), repeated_families=sum(r['source_count']>1 for r in rows))
    return {'watermark': doc['watermark'], 'as_of': doc['as_of'], 'scope': doc['scope'],
            'grouping': doc['grouping'], 'media':media, 'stats': stats, 'categories': dict(categories), 'guide_edition':doc['guide_edition'],
            'sources': dict(sources), 'owners': [{'name': k, 'records': v, 'families': owner_families[k]} for k,v in owners.items()],
            'coverage': doc['coverage'], 'refresh': 'Reads the latest completed four-source sweep. Checks for a new edition every 15 seconds while this view is open. Native source collection is a deliberate sweep, not performed by this page.'}


def catalog(q='', role='', category='', reviewed='', flag='', source='', order='priority', after=0, limit=24, id='', watermark='', media=''):
    doc = _load()
    if watermark and watermark != doc['watermark']:
        raise Refusal('protocol_edition_changed', 'The protocol inventory changed. Refresh the catalog to read one consistent edition.', 409)
    from . import protocol_media
    media_data=protocol_media.load(doc)
    after, limit = max(0, int(after)), min(100, max(1, int(limit)))
    rows = doc['rows']
    if id:
        row = next((r for r in rows if r['catalog_id']==id), None)
        if row is None:
            raise Refusal('protocol_family_missing','That family is absent from the current inventory.',404)
        return {**{k:v for k,v in row.items() if k not in ('record_details','record_indices')},
                'guide': doc['guides'].get(id), 'guide_edition':doc['guide_edition'],
                'records': row['record_details'][after:after+limit],
                'next': after+limit if after+limit<len(row['record_details']) else None,
                'as_of':doc['as_of'], 'watermark':doc['watermark']}
    query = str(q).casefold()[:500]
    matches = [r for r in rows if (not role or r['role']==role)
               and (not category or r['category']==category)
               and (not reviewed or (r['review']=='Reviewed synthesis')==(reviewed=='yes'))
               and (not flag or (r['source_count']>1 if flag=='multiple-records' else any(flag.casefold() in s.casefold() for s in r['flags'])))
               and (not source or any(OWNER.get(s,s)==source for s in r['sources']))
               and (not query or query in ' '.join([r['title'],r['summary'],r['applications'],r['protocol_id'],*r['aliases'],doc['guides'].get(r['catalog_id'],{}).get('body_md','')]).casefold())]
    if media: matches=[r for r in matches if (protocol_media.brief(r['catalog_id'],media_data)['state']==media)]
    if order=='title': matches=sorted(matches,key=lambda r:r['title'].casefold())
    elif order=='records': matches=sorted(matches,key=lambda r:(-r['source_count'],r['title']))
    return {'items': [{**{k:v for k,v in r.items() if k not in ('record_details','record_indices','aliases')}, 'guide_words':doc['guides'].get(r['catalog_id'],{}).get('words',0), 'media':protocol_media.brief(r['catalog_id'],media_data)} for r in matches[after:after+limit]],
            'total':len(matches), 'families':len(rows), 'matched_records':sum(r['source_count'] for r in matches),
            'next': after+limit if after+limit<len(matches) else None, 'after':after, 'watermark':doc['watermark']}


def review():
    path = ROOT / 'REDUNDANCY_AND_NAMING_REVIEW.md'
    try:
        with path.open() as stream: text=stream.read(128*1024+1)
        if len(text)>128*1024: raise ValueError('Review exceeds its read budget.')
        return {'text':text, 'source':str(path), 'watermark':sha256(text.encode()).hexdigest()}
    except (OSError,ValueError) as exc:
        raise Refusal('protocol_review_unavailable',str(exc),503)
