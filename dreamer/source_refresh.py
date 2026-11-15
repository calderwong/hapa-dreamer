"""All registered local chat sources, on the existing capture process handle."""
import json, os, subprocess, sys, time, uuid
from pathlib import Path
from . import capture_execution as capture, capture_plan
from .sources import readonly
from .store import Refusal, digest, encoded, now


def inventory(owner):
    with readonly(owner['database']) as db:
        return [dict(r) for r in db.execute('SELECT s.source_id,s.adapter,l.locator FROM registered_sources s JOIN source_locator_claims l USING(source_id) WHERE l.claim_seq=(SELECT MAX(x.claim_seq) FROM source_locator_claims x WHERE x.source_id=s.source_id) ORDER BY s.source_id')]


def receipt(manifest, phase):
    with readonly(manifest['owner']['database']) as db:
        row=db.execute("SELECT kind,payload_json FROM refresh_events WHERE cycle=? ORDER BY seq DESC LIMIT 1",(phase['native_run'],)).fetchone()
        if not row or row['kind']!='finished':return None
        value=json.loads(row['payload_json'])
        if value.get('cycle')!=phase['native_run'] or value.get('selected_sources')!=[r['source_id'] for r in phase['source_scope']]:
            raise Refusal('source_refresh_receipt_mismatch','Native source scope differs from this refresh.')
        return value


def change(execution,state,extra):
    ctx=execution.context;app=execution.app
    def save(db):
        u=capture.unit(db,ctx['run_id']);p=u['source_refresh']
        if p['key']!=ctx['key']:raise Refusal('source_refresh_changed','Source refresh allocation changed.')
        if state=='observed':
            saved=receipt(ctx['manifest'],p)
            if not saved or extra.get('receipt')!={**saved,**({'reused':True} if extra.get('receipt',{}).get('reused') else {})}:
                raise Refusal('source_refresh_receipt_mismatch','Native source refresh did not retain the returned result.')
            previous=p.get('previous_receipt') or {}
            def progress(r):return (sum(s.get('status') in ('captured','cursor_sizes_unchanged') for s in r.get('sources',[])),sum(s.get('processed_bytes') or 0 for s in r.get('sources',[])))
            p['stalled']=0 if not previous or progress(saved)>progress(previous) or saved.get('added_messages',0)>0 else p.get('stalled',0)+1
        p.update(state=state,updated_at=now(),**extra)
        db.execute("UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id='capture'",(encoded(u),now(),ctx['run_id']))
        db.execute('UPDATE runs SET updated_at=? WHERE id=?',(now(),ctx['run_id']))
        app.store.event(db,'capture.sources_'+state,{'run_id':ctx['run_id'],**p},ctx['key']+':sources:'+state)
        return {'ok':True,'run_id':ctx['run_id'],'state':state,'phase':'sources'}
    return app.store.mutation(ctx['key']+':sources:'+state,extra,save)


