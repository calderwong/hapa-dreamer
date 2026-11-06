"""One event-loop-owned native artwork process; durable permits precede spend."""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from . import card_owner, card_control
from .store import Refusal, digest, encoded, now
from .knowledge import sha

ACTIVE = {'starting', 'running', 'awaiting_receipt'}
EXTRA_FILES = ('electron/provider-credential-store.cjs', 'electron/hell-week-registration.cjs')


def configuration(app, owner):
    p=app.store.root/'card-execution.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384:
        raise Refusal('execution_unconfigured','The native execution boundary has not been configured.')
    c=json.loads(p.read_text());root=Path(owner['root']);exe=Path(c['electron'])
    expected=(root/'node_modules/electron/dist/Electron.app/Contents/MacOS/Electron').resolve()
    if exe!=expected or not exe.is_file() or exe.resolve()!=exe or [exe.stat().st_dev,exe.stat().st_ino]!=c['electron_identity']:
        raise Refusal('execution_owner_changed','The registered native executable changed.')
    if set(c['files'])!=set(EXTRA_FILES):raise Refusal('execution_owner_changed','Execution modules differ from the reviewed boundary.')
    for name in EXTRA_FILES:
        p=root/name
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>1024*1024 or sha(p.read_bytes())!=c['files'][name]:
            raise Refusal('execution_owner_changed','A native execution module changed; reconcile before dispatch.')
    if not re.fullmatch(r'http://127\.0\.0\.1:[1-9][0-9]{0,4}',c['api_base']) or int(c['api_base'].rsplit(':',1)[1])>65535:
        raise Refusal('execution_owner_changed','Use the exact registered loopback Builder API.')
    return c


def unit(db,rid):
    return json.loads(db.execute("SELECT result FROM units WHERE run_id=? AND id='delivery'",(rid,)).fetchone()[0])


def write_unit(db,rid,u):
    db.execute("UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id='delivery'",(encoded(u),now(),rid))
    db.execute('UPDATE runs SET updated_at=? WHERE id=?',(now(),rid))


def validate(app,db,rid):
    r=card_owner.load(db,rid);m=r['manifest'];card_owner.permission(app,db,m)
    if card_owner.configuration(app)!=m['owner_config']:raise Refusal('execution_owner_changed','The frozen Builder owner changed.')
    card_owner.verify_files(m)
    from .lineage import require_current
    require_current(app,db,{'kind':'record',**m['record']})
    return r,m,configuration(app,m['owner_config'])


