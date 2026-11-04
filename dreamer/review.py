"""Finite, explicit review of frozen saved observations. No owner dispatch."""
from datetime import datetime, timezone
import json
import time
from .store import Refusal, digest, encoded, now


def parse_deadline(value):
    try:
        parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
        if parsed.tzinfo is None:raise ValueError()
        return parsed.timestamp()
    except (AttributeError,ValueError,TypeError):
        raise Refusal('invalid_deadline','Supply an absolute deadline with timezone.',400)


def prepare(app,payload,key):
    selected=payload.get('sources');purpose=payload.get('purpose')
    if not isinstance(selected,list) or not 1<=len(selected)<=16 or any(not isinstance(s,str) for s in selected) or len(set(selected))!=len(selected):
        raise Refusal('selection_limit','Choose 1–16 distinct saved source views.',400)
    if not isinstance(purpose,str) or not purpose.strip() or len(purpose)>500:raise Refusal('purpose_required','Name a review purpose of at most 500 characters.',400)
    deadline=parse_deadline(payload.get('deadline'))
    def save(db):
        remaining=deadline-time.time()
        if remaining<2 or remaining>86400:raise Refusal('deadline_window','Deadline must be at least two seconds and at most 24 hours ahead.',400)
        snapshots=[]
        for sid in selected:
            row=db.execute('SELECT * FROM sources WHERE id=?',(sid,)).fetchone()
            if not row:raise Refusal('source_unavailable','Refresh each selected source before preparing a review.',400)
            snapshots.append(dict(row));snapshots[-1]['body']=json.loads(row['body'])
        manifest={'kind':'saved_evidence_review','scope':'finite coverage/control review of saved snapshots; no native dispatch',
                  'sources':snapshots,'deadline':payload['deadline'],'estimated_unit_seconds':0.5,
                  'execution_budget_seconds':5,'commit_reserve_seconds':1,'cleanup_reserve_seconds':0.25,
                  'native_dispatch':False,'omissions':['No new capture or backup','No model inference or external research','No semantic whole-corpus assessment','No accepted canon or native owner delivery']}
        if len(encoded(manifest).encode())>256*1024:raise Refusal('manifest_limit','Select fewer source snapshots for this bounded review.',413)
        rid='review:'+digest([key,payload])[:24];at=now()
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared',purpose,encoded(manifest),at,at,None))
        for index,source in enumerate(snapshots):
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,f'{index:03d}',source['id'],'pending',encoded({'attempts':0}),at))
        app.store.event(db,'review.prepared',{'run_id':rid,'units':len(snapshots),'deadline':payload['deadline']},key)
        return {'ok':True,'run_id':rid,'state':'prepared','units':len(snapshots),'native_dispatch':False}
    return app.store.mutation(key,payload,save)


def observation(source):
    body=source['body'];findings=[];kind=source['kind'];refs=body.get('record_ids',[])
    if source['status']!='available':findings.append({'kind':'coverage_gap','severity':'attention','text':'The source was '+source['status']+' when this snapshot was pinned. Last-good observations may remain usable with that qualifier.'})
    if kind=='media_status':
        if body.get('state')=='needs_review' or body.get('error'):findings.append({'kind':'owner_hold','severity':'attention','text':'Native media receipt reports '+str(body.get('error') or body.get('state'))+'. Dreamer did not resume or renew it.'})
        findings.append({'kind':'coverage','severity':'information','text':body.get('source_coverage') or 'Media coverage unknown.'})
        findings.append({'kind':'protection_unknown','severity':'attention','text':'Indexed/imported counters alone do not establish independently verified backup or accepted semantic quality.'})
    elif kind=='repository_audit':findings.append({'kind':'freshness_gap','severity':'attention','text':'Repository inventory is dated owner evidence. A source/documentation score does not establish deployed utility or human acceptance.'})
    elif kind=='board':findings.append({'kind':'work_acceptance_gap','severity':'information','text':'Recorded task columns describe native work state. Done is not fresh runtime or quality proof; prioritization needs a separately reviewed proposal.'})
    elif kind=='ledger':findings.append({'kind':'capture_gap','severity':'information','text':'Indexed message counts describe this owner corpus, not every possible AI window, account or harness.'})
    else:findings.append({'kind':'scope','severity':'information','text':'This is a bounded saved source observation. Conflicting claims and fresh runtime evidence require explicit expansion.'})
    return {'source_id':source['id'],'source_kind':kind,'watermark':source['watermark'],
            'snapshot_read_at':source['observed_at'],'source_recorded_at':body.get('observed_at') or body.get('generated_at') or body.get('last_event_at'),
            'evidence_count':len(refs),'evidence_refs':refs,'findings':findings,
            'method':'deterministic-owner-coverage-review-v1','assessment':'coverage/control observations only','native_dispatch':False}


