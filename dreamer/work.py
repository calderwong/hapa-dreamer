"""Bounded board diagnostics and cited proposals. Native event logs are never written."""
import json
from collections import Counter,defaultdict
from datetime import datetime,timezone
from .store import Refusal,digest,now
from .service import unpack,required_text
from .board_projection import VERSION,COLUMNS

FIELDS={'title','description','priority','column','owner','dependsOn','acceptance'}


def snapshot(app,source):
    cfg=app.sources.config.get(source)
    if not cfg or cfg.get('kind')!='board':raise Refusal('board_required','Choose a registered native board.',404)
    with app.store.connect() as db:
        s=unpack(db.execute('SELECT * FROM sources WHERE id=?',(source,)).fetchone())
        if not s:raise Refusal('board_unavailable','Refresh this registered board before diagnosing it.',404)
        ids=s['body'].get('record_ids',[])
        if len(ids)>3000:raise Refusal('board_limit','Split this board selection before review.',413)
        items=[];omitted=[]
        for ref in ids:
            ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone())
            try:
                app.check_evidence(ev)
                if ev['kind']!='task':continue
                task=json.loads(ev['excerpt'])
                if not isinstance(task,dict) or not isinstance(task.get('id'),str):raise ValueError()
                items.append({'evidence_id':ref,'task':task,'locator':ev['locator']})
            except (Refusal,ValueError):omitted.append(ref)
    return s,items,omitted


def boards(app):
    with app.store.connect() as db:
        rows=[unpack(r) for r in db.execute("SELECT * FROM sources WHERE kind='board' ORDER BY id")]
    return {'items':[{'source_id':s['id'],'project_id':s['body'].get('project_id'),'status':s['status'],'watermark':s['watermark'],
      'native_watermark':s['body'].get('watermark'),'tasks':s['body'].get('tasks'),'selected':s['body'].get('selected'),
      'source_time':s['body'].get('last_event_at'),'read_at':s['observed_at'],'projection_version':s['body'].get('projection_version','legacy_subset')} for s in rows],
      'scope':'Registered board snapshots only; this is not a fleet census or live process check.'}


def cycle_members(tasks):
    """Iterative path traversal; handles long chains without Python recursion."""
    colors={};cycles=set()
    for start in tasks:
        if colors.get(start):continue
        path=[];positions={};stack=[(start,False)]
        while stack:
            node,leaving=stack.pop()
            if leaving:
                colors[node]=2;positions.pop(node,None);path.pop();continue
            if colors.get(node)==1:
                cycles.update(path[positions[node]:]);continue
            if colors.get(node)==2:continue
            colors[node]=1;positions[node]=len(path);path.append(node);stack.append((node,True))
            for dep in reversed(tasks[node].get('dependsOn') or []):
                if dep in tasks:stack.append((dep,False))
    return cycles


