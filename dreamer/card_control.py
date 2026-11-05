"""Typed cooperative pause, with readback separate from design import acknowledgement."""
import json,time
from pathlib import Path
from . import card_owner
from .store import Refusal,digest,encoded,now


def invoke(m,action):
    c=m['owner_config'];helper=Path(__file__).resolve().parents[1]/'scripts/builder_control.cjs'
    argv=[c['node'],str(helper),c['root'],c['profile'],str(Path(m['folder'])/'packet.json'),action]
    def validate(r):
        if (r.get('ok') is not True or r.get('owner')!='hapa-avatar-builder' or r.get('id')!=m['native_run'] or r.get('packetHash')!=m['packet_sha256'] or r.get('action')!=action or r.get('nativeDispatch') is not False or type(r.get('pauseRequested')) is not bool or (action=='pause' and not r['pauseRequested']) or len(encoded(r).encode())>16384):
            raise Refusal('control_receipt_mismatch','Owner control readback did not match the exact requested action.')
        return r
    return card_owner.invoke_command(c,argv,validate,'card-owner-control')


def operate(app,p,key):
    action=p.get('action')
    if action not in {'check','pause'}:raise Refusal('invalid_control','Choose native control check or pause.',400)
    with app.store.connect() as db:
        old=db.execute('SELECT * FROM requests WHERE id=?',(key,)).fetchone()
        if old:
            if old['input_digest']!=digest(p):raise Refusal('request_key_conflict','Request key has different content.')
            return json.loads(old['response'])
        if db.execute('SELECT 1 FROM requests WHERE id=?',(key+':intent',)).fetchone():raise Refusal('control_uncertain','This control has a saved intent. Read back with a new check after its lease; do not replay it.')
    def admit(db):
        r=card_owner.load(db,p.get('run_id'));m=r['manifest'];card_owner.permission(app,db,m)
        if card_owner.configuration(app)!=m['owner_config']:raise Refusal('delivery_owner_changed','Configured owner differs from the frozen handoff.')
        card_owner.verify_files(m);clock=time.time()
        if db.execute("SELECT 1 FROM units WHERE stage='owner_delivery' AND json_extract(result,'$.lease_until')>? LIMIT 1",(clock,)).fetchone():raise Refusal('delivery_in_flight','An owner action is still within its saved lease.')
        u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()[0])
        if action=='pause' and u.get('control',{}).get('state')=='awaiting_receipt':raise Refusal('control_uncertain','Read back the earlier control before another pause.')
        u['control']={'state':'awaiting_receipt','action':action,'request_key':key,'at':now(),'prior_receipt':u.get('control',{}).get('receipt')}
        u['lease_until']=clock+card_owner.LEASE_SECONDS
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),r['id']))
        app.store.event(db,'card_control.intent',{'run_id':r['id'],'native_run':m['native_run'],'action':action,'lease_until':u['lease_until']},key+':intent')
        return {'run_id':r['id'],'manifest':m}
    admitted=app.store.mutation(key+':intent',p,admit);receipt=None;failure=None;started=time.monotonic()
    try:receipt=invoke(admitted['manifest'],action)
    except (Refusal,OSError,ValueError) as e:failure={'code':getattr(e,'code',type(e).__name__),'reason':str(e)}
    def finish(db):
        rid=admitted['run_id'];u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(rid,)).fetchone()[0])
        if u.get('control',{}).get('request_key')!=key:raise Refusal('control_changed','A later control superseded this action; inspect saved history.')
        result={'ok':failure is None,'run_id':rid,'action':action,'state':'awaiting_receipt' if failure else 'observed','receipt':receipt,'error':failure,'elapsed_seconds':round(time.monotonic()-started,6),'observed_at':now()}
        u['control']={**result,'request_key':key};u['lease_until']=0
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),rid))
        app.store.event(db,'card_control.result',result,key);return result
    return app.store.mutation(key,p,finish)
