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

p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--lane',choices=['stills','video'],default='stills');p.add_argument('--mode',choices=['new','revisions','discovery'],default='new');a=p.parse_args()
app=Dreamer(ROOT/'data');_,journal=media_delivery.configuration(app,a.lane);root=journal.parents[2]
native=json.loads((root/('data/get-current/config.json' if a.lane=='stills' else 'data/video-current/config.json')).read_text())
files=['dreamer_ingest/owner.py','dreamer_ingest/launch.py']
if a.lane=='video':files+=['dreamer_ingest/video.py','dreamer_ingest/video_launch.py']
if a.mode=='revisions':files=sorted(media_ingest.REVISION_FILES)
if a.mode=='discovery':files=sorted(media_ingest.DELTA_FILES)
c={'schema':'hapa.dreamer.media-ingest-owner.v1','root':str(root),'python':native['index_python'],
   'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files}}
if a.lane=='video':c['entrypoint']='dreamer_ingest/video.py'
if a.mode=='revisions':c['entrypoint']='dreamer_ingest/revision_'+a.lane+'.py'
if a.mode=='discovery':c['entrypoint']='dreamer_ingest/delta_'+a.lane+'.py'
if a.apply:
    filename=a.lane+'-'+a.mode+'-owner.json' if a.mode in {'revisions','discovery'} else ('media-ingest-owner.json' if a.lane=='stills' else 'video-ingest-owner.json')
    immutable(app.store.root/filename,(json.dumps(c,sort_keys=True)+'\n').encode())
    media_ingest.configuration(app,a.lane,a.mode)
print(json.dumps({'ok':True,'applied':a.apply,'owner':c,'native_dispatch':False}))
