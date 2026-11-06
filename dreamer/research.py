"""Durable agent-assisted research. Claims do not launch processes or providers."""
import json
import time
from datetime import datetime,timezone
from .store import Refusal,encoded,digest,now
from .intentions import text,citations
from .review import parse_deadline

TERMINAL={'completed','cancelled'}


def bounded(value,limit,kind):
    if len(encoded(value).encode())>limit:raise Refusal('research_size_limit',kind+' exceeds its declared byte allowance; preserve a smaller cited result.',413)
    return value


def unpack(row):
    if not row:raise Refusal('not_found','Research run is unavailable.',404)
    r=dict(row);r['manifest']=json.loads(r['manifest'])
    if r['manifest'].get('kind')!='research':raise Refusal('wrong_run_kind','Select a research run.',400)
    return r


def load(db,run_id):return unpack(db.execute('SELECT * FROM runs WHERE id=?',(run_id,)).fetchone())
def units(db,rid):return [{**dict(r),'result':json.loads(r['result'])} for r in db.execute('SELECT * FROM units WHERE run_id=? ORDER BY id',(rid,))]
def charge(rows):return sum(a['charged_seconds'] for u in rows for a in u['result']['attempts'])


def permission(app,db,m,results=()):
    app.permitted_record(db,m['brief']['id'],m['brief']['revision'])
    for sid,sha in m['source_config'].items():
        if digest(app.sources.config.get(sid))!=sha:raise Refusal('source_route_changed','Research source configuration changed; reconcile the frozen selection.')
    from .service import unpack as ev_unpack
    for u in results:
        for output in [u['result'].get('accepted'),*u['result'].get('checkpoints',[])]:
            if output:
                for ref in output['source_refs']:app.check_evidence(ev_unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone()))


def prepare(app,p,key):
    def save(db):
        r=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(p.get('brief_id'),p.get('brief_revision'))).fetchone()
        if not r or r['kind']!='research_brief':raise Refusal('brief_required','Select an exact frozen research brief.',400)
        b=json.loads(r['body']);app.permitted_record(db,r['id'],r['revision'])
        if parse_deadline(b['allowance']['deadline'])-time.time()<3:raise Refusal('deadline_expired','The frozen brief deadline cannot admit research.')
        from .lineage import require_current
        require_current(app,db,{'kind':'record','id':r['id'],'revision':r['revision']})
        prior=db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.kind')='research' AND json_extract(manifest,'$.brief.id')=? AND json_extract(manifest,'$.brief.revision')=?",(r['id'],r['revision'])).fetchone()
        if prior:raise Refusal('research_already_prepared','This exact brief already has a run: '+prior['id']+'. Reuse it; preparation cannot reset limits.')
        m={'kind':'research','brief':{'id':r['id'],'revision':r['revision'],'digest':r['digest']},'plan':b,'source_refs':json.loads(r['source_refs']),'source_config':{sid:digest(app.sources.config[sid]) for sid in b['source_policy']['local_sources']},'deadline':b['allowance']['deadline'],'seconds':b['allowance']['seconds'],'max_cost_usd':b['allowance']['max_cost_usd'],'provider_authority':'none; only no-additional-provider-dispatch research admitted','max_attempts_per_pass':3,'max_lease_seconds':300,'commit_reserve_seconds':2,'execution':'agent_assisted; no process or provider launch','protection':'local durable transaction; independent-device recovery not qualified'}
        rid='research:'+digest([r['id'],r['revision'],r['digest']])[:24];at=now()
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared',r['title'],encoded(m),at,at,None))
        for i,plan in enumerate(b['passes']):db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,str(i+1),'research_pass','pending',encoded({'plan':plan,'attempts':[],'checkpoints':[],'accepted':None}),at))
        app.store.event(db,'research.prepared',{'run_id':rid,'brief':m['brief'],'passes':len(b['passes']),'seconds':m['seconds']},key)
        return {'ok':True,'run_id':rid,'state':'prepared','passes':len(b['passes']),'dispatch':'none'}
    return app.store.mutation(key,p,save)