def diagnose(app,source,query='',after=0,limit=40,watermark=None,issue=''):
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=100 or len(query)>300:raise Refusal('query_limit','Use bounded work search.',400)
    s,entries,omitted=snapshot(app,source)
    if watermark and watermark!=s['watermark']:raise Refusal('work_scope_changed','The saved board changed; start this search again.')
    tasks={e['task']['id']:e['task'] for e in entries};cycles=cycle_members(tasks);names=defaultdict(list)
    for t in tasks.values():names[' '.join((t.get('title') or '').lower().split())].append(t['id'])
    items=[];issue_counts=Counter();owners=Counter();columns=Counter();check_time=datetime.now(timezone.utc)
    for entry in entries:
        t=entry['task'];flags=[];deps=t.get('dependsOn') or [];unmet=[d for d in deps if d not in tasks or tasks[d].get('column')!='done']
        if any(d not in tasks for d in deps):flags.append('dependency_outside_selection')
        if unmet and t.get('column') not in {'done'}:flags.append('unmet_dependencies')
        if unmet and t.get('column')=='ready' and not t.get('readinessWaiver'):flags.append('ready_without_completed_dependencies')
        if t['id'] in cycles:flags.append('dependency_cycle')
        if not t.get('owner'):flags.append('owner_not_recorded')
        duplicates=names[' '.join((t.get('title') or '').lower().split())]
        if len(duplicates)>1:flags.append('same_title_review_candidates')
        if t.get('column') in {'done','in_progress'}:flags.append('consequential_status_needs_evidence_review')
        age=None
        try:
            dt=datetime.fromisoformat(t['updated_at'].replace('Z','+00:00'))
            if dt.tzinfo is not None:age=max(0,(check_time-dt).days)
        except (ValueError,KeyError,AttributeError):pass
        if age is not None and age>=30 and t.get('column') not in {'done'}:flags.append('quiet_30_days_not_failure')
        if t.get('column')=='in_progress':owners[t.get('owner') or 'unknown']+=1
        columns[t.get('column') or 'unknown']+=1;issue_counts.update(flags)
        if query.lower() not in ((t.get('title') or '')+' '+t['id']+' '+(t.get('description') or '')).lower():continue
        if issue and issue not in flags:continue
        items.append({**entry,'flags':flags,'unmet_dependencies':unmet,'same_title_tasks':[x for x in duplicates if x!=t['id']],
          'days_since_recorded_event':age,'goal_link_state':'not_assessed_by_native_projection','outcome_verification':'not_proven_by_board_status'})
    return {'schema':'hapa.dreamer.work.v1','source_id':source,'project_id':s['body'].get('project_id'),'watermark':s['watermark'],
      'native_watermark':s['body'].get('watermark'),'read_at':s['observed_at'],'source_time':s['body'].get('last_event_at'),
      'snapshot_status':s['status'],'projection_version':s['body'].get('projection_version','legacy_subset'),
      'counts':{'native_tasks':s['body'].get('tasks'),'visible_tasks':len(entries),'omitted_evidence':len(omitted),'matching':len(items),'columns':dict(columns),'issues':dict(issue_counts)},
      'work_in_progress_by_recorded_owner':dict(owners),'wip_limit':None,'wip_note':'No calibrated per-owner WIP limit is registered; counts alone do not establish overload or agent assignment.',
      'items':items[after:after+limit],'next_cursor':after+limit if after+limit<len(items) else None,
      'omissions':s['body'].get('omissions',[])+['No goal-link census, runtime probe or outcome acceptance is inferred. Same-title tasks are review candidates, not duplicates by identity.','Quiet means no recent recorded event, not failure; pauses and historical work may explain it.'],
      'unprojected_event_types':s['body'].get('unprojected_event_types',[]),'observed_at':now()}


