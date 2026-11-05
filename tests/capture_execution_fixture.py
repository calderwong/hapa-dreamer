import json,sys,time
p=json.loads(sys.argv[1]);print(json.dumps({'type':'admitted','native_run':p['native_run'],'scope':{'files':3,'captured_bytes':240,'previous_cursor_bytes':90,'inventory_digest':'a'*64,'source_set_digest':p['source_set_digest']}}),flush=True);time.sleep(p.get('delay',.05))
if p.get('stall'):time.sleep(120)
print(json.dumps({'type':'result','native_run':p['native_run'],'receipt':{'ok':True,'latest':{'run_id':p['native_run'],'status':p.get('status','complete'),'pid':None},'processed_bytes':p.get('processed_bytes',240),'captured_bytes':240,'publication':{'status':'publication_deferred'}}}),flush=True)
