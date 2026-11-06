"""Shared finite owner-delivery journal; adapters supply exact authority and dispatch."""
import json,time
from .store import Refusal,digest,encoded,now

def advance(app,p,key,adapter):
    mode=p.get('action')
    if mode not in {'check','apply'}:raise Refusal('invalid_delivery_action','Choose check or apply.',400)
    # A committed request receipt wins over any current-state changes on replay.
    with app.store.connect() as db:
        old=db.execute('SELECT * FROM requests WHERE id=?',(key,)).fetchone()
        if old:
            if old['input_digest']!=digest(p):raise Refusal('request_key_conflict','Request key has different content.')
            return json.loads(old['response'])
    intent_key=key+':intent'
    def admit(db):
        r=adapter.load(db,p.get('run_id'));m=r['manifest'];adapter.permission(app,db,m)
        if adapter.configuration(app)!=m['owner_config']:raise Refusal('delivery_owner_changed','Configured owner differs from the frozen delivery.')
        adapter.verify_files(m)
        u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()[0])
        clock=time.time()
        if db.execute("SELECT 1 FROM units WHERE stage='owner_delivery' AND json_extract(result,'$.lease_until')>? LIMIT 1",(clock,)).fetchone():
            raise Refusal('delivery_in_flight','An owner action has a live saved lease; at most one delivery child is admitted.')
        if u['lease_until']>clock:raise Refusal('delivery_in_flight','An owner action may still be active; inspect its saved lease before reconciliation.')
        if mode=='apply':
            if hasattr(adapter,'require_admission'):adapter.require_admission(app,db,m)
            from .lineage import require_current
            if getattr(adapter,'SOURCE_CONTENT_REQUIRED',True):
                require_current(app,db,{'kind':'record',**m['record']})
            if r['status']!='ready' or clock-u.get('checked_at',0)>60:raise Refusal('fresh_check_required','Run a fresh owner check before applying; ambiguous writes require reconciliation first.')
            if len(u['attempts'])>=m['max_apply_attempts'] or clock>=m['deadline']:raise Refusal('delivery_budget_exhausted','Delivery attempt/deadline allowance is exhausted; receipts remain visible.')
            u['attempts'].append({'request_key':key,'at':now(),'status':'intent_recorded'})
        else:
            if u['checks']>=m['max_checks']:raise Refusal('delivery_checks_exhausted','Twelve owner checks consumed; inspect the unresolved delivery before further work.')
            u['checks']+=1
        u['lease_until']=clock+getattr(adapter,'LEASE_SECONDS',30);u['action_key']=key;state='applying' if mode=='apply' else 'checking';at=now()
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=?',(state,encoded(u),at,r['id']))
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=NULL WHERE id=?',(state,at,r['id']))
        app.store.event(db,adapter.EVENT_PREFIX+'.'+state,{'run_id':r['id'],'action':mode,'lease_until':u['lease_until'],'attempts':len(u['attempts']),'checks':u['checks']},intent_key)
        return {'ok':True,'run_id':r['id'],'manifest':m}
    # A replay of an uncertain dispatch never executes it again.
    with app.store.connect() as db:
        if db.execute('SELECT 1 FROM requests WHERE id=?',(intent_key,)).fetchone():
            raise Refusal('delivery_needs_reconciliation','This action has a saved dispatch intent but no result receipt. Use a new check action after its lease; do not replay the write.')
    intent=app.store.mutation(intent_key,p,admit);m=intent['manifest'];report=None;failure=None;started=time.monotonic()
    try:report=adapter.invoke(m,mode=='apply')
    except (Refusal,OSError,ValueError) as e:failure={'code':e.code if isinstance(e,Refusal) else type(e).__name__,'reason':str(e)}
    def finish(db):
        r=adapter.load(db,intent['run_id']);u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()[0])
        if u.get('action_key')!=key:raise Refusal('delivery_action_changed','Another reconciliation superseded this action; inspect saved state.')
        state='needs_reconciliation' if failure or mode=='apply' else ('acknowledged' if report['fresh'] else 'ready')
        u.update(lease_until=0,last_action=mode,last_error=failure,last_elapsed_seconds=round(time.monotonic()-started,6))
        if mode=='check' and report:u['checked_at']=time.time();u['receipt']=report if report['fresh'] else None
        if mode=='apply':u['attempts'][-1].update(status='uncertain' if failure else 'owner_applied_needs_readback',report=report,error=failure)
        if mode=='check' and report and report['fresh'] and hasattr(adapter,'accept_report'):adapter.accept_report(app,db,m,report)
        at=now();db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=?',(state,encoded(u),at,r['id']))
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,at,failure['reason'] if failure else None,r['id']))
        result={'ok':failure is None,'run_id':r['id'],'state':state,'action':mode,'receipt':report,'error':failure,'elapsed_seconds':u['last_elapsed_seconds']}
        app.store.event(db,adapter.EVENT_PREFIX+'.action_result',result,key)
        return result
    return app.store.mutation(key,p,finish)

