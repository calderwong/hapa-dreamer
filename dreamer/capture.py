"""Bounded native capture telemetry. Reads never dispatch or change controls."""
import json
from pathlib import Path
from .sources import readonly
from .store import Refusal, now
from .library import bounded


def payload(text):
    if len(text)>65536:raise Refusal('source_limit','Native capture receipt exceeds the 64 KiB metadata limit.',413)
    value=json.loads(text)
    if not isinstance(value,dict):raise Refusal('source_schema_changed','Native capture receipt is not an object.',503)
    return value


def configuration(sources, source):
    cfg=sources.config.get(source)
    if not cfg or cfg.get('kind')!='ledger':
        raise Refusal('source_unavailable','Select a registered native Turns Ledger.',404)
    return cfg


def read_permission(sources, manifest):
    """Saved operational history needs its registered owner, not execution consent.

    A pause, unavailable database or later code revision does not erase the dated
    receipt. This checks routing only; native_read separately checks live identity.
    """
    cfg=configuration(sources,manifest['source'])
    owner=manifest.get('owner_identity') if manifest['kind']=='capture_preview' else manifest.get('owner')
    if owner and cfg['path']!=owner['database']:
        raise Refusal('capture_owner_changed','The saved capture belongs to a different registered database.')


def source_result(value):
    # Native receipts may contain paths or copied payloads. This is operational
    # telemetry only; exact source prose stays in the existing evidence reader.
    return {k:value[k] for k in ('source_id','status','updated_at','added_messages','error_code') if k in value}


def inspect(db):
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('refresh_events','bulk_runs','bulk_files','bulk_events')")}
    result={'refresh':{'control':'unknown','cycle':None},'bulk':None,
            'worker_liveness':'unprobed','schedule_state':'unprobed',
            'scope':'Native recorded capture only; enabled control or stored PID does not prove a live worker or schedule.',
            'dispatch':'none','unavailable_tables':sorted({'refresh_events','bulk_runs','bulk_files','bulk_events'}-tables)}
    if 'refresh_events' in tables:
        control=db.execute("SELECT seq,kind,at FROM refresh_events WHERE kind IN ('pause','resume') ORDER BY seq DESC LIMIT 1").fetchone()
        refresh=result['refresh']
        refresh.update(control='enabled' if control and control['kind']=='resume' else 'paused_by_default' if not control else 'paused',
                       control_receipt=dict(control) if control else None)
        start=db.execute("SELECT seq,cycle,at FROM refresh_events WHERE kind='started' ORDER BY seq DESC LIMIT 1").fetchone()
        if start:
            terminal=db.execute("SELECT seq,kind,at,substr(payload_json,1,65537) AS payload_json FROM refresh_events WHERE cycle=? AND kind IN ('finished','interrupted') ORDER BY seq DESC LIMIT 1",(start['cycle'],)).fetchone()
            rows=db.execute("SELECT seq,kind,at,substr(payload_json,1,65537) AS payload_json FROM refresh_events WHERE cycle=? AND kind IN ('source_started','source_finished') ORDER BY seq DESC LIMIT 501",(start['cycle'],)).fetchall()
            sources={}
            for row in reversed(rows[:500]):
                data=payload(row['payload_json'])
                sid=data.get('source_id')
                if sid:sources[sid]={**source_result(data),'status':data.get('status',row['kind']),'updated_at':row['at']}
            final=payload(terminal['payload_json']) if terminal else {}
            for item in final.get('sources',[])[:64]:
                sid=item.get('source_id')
                if sid:sources[sid]={**sources.get(sid,{}),**source_result(item)}
            refresh.update(cycle=start['cycle'],started_at=start['at'],terminal_at=terminal['at'] if terminal else None,
                status=final.get('status',terminal['kind']) if terminal else 'started_without_terminal_receipt',
                added_messages=final.get('added_messages'),sources=list(sources.values()),
                source_events_complete=len(rows)<=500,source_event_limit=500,
                omitted_terminal_source_results=max(0,len(final.get('sources',[]))-64))
    if {'bulk_runs','bulk_files','bulk_events'}<=tables:
        row=db.execute('SELECT run_id,source_id,status,created_at,updated_at,active_seconds,initial_bytes,pause_requested,pid,error_code FROM bulk_runs ORDER BY created_at DESC,rowid DESC LIMIT 1').fetchone()
        if row:
            bulk=dict(row);run=row['run_id']
            totals=db.execute('SELECT COUNT(*) AS files,COALESCE(SUM(captured_bytes),0) AS captured_bytes,COALESCE(SUM(done_bytes),0) AS processed_bytes,COALESCE(SUM(attempts),0) AS consumed_file_attempts FROM bulk_files WHERE run_id=?',(run,)).fetchone()
            bulk.update(dict(totals))
            bulk['file_states']=dict(db.execute('SELECT status,COUNT(*) FROM bulk_files WHERE run_id=? GROUP BY status',(run,)))
            bulk['issues']=[dict(r) for r in db.execute('SELECT ordinal,status,attempts,error_code FROM bulk_files WHERE run_id=? AND error_code IS NOT NULL ORDER BY ordinal LIMIT 25',(run,))]
            bulk['issue_total']=db.execute('SELECT COUNT(*) FROM bulk_files WHERE run_id=? AND error_code IS NOT NULL',(run,)).fetchone()[0]
            bulk['issues_omitted']=max(0,bulk['issue_total']-len(bulk['issues']))
            last=db.execute("SELECT seq,recorded_at FROM bulk_events WHERE run_id=? AND kind='batch' ORDER BY seq DESC LIMIT 1",(run,)).fetchone()
            bulk['last_committed_batch']=dict(last) if last else None
            bulk['event_watermark']=db.execute('SELECT MAX(seq) FROM bulk_events WHERE run_id=?',(run,)).fetchone()[0]
            publication=db.execute("SELECT seq,kind,recorded_at,substr(payload_json,1,65537) AS payload_json FROM bulk_events WHERE run_id=? AND kind IN ('publication_pending','publication_started','publication_result','publication_interrupted') ORDER BY seq DESC LIMIT 1",(run,)).fetchone()
            bulk['reading_publication']=None
            if publication:
                value=payload(publication['payload_json'])
                fields={'ok','status','reason','edition','source_watermark','error_type','capture_status','capture_progress','publication_started','mode'}
                bulk['reading_publication']={'seq':publication['seq'],'kind':publication['kind'],'recorded_at':publication['recorded_at'],
                    'receipt':{k:v for k,v in value.items() if k in fields},'omitted_payload_fields':len(set(value)-fields)}
            bulk['pending_bytes']=max(0,bulk['captured_bytes']-bulk['processed_bytes'])
            bulk['bytes_per_active_second']=max(0,bulk['processed_bytes']-bulk['initial_bytes'])/bulk['active_seconds'] if bulk['active_seconds']>0 else None
            bulk['rate_basis']='Historical cursor advancement per recorded active second; excludes recovery, publication and other harnesses. No live ETA.'
            result['bulk']=bulk
    return result


