#!/usr/bin/env python3
"""Register the existing design-only custody API; no native writes or execution."""
import argparse,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dreamer.service import Dreamer
from dreamer import card_owner,card_custody
from dreamer.knowledge import sha,immutable
p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--api-base',default='http://127.0.0.1:8797');a=p.parse_args()
if not re.fullmatch(r'http://127\.0\.0\.1:[1-9][0-9]{0,4}',a.api_base):p.error('Literal loopback authority required')
app=Dreamer(ROOT/'data');owner=card_owner.configuration(app);root=Path(owner['root'])
c={'api_base':a.api_base,'files':{n:sha((root/n).read_bytes()) for n in ('server/card-custody-service.mjs','src/domain/card-custody.js')}}
if a.apply:
    immutable(app.store.root/'card-custody.json',(json.dumps(c,sort_keys=True)+'\n').encode());card_custody.configuration(app)
print(json.dumps({'ok':True,'applied':a.apply,'configuration':c,'native_writes':0}))