def claim(app,p,key):
    worker=text(p,'worker',200);seconds=p.get('lease_seconds',60)
    if type(seconds) is not int or not 3<=seconds<=300:raise Refusal('lease_limit','Reserve a 3–300 second pass window, including two seconds to commit.',400)
    if p.get('additional_provider_cost_usd',0)!=0:raise Refusal('provider_not_authorized','A brief ceiling is not provider spending authority.',403)
    def admit(db):
        r=load(db,p.get('run_id'));m=r['manifest'];rows=units(db,r['id']);permission(app,db,m,rows)
        from .lineage import require_current
        require_current(app,db,{'kind':'record',**m['brief']})
        if r['status'] not in {'prepared','running'}:raise Refusal('research_not_active','Research is '+r['status']+'; no pass admitted.')
        if any(u['status']=='leased' for u in rows):raise Refusal('lease_in_flight','Inspect or reconcile the existing pass before another claim.')
        left=m['seconds']-charge(rows)
        if seconds>left or time.time()+seconds>parse_deadline(m['deadline']):raise Refusal('research_budget_exhausted','The complete pass reservation does not fit the remaining time allowance/deadline.')
        u=next((u for u in rows if u['status']=='pending'),None)
        if not u:raise Refusal('no_pending_pass','All planned passes have accepted results; prepare the dossier.')
        b=u['result']
        if len(b['attempts'])>=m['max_attempts_per_pass']:raise Refusal('research_no_progress','Three attempts consumed for this pass; inspect retained work. No automatic retry.')
        start=time.time();lease='lease:'+digest([r['id'],u['id'],len(b['attempts'])+1,key])[:24]
        a={'id':lease,'worker':worker,'started_at':start,'deadline':start+seconds,'charged_seconds':seconds,'status':'claimed','additional_provider_cost_usd':0}
        b['attempts'].append(a);at=now();db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('leased',encoded(b),at,r['id'],u['id']))
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=NULL WHERE id=?',('running',at,r['id']))
        app.store.event(db,'research.pass_claimed',{'run_id':r['id'],'pass_id':u['id'],'lease':a,'charged_total_seconds':charge(rows)},key)
        return {'ok':True,'run_id':r['id'],'pass_id':u['id'],'lease_id':lease,'deadline':a['deadline'],'usable_seconds':seconds-m['commit_reserve_seconds'],'charged_seconds':seconds,'plan':b['plan'],'brief':m['brief'],'source_policy':m['plan']['source_policy'],'prior_outputs':[{'pass_id':x['id'],'output':x['result']['accepted']} for x in rows if x['result']['accepted']],'retained_checkpoints':b['checkpoints'],'execution':'Claim issued to named operator/agent; no worker liveness or provider launch implied.'}
    return app.store.mutation(key,p,admit)


def output(app,db,m,p):
    refs=p.get('source_refs');citations(refs,refs if isinstance(refs,list) else [])
    from .service import unpack as ev_unpack
    for ref in refs:
        e=ev_unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone());app.check_evidence(e)
        from .research_sources import admitted
        if e['source_id'] not in m['source_config'] and ref not in m['source_refs'] and not admitted(e,m):raise Refusal('outside_research_policy','New evidence must come from the frozen registered source policy.',403)
    for field in ['summary','uncertainty_resolved','limitations','next_uncertainty']:text(p,field,6000)
    claims=p.get('claims')
    if not isinstance(claims,list) or not 1<=len(claims)<=16:raise Refusal('research_claims_required','Provide 1–16 cited findings, including inconclusive findings.',400)
    for c in claims:
        if not isinstance(c,dict):raise Refusal('invalid_claim','Use a structured research finding.',400)
        text(c,'text',4000);text(c,'applicability',2000);citations(c.get('source_refs'),refs)
        if c.get('basis') not in {'source_report','source_observation','inference'}:raise Refusal('invalid_claim_basis','Distinguish report, source observation and inference.',400)
    challenge=p.get('challenge')
    if not isinstance(challenge,dict) or challenge.get('disposition') not in {'contrary_evidence','none_found','not_yet_searched'}:raise Refusal('challenge_required','Record contrary evidence or the exact unsuccessful search.',400)
    text(challenge,'method',3000);text(challenge,'result',3000)
    if challenge['disposition']=='contrary_evidence':citations(challenge.get('source_refs'),refs)
    elif challenge.get('source_refs'):citations(challenge['source_refs'],refs)
    if p.get('additional_provider_cost_usd',0)!=0:raise Refusal('unexpected_provider_cost','Preserve the external receipt and reconcile authority; this executor admits no provider dispatch.')
    return bounded({k:p[k] for k in ['source_refs','summary','uncertainty_resolved','limitations','next_uncertainty','claims','challenge']},24*1024,'Pass output')


