"""Protocol history attached by reviewed evidence or exact native result identity.

No source writes or corpus copies. Reviewed references: <=256 KiB local JSON.
Shared in-memory membership index: <=8 MiB serialized, <=64 MiB sequential
packet reads per rebuild, one packet at a time; 5-minute reuse. No DB/WAL,
logs, media, workers or new timers. Original text uses existing owner readers.
"""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from . import protocol_inventory, library, semantic, secondbrain_chats
from .reading import ledger_config
from .sources import readonly, read_json
from .store import Refusal, encoded

_membership = None


def registry():
    path = protocol_inventory.ROOT / 'history-links.json'
    if not path.exists():
        return {'events': [], 'scope': 'No reviewed protocol histories attached yet.'}
    doc, _, _ = read_json(path, 256*1024)
    if doc.get('schema') != 'hapa.protocol-history/v1':
        raise Refusal('history_schema', 'The reviewed history registry has an unsupported format.', 503)
    if len({e['id'] for e in doc['events']}) != len(doc['events']):
        raise Refusal('history_schema', 'Repeated reviewed history identity.', 503)
    return doc


def family(id, watermark=''):
    doc = protocol_inventory._load()
    if watermark and doc['watermark'] != watermark:
        raise Refusal('protocol_edition_changed', 'Refresh the protocol catalog before opening its history.', 409)
    row = next((r for r in doc['rows'] if r['catalog_id'] == id), None)
    if row is None:
        raise Refusal('protocol_family_missing', 'Protocol family is absent from the current inventory.', 404)
    return row, doc


def evidence(sources, item):
    owner = item['owner']
    if owner == 'ledger':
        cfg = ledger_config(sources, 'turns-ledger')
        with readonly(cfg['path']) as db:
            row = db.execute('SELECT message_id,role,source_time,body FROM corpus_messages WHERE message_id=?', (item['message_id'],)).fetchone()
    elif owner == 'second-brain':
        _, path = secondbrain_chats.configuration(sources)
        with readonly(path) as db:
            row = db.execute('SELECT message_id,role,created_at_source source_time,content_text body FROM ai_chat_messages WHERE message_id=?', (item['message_id'],)).fetchone()
    else:
        raise Refusal('history_owner', 'Unrecognized history evidence owner.', 503)
    if row is None:
        return {**item, 'state':'missing', 'excerpt':'', 'source_time':None}
    sha = hashlib.sha256(row['body'].encode()).hexdigest()
    return {**item, 'state':'verified' if sha == item['sha256'] else 'changed',
            'source_time':row['source_time'], 'role':row['role'], 'excerpt':row['body'][:900]}


def volume_index(sources):
    global _membership
    cfg = library.config(sources, 'turns-library')
    flags, policy_sha = library.policy(cfg)
    identity = (str(Path(cfg['path']).resolve()), policy_sha)
    if _membership and _membership[0] == identity and time.monotonic() < _membership[1]:
        return _membership[2]
    with readonly(cfg['path']) as db:
        batches = [r[0] for r in db.execute("SELECT batch_id FROM batches WHERE status='saved' ORDER BY ordinal")]
    items, read_bytes = [], 0
    for batch_id in batches:
        with readonly(cfg['path']) as db:
            row, result, body = library.batch(db, cfg, batch_id=batch_id)
        read_bytes += len(encoded(body).encode())
        if read_bytes > 64*1024*1024:
            raise Refusal('history_budget', 'Volume membership scan exceeded its 64 MiB allowance; coverage is unknown.', 503)
        held = library.held_chapters(body, flags)
        volumes = result['volumes']
        for chapter in body['chapters']:
            containing = [v for v in volumes if chapter['chapter_ref'] in v['chapter_refs']]
            items.append({'batch_id':batch_id, 'chapter_ref':chapter['chapter_ref'],
                          'pointers':chapter['pointers'], 'restricted':chapter['chapter_ref'] in held,
                          'volumes':[{'ref':v['edition_ref'], 'restricted':bool(set(v['chapter_refs']) & held)} for v in containing],
                          'saved_at':row['saved_at']})
    if len(encoded(items).encode()) > 8*1024*1024:
        raise Refusal('history_budget', 'Volume membership exceeds its shared 8 MiB allocation; coverage is unknown.', 503)
    result = {'items':items, 'batches':len(batches), 'checked_at':datetime.now(timezone.utc).isoformat()}
    _membership = (identity, time.monotonic()+300, result)
    return result


