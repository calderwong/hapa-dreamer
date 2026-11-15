"""One fixture child writes the owner's journal; no descendants or GUI."""
import json,sqlite3,sys,time
p=json.loads(sys.argv[1])
if p.get('stall'):
    time.sleep(10)
else:
    receipt={'ok':True,'mode':'apply','edition':'reading:fixture-'+str(p['target_watermark']),'source_watermark':p['target_watermark'],
        'manifest_sha':'a'*64,'turns':2,'segments':1,'messages':3,'conversations':1,
        'dreamer_publication':p['native_key'],'capture_run':p['native_run']}
    with sqlite3.connect(p['owner']['database']) as db:
        db.execute('CREATE TABLE IF NOT EXISTS reading_editions(edition,source_watermark,manifest_sha,turns,segments,messages,conversations)')
        db.execute('INSERT INTO reading_editions VALUES(?,?,?,?,?,?,?)',tuple(receipt[k] for k in ('edition','source_watermark','manifest_sha','turns','segments','messages','conversations')))
        db.execute('INSERT INTO bulk_events(run_id,kind,recorded_at,payload_json) VALUES(?,?,?,?)',(p['native_run'],'publication_result','2026-11-08',json.dumps(receipt)))
    print(json.dumps({'type':'reading_result','receipt':receipt}),flush=True)