def advance(app,payload,key):
    run_id=payload.get('run_id');budget=payload.get('lease_seconds',5)
    if not isinstance(run_id,str) or type(budget) not in {int,float} or not 0<budget<=5:raise Refusal('invalid_advance','Choose a run and a positive execution budget up to five seconds.',400)
    started=time.monotonic()
    def step(db):
        row=db.execute('SELECT * FROM runs WHERE id=?',(run_id,)).fetchone()
        if not row:raise Refusal('not_found','Review run is unavailable.',404)
        m=json.loads(row['manifest'])
        if m.get('kind')!='saved_evidence_review':raise Refusal('wrong_run_kind','This action advances saved-evidence review only.',400)
        if row['status']=='completed':return {'ok':True,'run_id':run_id,'state':'completed','reused':True}
        if row['status'] not in {'prepared','running'}:raise Refusal('run_not_active','Run is '+row['status']+'. No unit was admitted.')
        if time.time()>=parse_deadline(m['deadline']):
            db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',('deadline_expired',now(),'Absolute review deadline expired',run_id))
            app.store.event(db,'review.deadline_expired',{'run_id':run_id},key)
            return {'ok':False,'run_id':run_id,'state':'deadline_expired','admitted':False}
        available=min(budget-(time.monotonic()-started),parse_deadline(m['deadline'])-time.time())
        required=m['estimated_unit_seconds']+m['commit_reserve_seconds']+m['cleanup_reserve_seconds']
        if available<required:raise Refusal('lease_insufficient','The next unit and commit reserve do not fit. No unit was admitted.')
        unit=db.execute('SELECT * FROM units WHERE run_id=? AND status=? ORDER BY id LIMIT 1',(run_id,'pending')).fetchone()
        if not unit:raise Refusal('unit_state_mismatch','No pending unit is available; inspect the saved run.')
        source=next(s for s in m['sources'] if s['id']==unit['stage'])
        for ref in source['body'].get('record_ids',[]):
            ev=db.execute('SELECT restricted FROM evidence WHERE id=?',(ref,)).fetchone()
            if not ev or ev[0]:
                db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',('needs_review',now(),'A frozen source is unavailable or restricted',run_id))
                app.store.event(db,'review.held',{'run_id':run_id,'unit_id':unit['id'],'reason':'source_restricted'},key)
                return {'ok':False,'run_id':run_id,'state':'needs_review','admitted':False}
        result=observation(source);result['attempts']=json.loads(unit['result']).get('attempts',0)+1
        result['duration_seconds']=round(time.monotonic()-started,6);result['output_digest']=digest(result)
        if budget-(time.monotonic()-started)<m['commit_reserve_seconds'] or parse_deadline(m['deadline'])-time.time()<m['commit_reserve_seconds']:
            raise Refusal('lease_exhausted','Review computation reached its commit reserve; no unit was accepted.')
        at=now();db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('accepted',encoded(result),at,run_id,unit['id']))
        pending=db.execute('SELECT count(*) FROM units WHERE run_id=? AND status=?',(run_id,'pending')).fetchone()[0]
        state='running' if pending else 'completed'
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=NULL WHERE id=?',(state,at,run_id))
        app.store.event(db,'review.unit_accepted',{'run_id':run_id,'unit_id':unit['id'],'output_digest':result['output_digest'],'remaining':pending},key)
        return {'ok':True,'run_id':run_id,'state':state,'accepted_unit':unit['id'],'remaining':pending,'output_digest':result['output_digest'],'native_dispatch':False}
    return app.store.mutation(key,payload,step)


def control(app,payload,key):
    action=payload.get('action');run_id=payload.get('run_id')
    if action not in {'pause','resume','cancel'} or not isinstance(run_id,str):raise Refusal('invalid_control','Choose pause, resume or cancel for a saved review.',400)
    def change(db):
        row=db.execute('SELECT * FROM runs WHERE id=?',(run_id,)).fetchone()
        if not row:raise Refusal('not_found','Run unavailable.',404)
        m=json.loads(row['manifest'])
        if m.get('kind')!='saved_evidence_review':raise Refusal('wrong_run_kind','This control is for saved-evidence reviews.',400)
        old=row['status']
        if old in {'completed','cancelled','deadline_expired'}:raise Refusal('terminal_run','Terminal runs retain their history and cannot be resumed.')
        if action=='pause' and old not in {'prepared','running'}:raise Refusal('not_active','Only an active review can be paused; holds retain their reason.')
        if action=='resume' and old!='paused':raise Refusal('not_paused','Only an explicitly paused run can resume.')
        if action=='resume' and time.time()>=parse_deadline(m['deadline']):raise Refusal('deadline_expired','Resume cannot renew an expired deadline.')
        state={'pause':'paused','resume':'running','cancel':'cancelled'}[action]
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,now(),'Explicit '+action if action!='resume' else None,run_id))
        app.store.event(db,'review.'+action,{'run_id':run_id,'from':old,'to':state},key)
        return {'ok':True,'run_id':run_id,'state':state,'accepted_outputs_retained':True}
    return app.store.mutation(key,payload,change)
