import json,sys,time
p=json.loads(sys.argv[1]);time.sleep(p.get('delay',.05))
if p.get('stall'):time.sleep(120)
print(json.dumps({'type':'result','native_run':p['native_run'],'receipt':{'ok':True,'latest':{'run_id':p['native_run'],'status':p.get('status','complete'),'pid':None},'processed_bytes':p.get('processed_bytes',240),'captured_bytes':240,'publication':{'status':'publication_deferred'}}}),flush=True)
