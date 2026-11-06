#!/usr/bin/env python3
"""Pin existing owner methods. Registration does not execute publication."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dreamer.service import Dreamer
from dreamer import card_owner,card_custody
from dreamer.knowledge import sha,immutable

p=argparse.ArgumentParser()
p.add_argument('--apply',action='store_true')
p.add_argument('--permit',choices=['stage','send'],action='append',default=[])
p.add_argument('--reason',default='Live publication remains held: the native owner pre-change boundary and selected delivery scope have not been qualified. Restoration remains deferred.')
a=p.parse_args();app=Dreamer(ROOT/'data');owner=card_owner.configuration(app);root=Path(owner['root'])
c={'files':{n:sha((root/n).read_bytes()) for n in sorted(card_custody.PUBLICATION_FILES)},'actions':sorted(set(a.permit)),'reason':a.reason}
if not a.reason.strip():p.error('Describe the current owner authority or hold')
if a.apply:
    immutable(app.store.root/'card-publication.json',(json.dumps(c,sort_keys=True)+'\n').encode())
    card_custody.publication_configuration(app)
print(json.dumps({'ok':True,'applied':a.apply,'configuration':c,'native_writes':0,'note':'Permits require actual current owner authorization and pre-change qualification; this registration does not establish either.'}))