def containers(sources, message_ids):
    """Exact message -> pinned reading Turn -> Chapter/Volume containment."""
    cfg, refs, policy_sha, other = semantic.config(sources, 'turns-ledger')
    with readonly(cfg['path']) as db:
        ed = semantic.spec(db, 'latest')
        reading = semantic.metadata(db, ed)['reading_edition']
        members = [dict(r) for r in db.execute('''SELECT DISTINCT u.edition,u.ordinal,u.kind_ordinal
          FROM reading_members r JOIN reading_units u ON u.edition=r.edition AND u.ordinal=r.unit_ordinal
          WHERE r.message_id IN (SELECT value FROM json_each(?)) AND u.kind='T' ''', (encoded(message_ids),))]
        pointers = {f"HTLN1/{r['edition']}/T{r['kind_ordinal']:07d}" for r in members}
        selected = [r for r in members if r['edition'] == reading]
        ordinals = [r['kind_ordinal'] for r in selected]
        chapter_ordinals = [r[0]+1 for r in db.execute('''SELECT n.key FROM semantic_editions s,json_each(s.document_json,'$.chapters') n
          WHERE s.edition=? AND EXISTS(SELECT 1 FROM json_each(?) t WHERE t.value BETWEEN
          json_extract(n.value,'$.first_turn') AND json_extract(n.value,'$.last_turn'))''', (ed['edition'],encoded(ordinals)))]
        control = semantic.controls(db, refs)
        held = semantic.holds(db, ed['edition'], refs)
        chapters = [semantic.header(db, ed['edition'], 'chapters', n, held, control) for n in chapter_ordinals]
    index = volume_index(sources)
    inputs = []
    for item in index['items']:
        matches = sorted(pointers.intersection(item['pointers']))
        if matches:
            linked = {**{k:v for k,v in item.items() if k != 'pointers'}, 'matched_pointers':matches}
            chapter = library.chapter(sources,'turns-library',item['batch_id'],item['chapter_ref'])['chapter']
            visible = [i for i in chapter['interpretations'] if i.get('status') != 'source_restricted']
            linked['name'] = visible[0]['name'] if visible else 'Owner-restricted chapter input'
            linked['summary'] = visible[0]['summary'][:650] if visible else ''
            linked['volumes'] = []
            for volume in item['volumes']:
                label = {**volume, 'title':'Owner-restricted Volume', 'summary':''}
                if not volume['restricted']:
                    native = library.read(sources,'turns-library',volume['ref'])['edition']
                    label.update(title=native['title'],summary=native['summary']['text'][:650])
                linked['volumes'].append(label)
            inputs.append(linked)
    return {'turns':selected, 'chapters':chapters, 'volume_inputs':inputs,
            'semantic_edition':ed['edition'], 'semantic_saved_at':ed['recorded_at'],
            'volume_checked_at':index['checked_at'], 'volume_batches_checked':index['batches']}


