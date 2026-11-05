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

p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--lane',choices=['stills','video'],default='stills');a=p.parse_args()
app=Dreamer(ROOT/'data');_,journal=media_delivery.configuration(app,a.lane);root=journal.parents[2]
native=json.loads((root/('data/get-current/config.json' if a.lane=='stills' else 'data/video-current/config.json')).read_text())
files=['dreamer_ingest/owner.py','dreamer_ingest/launch.py']
if a.lane=='video':files+=['dreamer_ingest/video.py','dreamer_ingest/video_launch.py']
c={'schema':'hapa.dreamer.media-ingest-owner.v1','root':str(root),'python':native['index_python'],
   'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files}}
if a.lane=='video':c['entrypoint']='dreamer_ingest/video.py'
if a.apply:
    immutable(app.store.root/('media-ingest-owner.json' if a.lane=='stills' else 'video-ingest-owner.json'),(json.dumps(c,sort_keys=True)+'\n').encode())
    media_ingest.configuration(app,a.lane)
print(json.dumps({'ok':True,'applied':a.apply,'owner':c,'native_dispatch':False}))
