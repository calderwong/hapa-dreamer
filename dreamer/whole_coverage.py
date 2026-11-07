"""Whole-source goal and exact finite selections. Passive, paged owner readers."""
import json
import sqlite3
from . import capture, capture_execution, coverage, media_coverage
from .sources import readonly
from .store import Refusal, now

KINDS=('capture_execution','media_ingest')

def describe(row, manifest, result):
    receipt=result.get('receipt') or {};kind=manifest['kind'];page=receipt.get('page') or {}
    if kind=='capture_execution':
        admitted=result.get('admitted_scope') or {}
        selection='Codex capture · '+str(admitted.get('files',receipt.get('files','not admitted')))+' frozen files · '+str(admitted.get('captured_bytes','unknown'))+' bytes'
        outcome=(receipt.get('latest') or {}).get('status') or receipt.get('state') or row['status']
    else:
        mode=manifest.get('mode','new');lane=manifest.get('lane','stills')
        selection=('Video' if lane=='video' else 'Photo')+' · '+{'new':'new original acquisition','discovery':'metadata comparison','revisions':'selected revision check'}.get(mode,mode)+' · up to '+str(manifest.get('max_items'))
        if page:selection+=' · cursor '+str(page.get('start_cursor'))+' → '+str(page.get('cursor'))+' of '+str(page.get('frozen_upper'))
        outcome=', '.join(str(v)+' '+k.replace('_',' ') for k,v in (receipt.get('counts') or {}).items()) or row['status']
    return dict(id=row['id'],created_at=row['created_at'],status=row['status'],selection=selection,outcome=outcome)

def view(app,after=0,limit=30):
    if after<0 or not 1<=limit<=100:raise Refusal('query_limit','Invalid coverage page.',400)
    with app.store.connect() as db:
        where="json_extract(manifest,'$.kind') IN ('capture_execution','media_ingest')"
        total=db.execute('SELECT count(*) FROM runs WHERE '+where).fetchone()[0]
        rows=db.execute('SELECT rowid,* FROM runs WHERE '+where+' AND rowid>? ORDER BY rowid LIMIT ?',(after,limit+1)).fetchall()
        items=[]
        for r in rows[:limit]:
            m=json.loads(r['manifest']);u=db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()
            items.append(describe(r,m,json.loads(u[0]) if u else {}))
    try:cap=capture.status(app.sources)
    except (Refusal,OSError,ValueError,sqlite3.Error) as e:cap={'error':str(e)}
    return dict(observed_at=now(),chats=coverage.inventory(app),capture=cap,media=media_coverage.coverage(app),
        batches=dict(items=items,total=total,next_cursor=rows[limit-1]['rowid'] if len(rows)>limit else None),
        completion_rule='Full coverage requires a known source population and watermark, accounted-for items at each requested stage, continuing deltas, and named unresolved or explicitly accepted exclusions. Unknown populations never count as complete. No automatic all-source capture/cultivation worker is implemented by this reader.',
        remaining_owner='DRM-57 owns whole-source completion; Ledger htl-s12 and Raw Library m4 / rawlib-v05-20261027 own native backfill and continuation.',
        media_remainder='Whole-library original backup and search coverage remain unverified across legacy and current stores. Do not subtract this journal from the census to invent a remaining count. Metadata comparison, original acquisition, search indexing and Lore/Card cultivation are separate steps.')

def selection(app,rid,after=0,limit=50):
    if after<0 or not 1<=limit<=100:raise Refusal('query_limit','Invalid selection page.',400)
    run=app.run(rid);m=run['manifest'];kind=m.get('kind')
    if kind not in KINDS:raise Refusal('selection_kind','Select a capture or media acquisition run.',400)
    result=run['units'][0]['result'] if run['units'] else {};r=describe(run,m,result)
    if kind=='capture_execution':
        capture.read_permission(app.sources,m);capture_execution.native_read(m,app)
        with readonly(m['owner']['database']) as db:
            db.execute('BEGIN')
            total=db.execute('SELECT count(*) FROM bulk_files WHERE run_id=?',(m['native_run'],)).fetchone()[0]
            rows=[dict(x) for x in db.execute('SELECT ordinal,locator,captured_bytes,done_bytes,status,error_code FROM bulk_files WHERE run_id=? ORDER BY ordinal LIMIT ? OFFSET ?',(m['native_run'],limit,after))]
        fields=['ordinal','locator','captured_bytes','done_bytes','status','error_code'];columns=['File','Exact source path','Frozen bytes','Processed bytes','State','Error']
        meaning='These are the exact native batch files and frozen byte boundaries. They are not all harnesses, future file growth or proof of Turn derivation/mining.'
    else:
        receipt=result.get('receipt') or {};page=receipt.get('page') or {}
        allrows=page.get('items') if page else receipt.get('items',[])
        allrows=allrows or [];total=len(allrows);rows=[]
        for x in allrows[after:after+limit]:
            resources=(x.get('result') or {}).get('resources') or []
            rows.append(dict(uuid=x.get('uuid'),title=x.get('title') or (resources[0].get('name') if resources else None),state=x.get('state'),reason=x.get('reason') or x.get('error'),result=x.get('result') or {k:v for k,v in x.items() if k not in {'uuid','title','state','reason','error'}}))
        fields=['uuid','title','state','reason','result'];columns=['Photos identity','Filename','State','Meaning / error','Saved result']
        meaning=('Metadata comparison only; original backup and reindexing require separate work.' if page else 'Exact identities in the saved owner receipt. Partial video indexing samples intervals; it does not analyze every frame.')
        if not allrows:meaning+=' No item receipt was saved for this attempt; inspect its full run for the failure or admission state.'
    return {**r,'items':rows,'fields':fields,'columns':columns,'total':total,'next_cursor':after+limit if after+limit<total else None,'meaning':meaning}
