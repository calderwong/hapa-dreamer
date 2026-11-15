"""Reading publication phase on the existing capture execution handle."""
import json,os,subprocess,sys,time
from pathlib import Path
from . import capture_plan,capture_execution
from .sources import readonly
from .store import Refusal,digest,encoded,now


def source_watermark(unit):
    receipt=(unit.get('source_refresh') or {}).get('receipt') or {}
    value=receipt.get('source_watermark',(receipt.get('text_weights') or {}).get('message_watermark',0))
    return value if type(value) is int and value>=0 else 0


def native_receipt(m, publication):
    """Read the exact native publication journal and verify its retained edition."""
    with readonly(m['owner']['database']) as db:
        row=db.execute("SELECT payload_json FROM bulk_events WHERE run_id=? AND kind='publication_result' AND json_extract(payload_json,'$.dreamer_publication')=? ORDER BY seq DESC LIMIT 1",(m['native_run'],publication['native_key'])).fetchone()
        if not row:return None
        receipt=json.loads(row[0]);edition=receipt.get('edition')
        if not receipt.get('ok') or not isinstance(edition,str):return None
        saved=db.execute('SELECT edition,source_watermark,manifest_sha,turns,segments,messages,conversations FROM reading_editions WHERE edition=?',(edition,)).fetchone()
        if not saved or any(receipt.get(k)!=saved[k] for k in saved.keys()) or saved['source_watermark']<publication['target_watermark']:
            raise Refusal('reading_receipt_mismatch','The native reading receipt does not match its saved edition.')
        return receipt


def change(execution,state,extra):
    ctx=execution.context;app=execution.app
    def save(db):
        u=capture_execution.unit(db,ctx['run_id']);p=u['reading']
        if p['key']!=ctx['key']:raise Refusal('reading_changed','Reading allocation changed.')
        receipt=extra.get('receipt')
        if state=='observed':
            saved=native_receipt(ctx['manifest'],p)
            if not saved or receipt!=saved:raise Refusal('reading_receipt_mismatch','Read back the exact native publication before acceptance.')
        p.update(state=state,updated_at=now(),**extra)
        db.execute("UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id='capture'",(encoded(u),now(),ctx['run_id']))
        db.execute('UPDATE runs SET updated_at=? WHERE id=?',(now(),ctx['run_id']))
        app.store.event(db,'capture.reading_'+state,{'run_id':ctx['run_id'],**p},ctx['key']+':reading:'+state)
        return {'ok':True,'run_id':ctx['run_id'],'state':state,'phase':'reading'}
    return app.store.mutation(ctx['key']+':reading:'+state,extra,save)


