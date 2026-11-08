"""Read-only, typed run progress from existing units, queue and event receipts.

No native probes, new writes, scheduler or inferred process liveness. Unknown
recovery/spend/eligibility stays unknown rather than becoming zero or complete.
"""
from collections import Counter
from datetime import datetime, timezone
import json
import time
from .store import digest, Refusal

COMMITTED = {'accepted', 'selected', 'no_candidate', 'acknowledged', 'observed', 'complete', 'complete_with_exceptions'}
HELD = {'held', 'needs_review', 'needs_attention', 'needs_reconciliation', 'failed', 'source_restricted', 'source_unavailable'}
ACTIVE = {'prepared', 'running', 'reviewing'}
RUN_HOLDS = {'paused', 'cancelled', 'deadline_expired', 'stopped', 'stop_requested',
             'needs_review', 'needs_attention', 'needs_reconciliation',
             'lease_expired_needs_reconciliation', 'attempts_exhausted_needs_review',
             'admission_budget_exhausted'}
ADVANCES = ('review.unit_accepted', 'cycle.unit_accepted', 'research.pass_accepted',
            'research.dossier_saved', 'media.review_decided', 'card_run.prepared')


def seconds(value):
    try:
        if isinstance(value, (int, float)):return float(value)
        return datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError, AttributeError):return None


def attempts(result):
    value=result.get('attempts', 0)
    return len(value) if isinstance(value, list) else value if type(value) is int and value>=0 else 0