class Execution:
    """No startup work. Only explicit start creates a child; poll owns its lifetime."""
    def __init__(self,app):
        self.app=app;self.child=None;self.lock=None;self.context=None;self.buffers={};self.output_bytes=0;self.result=None

    def start(self,p,key):
        if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','A worker cannot launch execution.')
        with self.app.store.connect() as db:
            old=db.execute('SELECT * FROM requests WHERE id=?',(key,)).fetchone()
            if old:
                if old['input_digest']!=digest(p):raise Refusal('request_key_conflict','Request key has different content.')
                return json.loads(old['response'])
        if self.child:raise Refusal('execution_active','Dreamer already owns an execution; use its pause or inspect action.')
        if p.get('authorize_paid_requests') is not True or type(p.get('resume_paused')) is not bool:
            raise Refusal('execution_authorization','Explicit paid-request authorization and paused-run choice are required.',400)
        n=p.get('image_limit');seconds=p.get('seconds');author=p.get('author')
        if type(n) is not int or not 1<=n<=128 or type(seconds) is not int or not 360<=seconds<=1800 or not isinstance(author,str) or not 1<=len(author.strip())<=200:
            raise Refusal('execution_allocation','Choose 1–128 requests, 360–1800 seconds and attribution.',400)
        self._lock()
        try:
            def admit(db):
                r,m,c=validate(self.app,db,p.get('run_id'));u=unit(db,r['id'])
                card_owner.require_admission(self.app,db,m)
                if r['status']!='acknowledged' or not u.get('receipt') or n>m['cards']:
                    raise Refusal('execution_import_required','Acknowledge the exact imported designs before artwork.')
                for row in db.execute("SELECT result FROM units WHERE stage='owner_delivery'"):
                    other=json.loads(row[0])
                    if other.get('execution',{}).get('state') in ACTIVE or other.get('lease_until',0)>time.time():
                        raise Refusal('execution_reconcile_required','An earlier owner action needs completion or native readback.')
                deadline=time.time()+seconds
                e={'key':key,'state':'starting','author':author.strip(),'image_limit':n,'seconds':seconds,'deadline':deadline,'resume_paused':p['resume_paused'],'permits':[], 'created_at':now(),'owner_config':c,'receipt':None}
                u['execution']=e;write_unit(db,r['id'],u)
                self.app.store.event(db,'card_execution.allocated',{'run_id':r['id'],**e},key)
                return {'ok':True,'run_id':r['id'],'execution_key':key,'state':'starting','deadline':deadline,'image_limit':n}
            accepted=self.app.store.mutation(key,p,admit)
            with self.app.store.connect() as db:
                r,m,c=validate(self.app,db,p['run_id']);e=unit(db,r['id'])['execution']
            self.context={'run_id':r['id'],'key':key,'manifest':m,'config':c,'deadline':e['deadline']}
            argv=[c['electron'],str(Path(__file__).resolve().parents[1]/'scripts/builder_execute.cjs'),m['owner_config']['root'],m['owner_config']['profile'],str(Path(m['folder'])/'packet.json'),c['api_base'],str(n),str(e['deadline']),str(p['resume_paused']).lower()]
            self.child=subprocess.Popen(argv,cwd=m['owner_config']['root'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'UV_THREADPOOL_SIZE':'1','HAPA_DREAMER_ROLE':'card-owner-execution'},start_new_session=True,bufsize=0)
            self.buffers={self.child.stdout:b'',self.child.stderr:b''};self.output_bytes=0;self.result=None;self.failure=None;self.seen=set()
            for stream in self.buffers:os.set_blocking(stream.fileno(),False)
            os.set_blocking(self.child.stdin.fileno(),False)
            self._change('running',{'pid':self.child.pid})
            return {**accepted,'state':'running'}
        except BaseException:
            if self.context:self.close('launch_interrupted')
            else:self._unlock()
            raise

    def _lock(self):
        p=self.app.store.root/'card-execution.lock'
        fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);self.lock=os.fdopen(fd,'r+')
        try:fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            self._unlock();raise Refusal('execution_active','Another Dreamer process owns native artwork execution.')

    def _unlock(self):
        if self.lock:self.lock.close();self.lock=None

    def _change(self,state,extra=None):
        ctx=self.context
        def save(db):
            u=unit(db,ctx['run_id']);e=u['execution']
            if e['key']!=ctx['key']:raise Refusal('execution_changed','Execution identity changed.')
            e.update(state=state,updated_at=now(),**(extra or {}));write_unit(db,ctx['run_id'],u)
            self.app.store.event(db,'card_execution.'+state,{'run_id':ctx['run_id'],**e},ctx['key']+':'+state)
            return {'ok':True,'state':state}
        return self.app.store.mutation(ctx['key']+':'+state,extra or {},save)

    def _message(self,msg):
        if not isinstance(msg,dict):raise ValueError('Invalid execution message')
        if msg.get('type') in {'permit','registration'}:
            nonce=msg.get('nonce');request_hash=msg.get('request_hash')
            if not isinstance(nonce,str) or not re.fullmatch(r'[a-f0-9]{32}',nonce) or not isinstance(request_hash,str) or not re.fullmatch(r'[a-f0-9]{64}',request_hash):raise ValueError('Invalid permit')
            if nonce in self.seen:raise Refusal('execution_replay','Permit replay is not allowed.')
            self.seen.add(nonce)
            registration=msg['type']=='registration'
            def grant(db):
                r,m,c=validate(self.app,db,self.context['run_id']);u=unit(db,r['id']);e=u['execution']
                if not registration:card_owner.require_admission(self.app,db,m)
                if c!=self.context['config'] or e['key']!=self.context['key'] or e['state']!='running':raise Refusal('execution_changed','Execution changed.')
                if (not registration and len(e['permits'])>=e['image_limit']) or time.time()+(60 if registration else 330)>e['deadline']:raise Refusal('execution_exhausted','Allocation or remaining execution time is exhausted.')
                if any(x['nonce']==nonce for x in e['permits']):raise Refusal('execution_replay','Permit replay is not allowed.')
                entries=e.setdefault('registrations',[]) if registration else e['permits']
                if registration and len(entries)>=m['cards']:raise Refusal('execution_exhausted','Registration allocation exhausted.')
                entries.append({'nonce':nonce,'request_hash':request_hash,'at':now()});write_unit(db,r['id'],u)
                self.app.store.event(db,'card_execution.registration' if registration else 'card_execution.permit',{'run_id':r['id'],'execution_key':e['key'],**entries[-1]},e['key']+':permit:'+nonce)
                return {'ok':True,'nonce':nonce}
            reply=self.app.store.mutation(self.context['key']+':permit:'+nonce,{'request_hash':request_hash},grant)
            self.child.stdin.write((encoded(reply)+'\n').encode())
        elif msg.get('type')=='failure':
            if not isinstance(msg.get('message'),str) or len(msg['message'])>500:raise ValueError('Invalid native failure')
            self.failure=msg['message']
        elif msg.get('type')=='result':
            m=self.context['manifest']
            if self.result or msg.get('id')!=m['native_run'] or msg.get('packetHash')!=m['packet_sha256'] or msg.get('workerActive') is not False:raise ValueError('Wrong native result')
            self.result=msg
        else:raise ValueError('Unknown execution message')

    def poll(self):
        if not self.child:return
        try:
            if time.time()>self.context['deadline']:
                self.close('deadline');return
            for stream in self.buffers:
                for _ in range(16):
                    try:chunk=os.read(stream.fileno(),4096)
                    except BlockingIOError:break
                    if not chunk:break
                    self.output_bytes+=len(chunk)
                    if self.output_bytes>65536:raise Refusal('execution_output_limit','Native execution output exceeded64KiB.')
                    if stream is self.child.stderr:continue # Never persist arbitrary native stderr.
                    self.buffers[stream]+=chunk
                    while b'\n' in self.buffers[stream]:
                        line,self.buffers[stream]=self.buffers[stream].split(b'\n',1)
                        self._message(json.loads(line))
            if self.child.poll() is not None:
                result=self.result;code=self.child.returncode
                self._cleanup()
                self._change('observed' if result and code==0 else 'awaiting_receipt',{'receipt':result,'exit_code':code,'reason':None if result and code==0 else self.failure or 'Native execution ended without a verified result. Read back before another allocation.'})
                self.context=None;self._unlock()
        except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:self.close(exc.code+': '+exc.message if isinstance(exc,Refusal) else 'execution_protocol_failure')

    def _cleanup(self):
        child=self.child
        if not child:return
        try:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
        finally:
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            for stream in (child.stdin,child.stdout,child.stderr):stream.close()
            self.child=None

    def close(self,reason='server_stopped'):
        try:
            self._cleanup()
            if self.context:self._change('awaiting_receipt',{'reason':reason,'receipt':self.result})
        finally:self.context=None;self._unlock()

    def reconcile(self,p,key):
        if self.child:raise Refusal('execution_active','The owned process is still running; inspect or pause it.')
        self._lock()
        try:
            observed=card_control.operate(self.app,{'run_id':p.get('run_id'),'action':'check'},key+':control')
            receipt=observed.get('receipt')
            if not receipt or receipt.get('workerActive') is not False:raise Refusal('execution_active','Native readback does not prove the worker is inactive.')
            def save(db):
                r=card_owner.load(db,p.get('run_id'));u=unit(db,r['id']);e=u.get('execution')
                if not e:raise Refusal('execution_missing','No artwork allocation exists.')
                e.update(state='observed',receipt=receipt,reconciled_at=now());write_unit(db,r['id'],u)
                self.app.store.event(db,'card_execution.reconciled',{'run_id':r['id'],**e},key)
                return {'ok':True,'run_id':r['id'],'state':'observed','receipt':receipt}
            return self.app.store.mutation(key,p,save)
        finally:self._unlock()
