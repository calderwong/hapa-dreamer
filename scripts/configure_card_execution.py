#!/usr/bin/env python3
"""Prepare the exact local execution boundary. No credentials or provider calls."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dreamer.service import Dreamer
from dreamer import card_owner,card_execution
from dreamer.knowledge import sha,immutable
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--api-base',default='http://127.0.0.1:8797');a=p.parse_args()
app=Dreamer(ROOT/'data');owner=card_owner.configuration(app);root=Path(owner['root']);exe=(root/'node_modules/electron/dist/Electron.app/Contents/MacOS/Electron').resolve();st=exe.stat()
c={'electron':str(exe),'electron_identity':[st.st_dev,st.st_ino],'api_base':a.api_base,'files':{n:sha((root/n).read_bytes()) for n in card_execution.EXTRA_FILES}}
if a.apply:immutable(app.store.root/'card-execution.json',(json.dumps(c,sort_keys=True)+'\n').encode());card_execution.configuration(app,owner)
print(json.dumps({'ok':True,'applied':a.apply,'configuration':c,'paid_requests':0}))