def validate(app,db,body,refs,previous=None):
    for k in ['rationale','impact','responsible_owner','author']:required_text(body,k,4000)
    if body.get('review_state') not in {'proposed','deferred','dismissed'}:raise Refusal('invalid_proposal_state','A proposal is proposed, deferred or dismissed; native application is separate.',400)
    if body['review_state']!='proposed':required_text(body,'decision_reason',2000)
    baseline=body.get('baseline')
    if not isinstance(baseline,dict) or baseline.get('evidence_id') not in refs:raise Refusal('proposal_baseline_required','Cite the exact target task observation.',400)
    ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(baseline['evidence_id'],)).fetchone());app.check_evidence(ev)
    if ev['kind']!='task' or ev['locator'].get('projection_version')!=VERSION:raise Refusal('proposal_projection_required','Refresh the board using the qualified projection before preparing a change.',400)
    task=json.loads(ev['excerpt']);cfg=app.sources.config.get(ev['source_id'],{})
    if cfg.get('kind')!='board':raise Refusal('board_required','The native board is no longer registered.',400)
    expected={'source_id':ev['source_id'],'project_id':cfg.get('project_id'),'task_id':task['id'],'native_watermark':ev['locator']['sha256']}
    if any(baseline.get(k)!=v for k,v in expected.items()):raise Refusal('proposal_target_mismatch','Target identity and native event watermark must match the cited observation.',400)
    if previous and previous.get('schema')=='hapa.dreamer.board-proposal.v1':
        if any(previous['baseline'][k]!=baseline[k] for k in ['source_id','project_id','task_id']):raise Refusal('proposal_retarget','Create a separate proposal for another owner task.',400)
        required_text(body,'change_reason',2000)
    changes=body.get('changes')
    if not isinstance(changes,dict) or not changes or len(changes)>7 or any(k not in FIELDS for k in changes):raise Refusal('invalid_change_set','Choose 1–7 supported task fields.',400)
    for field,pair in changes.items():
        if not isinstance(pair,dict) or set(pair)!={'before','after'} or pair['before']!=task.get(field):raise Refusal('proposal_before_mismatch','Every before value must match the exact cited task.',400)
        after=pair['after']
        if after==pair['before']:raise Refusal('empty_change','A proposed field must actually change.',400)
        if field in {'dependsOn','acceptance'}:
            if not isinstance(after,list) or len(after)>128 or any(not isinstance(x,str) or not x.strip() or len(x)>2000 for x in after):raise Refusal('invalid_change_value','Use a bounded text list.',400)
            if field=='dependsOn' and (task['id'] in after or len(set(after))!=len(after)):raise Refusal('invalid_dependency','Self dependencies and duplicate links refuse.',400)
        elif not isinstance(after,str) or not after.strip() or len(after)>8000:raise Refusal('invalid_change_value','Use bounded nonempty text.',400)
        if field=='column' and after not in COLUMNS:raise Refusal('invalid_column','Use a known board column.',400)
        if field=='priority' and after not in {'P0','P1','P2','P3'}:raise Refusal('invalid_priority','Use the selected board priority convention.',400)
    assessment=body.get('priority_assessment')
    if not isinstance(assessment,dict) or assessment.get('precedence') not in {'human_constraint','incident_or_dependency','goal_value'}:raise Refusal('priority_basis_required','Explain priority precedence.',400)
    for key in ['human_constraints','blockers','benefit','effort','uncertainty']:required_text(assessment,key,4000)
    criteria=body.get('acceptance')
    if not isinstance(criteria,list) or not criteria or len(criteria)>32 or any(not isinstance(x,str) or not x.strip() or len(x)>2000 for x in criteria):raise Refusal('proposal_acceptance_required','Name 1–32 outcome checks for the proposal.',400)
    objectives=body.get('objectives')
    if not isinstance(objectives,list) or not 1<=len(objectives)<=8:raise Refusal('objective_required','Pin 1–8 intention editions explaining the benefit.',400)
    seen=set()
    for obj in objectives:
        if not isinstance(obj,dict) or not isinstance(obj.get('id'),str) or type(obj.get('revision')) is not int:raise Refusal('invalid_objective','Use exact intention editions.',400)
        pair=(obj['id'],obj['revision'])
        if pair in seen:raise Refusal('duplicate_objective','An intention is listed twice.',400)
        seen.add(pair);r=db.execute('SELECT kind,digest,body FROM records WHERE id=? AND revision=?',pair).fetchone()
        if not r or r['kind']!='goal' or json.loads(r['body']).get('schema')!='hapa.dreamer.intention.v1':raise Refusal('invalid_objective','Use a qualified intention edition.',400)
        app.permitted_record(db,*pair)
        if obj.get('digest',r['digest'])!=r['digest']:raise Refusal('objective_revision_changed','Intention digest does not match.',400)
        obj['digest']=r['digest']
    body.update(schema='hapa.dreamer.board-proposal.v1',delivery='not_dispatched',authority='authored_proposal_not_native_task_state_or_assignment')


def check_proposal(app,record_id,revision=None):
    r=app.record(record_id,revision);b=r['body']
    if r['kind']!='board_proposal' or b.get('schema')!='hapa.dreamer.board-proposal.v1':raise Refusal('unqualified_proposal','This older proposal needs a typed baseline before current-state checks.',400)
    base=b['baseline'];app.expand_evidence(base['evidence_id']);native=app.sources.inspect(base['source_id']);current=next((json.loads(e['excerpt']) for e in native['records'] if e['native_id']==base['task_id']),None)
    changed=native['body']['watermark']!=base['native_watermark']
    configured=False
    try:
        from .board_delivery import configuration
        route=configuration(app);configured=route['projects'].get(base['project_id'])==app.sources.config[base['source_id']]['path']
    except (Refusal,OSError,ValueError,KeyError):pass
    return {'record_id':record_id,'revision':r['revision'],'checked_at':now(),'state':'board_changed_requires_review' if changed else 'same_native_event_watermark',
      'baseline_watermark':base['native_watermark'],'current_watermark':native['body']['watermark'],
      'task_exists':current is not None,'field_conflicts':{k:{'expected':v['before'],'current':current.get(k) if current else None} for k,v in b['changes'].items() if current is None or current.get(k)!=v['before']},
      'apply_supported':configured,'meaning':'Read-only preflight. A later event may race it; exact prepared delivery performs the native locked comparison. Unconfigured boards remain proposal-only.'}
