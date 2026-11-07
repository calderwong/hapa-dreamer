"""One node, no dispatch recursion, no source writes. Parent owns process group."""
import json
import os
from pathlib import Path
import resource
import sys
if os.environ.get('HAPA_DREAMER_ROLE')!='node-status-worker':raise SystemExit('Wrong worker role')
resource.setrlimit(resource.RLIMIT_FSIZE,(1024*1024,1024*1024))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dreamer.node_probe import probe
try:result=probe(sys.argv[1])
except Exception as exc:result={'path':sys.argv[1],'github':'unknown','sync':'unknown','error':str(exc)[:500]}
print(json.dumps(result))
