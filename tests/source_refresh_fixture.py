import json,sys,sqlite3,uuid,time
p=json.loads(sys.argv[1])
if p.get('stall'):time.sleep(30)
native='refresh:'+uuid.uuid5(uuid.NAMESPACE_URL,p['native_key']).hex
receipt={'ok':True,'cycle':native,'status':'complete','sources':[{'source_id':r['source_id'],'status':'captured'} for r in p['source_scope']],'selected_sources':[r['source_id'] for r in p['source_scope']],'added_messages':7}
with sqlite3.connect(p['owner']['database']) as db:db.execute("INSERT INTO refresh_events(cycle,kind,at,payload_json) VALUES(?,'finished','2026-11-14',?)",(native,json.dumps(receipt)))
print(json.dumps({'type':'source_refresh_result','receipt':receipt}),flush=True)
