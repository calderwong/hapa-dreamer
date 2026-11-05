"""Register the inspected read-only native planner; no pipeline dispatch."""
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dreamer.capture_plan import code_digest
from dreamer.store import encoded

def main():
    native=Path.home()/'Documents/Codex/2026-05-27/can-you-do-a-servey-of/work/hapa-turn-ledger'
    database=native/'runtime/restart-proof/ledger.sqlite'
    sources=json.loads((ROOT/'data/sources.json').read_text())
    if sources['turns-ledger']['path']!=str(database) or database.resolve()!=database:
        raise RuntimeError('Registered Ledger differs; inspect rather than replace.')
    st=database.stat()
    cfg={'source':'turns-ledger','root':str(native),'database':str(database),
         'database_identity':[st.st_dev,st.st_ino],'code_digest':code_digest(native),'native_source':'source:codex-local-default'}
    p=ROOT/'data/capture-owner.json'
    if p.exists():
        if p.is_symlink() or json.loads(p.read_text())!=cfg:raise RuntimeError('Existing registration differs; inspect before changing.')
    else:
        with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:
            f.write(encoded(cfg)+'\n');f.flush();os.fsync(f.fileno())
    print(json.dumps({'ok':True,'operation':'read-only native preview','source':'turns-ledger','native_writes':0}))

if __name__=='__main__':main()
