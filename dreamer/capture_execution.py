"""Explicit native capture through the existing event-loop process owner."""
import fcntl,json,os,re,subprocess,sys,time
from contextlib import ExitStack
from pathlib import Path
from . import capture_plan,capture
from .card_execution import Execution as OwnedExecution
from .store import Refusal,digest,encoded,now
from .sources import readonly

ACTIVE={'starting','running','awaiting_receipt'}

def load(db,rid):
    row=db.execute("SELECT * FROM runs WHERE id=? AND json_extract(manifest,'$.kind')='capture_execution'",(rid,)).fetchone()
    if not row:raise Refusal('capture_missing','Select an existing capture run.')
    return json.loads(row['manifest'])

def unit(db,rid):
    return json.loads(db.execute("SELECT result FROM units WHERE run_id=? AND id='capture'",(rid,)).fetchone()[0])

def latest(app):
    with app.store.connect() as db:
        row=db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.kind')='capture_execution' ORDER BY created_at DESC,rowid DESC LIMIT 1").fetchone()
    return {'latest':app.run(row[0]) if row else None}

def validate(app,m):
    if capture_plan.configuration(app,m['source'])!=m['owner']:
        raise Refusal('capture_owner_changed','The frozen native owner changed; reconcile the registration.')
    cfg=capture.configuration(app.sources,m['source'])
    with readonly(cfg['path']) as db:
        current=capture.inspect(db)
    if current['refresh']['control']!='enabled':raise Refusal('source_capture_operator_paused','Native capture is paused or has no current enabled control.')
    if current['bulk'] and current['bulk']['pause_requested']:
        raise Refusal('source_capture_operator_paused','The latest native capture is paused.')

def native_read(m,app=None):
    if app is not None:
        cfg=capture.configuration(app.sources,m['source']);database=Path(cfg['path'])
        if str(database)!=m['owner']['database'] or database.resolve()!=database or [database.stat().st_dev,database.stat().st_ino]!=m['owner']['database_identity']:
            raise Refusal('capture_owner_changed','The native database identity changed.')
    with readonly(m['owner']['database']) as db:
        row=db.execute('SELECT run_id,status,pause_requested,pid,updated_at FROM bulk_runs WHERE run_id=?',(m['native_run'],)).fetchone()
        if not row:return {'latest':None,'state':'not_prepared'}
        totals=dict(db.execute('SELECT COUNT(*) files,COALESCE(SUM(captured_bytes),0) captured_bytes,COALESCE(SUM(done_bytes),0) processed_bytes,COALESCE(SUM(attempts),0) consumed_attempts FROM bulk_files WHERE run_id=?',(m['native_run'],)).fetchone())
        publication=db.execute("SELECT seq,kind,payload_json,recorded_at FROM bulk_events WHERE run_id=? AND kind IN ('publication_pending','publication_started','publication_result','publication_interrupted') ORDER BY seq DESC LIMIT 1",(m['native_run'],)).fetchone()
        states=dict(db.execute('SELECT status,COUNT(*) FROM bulk_files WHERE run_id=? GROUP BY status',(m['native_run'],)))
        return {'latest':dict(row),**totals,'file_states':states,
            'reading_publication':{'seq':publication['seq'],'kind':publication['kind'],'recorded_at':publication['recorded_at'],'receipt':json.loads(publication['payload_json'])} if publication else None}

