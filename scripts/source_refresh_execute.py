"""One registered-source refresh on Dreamer's existing managed capture handle."""
import hashlib, json, os, signal, sys, time, uuid
from pathlib import Path


def main():
    if os.environ.get('HAPA_DREAMER_ROLE')!='capture-execution':raise ValueError('worker_role_required')
    p=json.loads(sys.argv[1]);c=p['owner'];root=Path(c['root']);database=Path(c['database']);state=database.parent
    paths=sorted((root/'turn_ledger').glob('*.py'))
    if root.resolve()!=root or database.resolve()!=database or not paths or len(paths)>512 or sum(x.stat().st_size for x in paths)>16*1024**2 or any(x.resolve()!=x for x in paths):raise ValueError('capture_owner_changed')
    code=hashlib.sha256(json.dumps([[x.name,hashlib.sha256(x.read_bytes()).hexdigest()] for x in paths],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if code!=c['code_digest'] or [database.stat().st_dev,database.stat().st_ino]!=c['database_identity']:raise ValueError('capture_owner_changed')
    sys.path.insert(0,str(root))
    from turn_ledger import bulk,core,refresh
    rows=refresh.inventory(state)
    if [{k:r[k] for k in ('source_id','adapter','locator')} for r in rows]!=p['source_scope']:raise ValueError('refresh_source_scope_changed')
    def guard():
        if os.getppid()!=p['parent_pid']:raise ValueError('capture_parent_exited')
        if time.time()>=p['deadline']-5:raise ValueError('refresh_budget_exhausted')
    def stop(sig,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop);guard()
    # Shared with the existing capture and reading publication allocations.
    # Include the Bionic snapshot owner and main DB/WAL/SHM/snapshots/logs.
    bionic=state.parent/'bionic-canary'
    native='refresh:'+uuid.uuid5(uuid.NAMESPACE_URL,p['native_key']).hex
    db=core.connect_readonly(state)
    try:
        prior=db.execute("SELECT payload_json FROM refresh_events WHERE cycle=? AND kind='storage_admitted' ORDER BY seq LIMIT 1",(native,)).fetchone()
    finally:db.close()
    def size():return bulk.state_bytes(state)+(bulk.state_bytes(bionic) if bionic.exists() else 0)
    limits=json.loads(prior[0]) if prior else {'baseline':size(),'maximum':128*1024**3,'growth':12*1024**3,'database_start':database.stat().st_size,'database_growth':4*1024**3,'reserve':3*1024**3}
    ceiling=min(limits['maximum'],limits['baseline']+limits['growth']);last=[0,limits['baseline']]
    def budget():
        if time.monotonic()-last[0]>=15:
            last[:]=[time.monotonic(),size()]
        if last[1]+limits['reserve']>ceiling:raise ValueError('refresh_storage_budget_exhausted')
        return min(limits['database_start']+limits['database_growth'],database.stat().st_size()+ceiling-last[1]-limits['reserve'])
    budget()
    if not prior:refresh.record(state,native,'storage_admitted',limits)
    with core.guarded_writes(state,budget,guard):
        result=refresh.cycle(state,bionic_state=bionic,max_seconds=max(1,int(p['deadline']-time.time()-10)),apply=True,
            request_key=p['native_key'],source_ids=[r['source_id'] for r in rows],access_guard=guard,
            max_source_seconds=max(1,min(180,int((p['deadline']-time.time()-15)/len(rows)))),
            max_state_bytes=128*1024**3,max_growth_bytes=12*1024**3)
    print(json.dumps({'type':'source_refresh_result','receipt':result}),flush=True)


if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as exc:
        message=str(exc);code=message if message and message.replace('_','').isalnum() and len(message)<100 else type(exc).__name__
        print(json.dumps({'type':'failure','message':code}),flush=True);sys.exit(1)
