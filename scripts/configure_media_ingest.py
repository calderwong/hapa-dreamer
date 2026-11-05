"""Register the existing native finite-request CLI. No process or media work."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dreamer.service import Dreamer
from dreamer import media_delivery,media_ingest
from dreamer.knowledge import immutable

p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
app=Dreamer(ROOT/'data');_,journal=media_delivery.configuration(app,'stills');root=journal.parents[2]
native=json.loads((root/'data/get-current/config.json').read_text())
c={'schema':'hapa.dreamer.media-ingest-owner.v1','root':str(root),'python':native['index_python'],
   'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in ('dreamer_ingest/owner.py','dreamer_ingest/launch.py')}}
if a.apply:
    immutable(app.store.root/'media-ingest-owner.json',(json.dumps(c,sort_keys=True)+'\n').encode())
    media_ingest.configuration(app)
print(json.dumps({'ok':True,'applied':a.apply,'owner':c,'native_dispatch':False}))
