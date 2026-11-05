"""One finite native capture, no descendants; parent passes its lifetime lock."""
import hashlib,json,os,signal,sys,time
from pathlib import Path

def main():
    if os.environ.get('HAPA_DREAMER_ROLE')!='capture-execution':raise ValueError('worker_role_required')
    p=json.loads(sys.argv[1]);c=p['owner'];root=Path(c['root']);database=Path(c['database'])
    if root.resolve()!=root or database.resolve()!=database:raise ValueError('capture_owner_changed')
    paths=sorted((root/'turn_ledger').glob('*.py'))
    if not paths or len(paths)>512 or sum(x.stat().st_size for x in paths)>16*1024**2:raise ValueError('capture_owner_changed')
    if any(x.resolve()!=x for x in paths):raise ValueError('capture_owner_changed')
    hashes=[[x.name,hashlib.sha256(x.read_bytes()).hexdigest()] for x in paths]
    code=hashlib.sha256(json.dumps(hashes,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if code!=c['code_digest'] or [database.stat().st_dev,database.stat().st_ino]!=c['database_identity']:raise ValueError('capture_owner_changed')
    sys.path.insert(0,str(root))
    from turn_ledger import bulk,refresh
    parent=p['parent_pid'];deadline=p['deadline']
    def guard():
        if os.getppid()!=parent:raise ValueError('capture_parent_exited')
        if time.time()>=deadline:raise ValueError('bulk_deadline_reached')
        if not refresh.enabled(database.parent):raise ValueError('source_capture_operator_paused')
    def stop(sig,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    guard()
    plan=bulk.plan(database.parent,c['native_source'],'actor:hapa-dreamer',apply=True,
        request_key=p['native_key'],expected_source_set_digest=p['source_set_digest'],maximum_capture_bytes=p['maximum_capture_bytes'],preserve_pause=True)
    print(json.dumps({'type':'admitted','native_run':plan['run_id'],'scope':{k:plan[k] for k in ('files','captured_bytes','previous_cursor_bytes','inventory_digest','source_set_digest')}}),flush=True)
    guard()
    result=bulk.run(database.parent,plan['run_id'],max_seconds=max(1,int(deadline-time.time()-5)),
        max_state_bytes=128*1024**3,max_growth_bytes=12*1024**3,preserve_pause=True,
        publish_reading=False,access_guard=guard)
    print(json.dumps({'type':'result','native_run':plan['run_id'],'receipt':result}),flush=True)

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:
        text=str(e);code=text if text and text.replace('_','').isalnum() and len(text)<100 else type(e).__name__
        print(json.dumps({'type':'failure','message':code}),flush=True);sys.exit(1)
