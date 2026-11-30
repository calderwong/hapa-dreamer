"""Aggregate Apple Notes owner inventory; never export bodies or run capture.

An explicit private metrics registration pins the owner's database identity.
Saved rich text is source preservation, not subsequent analysis or dreaming.
"""
from pathlib import Path
import json
from .metrics import config, dbread
from .store import Refusal, now


def append_apple_notes(app, row):
    collections=[dict(id='agent-notes',name='Second Brain agent notes',
        known=row['known'],indexed=row['indexed'],analyzed=row['analyzed'],
        dreamed=None,scope='Registered agent notes; enrichment must explicitly target the note ID.')]
    row['note_collections']=collections
    entry=config(app).get('apple_notes')
    if not entry:
        row['notes_inventory_gap']='Apple Notes owner is not registered for measurement.'
        return
    p=Path(entry['path'])
    if p.resolve(strict=True)!=p or list((p.stat().st_dev,p.stat().st_ino))!=entry.get('identity'):
        raise Refusal('notes_owner_changed','Apple Notes database identity changed; retain the last good inventory.',503)
    with dbread(p) as db:
        known=db.execute('SELECT count(*) FROM sources').fetchone()[0]
        # Scan FTS once; its source_id column has no ordinary lookup index.
        # A correlated EXISTS rescans all saved text for every Note.
        indexed=db.execute('''SELECT count(DISTINCT s.id) FROM source_fts f
            CROSS JOIN sources s ON s.id=f.source_id JOIN revisions r
            ON r.source_id=s.id AND r.id=s.current_revision
            WHERE f.title=r.title AND f.text=r.text''').fetchone()[0]
        html=db.execute('''SELECT count(*) FROM sources s JOIN revisions r
            ON r.source_id=s.id AND r.id=s.current_revision WHERE
            json_type(r.metadata_json,'$.bodies."body.html"') IS NOT NULL OR
            json_type(r.metadata_json,'$.bodies."body.html.json"') IS NOT NULL''').fetchone()[0]
        attachments=dict(db.execute('''SELECT json_extract(a.value,'$.status'),count(*)
            FROM sources s JOIN revisions r ON r.source_id=s.id AND r.id=s.current_revision,
            json_each(r.metadata_json,'$.assets') a GROUP BY 1'''))
        latest=db.execute('SELECT max(last_seen) FROM sources').fetchone()[0]
        revisions=dict(db.execute('''SELECT s.id,json_extract(r.metadata_json,'$.bodies."body.txt"')
            FROM sources s JOIN revisions r ON r.source_id=s.id AND r.id=s.current_revision'''))
        # Only operational counters leave this private owner. No titles, text,
        # account/native IDs, note bodies or attachment URLs enter telemetry.
        runs=[dict(r) for r in db.execute('''SELECT id,started_at,ended_at,status,
            json_extract(report_json,'$.selected') selected,
            json_extract(report_json,'$.remaining') remaining,
            json_extract(report_json,'$.counts.html_captured') html_captured,
            json_extract(report_json,'$.counts.html_saved_externally') html_saved_externally,
            json_extract(report_json,'$.counts.html_unavailable') html_unavailable,
            json_extract(report_json,'$.counts.direct_export_held') direct_export_held
            FROM runs ORDER BY started_at DESC LIMIT 8''')]
    analyzed=set();analysis_records=set()
    if app is not None:
        with app.store.connect() as db:
            citations={r['id']:json.loads(r['locator']) for r in db.execute("SELECT id,locator FROM evidence WHERE kind='apple_note'")}
            for record in db.execute('''SELECT r.id,r.revision,r.source_refs FROM records r
                JOIN heads h ON h.id=r.id AND h.revision=r.revision
                WHERE r.kind IN ('narrative_entry','finding','research','history_review','chapter')'''):
                for ref in json.loads(record['source_refs']):
                    c=citations.get(ref,{})
                    if c.get('text_sha256') and revisions.get(c.get('note_id'))==c['text_sha256']:
                        analyzed.add(c['note_id']);analysis_records.add((record['id'],record['revision']))
    collections.append(dict(id='apple-notes',name='Apple Notes · Second Brain native owner',
        known=known,indexed=indexed,analyzed=len(analyzed) if analyzed else None,dreamed=None,
        current_html_saved=html,attachments_saved=attachments.get('saved',0),
        attachments_unavailable=attachments.get('unavailable',0),source_at=latest,checked_at=now(),
        scope='One native source identity per Note. Indexed requires current text in native full-text search. HTML and attachments preserve sources; they do not count as AI analysis. Linked text synthesis and dream uses are counted; older unlinked work and attachment interpretation remain unfinished.'))
    row.update(known=row['known']+known,indexed=row['indexed']+indexed,
        analyzed=row['analyzed']+len(analyzed),analysis_records=row.get('analysis_records',0)+len(analysis_records),
        unit='registered note records',analysis_unmeasured=known-len(analyzed),dream_unmeasured=known,
        note_capture_runs=runs,notes_inventory_gap=None,
        scope='Second Brain agent-note records plus Apple Notes source identities. Collections are counted separately by native identity, not deduplicated by similar prose. Uncaptured notes outside these inventories remain unknown.',
        analysis_basis=row['analysis_basis']+' Apple Notes counts current-text citations in authored narrative, finding, research, history or chapter outputs; one passage can establish partial analysis. Historical unlinked work is unresolved, so the count is a lower bound. Source exports are not analysis.')