def native_links(sources, row):
    """Keep native scored associations as associations, never causal proof."""
    _, path = secondbrain_chats.configuration(sources)
    refs = {r[k] for r in row['record_details'] for k in ('ref','native_ref') if r.get(k)}
    ids = {v.rsplit('/',1)[-1] for v in refs if '.db#' in v}
    with readonly(path) as db:
        rows = [dict(r) for r in db.execute('''SELECT l.link_id,l.turn_id,l.relation_type,l.score,
          l.result_title,l.result_path,substr(l.evidence_text,1,900) explanation,
          t.user_message_id,t.turn_started_at
          FROM turn_result_links l LEFT JOIN ai_chat_turns t ON t.turn_id=l.turn_id
          WHERE l.result_id IN (SELECT value FROM json_each(?)) OR l.result_path IN (SELECT value FROM json_each(?))''', (encoded(sorted(ids)),encoded(sorted(refs))))]
    return rows


def history(sources, id, watermark=''):
    row, doc = family(id, watermark)
    reg = registry()
    entries, errors = [], []
    for event in reg['events']:
        if id not in event['protocol_ids']:
            continue
        item = {k:v for k,v in event.items() if k not in ('evidence','protocol_ids')}
        proof = [evidence(sources, e) for e in event['evidence']]
        item.update(evidence=proof, verified=all(p['state']=='verified' for p in proof), source_time=proof[0]['source_time'])
        # Only the reviewed human input anchors the Turn; a report's separate
        # execution placement must not become a second invented human Turn.
        anchor = proof[0]
        try:
            item['containers'] = containers(sources, [anchor['message_id']]) if anchor['owner']=='ledger' and anchor['state']=='verified' else None
        except (Refusal, OSError, ValueError) as exc:
            item['containers'] = None
            item['containment_error'] = str(exc)
        entries.append(item)
    try:
        native = native_links(sources, row)
    except (Refusal, OSError) as exc:
        native = None
        errors.append('Native result associations unavailable: '+str(exc))
    chapters, inputs, volumes = set(), set(), set()
    complete = True
    for item in entries:
        c = item.get('containers')
        if c is None:
            complete = False
            continue
        chapters.update(v['pointer'] for v in c['chapters'])
        inputs.update(v['chapter_ref'] for v in c['volume_inputs'])
        volumes.update(v['ref'] for i in c['volume_inputs'] for v in i['volumes'])
    return {'catalog_id':id,'title':row['title'],'watermark':doc['watermark'],
            'checked_at':datetime.now(timezone.utc).isoformat(),'events':entries,'native_associations':native,'errors':errors,
            'counts':{'reviewed_turns':len({e['turn_id'] for e in entries}),
                      'verified_turns':len({e['turn_id'] for e in entries if e['verified']}),
                      'semantic_chapters':len(chapters) if complete else None,
                      'volume_chapter_inputs':len(inputs) if complete else None,'volumes':len(volumes) if complete else None},
            'scope':reg['scope'],
            'basis':'Reviewed introductions and contributions are distinct from native scored associations and unreviewed mentions. Chapters and Volumes contain matched Turns; containment does not establish authorship. Counts cover attached reviewed Turns, not every historical discussion.'}


def mentions(sources, id, after=0, limit=12):
    row, doc = family(id)
    if after < 0 or not 1 <= limit <= 30:
        raise Refusal('query_limit','Invalid mention page.',400)
    phrase = '"'+row['title'].replace('"','""')+'"'
    cfg = ledger_config(sources,'turns-ledger')
    with readonly(cfg['path']) as db:
        rows = [dict(r) for r in db.execute('''SELECT m.row_id,m.message_id,m.role,m.source_time,
          snippet(corpus_fts,1,'','',' … ',55) excerpt FROM corpus_fts
          JOIN corpus_messages m ON m.row_id=corpus_fts.rowid
          WHERE corpus_fts MATCH ? AND m.row_id>? AND m.role IN ('user','assistant')
          ORDER BY m.row_id LIMIT ?''',(phrase,after,limit+1))]
    return {'items':rows[:limit],'next':rows[limit-1]['row_id'] if len(rows)>limit else None,
            'query':row['title'],'scope':'Literal-name matches in captured Ledger messages. Includes quotations, copied context and unrelated uses. These are NOT attached origin or contribution claims.'}