def submit(app,p,key,checkpoint=False):
    def accept(db):
        r=load(db,p.get('run_id'));m=r['manifest'];rows=units(db,r['id']);permission(app,db,m,rows)
        if r['status']!='running':raise Refusal('research_not_active','Research must be running to accept a pass result.')
        u=next((u for u in rows if u['id']==p.get('pass_id')),None)
        if not u or u['status']!='leased' or u['result']['attempts'][-1]['id']!=p.get('lease_id'):raise Refusal('stale_research_lease','Use the exact current pass and lease; accepted work cannot be overwritten.')
        b=u['result'];a=b['attempts'][-1];clock=time.time()
        if clock<a['started_at']:raise Refusal('clock_regressed','Clock moved behind the saved claim; reconcile without resetting limits.')
        if clock>=min(a['deadline'],parse_deadline(m['deadline']))-m['commit_reserve_seconds']:raise Refusal('research_lease_expired','The pass reached its commit reserve. Retained checkpoints and charged allowance remain; reconcile explicitly.')
        result=output(app,db,m,p);result.update(author=a['worker'],recorded_at=now(),lease_id=a['id'],elapsed_seconds=round(clock-a['started_at'],6),additional_provider_cost_usd=0,cost_scope='No additional provider invoked by Dreamer; host conversation cost is outside this measurement.')
        result['digest']=digest(result)
        if time.time()>=min(a['deadline'],parse_deadline(m['deadline']))-m['commit_reserve_seconds']:raise Refusal('research_lease_expired','Validation reached the commit reserve; retained checkpoints remain.')
        if checkpoint:
            if len(b['checkpoints'])>=6:raise Refusal('checkpoint_limit','Six checkpoints per pass maximum; keep the next update bounded.')
            b['checkpoints'].append(result);state='leased';runstate='running'
        else:
            b['accepted']=result;a['status']='accepted';state='accepted';runstate='awaiting_dossier' if all(x['id']==u['id'] or x['status']=='accepted' for x in rows) else 'running'
        bounded(b,180*1024,'Pass history')
        at=now();db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',(state,encoded(b),at,r['id'],u['id']));db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',(runstate,at,r['id']))
        app.store.event(db,'research.checkpoint' if checkpoint else 'research.pass_accepted',{'run_id':r['id'],'pass_id':u['id'],'lease_id':a['id'],'output_digest':result['digest'],'state':runstate},key)
        return {'ok':True,'run_id':r['id'],'pass_id':u['id'],'state':runstate,'output_digest':result['digest'],'checkpoint':checkpoint}
    return app.store.mutation(key,p,accept)


def control(app,p,key):
    action=p.get('action')
    if action not in {'pause','resume','cancel','reconcile'}:raise Refusal('invalid_research_control','Choose pause, resume, cancel or reconcile.',400)
    reason=text(p,'reason',2000)
    def change(db):
        r=load(db,p.get('run_id'));rows=units(db,r['id']);m=r['manifest']
        if r['status'] in TERMINAL:raise Refusal('terminal_run','Completed/cancelled research keeps its accepted history.')
        if action=='resume':
            if r['status']!='paused':raise Refusal('not_paused','Only explicitly paused research may resume.')
            permission(app,db,m,rows)
            if time.time()>=parse_deadline(m['deadline']):raise Refusal('deadline_expired','Resume cannot renew the frozen deadline.')
        if action=='pause' and r['status'] not in {'prepared','running','awaiting_dossier'}:raise Refusal('not_active','Only active research can pause.')
        leased=[u for u in rows if u['status']=='leased']
        if action=='reconcile' and not leased:raise Refusal('no_lease_to_reconcile','There is no interrupted/abandoned claim.')
        if action in {'pause','cancel','reconcile'}:
            for u in leased:
                b=u['result'];b['attempts'][-1].update(status='abandoned',reconciliation=reason,reconciled_at=now());db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('pending',encoded(b),now(),r['id'],u['id']))
        state={'pause':'paused','resume':'running','cancel':'cancelled','reconcile':'running'}[action]
        if action=='reconcile' and r['status']=='paused':state='paused'
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,now(),reason,r['id']))
        app.store.event(db,'research.'+action,{'run_id':r['id'],'from':r['status'],'to':state,'reason':reason,'charged_seconds_retained':charge(rows)},key)
        return {'ok':True,'run_id':r['id'],'state':state,'charged_seconds':charge(rows),'accepted_outputs_retained':True}
    return app.store.mutation(key,p,change)


