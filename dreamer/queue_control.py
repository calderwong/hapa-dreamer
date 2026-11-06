"""Attributed decisions and admission controls on exact saved queue occurrences.

No worker dispatch, owner mutation, schema or second queue. Existing transaction,
request receipts and append-only events retain decisions across interruptions.
"""
import json
from .service import required_text, unpack
from .store import Refusal, encoded, now

ACTIONS = {'approve', 'request_revision', 'reject', 'pause', 'resume', 'cancel'}


def state(body):
    review=body.get('queue_review') or {}
    admission=body.get('queue_admission') or {}
    return {'review':review.get('decision','not_recorded'),
            'admission':admission.get('state','open')}


def blocker(controls):
    if controls['admission']!='open':return 'admission_'+controls['admission']
    if controls['review'] in {'needs_revision','rejected'}:return 'review_'+controls['review']
    return 'none_recorded'


def require_admission(db, illustration_run, design_id=None):
    rows=db.execute('SELECT body FROM queue WHERE run_id=? ORDER BY id',(illustration_run,)).fetchall()
    if not rows:raise Refusal('queue_missing','The exact saved queue is unavailable.')
    found=False
    for raw in rows:
        body=json.loads(raw[0])
        if design_id and body['id']!=design_id:continue
        found=True
        hold=blocker(state(body))
        if hold!='none_recorded':
            raise Refusal('queue_admission_held','New work is held by '+hold+'. Inspect the exact queue decision; readback remains available.')
    if not found:raise Refusal('queue_missing','The selected design is not in this saved queue.')


def operate(app,p,key):
    action=p.get('action');selected=p.get('items')
    actor=required_text(p,'actor',200);reason=required_text(p,'reason',2000)
    if action not in ACTIONS or not isinstance(selected,list) or not 1<=len(selected)<=128:
        raise Refusal('queue_action','Choose a supported action on 1–128 explicit queue items.',400)
    if any(not isinstance(x,dict) or set(x)!={'id','version'} or not isinstance(x['id'],str)
           or not 1<=len(x['id'])<=240 or type(x['version']) is not int or x['version']<1 for x in selected):
        raise Refusal('queue_selection','Select exact queue IDs and observed versions.',400)
    if len({x['id'] for x in selected})!=len(selected):raise Refusal('queue_selection','Select each item once.',400)
    def apply(db):
        at=now();changes=[];groups={}
        # Validate the entire frozen selection before changing any row.
        for expected in selected:
            row=unpack(db.execute('SELECT * FROM queue WHERE id=?',(expected['id'],)).fetchone())
            if not row or row['version']!=expected['version']:
                raise Refusal('queue_changed','A selected queue item changed. Refresh and inspect before applying this decision.')
            body=row['body'];current=state(body)
            if action=='resume' and current['admission']!='paused':
                raise Refusal('queue_not_paused','Only paused admission can resume. Cancelled work stays cancelled; prepare a separate explicit run.')
            if action=='pause' and current['admission']=='cancelled':
                raise Refusal('queue_cancelled','Cancelled admission cannot become paused or reopen.')
            if action in {'approve','resume'}:
                app.permitted_record(db,body['id'],body['revision'])
                from .lineage import require_current
                require_current(app,db,{'kind':'record','id':body['id'],'revision':body['revision']})
                run=unpack(db.execute('SELECT * FROM runs WHERE id=?',(row['run_id'],)).fetchone())
                manifest=run['manifest'];app.permitted_record(db,row['set_id'],manifest['set_revision'])
                require_current(app,db,{'kind':'record','id':row['set_id'],'revision':manifest['set_revision']})
            changes.append((row,current))
        for row,current in changes:
            body=row['body'];decision={'actor':actor,'reason':reason,'at':at,'request_key':key}
            if action in {'approve','request_revision','reject'}:
                body['queue_review']={**decision,'decision':{'approve':'approved','request_revision':'needs_revision','reject':'rejected'}[action],
                    'design':{k:body[k] for k in ['id','revision','design_digest','prompt_digest']},
                    'scope':'Attributed decision for this frozen queue occurrence; not human identity verification, canon or spend authority.'}
            else:body['queue_admission']={**decision,'state':{'pause':'paused','resume':'open','cancel':'cancelled'}[action]}
            db.execute('UPDATE queue SET body=?,version=version+1,updated_at=? WHERE id=?',(encoded(body),at,row['id']))
            groups.setdefault(row['run_id'],[]).append({'id':row['id'],'prior_version':row['version'],'version':row['version']+1,
                                                       'before':current,'after':state(body)})
        for run,items in groups.items():
            app.store.event(db,'card_queue.decision',{'run_id':run,'action':action,'actor':actor,'reason':reason,'items':items,
                'native_dispatch':False,'scope':'New admission only; already admitted work may finish. Native pauses/deadlines and consumed permits remain unchanged.'},key+':'+run)
        return {'ok':True,'action':action,'items':[x for items in groups.values() for x in items],
                'native_dispatch':False,'note':'Readback and saving already admitted results remain available. Resume opens local admission only; it starts nothing and clears no native pause.'}
    return app.store.mutation(key,p,apply)
