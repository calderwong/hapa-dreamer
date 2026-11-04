"""One finite fixture worker, intentionally exits after a durable accepted pass."""
import json,os,sys
from pathlib import Path
if os.environ.get('HAPA_DREAMER_ROLE')!='research-interruption-fixture':raise SystemExit('Fixture role required')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dreamer.service import Dreamer
from dreamer import research
app=Dreamer(Path(sys.argv[1]));p=json.loads(Path(sys.argv[2]).read_text())
claim=research.claim(app,p['claim'],p['claim_key'])
result={**p['output'],'run_id':claim['run_id'],'pass_id':claim['pass_id'],'lease_id':claim['lease_id']}
research.submit(app,result,p['submit_key'])
os._exit(73)