class Execution(OwnedExecution):
    def _cleanup(self):
        # Capture, source refresh and reading publication workers create no
        # children. Reap an exited worker directly; signaling its vanished
        # process group can fail under host permissions and lose its receipt.
        child=self.child
        if child and child.poll() is not None:
            child.wait()
            for stream in (child.stdin,child.stdout,child.stderr):
                if stream:stream.close()
            self.child=None
            return
        super()._cleanup()

    # Reuse bounded pipe polling, signal escalation and child reaping. No second
    # scheduler/thread/store is introduced; native bulk owns data and cursors.
    def _lock(self):
        fd=os.open(self.app.store.root/'capture-execution.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        self.lock=os.fdopen(fd,'r+')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            self._unlock();raise Refusal('capture_active','A native capture still owns its lifetime lock.')

    def start(self,p,key):
        if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','Workers cannot start capture.')
        if set(p)-{'preview_id','run_id','seconds'} or bool(p.get('preview_id'))==bool(p.get('run_id')):
            raise Refusal('invalid_capture','Choose one saved preview or one existing capture run.',400)
        seconds=p.get('seconds',600)
        if type(seconds) is not int or not 30<=seconds<=1800:raise Refusal('invalid_capture','Choose30–1800 seconds.',400)
        request={'operation':'capture_execute',**p}
        with self.app.store.connect() as db:
            old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
            if old:
                if old['input_digest']!=digest(request):raise Refusal('request_key_conflict','Key belongs to different content.')
                return json.loads(old['response'])
        if self.child:raise Refusal('capture_active','Inspect or stop the current capture first.')
        self._lock()
        try:
            def admit(db):
                active=db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.kind')='capture_execution' AND status IN ('starting','running','awaiting_receipt') LIMIT 1").fetchone()
                if active:raise Refusal('capture_reconcile_required','Read back the earlier capture before another execution.')
                rid=p.get('run_id') or 'capture:'+digest(p['preview_id'])[:24]
                exists=db.execute('SELECT id FROM runs WHERE id=?',(rid,)).fetchone()
                if exists:
                    m=load(db,rid);u=unit(db,rid)
                    if ((u.get('receipt') or {}).get('latest') or {}).get('status') in {'complete','complete_with_gaps'}:
                        raise Refusal('capture_complete','This frozen scope is finished. Preview newer growth for another run.')
                    if u.get('attempts',0)>=32:raise Refusal('capture_attempt_limit','The32-window capture allocation is consumed; inspect the unfinished scope.')
                    if u.get('stalled',0)>=2:raise Refusal('capture_no_progress','Two windows made no committed advancement; correct the cause before further execution.')
                else:
                    row=db.execute("SELECT manifest FROM runs WHERE id=? AND status='preview_observed' AND json_extract(manifest,'$.kind')='capture_preview'",(p.get('preview_id'),)).fetchone()
                    if not row:raise Refusal('capture_preview_required','Preview the native scope first.')
                    preview=json.loads(row[0])
                    if not preview['inventory'].get('source_set_digest'):raise Refusal('capture_preview_required','Refresh this older preview to record source-set identity.')
                    owner=capture_plan.configuration(self.app,preview['source'])
                    expected={k:owner[k] for k in ('root','database','database_identity','code_digest','native_source')}
                    if preview['owner_identity']!=expected:raise Refusal('capture_owner_changed','Preview belongs to a different owner revision.')
                    native_key='dreamer:'+p['preview_id'];native_run='bulk:'+digest(['bulk',owner['native_source'],native_key])[:32]
                    m={'kind':'capture_execution','source':preview['source'],'source_refs':[],'owner':owner,'preview_id':p['preview_id'],
                       'inventory':preview['inventory'],'native_key':native_key,'native_run':native_run,
                       'max_state_bytes':128*1024**3,'max_growth_bytes':12*1024**3,'publication':'deferred','scope':'Frozen local Codex capture into native search; other harnesses and Lore remain separate.'}
                    at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared','Capture local Codex conversations',encoded(m),at,at,None))
                    u={'attempts':0,'stalled':0,'receipt':{},'committed_bytes':preview['inventory']['previous_cursor_bytes']}
                    db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'capture','native_capture','prepared',encoded(u),at))
                if not m['inventory'].get('source_set_digest'):raise Refusal('capture_preview_required','Refresh the older preview before another capture.')
                validate(self.app,m)
                u.update(key=key,state='starting',deadline=time.time()+seconds,attempts=u['attempts']+1,created_at=now())
                db.execute('UPDATE units SET result=?,status=?,updated_at=? WHERE run_id=?',(encoded(u),'starting',now(),rid))
                db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',('starting',now(),rid))
                self.app.store.event(db,'capture_execution.allocated',{'run_id':rid,'seconds':seconds,'attempt':u['attempts'],'deadline':u['deadline'],'native_run':m['native_run']},key)
                return {'ok':True,'run_id':rid,'state':'starting','deadline':u['deadline']}
            accepted=self.app.store.mutation(key,request,admit)
            with self.app.store.connect() as db:m=load(db,accepted['run_id']);u=unit(db,accepted['run_id'])
            self.context={'run_id':accepted['run_id'],'key':key,'manifest':m,'deadline':u['deadline']}
            args={'owner':m['owner'],'native_key':m['native_key'],'source_set_digest':m['inventory']['source_set_digest'],'maximum_capture_bytes':m['inventory']['captured_bytes']+16*1024**2,'deadline':u['deadline'],'parent_pid':os.getpid()}
            self.child=subprocess.Popen([sys.executable,'-E','-s','-B',str(Path(__file__).resolve().parents[1]/'scripts/capture_execute.py'),encoded(args)],
                cwd=m['owner']['root'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,start_new_session=True,
                pass_fds=(self.lock.fileno(),),env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'capture-execution'})
            self.buffers={self.child.stdout:b'',self.child.stderr:b''};self.output_bytes=0;self.result=None;self.failure=None;self.seen=set()
            for stream in self.buffers:os.set_blocking(stream.fileno(),False)
            self._change('running',{'pid':self.child.pid})
            return {**accepted,'state':'running'}
        except BaseException:
            if self.context:self.close('launch_interrupted')
            else:self._unlock()
            raise

    def publish(self,p,key):
        from .reading_publication import start
        return start(self,p,key)

    def publication_reconcile(self,p,key):
        from .reading_publication import reconcile
        return reconcile(self,p,key)

    def refresh_sources(self,p,key):
        from .source_refresh import start
        return start(self,p,key)

    def sources_reconcile(self,p,key):
        from .source_refresh import reconcile
        return reconcile(self,p,key)

    def _message(self,msg):
        if not isinstance(msg,dict):raise ValueError('invalid_capture_message')
        if msg.get('type')=='failure':
            code=msg.get('message','')
            if not isinstance(code,str) or not re.fullmatch('[a-zA-Z][a-zA-Z0-9_]{0,100}',code):raise ValueError('invalid_capture_failure')
            self.failure=code
        elif self.context.get('phase')=='reading' and msg.get('type')=='reading_result':
            if self.result or not isinstance(msg.get('receipt'),dict):raise ValueError('invalid_reading_receipt')
            self.result=msg['receipt']
        elif self.context.get('phase')=='sources' and msg.get('type')=='source_refresh_result':
            if self.result or not isinstance(msg.get('receipt'),dict):raise ValueError('invalid_source_refresh_receipt')
            self.result=msg['receipt']
        elif msg.get('type')=='admitted':
            scope=msg.get('scope',{});m=self.context['manifest']
            if msg.get('native_run')!=m['native_run'] or scope.get('source_set_digest')!=m['inventory']['source_set_digest'] or type(scope.get('captured_bytes')) is not int or not 0<=scope['captured_bytes']<=m['inventory']['captured_bytes']+16*1024**2:
                raise ValueError('wrong_capture_admission')
            def save(db):
                u=unit(db,self.context['run_id']);u['admitted_scope']=scope
                db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),self.context['run_id']))
                self.app.store.event(db,'capture_execution.scope_admitted',{'run_id':self.context['run_id'],'scope':scope},self.context['key']+':scope')
                return {'ok':True}
            self.app.store.mutation(self.context['key']+':scope',scope,save)
        elif msg.get('type')=='result':
            r=msg.get('receipt',{});native=self.context['manifest']['native_run']
            if self.result or msg.get('native_run')!=native or r.get('latest',{}).get('run_id')!=native:raise ValueError('wrong_capture_receipt')
            if r['latest'].get('pid') is not None or type(r.get('processed_bytes')) is not int:raise ValueError('capture_not_terminal')
            self.result=r
        else:raise ValueError('invalid_capture_message')

    def _change(self,state,extra=None):
        if self.context.get('phase')=='sources':
            from .source_refresh import change
            return change(self,state,extra or {})
        if self.context.get('phase')=='reading':
            from .reading_publication import change
            return change(self,state,extra or {})
        ctx=self.context;extra=extra or {}
        def save(db):
            u=unit(db,ctx['run_id'])
            if u['key']!=ctx['key']:raise Refusal('capture_changed','Capture allocation changed.')
            receipt=extra.get('receipt')
            if state=='observed' and receipt and u.get('counted_attempt')!=u['attempts']:
                u['counted_attempt']=u['attempts']
                count=receipt.get('processed_bytes',u['committed_bytes'])
                u['stalled']=0 if count>u['committed_bytes'] else u['stalled']+1;u['committed_bytes']=count
            u.update(state=state,updated_at=now(),**extra)
            db.execute('UPDATE units SET result=?,status=?,updated_at=? WHERE run_id=?',(encoded(u),state,now(),ctx['run_id']))
            db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,now(),extra.get('reason'),ctx['run_id']))
            self.app.store.event(db,'capture_execution.'+state,{'run_id':ctx['run_id'],**u},ctx['key']+':'+state)
            return {'ok':True,'run_id':ctx['run_id'],'state':state}
        return self.app.store.mutation(ctx['key']+':'+state,extra,save)

    def stop(self,p,key):
        request={'operation':'capture_stop',**p}
        with self.app.store.connect() as db:
            old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
            if old:
                if old['input_digest']!=digest(request):raise Refusal('request_key_conflict','Key belongs to different content.')
                return json.loads(old['response'])
        if set(p)!={'run_id'} or not self.child or p['run_id']!=self.context['run_id']:
            raise Refusal('capture_not_owned','No matching live capture is owned by this server.')
        rid=self.context['run_id'];self.close('operator_stopped')
        return self.app.store.mutation(key,request,lambda db:{'ok':True,'run_id':rid,'state':'awaiting_receipt'})

    def reconcile(self,p,key):
        if set(p)!={'run_id'} or self.child:raise Refusal('capture_active','Wait for or stop the owned capture before readback.')
        self._lock()
        try:
            with self.app.store.connect() as db:m=load(db,p['run_id']);u=unit(db,p['run_id'])
            cfg=capture.configuration(self.app.sources,m['source']);database=Path(cfg['path'])
            if str(database)!=m['owner']['database'] or database.resolve()!=database or [database.stat().st_dev,database.stat().st_ino]!=m['owner']['database_identity']:
                raise Refusal('capture_owner_changed','The native database identity changed; exact readback is unavailable.')
            r=native_read(m)
            # The inherited lifetime lock proves this exact Dreamer helper exited.
            # A separate native bulk caller must also be absent before continuation.
            path=Path(m['owner']['database']).parent/'bulk-worker.lock'
            with ExitStack() as stack:
                if path.exists():
                    lock=stack.enter_context(os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb'))
                    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:raise Refusal('capture_active','A native bulk worker is active.')
                self.context={'run_id':p['run_id'],'key':key}
                def identify(db):
                    current=unit(db,p['run_id']);current['key']=key
                    db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(current),p['run_id']))
                    return {'ok':True}
                self.app.store.mutation(key+':identity',p,identify)
                return self._change('observed',{'receipt':r,'reason':'Exact native readback after worker exit; capture and publication remain separate.'})
        finally:self.context=None;self._unlock()