def status(sources,source='turns-ledger'):
    cfg=configuration(sources,source)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN')
        result=inspect(db)
    connector=Path(cfg['path']).parent/'connector-inbox/chatgpt/status.json'
    if connector.is_file() and connector.resolve()==connector and connector.stat().st_size<=65536:
        result['chatgpt_connector']=payload(connector.read_text())
    return bounded({'contract':'hapa.dreamer.capture-status.v1','source_id':source,
                    'source_instance':{'owner':cfg.get('owner','unknown'),'database_path':str(Path(cfg['path']).resolve())},
                    'observed_at':now(),'recovery':recovery_status(cfg),**result},128*1024)


def recovery_status(cfg):
    """Read only the native owner's sibling candidate metadata, never payloads."""
    native=Path(cfg['path']).resolve().parent
    folder=native.parent/'dreamer-capture-rollback';scope_path=folder/'scope.json';journal=folder/'journal.sqlite'
    base={'owner':'hapa-turns-ledger','observed_at':now(),'scope':'Complete related native state; same-volume rollback only.',
          'independent_backup':False,'full_restore_proof':'not_recorded','worker_liveness':'unprobed',
          'control':'Read-only telemetry; no clone, verification or restore starts here.'}
    if not folder.exists():return {**base,'status':'not_recorded','reason':'No candidate metadata at the registered native recovery route.'}
    try:
        if folder.resolve()!=folder or scope_path.is_symlink() or journal.is_symlink() or not scope_path.is_file() or scope_path.stat().st_size>16384:
            raise Refusal('recovery_identity_changed','Recovery metadata is incomplete, redirected or outside its bound.')
        scope=json.loads(scope_path.read_text())
        if scope.get('schema')!='hapa.turns.rollback.v1' or scope.get('source')!=str(native) or scope.get('source_device')!=native.stat().st_dev:
            raise Refusal('recovery_scope_mismatch','Candidate does not match this registered native owner state.')
        with readonly(journal) as db:
            db.execute('BEGIN')
            phase=db.execute('SELECT phase FROM control WHERE id=1').fetchone()[0]
            counts=dict(db.execute('SELECT COUNT(*) AS files,COALESCE(SUM(size),0) AS logical_bytes,COALESCE(SUM(cloned),0) AS cloned_files,COALESCE(SUM(verified_bytes),0) AS verified_bytes,COALESCE(SUM(content_root IS NOT NULL),0) AS verified_files FROM files').fetchone())
            attempts=db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
            recent=[dict(r) for r in db.execute('SELECT id,started,finished,status,units,error_type FROM attempts ORDER BY id DESC LIMIT 10')]
        if counts['files']!=scope.get('files') or counts['logical_bytes']!=scope.get('bytes') or phase not in {'cloning','hashing','verified'}:
            raise Refusal('recovery_scope_mismatch','Recovery progress and frozen scope disagree.')
        complete=phase=='verified' and counts['cloned_files']==counts['files']==counts['verified_files'] and counts['verified_bytes']==counts['logical_bytes']
        if phase=='verified' and not complete:
            raise Refusal('recovery_scope_mismatch','Verified phase lacks complete recorded file and byte coverage.')
        return bounded({**base,'status':phase,'recorded_content_verification_complete':complete,**counts,
                'remaining_verification_bytes':counts['logical_bytes']-counts['verified_bytes'],
                'attempt_count':attempts,'recent_attempts':recent,'attempts_omitted':max(0,attempts-10),
                'inventory_digest':scope['inventory_digest'],'source_commit':scope['source_commit'],
                'limits':{k:scope[k] for k in ('payload_ceiling_bytes','metadata_ceiling_bytes','block_bytes')},
                'verification_basis':'Recorded native block checks; this reader does not rescan payloads or prove a full restore.'},32768)
    except Exception as exc:
        return {**base,'status':'unavailable','error':exc.code if isinstance(exc,Refusal) else 'recovery_metadata_unavailable',
                'reason':str(exc) if isinstance(exc,Refusal) else 'Native recovery metadata could not be read consistently.'}


