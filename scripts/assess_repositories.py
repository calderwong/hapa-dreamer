"""Finite resumable metadata assessment. No children or inspected-project execution."""
from pathlib import Path
import sys,time,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dreamer.service import Dreamer
from dreamer.metrics_inventory import catalog
from dreamer.repository_assessment import advance,targets,read
p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,default=45);a=p.parse_args()
app=Dreamer(Path(__file__).resolve().parents[1]/'data');inventory=catalog(app);wanted=targets(app,inventory);until=time.monotonic()+a.seconds;last=0
print(json.dumps({'target_roots':len(wanted)}),flush=True)
while time.monotonic()<until:
    pending=advance(app,inventory,seconds=1)
    if time.monotonic()-last>10 or not pending:
        r=read(app);print(json.dumps({'assessed':r['total'],'target':len(wanted),'counts':r['counts']}),flush=True);last=time.monotonic()
    if not pending:break