def finish(app,p,key):
    def publish(db):
        r=load(db,p.get('run_id'));m=r['manifest'];rows=units(db,r['id']);permission(app,db,m,rows)
        if r['status'] in TERMINAL or r['status']=='paused' or any(u['status']=='leased' for u in rows):raise Refusal('research_not_finalizable','Resolve the current claim or pause before publishing the retained findings.')
        accepted=[u for u in rows if u['result']['accepted']]
        if not accepted:raise Refusal('research_evidence_missing','A dossier needs at least one accepted research pass.')
        b=p.get('dossier')
        if not isinstance(b,dict):raise Refusal('dossier_required','Provide a structured cited dossier.',400)
        for k in ['answer','confidence_basis','implications','alternatives_tradeoffs','stop_reason']:text(b,k,8000)
        if b.get('disposition') not in {'answered','inconclusive'}:raise Refusal('dossier_disposition','Use answered or inconclusive; no automatic gap closure.',400)
        for k in ['competing_explanations','remaining_gaps','recommendations']:
            if not isinstance(b.get(k),list) or not 1<=len(b[k])<=16:raise Refusal('dossier_incomplete','Provide bounded '+k+' entries or an explicit none with reasons.',400)
            for value in b[k]:text({'text':value},'text',3000)
        allowed=set(m['source_refs'])|{ref for u in accepted for ref in u['result']['accepted']['source_refs']};refs=b.get('source_refs')
        citations(refs,list(allowed));claims=b.get('claims')
        if not isinstance(claims,list) or not 1<=len(claims)<=32:raise Refusal('dossier_claims','Provide a cited claim/evidence matrix.',400)
        for c in claims:
            if not isinstance(c,dict):raise Refusal('invalid_claim','Use a structured dossier finding.',400)
            text(c,'text',4000);text(c,'applicability',2000);citations(c.get('source_refs'),refs)
            if c.get('basis') not in {'source_report','source_observation','inference'}:raise Refusal('invalid_claim_basis','Label each dossier claim basis.',400)
        challenge=b.get('challenge')
        if not isinstance(challenge,dict) or challenge.get('disposition') not in {'contrary_evidence','none_found'}:raise Refusal('challenge_required','Complete a contrary-evidence pass or record the unsuccessful search.',400)
        text(challenge,'method',3000);text(challenge,'result',3000)
        if challenge['disposition']=='contrary_evidence' or challenge.get('source_refs'):citations(challenge.get('source_refs'),refs)
        if len(accepted)<len(rows) and b['disposition']=='answered':raise Refusal('incomplete_passes','An early stop publishes an inconclusive dossier; planned passes remain explicitly omitted.')
        body={**b,'schema':'hapa.dreamer.research-dossier.v1','run_id':r['id'],'brief':m['brief'],'members':[{'id':m['brief']['id'],'revision':m['brief']['revision']}],'pass_refs':[{'pass_id':u['id'],'digest':u['result']['accepted']['digest']} for u in accepted],'omitted_passes':[u['id'] for u in rows if u['status']!='accepted'],'charged_seconds':charge(rows),'charged_seconds_basis':'Nonrefundable admitted windows including commit reserve; measured active elapsed time is per accepted output. Not a wall-clock duration claim.','additional_provider_cost_usd':0,'delivery':'local_dossier_only','canon':'not_promoted','gap_state':'unchanged','text':b['answer']}
        bounded(body,96*1024,'Dossier')
        rid='record:'+digest(['research-dossier',r['id']])[:24];at=now();title=text(p,'title',500);dh=digest({'kind':'research','title':title,'body':body,'source_refs':refs})
        db.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)',(rid,1,'research',title,encoded(body),encoded(refs),at,dh));db.execute('INSERT INTO heads VALUES(?,?)',(rid,1));db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',('completed',at,b['stop_reason'],r['id']))
        app.store.event(db,'research.dossier_saved',{'run_id':r['id'],'record_id':rid,'revision':1,'digest':dh,'disposition':b['disposition'],'accepted_passes':len(accepted),'omitted_passes':body['omitted_passes']},key)
        return {'ok':True,'id':rid,'revision':1,'run_id':r['id'],'state':'completed','disposition':b['disposition'],'delivery':'local_dossier_only'}
    return app.store.mutation(key,p,publish)


def describe(run):
    m=run['manifest'];rows=run['units'];claimed=[u for u in rows if u['status']=='leased'];charged=charge(rows);clock=time.time()
    run['research_telemetry']={'accepted_passes':sum(u['status']=='accepted' for u in rows),'planned_passes':len(rows),'charged_seconds':charged,'remaining_admission_seconds':m['seconds']-charged,'attempts':sum(len(u['result']['attempts']) for u in rows),'checkpoints':sum(len(u['result']['checkpoints']) for u in rows),'liveness':'not measured; a claim is not a running process','protection':m['protection'],'eta':None,'eta_reason':'Agent research duration is not established by an active claim.'}
    if run['status'] not in TERMINAL and run['status']!='awaiting_dossier':
        if clock>=parse_deadline(m['deadline']):run['effective_state']='deadline_expired'
        elif claimed and clock>=claimed[0]['result']['attempts'][-1]['deadline']-m['commit_reserve_seconds']:run['effective_state']='lease_expired_needs_reconciliation'
        elif not claimed and any(u['status']=='pending' and len(u['result']['attempts'])>=m['max_attempts_per_pass'] for u in rows):run['effective_state']='attempts_exhausted_needs_review'
        elif not claimed and m['seconds']-charged<3:run['effective_state']='admission_budget_exhausted'
    return run


def cite(app,p,key):
    from .research_sources import cite as retain
    return retain(app,p,key)