def start(execution,p,key):
    app=execution.app
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','Workers cannot launch publication.')
    if set(p)-{'run_id','seconds'} or not p.get('run_id'):raise Refusal('invalid_publication','Choose a completed capture run.',400)
    seconds=p.get('seconds',180)
    if type(seconds) is not int or not 90<=seconds<=600:raise Refusal('invalid_publication','Use a 90–600 second publication window.',400)
    request={'operation':'reading_publish',**p}
    with app.store.connect() as db:
        old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
        if old:
            if old[0]!=digest(request):raise Refusal('request_key_conflict','Key belongs to other publication content.')
            return json.loads(old[1])
    if execution.child:raise Refusal('capture_active','The existing capture/publication handle is occupied.')
    execution._lock()
    try:
        def admit(db):
            rid=p['run_id'];m=capture_execution.load(db,rid);u=capture_execution.unit(db,rid)
            owner=capture_plan.configuration(app,m['source'])
            if any(owner[k]!=m['owner'][k] for k in ('root','database','database_identity','native_source')):raise Refusal('capture_owner_changed','Reading owner differs from the captured source.')
            # Capture can precede a reviewed owner-code update. Publication pins
            # the current registered revision separately, without rewriting capture.
            capture_execution.validate(app,{**m,'owner':owner})
            receipt=u.get('receipt') or {};latest=receipt.get('latest') or {}
            if u.get('state')!='observed' or latest.get('status')!='complete' or latest.get('pid') is not None:
                raise Refusal('capture_incomplete','Complete and read back capture before publishing its reading edition.')
            target=(receipt.get('publication') or (receipt.get('reading_publication') or {}).get('receipt') or {}).get('source_watermark')
            if type(target) is not int:raise Refusal('capture_watermark_missing','The capture has no saved publication watermark.')
            # Explicit publication covers already committed inbox imports too,
            # including arrivals after the last source-refresh receipt. Freeze
            # this high-water mark once; later arrivals belong to the next delta.
            with readonly(owner['database']) as native:
                current=native.execute('SELECT COALESCE(MAX(row_id),0) FROM corpus_messages').fetchone()[0]
            target=max(target,source_watermark(u),current)
            previous=u.get('reading') or {}
            if previous.get('state') in {'starting','running','awaiting_receipt'}:raise Refusal('reading_reconcile_required','Read back the previous publication before another attempt.')
            if previous.get('state')=='observed':
                if (previous.get('receipt') or {}).get('source_watermark',0)>=target:
                    raise Refusal('reading_complete','This capture already has a verified reading publication.')
                # A later source refresh is new work. Prior editions and their
                # attempt history remain in the append-only publication events.
                previous={}
            if previous.get('attempts',0)>=2:raise Refusal('reading_retry_limit','Two publication attempts did not finish; correct the cause before more execution.')
            publication={'key':key,'state':'starting','target_watermark':target,'owner':owner,
                'native_key':previous.get('native_key') or 'dreamer-reading:'+digest([rid,target]),
                'attempts':previous.get('attempts',0)+1,'deadline':time.time()+seconds,'seconds':seconds,
                'created_at':previous.get('created_at') or now(),'receipt':None}
            u['reading']=publication
            db.execute("UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id='capture'",(encoded(u),now(),rid))
            app.store.event(db,'capture.reading_allocated',{'run_id':rid,**publication},key)
            return {'ok':True,'run_id':rid,'state':'starting','phase':'reading','target_watermark':target}
        accepted=app.store.mutation(key,request,admit)
        with app.store.connect() as db:m=capture_execution.load(db,p['run_id']);publication=capture_execution.unit(db,p['run_id'])['reading']
        execution.context={'run_id':p['run_id'],'key':key,'manifest':m,'deadline':publication['deadline'],'phase':'reading'}
        args={'owner':publication['owner'],'native_run':m['native_run'],'native_key':publication['native_key'],
              'target_watermark':publication['target_watermark'],'deadline':publication['deadline'],'parent_pid':os.getpid()}
        execution.child=subprocess.Popen([sys.executable,'-E','-s','-B',str(Path(__file__).resolve().parents[1]/'scripts/reading_execute.py'),encoded(args)],
            cwd=publication['owner']['root'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,start_new_session=True,
            pass_fds=(execution.lock.fileno(),),env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'capture-execution'})
        execution.buffers={execution.child.stdout:b'',execution.child.stderr:b''};execution.output_bytes=0;execution.result=None;execution.failure=None;execution.seen=set()
        for stream in execution.buffers:os.set_blocking(stream.fileno(),False)
        change(execution,'running',{'pid':execution.child.pid})
        return {**accepted,'state':'running'}
    except BaseException:
        if execution.context:execution.close('reading_launch_interrupted')
        else:execution._unlock()
        raise


def reconcile(execution,p,key):
    if set(p)!={'run_id'} or execution.child:raise Refusal('capture_active','Wait for the owned worker to exit before publication readback.')
    execution._lock()
    try:
        app=execution.app
        with app.store.connect() as db:m=capture_execution.load(db,p['run_id']);publication=capture_execution.unit(db,p['run_id']).get('reading')
        if not publication:raise Refusal('reading_missing','There is no allocated publication to reconcile.')
        # The inherited lifetime lock guarantees the exact helper has exited.
        saved=native_receipt(m,publication)
        def identify(db):
            u=capture_execution.unit(db,p['run_id']);u['reading']['key']=key
            db.execute("UPDATE units SET result=? WHERE run_id=? AND id='capture'",(encoded(u),p['run_id']))
            return {'ok':True}
        app.store.mutation(key+':identity',p,identify)
        execution.context={'run_id':p['run_id'],'key':key,'manifest':m,'phase':'reading'}
        return change(execution,'observed' if saved else 'interrupted',{'receipt':saved,'reason':None if saved else 'No committed native publication; captured messages remain searchable.'})
    finally:execution.context=None;execution._unlock()
