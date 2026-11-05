"""Explicitly bind the existing local Second Brain CLI/DB; no native writes."""
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OWNER=Path('/Users/calderwong/Documents/Codex/2026-05-25/can-you-grab-my-1-amazon/hapa_second_brain')

def main():
    module=OWNER/'protocol_catalog.py';database=OWNER/'hapa_second_brain.db'
    for p in (module,database):
        if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('Exact existing owner path required')
    st=database.stat();config={'module':str(module),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'database':str(database),'database_identity':[st.st_dev,st.st_ino]}
    path=ROOT/'data/knowledge-owner.json';raw=json.dumps(config,sort_keys=True).encode()
    if path.exists():
        if path.is_symlink() or json.loads(path.read_bytes())!=config:raise ValueError('Existing route differs; inspect before changing it')
    else:
        with os.fdopen(os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    print(json.dumps({'ok':True,'owner':'hapa-second-brain','configured':True,'native_writes':0,'automatic_dispatch':False}))

if __name__=='__main__':main()