def start(execution,p,key):
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','Workers cannot launch source refresh.')
    if set(p)-{'run_id','seconds'} or not p.get('run_id'):raise Refusal('invalid_source_refresh','Choose the existing capture run.',400)
    seconds=p.get('seconds',900)
    if type(seconds) is not int or not 90<=seconds<=1800:raise Refusal('invalid_source_refresh','Use a90–1800 second execution window.',400)
    app=execution.app;request={'operation':'capture_sources',**p}
    with app.store.connect() as db:
        old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
        if old:
            if old[0]!=digest(request):raise Refusal('request_key_conflict','This key belongs to another request.')
            return json.loads(old[1])
    if execution.child:raise Refusal('capture_active','The existing capture handle is occupied.')
    execution._lock()
    try:
        def admit(db):
            rid=p['run_id'];m=capture.load(db,rid);u=capture.unit(db,rid)
            owner=capture_plan.configuration(app,m['source'])
            if any(owner[k]!=m['owner'][k] for k in ('root','database','database_identity','native_source')):
                raise Refusal('capture_owner_changed','Source refresh must use the same native owner.')
            capture.validate(app,{**m,'owner':owner})
            previous=u.get('source_refresh') or {};scope=inventory(owner)
            if not scope:raise Refusal('source_inventory_empty','No registered chat sources were found.')
            if previous.get('state') in {'starting','running','awaiting_receipt'}:raise Refusal('source_refresh_reconcile_required','Read back the previous attempt before continuing.')
            if previous and previous['source_scope']!=scope:raise Refusal('source_refresh_scope_changed','Source registrations changed; keep this run and prepare a new delta.')
            if (previous.get('receipt') or {}).get('status')=='complete':raise Refusal('source_refresh_complete','These source targets are complete; use a new capture for the next delta.')
            if previous.get('attempts',0)>=32:raise Refusal('source_refresh_attempt_limit','Inspect the remaining source failures before more execution.')
            if previous.get('stalled',0)>=2 and previous.get('owner')==owner:raise Refusal('source_refresh_no_progress','Two source windows made no progress. Repair the reported cause before continuing.')
            native_key=previous.get('native_key') or 'dreamer-sources:'+digest([rid,scope])
            phase={'key':key,'state':'starting','owner':owner,'source_scope':scope,'native_key':native_key,
                   'native_run':'refresh:'+uuid.uuid5(uuid.NAMESPACE_URL,native_key).hex,
                   'attempts':previous.get('attempts',0)+1,'deadline':time.time()+seconds,'seconds':seconds,
                   'created_at':previous.get('created_at') or now(),'receipt':None,
                   'previous_receipt':previous.get('receipt') or previous.get('previous_receipt'),'stalled':previous.get('stalled',0) if previous.get('owner')==owner else 0,
                   'scope':'Every registered local chat source; remote-only chats and unavailable exports remain separate required acquisition work.'}
            u['source_refresh']=phase
            db.execute("UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id='capture'",(encoded(u),now(),rid))
            app.store.event(db,'capture.sources_allocated',{'run_id':rid,**phase},key)
            return {'ok':True,'run_id':rid,'state':'starting','phase':'sources','registered_sources':len(scope)}
        accepted=app.store.mutation(key,request,admit)
        with app.store.connect() as db:m=capture.load(db,p['run_id']);phase=capture.unit(db,p['run_id'])['source_refresh']
        execution.context={'run_id':p['run_id'],'key':key,'manifest':m,'deadline':phase['deadline'],'phase':'sources'}
        args={k:phase[k] for k in ('owner','source_scope','native_key','deadline','seconds')};args['parent_pid']=os.getpid()
        execution.child=subprocess.Popen([sys.executable,'-E','-s','-B',str(Path(__file__).resolve().parents[1]/'scripts/source_refresh_execute.py'),encoded(args)],
            cwd=phase['owner']['root'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,start_new_session=True,
            pass_fds=(execution.lock.fileno(),),env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'capture-execution'})
        execution.buffers={execution.child.stdout:b'',execution.child.stderr:b''};execution.output_bytes=0;execution.result=None;execution.failure=None;execution.seen=set()
        for stream in execution.buffers:os.set_blocking(stream.fileno(),False)
        change(execution,'running',{'pid':execution.child.pid})
        return {**accepted,'state':'running'}
    except BaseException:
        if execution.context:execution.close('source_refresh_launch_interrupted')
        else:execution._unlock()
        raise


def reconcile(execution,p,key):
    if set(p)!={'run_id'} or execution.child:raise Refusal('capture_active','Wait for the existing worker to exit before readback.')
    execution._lock()
    try:
        app=execution.app
        with app.store.connect() as db:m=capture.load(db,p['run_id']);phase=capture.unit(db,p['run_id']).get('source_refresh')
        if not phase:raise Refusal('source_refresh_missing','No source refresh was allocated.')
        saved=receipt(m,phase)
        def identify(db):
            u=capture.unit(db,p['run_id']);u['source_refresh']['key']=key
            db.execute("UPDATE units SET result=? WHERE run_id=? AND id='capture'",(encoded(u),p['run_id']))
            return {'ok':True}
        app.store.mutation(key+':identity',p,identify)
        execution.context={'run_id':p['run_id'],'key':key,'manifest':m,'phase':'sources'}
        return change(execution,'observed' if saved else 'interrupted',{'receipt':saved,'reason':None if saved else 'No terminal native receipt. Completed source checkpoints remain retained.'})
    finally:execution.context=None;execution._unlock()
