"""Explicit reviewed native board route; no native writes, workers or other-board grant."""
import hashlib,json,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OWNER=Path('/Users/calderwong/Documents/Codex/2026-05-27/can-you-generate-me-some-concept/hapa-overwatch-kanban')
PROJECT='hapa-app-hapa-dreamer'
def main():
    files=['src/overwatch-core.mjs','src/avatar-board-contract.mjs','src/proposal-contract.mjs','bin/guarded-proposal.mjs','config/projects/'+PROJECT+'.json']
    hashes={}
    for name in files:
        p=OWNER/name
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>256*1024:raise ValueError('Exact bounded owner file required')
        hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    event=OWNER/'data'/PROJECT/'events.ndjson'
    if event.resolve()!=event or not event.is_file() or event.stat().st_size>16*1024*1024:raise ValueError('Existing bounded native event log required')
    node=Path(shutil.which('node')).resolve();st=node.stat()
    c={'root':str(OWNER),'node':str(node),'node_identity':[st.st_dev,st.st_ino],'files':hashes,'projects':{PROJECT:str(event)}}
    p=ROOT/'data/board-owner.json';raw=json.dumps(c,sort_keys=True).encode()
    if p.exists():
        if p.is_symlink() or json.loads(p.read_text())!=c:raise ValueError('Existing route differs; explicit reconciliation required')
    else:
        with os.fdopen(os.open(str(p),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    print(json.dumps({'ok':True,'owner':'hapa-overwatch-kanban','projects':[PROJECT],'native_writes':0,'automatic_dispatch':False}))
if __name__=='__main__':main()
