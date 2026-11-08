"""Read a Photos resource edition as a paged document, not isolated OCR lines.

Catalog-only reads; no original/media copies, workers, inference or native writes.
At most 48 observations and 96 KiB per page, one native detail alive at a time.
Saved evidence uses the existing Dreamer storage admission and citation budget.
"""
import json
from . import media
from .sources import readonly, evidence
from .store import Refusal, digest, encoded


def read(sources, edition, after=0, limit=48, watermark=None):
    if (not isinstance(edition, str) or not 1 <= len(edition) <= 200 or
        type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 48 or
        (watermark is not None and (type(watermark) is not int or watermark < 0))):
        raise Refusal('edition_query', 'Choose a resource edition and a bounded observation page.', 400)
    _, path = media.config(sources)
    with readonly(path) as db:
        db.execute('BEGIN')
        row = db.execute('SELECT id,uuid,metadata_pin,substr(metadata,1,16385) metadata,created FROM photos_resource_editions WHERE id=?', (edition,)).fetchone()
        if not row: raise Refusal('not_found', 'This saved Photos resource edition is unavailable.', 404)
        if len(row['metadata'].encode()) > 16384: raise Refusal('source_limit', 'Photos metadata exceeds the reader bound.', 413)
        metadata = json.loads(row['metadata'])
        head = db.execute('SELECT COALESCE(MAX(rowid),0) FROM observations').fetchone()[0]
        watermark = head if watermark is None else watermark
        if watermark > head or after > watermark: raise Refusal('invalid_watermark', 'The media reading window is unavailable.', 400)
        join = ' FROM photos_edition_resources r JOIN observations o ON r.asset=o.asset AND r.revision=o.revision WHERE r.edition=? AND o.rowid<=?'
        total = db.execute('SELECT count(DISTINCT o.rowid)'+join, (edition, watermark)).fetchone()[0]
        rows = list(db.execute('SELECT DISTINCT o.rowid cursor,o.id'+join+' AND o.rowid>? ORDER BY o.rowid LIMIT ?', (edition, watermark, after, limit+1)))
    body = {'schema': 'hapa.dreamer.media-edition.v1', 'edition': edition, 'uuid': row['uuid'],
            'metadata_pin': row['metadata_pin'], 'recorded_at': row['created'],
            'metadata': {k: metadata[k] for k in ('original_filename', 'creation_date', 'modification_date', 'width', 'height', 'duration_seconds', 'live_motion_deferred') if k in metadata},
            'after': after, 'limit': limit, 'watermark': watermark, 'total_observations': total,
            'observations': [], 'next_cursor': None, 'scope': media.SCOPE}
    for item in rows[:limit]:
        native = media.read(sources, item['id']); obs = native['body']['observation']
        projected = {k: obs[k] for k in ('id', 'analysis', 'asset', 'revision', 'kind', 'stream', 'start_us', 'end_us', 'bbox', 'payload', 'producer', 'uncertainty', 'created')}
        projected.update(cursor=item['cursor'], native_digest=native['digest'], reviews=native['body']['reviews'])
        body['observations'].append(projected)
        if len(encoded(body).encode()) > 96000:
            body['observations'].pop()
            if not body['observations']: raise Refusal('source_limit', 'This observation requires its individual native reader.', 413)
            break
    if len(rows) > len(body['observations']): body['next_cursor'] = body['observations'][-1]['cursor']
    title = metadata.get('original_filename') or row['uuid']
    lines = ['# '+title, '', 'Captured: '+str(metadata.get('creation_date') or 'Unknown'),
             'Analysis edition saved: '+str(row['created']), '', media.SCOPE, '',
             f"This page contains {len(body['observations'])} of {total} observations in this reading window.", '']
    for obs in body['observations']:
        payload = obs['payload']
        text = None
        if isinstance(payload, dict):
            text = payload.get('text') or payload.get('label')
            if not text and isinstance(payload.get('summary'), dict): text = payload['summary'].get('text')
        lines += ['## '+obs['kind'].replace('_', ' '), str(text or encoded(payload)), '',
                  'Observation: '+obs['id']+' · Analysis: '+obs['analysis'],
                  'Uncertainty: '+str(obs['uncertainty'] or 'Not recorded'), '']
        for review in obs['reviews']:
            lines += ['Review: '+str(review['state'])+' · '+str(review['actor']), str(review['text'] or ''), str(review['note'] or ''), '']
    if body['next_cursor'] is not None: lines += ['More observations remain. Continue with cursor '+str(body['next_cursor'])+'.']
    text = '\n'.join(lines)
    return {'body': body, 'text': text, 'title': title, 'characters': len(text), 'digest': digest(body), 'path': str(path)}


def citation(native):
    body = native['body']; text = native['text']
    if not body['observations']: raise Refusal('empty_source', 'This edition has no indexed observations in the reading window.')
    loc = {'kind': 'media_edition', 'path': native['path'], 'edition': body['edition'],
           'after': body['after'], 'limit': body['limit'], 'watermark': body['watermark'],
           'content_digest': native['digest'], 'captured_at': body['metadata'].get('creation_date'),
           'next_cursor': body['next_cursor'], 'observation_count': len(body['observations']),
           'total_observations': body['total_observations'],
           'selector': {'start': 0, 'end': min(10000, len(text)), 'unit': 'unicode_codepoints'},
           'truncated': len(text) > 10000 or body['next_cursor'] is not None}
    return evidence(media.SOURCE, body['edition']+':'+str(body['after']), native['title'], 'media_edition', text[:10000], loc,
                    max(o['created'] for o in body['observations']), 'native_analysis_reading')


def save_citation(app, db, ev, key):
    db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)', tuple(encoded(ev[k]) if k == 'locator' else ev[k] for k in ('id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth')))
    app.store.event(db, 'evidence.pinned', {'id': ev['id'], 'source_id': media.SOURCE, 'native_id': ev['native_id']}, key)
    return {'ok': True, 'id': ev['id'], 'scope': media.SCOPE, 'next_cursor': ev['locator']['next_cursor']}


def pin(app, payload, key):
    native = read(app.sources, payload.get('edition'), payload.get('after', 0), payload.get('limit', 48), payload.get('watermark'))
    if payload.get('digest') != native['digest']: raise Refusal('source_revision_changed', 'The reading or its source reviews changed; read the current edition first.')
    ev = citation(native)
    return app.store.mutation(key, payload, lambda db: save_citation(app, db, ev, key))