def describe(app, db, run):
    m=run['manifest'];kind=m.get('kind');state=run.get('effective_state',run['status'])
    hidden=bool(run.get('visibility'))
    if kind=='illustration':
        try:app.permitted_record(db,m['set_id'],m['set_revision'])
        except Refusal:hidden=True
    raw=run.get('units')
    if raw is None:
        raw=[dict(x) for x in db.execute('SELECT id,stage,status,result,updated_at FROM units WHERE run_id=? ORDER BY id',(run['id'],))]
        for x in raw:x['result']=json.loads(x['result'])
    units=[{**x,'result':{} if hidden else x['result']} for x in raw]
    selected=[x for x in units if x['status']!='not_requested']
    counts=Counter(x['status'] for x in selected)
    attempted=sum(attempts(x['result']) for x in selected)
    committed=sum(x['status'] in COMMITTED for x in selected)
    admitted=sum(attempts(x['result'])>0 or x['status'] in COMMITTED or x['status']=='leased' for x in selected)
    held=sum(x['status'] in HELD for x in selected)
    held_by_run=hidden or state in RUN_HOLDS
    if held_by_run:held=sum(x['status'] not in COMMITTED for x in selected)
    partial=sum(x['status'] not in COMMITTED and bool(x['result'].get('outputs') or x['result'].get('checkpoints')) for x in selected)
    pending=[x for x in selected if x['status']=='pending']
    eligible=None
    eligibility='Not freshly evaluated by this read; actual admission rechecks owner authority, source access, budget and deadline.'
    if state not in ACTIVE or hidden:
        eligible=0;eligibility='This saved run state does not admit a new local step.'
    elif kind=='dream_cycle':
        from .cycle import dependencies_ready
        plans={str(p['step']):p for p in m['stages']}
        eligible=sum(dependencies_ready(plans[x['stage']], units) for x in pending)
        eligibility='Pending local stages with satisfied saved dependencies; this count grants no native authority and does not validate a new submission.'
    elif kind=='saved_evidence_review':
        eligible=sum(not s['body'].get('withheld') and not any(not (ev:=db.execute('SELECT restricted FROM evidence WHERE id=?',(ref,)).fetchone()) or ev[0] for ref in s['body'].get('record_ids',[])) for s in m['sources'] if any(x['stage']==s['id'] for x in pending))
        eligibility='Pending local saved-source reviews with available evidence; the action still checks its lease and deadline.'
    rows=[]
    for x in selected:
        result=x['result'];status=x['status']
        rows.append({'id':x['id'],'stage':x['stage'] if not hidden else 'Source details unavailable',
            'state':status,'held_by_run':held_by_run and status not in COMMITTED,
            'committed':status in COMMITTED,'attempts':None if hidden else attempts(result),
            'partial':status not in COMMITTED and bool(result.get('outputs') or result.get('checkpoints')),
            'output_count':None if hidden else len(result.get('outputs',[])),
            'last_observation':x['updated_at']})
    facets=[]
    if kind=='illustration':
        from .queue_control import state as control_state, blocker
        queue=[json.loads(x[0]) for x in db.execute('SELECT body FROM queue WHERE run_id=?',(run['id'],))]
        requested=len(m.get('members',[]));admitted=sum(bool(x.get('owner_receipt')) for x in queue)
        committed=sum(bool((x.get('owner_receipt') or {}).get('image')) for x in queue)
        held=sum(blocker(control_state(x))!='none_recorded' for x in queue)
        eligible=None;partial=0;attempted=0
        counts=Counter(control_state(x)['admission'] for x in queue)
        facets=[{'label':'Saved designs','value':len(queue)}, {'label':'Native design receipts','value':admitted},
                {'label':'Saved artwork receipts','value':committed},
                {'label':'Native origin receipts','value':sum(bool(x.get('custody_receipt')) for x in queue)},
                {'label':'Attributed approvals','value':sum(control_state(x)['review']=='approved' for x in queue)}]
        unit_name='Card occurrences';meaning='Prepared designs, imported designs and saved artwork are distinct stages; artwork receipts do not imply review, publication or independent backup.'
    else:
        requested=len(selected);unit_name='local actions';meaning='Committed means this local action or review decision is saved, not full requirement, semantic quality, native output or independent recovery acceptance.'
    if kind=='research':
        t=run.get('research_telemetry',{});facets += [{'label':'Reserved seconds consumed','value':t.get('charged_seconds')},{'label':'Seconds available for admission','value':t.get('remaining_admission_seconds')},{'label':'Saved checkpoints','value':t.get('checkpoints')}]
        unit_name='research passes'
    if kind=='media_review':unit_name='media review decisions'
    if kind=='media_delivery':unit_name='selected media readbacks'
    if kind=='media_ingest':
        t=run.get('media_ingest',{});receipt=t.get('receipt') or {};page=receipt.get('window') or receipt.get('page') or {}
        attempted=len((receipt.get('execution') or {}).get('attempts',[]))
        admitted=int(attempted>0);eligible=None
        facets += [{'label':'Identities per page' if 'max_pages' in m else 'Requested maximum identities','value':m.get('max_items')},
                   {'label':'Verified indexed items','value':t.get('verified_indexed_items')},
                   {'label':'Metadata cursor','value':page.get('cursor')}, {'label':'Frozen known-identity upper bound','value':page.get('frozen_upper')}]
        if 'max_pages' in m:facets.append({'label':'Committed metadata pages','value':len(page.get('pages',[])) if page else None})
        for label,value in (receipt.get('counts') or {}).items():
            if type(value) is int:facets.append({'label':'Native '+label.replace('_',' '),'value':value})
        meaning='Local owner requests are counted here; native originals, metadata and indexed assets remain separate counters. A requested maximum is not an eligible-library census.'
    if kind in {'capture_execution','capture_preview'}:
        receipt=(units[0]['result'].get('receipt') or {}) if units else {}
        for key,label in [('files','Frozen files'),('captured_bytes','Frozen bytes'),('processed_bytes','Processed bytes'),('consumed_attempts','Native file attempts')]:facets.append({'label':label,'value':receipt.get(key)})
        meaning='Local capture windows and native frozen file/byte receipts are separate. Processed bytes do not establish Library/Lore publication or independent recovery.'
    delivery=run.get('delivery_telemetry') or {}
    if delivery:facets += [{'label':'Owner acknowledgement','value':delivery['acknowledged']},{'label':'Delivery attempts','value':delivery['apply_attempts']},{'label':'Owner checks (not progress)','value':delivery['checks']}]
    execution=(units[0]['result'].get('execution') or {}) if units else {}
    if execution:facets += [{'label':'Image request allowance','value':execution.get('image_limit')},{'label':'Consumed image permits','value':len(execution.get('permits',[]))},{'label':'Saved registration permits','value':len(execution.get('registrations',[]))}]
    placeholders=','.join('?' for _ in ADVANCES)
    last=db.execute('SELECT max(at) FROM events WHERE json_extract(payload,\'$.run_id\')=? AND type IN ('+placeholders+')',(run['id'],*ADVANCES)).fetchone()[0]
    # For owner readbacks, repeated successful checks are not a new advancement.
    # Until the owner exposes a committed-output timestamp, retain unknown here.
    start=seconds(run['created_at']);clock=time.time();elapsed=max(0,clock-start) if start is not None else None
    terminal=state in {'completed','completed_for_scope','reviewed','cancelled','acknowledged','deadline_expired'}
    if terminal and start is not None:elapsed=max(0,(seconds(run['updated_at']) or clock)-start)
    wait_since=min((x['updated_at'] for x in selected if x['status'] not in COMMITTED),default=None)
    rate=None;eta=None;sample=0
    eta_reason='No comparable measured sample for the remaining work; no whole-library or mixed-stage estimate.'
    # Homogeneous local source reviews only. Includes all waiting since preparation.
    if kind=='saved_evidence_review' and not hidden and elapsed and committed:
        rate=committed/elapsed;sample=committed
        if not terminal and state in ACTIVE and committed>=2 and eligible==len(pending) and not held:
            eta=len(pending)/rate;eta_reason='Conditional on unchanged scope and the same source mix and observed wall-time rate, including waiting; not a running-process or completion promise.'
        elif terminal:eta_reason='Run is terminal; historical throughput is not a forecast.'
        elif committed<2:eta_reason='Fewer than two committed source reviews; insufficient sample for an estimate.'
        else:eta_reason='The run or remaining source work is held; no completion estimate.'
    watermarks=[] if hidden else [{'source':x['id'],'watermark':x.get('watermark')} for x in m.get('sources',[]) if isinstance(x,dict) and 'id' in x]
    return {'contract':'hapa.dreamer.run-progress.v1','unit':unit_name,'meaning':meaning,
        'requested':requested,'eligible':eligible,'eligibility':eligibility,'admitted':None if hidden else admitted,
        'committed':committed,'partial':None if hidden else partial,'held':held,'state_counts':dict(counts),
        'attempts':None if hidden else attempted,'stages':rows,'native_counters':[] if hidden else facets,
        'last_durable_advance':last,'last_observation':run['updated_at'],'oldest_unfinished_observation':wait_since,
        'elapsed_wall_seconds':elapsed,'rate_per_second':rate,'rate_sample_units':sample,'rate_window_start':run['created_at'],
        'eta_seconds':eta,'eta_reason':eta_reason,'deadline':m.get('deadline') or execution.get('deadline'),
        'input_watermarks':watermarks,'output_watermark':digest([[x['id'],x['status'],x['result']] for x in units]),
        'recipe_or_model':None if hidden else m.get('model') or m.get('recipe') or kind,
        'liveness':'Not probed; a saved running state or claim is not a live process.',
        'protection':{'state':'not_qualified','protected_units':None,'lag_units':None,'oldest_unprotected_at':None,
            'reason':'No independently verified recovery receipt is attached to this run. Local commits, origin custody, delivery acknowledgement and media backup are separate; no restoration is started.'},
        'cost':{'charged_money':None,'reason':'No verified monetary ledger attached; consumed permits/reservations remain visible separately.'}}
