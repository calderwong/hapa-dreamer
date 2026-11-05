"""Explicit delivery of exact reviewed proposals through the native board owner."""
import json,os,signal,subprocess,sys,threading,time
from pathlib import Path
from .store import Refusal,digest,encoded,now,MAX_LOCAL_BYTES,COMMIT_RESERVE
from .knowledge import sha,immutable,describe
EVENT_PREFIX='board_delivery'


def configuration(app):
    p=app.store.root/'board-owner.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384:raise Refusal('board_owner_unconfigured','The exact authorized board delivery route is not configured.')
    c=json.loads(p.read_text())
    for name,expected in c['files'].items():
        f=Path(c['root'])/name
        if f.is_symlink() or f.resolve()!=f or not f.is_file() or f.stat().st_size>256*1024 or sha(f.read_bytes())!=expected:raise Refusal('board_owner_changed','Board owner code changed; inspect before dispatch.')
    node=Path(c['node']);st=node.stat()
    if not node.is_absolute() or str(node.resolve())!=str(node) or [st.st_dev,st.st_ino]!=c['node_identity']:raise Refusal('board_owner_changed','Registered Node executable changed.')
    return c


def permission(app,db,m):
    r=m['record'];app.permitted_record(db,r['id'],r['revision'])
    b=m['baseline'];source=app.sources.config.get(b['source_id'],{})
    if source.get('kind')!='board' or source.get('project_id')!=b['project_id'] or source.get('path')!=m['owner_config']['projects'].get(b['project_id']):raise Refusal('board_owner_changed','Exact authorized board route differs from the frozen proposal.')
    path=Path(source['path']);st=path.stat()
    if path.resolve()!=path or [st.st_dev,st.st_ino]!=m['native_identity']:raise Refusal('board_owner_changed','Native event log identity changed; reconcile the owner.')


def load(db,rid):
    from .service import unpack
    r=unpack(db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone())
    if not r or r['manifest'].get('kind')!='board_delivery':raise Refusal('delivery_not_found','Select an existing board proposal delivery.',404)
    return r


