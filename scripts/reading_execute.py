"""Publish a captured watermark through the native owner; zero descendants."""
import fcntl,hashlib,json,os,signal,sys,time
from pathlib import Path


def main():
    if os.environ.get('HAPA_DREAMER_ROLE')!='capture-execution':raise ValueError('worker_role_required')
    p=json.loads(sys.argv[1]);c=p['owner'];root=Path(c['root']);database=Path(c['database']);state=database.parent
    if root.resolve()!=root or database.resolve()!=database:raise ValueError('capture_owner_changed')
    paths=sorted((root/'turn_ledger').glob('*.py'))
    if not paths or len(paths)>512 or sum(x.stat().st_size for x in paths)>16*1024**2 or any(x.resolve()!=x for x in paths):raise ValueError('capture_owner_changed')
    hashes=[[x.name,hashlib.sha256(x.read_bytes()).hexdigest()] for x in paths]
    code=hashlib.sha256(json.dumps(hashes,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if code!=c['code_digest'] or [database.stat().st_dev,database.stat().st_ino]!=c['database_identity']:raise ValueError('capture_owner_changed')
    sys.path.insert(0,str(root))
    from turn_ledger import bulk,refresh,navigation,core
    parent=p['parent_pid'];deadline=p['deadline'];last=[0]
    def guard():
        if os.getppid()!=parent:raise ValueError('capture_parent_exited')
        if time.time()>=deadline-5:raise ValueError('reading_publication_deadline')
        if time.monotonic()-last[0]>.25:
            last[0]=time.monotonic()
            if not refresh.enabled(state):raise ValueError('source_capture_operator_paused')
            db=core.connect_readonly(state)
            try:
                row=db.execute('SELECT status,pause_requested FROM bulk_runs WHERE run_id=?',(p['native_run'],)).fetchone()
                if not row or row['status']!='complete' or row['pause_requested']:raise ValueError('source_capture_operator_paused')
            finally:db.close()
    def stop(sig,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop);guard()
    lock=os.open(state/'bulk-worker.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        db=core.connect_private(state)
        try:
            prior=db.execute("SELECT payload_json FROM bulk_events WHERE run_id=? AND kind='publication_result' AND json_extract(payload_json,'$.dreamer_publication')=? ORDER BY seq DESC LIMIT 1",(p['native_run'],p['native_key'])).fetchone()
            if prior:
                print(json.dumps({'type':'reading_result','receipt':json.loads(prior[0])}),flush=True);return
            limits=bulk.storage_admission(db,state,p['native_run'],128*1024**3,12*1024**3)
            shared_ceiling=bulk.storage_check(db,state,limits)
            # Fixed atomic edition: <=256MiB new DB pages, with >=1GiB journal/
            # commit workspace inside the existing owner's shared reservation.
            size=(state/'ledger.sqlite').stat().st_size
            ceiling=min(shared_ceiling,size+256*1024**2)
            if bulk.state_bytes(state)+1024**3>min(limits['maximum_bytes'],limits['baseline_bytes']+limits['growth_bytes']):raise ValueError('bulk_storage_budget_exhausted')
            with db:bulk.event(db,p['native_run'],'publication_started',{'dreamer_publication':p['native_key'],'source_watermark':p['target_watermark']})
        finally:db.close()
        guard()
        result=navigation.build(state,apply=True,actor_ref='actor:hapa-dreamer',deadline=time.monotonic()+max(0,deadline-time.time()-5),access_guard=guard,database_ceiling=ceiling)
        if result['source_watermark']<p['target_watermark']:raise ValueError('reading_watermark_not_reached')
        result={**result,'dreamer_publication':p['native_key'],'capture_run':p['native_run']}
        guard()
        db=core.connect_private(state)
        try:
            with db:bulk.event(db,p['native_run'],'publication_result',result)
        finally:db.close()
        print(json.dumps({'type':'reading_result','receipt':result}),flush=True)
    finally:os.close(lock)

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as exc:
        message=str(exc);code=message if message and message.replace('_','').isalnum() and len(message)<100 else type(exc).__name__
        print(json.dumps({'type':'failure','message':code}),flush=True);sys.exit(1)