def events(sources,source,run_id,after=0,watermark=None,limit=30):
    if not isinstance(run_id,str) or not 1<=len(run_id)<=200 or type(after) is not int or after<0 or not 1<=limit<=50:
        raise Refusal('query_limit','Use a native run ID, nonnegative cursor and 1–50 events.',400)
    if watermark is not None and (type(watermark) is not int or watermark<after):
        raise Refusal('query_limit','Invalid frozen capture event watermark.',400)
    cfg=configuration(sources,source)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN')
        if not db.execute('SELECT 1 FROM bulk_runs WHERE run_id=?',(run_id,)).fetchone():
            raise Refusal('not_found','Native capture run was not found.',404)
        high=db.execute('SELECT COALESCE(MAX(seq),0) FROM bulk_events WHERE run_id=?',(run_id,)).fetchone()[0]
        if watermark is None:watermark=high
        if watermark>high:raise Refusal('source_revision_changed','Capture history is behind the requested watermark.',409)
        rows=db.execute('SELECT seq,kind,recorded_at,substr(payload_json,1,65537) AS payload_json FROM bulk_events WHERE run_id=? AND seq>? AND seq<=? ORDER BY seq LIMIT ?',
                        (run_id,after,watermark,limit+1)).fetchall()
    allowed={'files','captured_bytes','previous_cursor_bytes','inventory_digest','file_ordinal','start','end','messages_added','state','attempt','error_code','status','budget_seconds','retry_gaps','pid','ok','reason','edition','source_watermark','error_type','capture_status','capture_progress','publication_started','mode'}
    items=[]
    for row in rows[:limit]:
        data=payload(row['payload_json'])
        items.append({'seq':row['seq'],'kind':row['kind'],'recorded_at':row['recorded_at'],
                      'data':{k:v for k,v in data.items() if k in allowed},'omitted_payload_fields':len(set(data)-allowed)})
    return bounded({'items':items,'run_id':run_id,'source_id':source,'watermark':watermark,
            'source_instance':{'owner':cfg.get('owner','unknown'),'database_path':str(Path(cfg['path']).resolve())},
            'next_cursor':rows[limit-1]['seq'] if len(rows)>limit else None,
            'scope':'Native append-only event metadata; private paths and source payloads omitted, never inferred.'},128*1024)