def prepare(app,p,key):
    from .service import unpack,required_text
    author=required_text(p,'author',200)
    def save(db):
        c=configuration(app);r=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(p.get('record_id'),p.get('revision'))).fetchone())
        if not r or r['kind']!='board_proposal' or r['body'].get('schema')!='hapa.dreamer.board-proposal.v1' or r['body']['review_state']!='proposed':raise Refusal('typed_proposal_required','Select an exact proposed edition with a typed native baseline.',400)
        b=r['body'];base=b['baseline'];project=base['project_id'];rid='board-delivery:'+digest([r['id'],r['revision'],r['digest']])[:24]
        if project not in c['projects']:raise Refusal('board_delivery_scope','This board remains proposal-only; no native write scope is configured.')
        if db.execute('SELECT 1 FROM runs WHERE id=?',(rid,)).fetchone():raise Refusal('delivery_exists','This edition already has '+rid+'; reuse its saved attempts.')
        m={'kind':'board_delivery','record':{k:r[k] for k in ['id','revision','digest']},'baseline':base,'owner':'hapa-overwatch-kanban','owner_config':c,'author':author,'source_refs':r['source_refs'],'max_apply_attempts':3,'max_checks':12,'deadline':time.time()+86400,'visibility':'local-private'}
        native=Path(c['projects'][project]);st=native.stat();m['native_identity']=[st.st_dev,st.st_ino];permission(app,db,m)
        from .lineage import require_current
        require_current(app,db,{'kind':'record',**m['record']})
        e={'id':rid,'project_id':project,'type':'task_proposal_applied','actor':author,'task_id':base['task_id'],'parent_event_id':None,'visibility':'project','protocol':{'truthStatus':'attributed_proposal_applied','recordOwner':'hapa-overwatch-kanban','source':'hapa-dreamer'},'links':[{'label':'Exact Dreamer proposal','href':'urn:hapa-dreamer:'+r['id']+':r'+str(r['revision'])}],'payload':{'schema':'hapa.board-proposal-apply.v1','expected_watermark':base['native_watermark'],'proposal':{'owner':'hapa-dreamer','id':r['id'],'revision':r['revision'],'digest':r['digest']},'reason':b['rationale'],'changes':b['changes']}}
        raw=encoded(e).encode()
        if len(raw)>64*1024:raise Refusal('proposal_size_limit','Atomic native event exceeds 64 KiB.',413)
        if app.store.footprint()+COMMIT_RESERVE+1024*1024>MAX_LOCAL_BYTES:raise Refusal('storage_held','Proposal and journal exceed the shared local reservation.')
        folder=app.store.root/'board-delivery'/rid.split(':')[1]
        if folder.is_symlink() or folder.parent.is_symlink():raise Refusal('storage_symlink','Prepared directory is redirected.')
        folder.mkdir(parents=True,exist_ok=True,mode=0o700);immutable(folder/'event.json',raw)
        m.update(folder=str(folder),event_sha256=sha(raw),event_digest=sha(json.dumps(e,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()),event_id=rid,bytes=len(raw))
        at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared','Board proposal delivery · '+r['title'],encoded(m),at,at,None));db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'delivery','owner_delivery','prepared',encoded({'attempts':[],'checks':0,'lease_until':0,'receipt':None}),at))
        app.store.event(db,'board_delivery.prepared',{'run_id':rid,'record':m['record'],'project_id':project,'event_id':rid,'bytes':len(raw)},key)
        return {'ok':True,'run_id':rid,'state':'prepared','native_write':False}
    return app.store.mutation(key,p,save)


def verify_files(m):
    p=Path(m['folder'])/'event.json'
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>65536 or sha(p.read_bytes())!=m['event_sha256']:raise Refusal('delivery_file_changed','Frozen proposal payload is missing or changed.')


def invoke(m,apply):
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','Worker may not orchestrate owner dispatch.')
    c=m['owner_config'];argv=[c['node'],str(Path(c['root'])/'bin/guarded-proposal.mjs'),m['baseline']['project_id'],str(Path(m['folder'])/'event.json'),'--apply' if apply else '--check']
    child=None;prior=None;guard=threading.current_thread() is threading.main_thread()
    def interrupted(signum,frame):raise SystemExit(128+signum)
    try:
        if guard:prior=signal.signal(signal.SIGTERM,interrupted)
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_ROLE':'board-owner'},cwd=c['root'])
        out,err=child.communicate(timeout=20)
        if len(out)+len(err)>65536:raise Refusal('owner_receipt_limit','Owner receipt exceeded its reviewed allowance; reconcile.')
        report=json.loads(out)
        if child.returncode!=0 or not report.get('ok'):raise Refusal(report.get('error','board_owner_failed'),report.get('reason','Owner check failed.'))
        expected={'schema':'hapa.board-proposal-apply.v1','project_id':m['baseline']['project_id'],'event_id':m['event_id'],'event_digest':m['event_digest'],'proposal':{'owner':'hapa-dreamer',**m['record']}}
        if any(report.get(k)!=v for k,v in expected.items()) or report.get('state') not in {'ready','acknowledged'}:raise Refusal('owner_receipt_mismatch','Receipt differs from the frozen event or source proposal.')
        if apply and report['state']!='acknowledged':raise Refusal('owner_receipt_mismatch','Write has no exact native event acknowledgement.')
        report['fresh']=report['state']=='acknowledged';return report
    except subprocess.TimeoutExpired:raise Refusal('owner_timeout','Owner exceeded its finite window; inspect the exact child and reconcile before retry.')
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
        if child:
            for stream in (child.stdout,child.stderr):
                if stream:stream.close()
        if guard and prior is not None:signal.signal(signal.SIGTERM,prior)


def advance(app,p,key):
    from .delivery import advance as execute
    return execute(app,p,key,sys.modules[__name__])
