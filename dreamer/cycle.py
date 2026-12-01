"""Cycle manifests and local commits; typed native execution uses the server coordinator."""
import json
import time
from .store import Refusal, digest, encoded, now
from .review import parse_deadline
from .service import unpack, required_text
from .context import STAGES

ORDER = [0, 7, 1, 2, 8, 3, 4, 5, 9, 10, 11, 6]
KINDS = {
    0: {'narrative_entry', 'card_design', 'finding'},
    1: {'history_review'}, 2: {'finding', 'truth_review'},
    3: {'story_frame', 'gap', 'watch'}, 4: {'research'},
    5: {'board_proposal'}, 7: {'finding', 'narrative_entry', 'card_design'},
    8: {'truth_review', 'finding'},
    9: {'narrative_entry', 'chapter', 'book', 'volume', 'synopsis'},
    10: {'card_design', 'card_set'},
}
TERMINAL = {'completed_for_scope', 'cancelled', 'deadline_expired'}


def units(db, rid):
    return [unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=? ORDER BY id', (rid,))]


def row(db, rid):
    r = unpack(db.execute('SELECT * FROM runs WHERE id=?', (rid,)).fetchone())
    if not r or r['manifest'].get('kind') != 'dream_cycle':
        raise Refusal('cycle_not_found', 'Choose a saved dreaming cycle.', 404)
    return r


def record_ref(app, db, ref, allowed=None):
    if not isinstance(ref, dict) or not isinstance(ref.get('id'), str) or type(ref.get('revision')) is not int:
        raise Refusal('invalid_output', 'Choose an exact record ID and edition.', 400)
    r = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (ref['id'], ref['revision'])).fetchone())
    if not r or (allowed is not None and r['kind'] not in allowed):
        raise Refusal('invalid_output_kind', 'The selected edition does not satisfy this stage’s output type.', 400)
    if ref.get('digest') and ref['digest'] != r['digest']:
        raise Refusal('output_changed', 'The exact output fingerprint does not match.')
    app.permitted_record(db, r['id'], r['revision'])
    return {'type': 'record', **{k: r[k] for k in ('id', 'revision', 'digest', 'kind')}}


def permission(app, db, manifest, stage_units):
    for ref in manifest.get('source_refs', []):
        app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?', (ref,)).fetchone()))
    for ref in manifest.get('goals', []):record_ref(app, db, ref, {'goal'})
    for plan in manifest.get('stages', []):
        for ref in plan.get('outputs', []):record_ref(app, db, ref)
        if plan.get('owner_run'):
            from .cycle_owners import linked_run
            linked_run(app, db, plan['owner_run'])
        for ref in plan.get('owner_runs',[]):
            from .cycle_owners import linked_run
            linked_run(app,db,ref)
        if plan.get('action') == 'card_queue' and 'set_id' in plan:
            record_ref(app, db, {'id': plan['set_id'], 'revision': plan['set_revision']}, {'card_set'})
    for unit in stage_units:
        for batch in unit['result'].get('input_batches', []):
            for ref in batch['source_refs']:
                app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?', (ref,)).fetchone()))
            for ref in batch['goals']:record_ref(app,db,ref,{'goal'})
        for ref in unit['result'].get('outputs', []):
            if ref['type'] == 'record':record_ref(app, db, ref)
            elif ref['type'] == 'run':
                from .cycle_owners import linked_run
                linked_run(app, db, ref)


def describe(run):
    counts = {s: sum(u['status'] == s for u in run['units']) for s in ['pending', 'accepted', 'held', 'not_requested']}
    run['cycle_telemetry'] = {**counts, 'requested': 12-counts['not_requested'],
        'author_updates_supported': True,
        'no_progress':sum(u['status']=='held' and u['result'].get('no_progress') is True for u in run['units']),
        'last_durable_advance': max((u['updated_at'] for u in run['units'] if u['status'] == 'accepted'), default=None),
        'output_count': sum(len(u['result'].get('outputs', [])) for u in run['units']),
        'accepted_meaning': 'Selected local action committed; not full requirement, quality or owner-delivery acceptance.',
        'deadline': run['manifest'].get('deadline'), 'native_dispatch': run['manifest'].get('native_dispatch', False)}


def active_state(stage_units):
    if any(u['status']=='pending' for u in stage_units):return 'running'
    if any(u['status']=='held' and u['result'].get('no_progress') for u in stage_units):return 'no_progress'
    if any(u['status']=='held' for u in stage_units):return 'waiting_for_owner'
    return 'completed_for_scope'


def dependencies_ready(plan, stage_units):
    """The same saved dependency rule for execution and the passive readout."""
    states = {int(u['stage']): u['status'] for u in stage_units}
    return all(states[d] in {'accepted', 'not_requested'} for d in plan['depends_on'])


def invalidate_context(db, rid, changed_stage, destinations=True):
    """Retain old reports; changed work requires a new snapshot before completion."""
    if str(changed_stage) == '6':
        return
    if destinations and str(changed_stage) != '11':
        db.execute("UPDATE units SET status='pending' WHERE run_id=? AND stage='11' "
                   "AND status IN ('accepted','held') AND json_extract(result,'$.action')='dashboard'", (rid,))
    db.execute("UPDATE units SET status='pending' WHERE run_id=? AND stage='6' "
               "AND status='accepted' AND json_extract(result,'$.action')='context'", (rid,))


def prepare(app, payload, key):
    purpose = required_text(payload, 'purpose', 500)
    plans = payload.get('stages')
    # New dreams consume saved inputs. Backup/capture and local analysis have
    # independent owners; old saved manifests remain readable and resumable.
    if isinstance(plans, list) and any(isinstance(p, dict) and p.get('action') in {'execute', 'capture_current'} for p in plans):
        raise Refusal('independent_queue_required', 'Start capture/backup through its independent owner. Dream now from saved inputs; it never waits for that queue.', 400)
    sources = payload.get('sources', [])
    goals = payload.get('goals', [])
    if not isinstance(plans, list) or not 1 <= len(plans) <= 12 or any(not isinstance(p, dict) or type(p.get('step')) is not int or p['step'] not in range(12) for p in plans):
        raise Refusal('invalid_stages', 'Choose 1–12 numbered stages.', 400)
    if len({p['step'] for p in plans}) != len(plans):raise Refusal('duplicate_stage', 'Choose each stage once.', 400)
    if not isinstance(sources, list) or not 1 <= len(sources) <= 16 or any(not isinstance(s, str) for s in sources) or len(set(sources)) != len(sources):
        raise Refusal('invalid_sources', 'Choose 1–16 distinct saved sources.', 400)
    if not isinstance(goals, list) or len(goals) > 8:raise Refusal('invalid_goals', 'Choose at most eight exact intention editions.', 400)
    deadline = parse_deadline(payload['deadline']) if payload.get('deadline') else None
    def save(db):
        if deadline is not None and not 2 <= deadline-time.time() <= 86400:raise Refusal('deadline_window', 'Choose an absolute deadline within the next 24 hours.', 400)
        frozen = []
        for sid in sources:
            source = unpack(db.execute('SELECT * FROM sources WHERE id=?', (sid,)).fetchone())
            if not source:raise Refusal('source_unavailable', 'Refresh the selected source before preparation.')
            frozen.append({k: source[k] for k in ['id', 'kind', 'status', 'watermark', 'observed_at']})
        refs = payload.get('source_refs', [])
        if not isinstance(refs, list) or len(refs) > 64 or any(not isinstance(r, str) for r in refs) or len(set(refs)) != len(refs):
            raise Refusal('invalid_evidence', 'Choose up to 64 distinct saved evidence IDs.', 400)
        for ref in refs:
            ev = unpack(db.execute('SELECT * FROM evidence WHERE id=?', (ref,)).fetchone())
            app.check_evidence(ev)
            if ev['source_id'] not in sources:raise Refusal('evidence_outside_scope', 'Evidence must belong to a selected source.', 400)
        pinned_goals = [record_ref(app, db, g, {'goal'}) for g in goals]
        selected = {p['step']: p for p in plans};normalized = []
        for step in ORDER:
            p = selected.get(step, {'step': step, 'action': 'not_requested'})
            if step==8 and p.get('action')=='not_requested':p={**p,'action':'reconcile'}
            action = p.get('action');plan = {'step': step, 'name': STAGES[step][1], 'action': action}
            allowed = {'not_requested', 'native'}
            if step in KINDS:allowed |= {'reuse', 'author', 'compose'}
            if step in {0, 7}:allowed.add('execute')
            if step == 8:allowed.add('reconcile')
            if step == 0:allowed |= {'mine','capture_current'}
            if step == 9:allowed.add('lore_cards')
            if step == 10:allowed.add('card_queue')
            if step in {0, 4, 5, 7, 10}:allowed.add('owner_run')
            if step == 6:allowed.add('context')
            if step == 11:allowed.add('dashboard')
            if action not in allowed:raise Refusal('invalid_action', 'Choose a supported typed stage action.', 400)
            if action in {'mine', 'lore_cards'} and not refs:raise Refusal('evidence_required', 'Select saved evidence for Lore and Card co-production before freezing the cycle.', 400)
            dependencies = p.get('depends_on', [])
            if not isinstance(dependencies, list) or any(type(d) is not int or d not in ORDER[:ORDER.index(step)] for d in dependencies) or len(set(dependencies)) != len(dependencies):
                raise Refusal('invalid_dependencies', 'Dependencies must be distinct earlier stages in cycle order.', 400)
            if action == 'lore_cards' and selected.get(0, {}).get('action') == 'mine':
                dependencies = sorted(set(dependencies+[0]))
            if action == 'lore_cards':
                if type(p.get('maintain_narrative',False)) is not bool:raise Refusal('invalid_narrative_scope','Choose whether to maintain narrative proposals.',400)
                plan['maintain_narrative']=p.get('maintain_narrative',False)
            plan['depends_on'] = dependencies
            if action == 'owner_run':
                from .cycle_owners import freeze, KINDS as OWNER_KINDS
                plan['owner_run'] = freeze(app, db, p.get('owner_run'), OWNER_KINDS[step])
                if step in {0,7}:
                    from .cycle_owners import outcome
                    if not outcome(app,db,plan['owner_run'])['satisfied']:
                        raise Refusal('snapshot_result_unavailable','Choose saved completed source results or author from currently indexed evidence. A dream cannot wait on an acquisition queue.',400)
            if action=='compose':
                from .cycle_owners import freeze,KINDS as OWNER_KINDS
                records=p.get('outputs',[]);owners=p.get('owner_runs',[])
                if not isinstance(records,list) or not isinstance(owners,list) or len(records)>8 or len(owners)>8 or not records and not owners:raise Refusal('composition_limit','Choose up to eight exact records and eight existing runs; at least one result is required.',400)
                if owners and step not in OWNER_KINDS:raise Refusal('wrong_child','This stage accepts record editions only.',400)
                plan['outputs']=[record_ref(app,db,r,KINDS[step]) for r in records]
                allowed_owners=OWNER_KINDS.get(step,set())|({'illustration'} if step==10 else set())
                plan['owner_runs']=[freeze(app,db,r,allowed_owners) for r in owners]
                if step in {0,7}:
                    from .cycle_owners import outcome
                    if any(not outcome(app,db,r)['satisfied'] for r in plan['owner_runs']):
                        raise Refusal('snapshot_result_unavailable','Compose currently available source results; unfinished acquisition remains in its independent queue.',400)
                if len({(r['id'],r['revision']) for r in plan['outputs']})!=len(records) or len({r['id'] for r in plan['owner_runs']})!=len(owners):raise Refusal('duplicate_output','Each exact result may occur once within a stage.',400)
            if action == 'reuse':
                outputs = p.get('outputs', [])
                if not isinstance(outputs, list) or not 1 <= len(outputs) <= 8:raise Refusal('output_limit', 'Choose 1–8 exact outputs for a stage.', 400)
                plan['outputs'] = [record_ref(app, db, r, KINDS[step]) for r in outputs]
                if len({(r['id'], r['revision']) for r in plan['outputs']}) != len(outputs):raise Refusal('duplicate_output', 'An output occurs twice.', 400)
            if action == 'card_queue':
                plan['completion'] = p.get('completion', 'prepared')
                if plan['completion'] not in {'prepared', 'owner_registered'}:
                    raise Refusal('invalid_completion', 'Choose queue preparation or artwork/custody readback as the stage criterion.', 400)
                if 'set_from_stage' in p:
                    if p['set_from_stage'] != 9 or selected.get(9, {}).get('action') != 'lore_cards' or p.get('set_id'):
                        raise Refusal('invalid_set_dependency', 'Choose the Card set co-produced by Narrative stage 9, or an existing set.', 400)
                    plan['set_from_stage'] = 9
                    plan['depends_on'] = sorted(set(dependencies+[9]))
                else:
                    pinned = record_ref(app, db, {'id': p.get('set_id'), 'revision': p.get('set_revision')}, {'card_set'})
                    plan.update(set_id=pinned['id'], set_revision=pinned['revision'], set_digest=pinned['digest'])
                plan['model'] = required_text(p, 'model', 200)
                settings = p.get('settings', {})
                if not isinstance(settings, dict) or len(encoded(settings).encode()) > 8000:raise Refusal('invalid_settings', 'Use bounded model settings.', 400)
                plan['settings'] = settings
            if action == 'capture_current':
                from .cycle_execution import freeze_current
                plan['execution'] = freeze_current(app, p.get('request',{}))
            if action == 'execute':
                from .cycle_execution import freeze
                plan['execution'] = freeze(app, db, step, p.get('request'))
            if action == 'native':plan['reason'] = 'Native execution is not connected to this cycle. Existing owner pauses, deadlines and delivery controls remain unchanged.'
            normalized.append(plan)
        if all(p.get('action') == 'not_requested' for p in plans):raise Refusal('empty_cycle', 'Choose at least one action.', 400)
        from .pipeline_lanes import read as read_lanes
        manifest = {'kind': 'dream_cycle', 'schema': 'hapa.dreamer.cycle.v1', 'deadline': payload.get('deadline'),
            'pipeline_policy': 'independent-snapshot-v1', 'input_snapshot_at': now(),
            'pipeline_snapshot': read_lanes(app),
            'sources': frozen, 'source_refs': refs, 'goals': pinned_goals, 'stages': normalized,
            'execution_budget_seconds': 5, 'estimated_unit_seconds': .5, 'commit_reserve_seconds': 1,
            'cleanup_reserve_seconds': .25, 'max_outputs_per_unit': 16 if any(p['action']=='compose' for p in normalized) else 8, 'native_dispatch': any(p['action'] in {'execute','capture_current'} for p in normalized),
            'scope': ('Connected native requests and local stage work. Each request retains its frozen scope; whole-source continuation is separate. Authored stages require an agent/operator.' if any(p['action'] in {'execute','capture_current'} for p in normalized) else 'Finite local composition. Authored inputs require an agent/operator; no autonomous semantic model execution.')}
        if payload.get('media_review') is not None:
            from .media_review import freeze_cultivation
            manifest['media_review']=freeze_cultivation(app,db,payload['media_review'],refs)
        if len(encoded(manifest).encode()) > 32768:raise Refusal('manifest_limit', 'Reduce the frozen cycle selection.', 413)
        rid = 'cycle:'+digest([key, payload])[:24];at = now()
        initial = 'waiting_for_owner' if all(p['action'] in {'native','not_requested'} for p in normalized) else 'prepared'
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)', (rid, initial, purpose, encoded(manifest), at, at, None))
        for index, plan in enumerate(normalized):
            status = 'not_requested' if plan['action'] == 'not_requested' else 'held' if plan['action'] == 'native' else 'pending'
            result = {'attempts': 0, 'outputs': [], 'input_digest': digest(plan), 'action': plan['action']}
            if plan.get('reason'):result['reason'] = plan['reason']
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)', (rid, f'{index:02d}', str(plan['step']), status, encoded(result), at))
        app.store.event(db, 'cycle.prepared', {'run_id': rid, 'deadline': payload.get('deadline'), 'manifest_digest': digest(manifest)}, key)
        return {'ok': True, 'run_id': rid, 'state': initial, 'native_dispatch': manifest['native_dispatch']}
    return app.store.mutation(key, payload, save)


def context_record(app, db, run, current_units, event_key):
    dispositions = []
    outputs = []
    targets = []
    for u in current_units:
        if u['stage'] == '6':
            # Earlier reports remain editions, not recursively nested inputs.
            u = {**u, 'result': {**u['result'], 'outputs': [], 'reason': None}}
        plan = next(p for p in run['manifest']['stages'] if str(p['step']) == u['stage'])
        from .cycle_owners import stage_outcome
        owner = stage_outcome(app, db, plan, u)
        dispositions.append({'step': plan['step'], 'name': plan['name'], 'action': plan['action'],
            'state': 'being_compiled' if plan['step'] == 6 else 'no_progress' if u['status']=='held' and u['result'].get('no_progress') else u['status'],
            'outputs': u['result'].get('outputs', []), 'reason': u['result'].get('reason'),
            **({'narrative_proposals':u['result']['narrative_proposals']} if u['result'].get('narrative_proposals') else {}),
            **({'owner_progress': owner} if owner else {}),
            **({'destinations':u['result']['destinations']} if u['result'].get('destinations') else {}),
            **({'attention_receipt':{'run_id':run['id'],'fingerprint':u['result']['attention']['fingerprint'],'remaining':sum(i['state'] not in {'recorded_done','scope_boundary'} for i in u['result']['attention']['items']),'changes':len(u['result']['attention']['changes'])}} if u['result'].get('attention') else {})})
        outputs.extend(o for o in u['result'].get('outputs', []) if o['type'] == 'record')
        targets.extend({**o,'kind':o['type']} for o in u['result'].get('outputs',[]) if o['type'] in {'record','run'})
        if owner:
            for member in owner.get('members',[owner]):
                if member.get('run'):targets.append({**member['run'], 'kind': 'run'})
                if member.get('dossier'):targets.append({**member['dossier'], 'kind': 'record'})
    # These are routing indexes, not another copy of every stage commitment.
    # Stage receipts retain full fingerprints and every meaningful occurrence.
    outputs=list({(r['id'],r['revision']):{'id':r['id'],'revision':r['revision']} for r in outputs}.values())
    targets=list({(r['kind'],r['id'],r.get('revision')):{k:r[k] for k in ('kind','id','revision','manifest_digest') if k in r} for r in targets}.values())
    unfinished = [int(u['stage']) for u in current_units if u['stage'] != '6' and u['status'] not in {'accepted', 'not_requested'}]
    packet = {'schema': 'hapa.dreamer.cycle-context.v1', 'cycle_id': run['id'], 'purpose': run['purpose'],
        'report_state': 'partial' if unfinished else 'complete_for_scope', 'unfinished_steps': unfinished,
        'reference_catalog':'Deduplicated routing indexes. Exact commitments and ordered occurrences remain in the stage receipts.',
        'generated_at': now(), 'stages': dispositions, 'sources': run['manifest']['sources'],
        'goals': run['manifest']['goals'], 'outputs': outputs, 'targets': targets,
        'text': ('Partial update; unfinished work remains. ' if unfinished else 'Completed selected cycle actions. ')+run['purpose']+'. '+str(sum(u['status']=='accepted' for u in current_units if u['stage']!='6'))+' local actions committed; '+str(sum(u['status']=='held' for u in current_units))+' requested stages held. Follow exact output editions below. Reused outputs are not newly generated work.',
        'next_action': 'Resolve remaining stage work within current authority. Native holds require a qualified owner route; this packet does not resume them.'}
    additions=[batch for u in current_units for batch in u['result'].get('input_batches',[])]
    packet['added_reading_batches']=[{'id': b['id'], 'step': int(u['stage']),
        'digest': digest(b), 'source_count': len(b['source_refs']),
        'route': '/v1/dreamer/agent-work?run_id='+run['id']+'&step='+u['stage']}
        for u in current_units for b in u['result'].get('input_batches', [])]
    packet['reading_detail']='Exact batch scope, sources, goals and dates remain in the linked saved stage packets; this report indexes them without copying each batch.'
    if run['manifest'].get('media_review'):packet['media_review']=run['manifest']['media_review']
    from .cultivation import narrative_state
    state=narrative_state(app,db,current_units)
    if state:
        state['meaning']='Saved local reviews when this context was compiled. Later review decisions do not rewrite this snapshot; local acceptance is separate from fidelity and canon.'
        packet['narrative_review_snapshot']=state
    from .cycle_context_parts import compact
    refs = list(dict.fromkeys(run['manifest']['source_refs']+[ref for batch in additions for ref in batch['source_refs']]))
    packet, refs = compact(app, db, packet, refs, event_key)
    report_id = 'context:' + digest(['cycle-report', run['id'], event_key])[:24]
    return app.save_record({'id': report_id,
        'kind': 'context', 'title': 'Cycle handoff · '+run['purpose'][:450],
        'source_refs': refs, 'body': packet}, event_key, _db=db)


def advance(app, payload, key, _db=None):
    from .dream_hold import require_released
    require_released(app)
    if _db is None and payload.get('step') == 11:
        with app.store.connect() as db:
            run = row(db, payload.get('run_id'))
            dashboard = any(p['step']==11 and p['action']=='dashboard' for p in run['manifest']['stages'])
        if dashboard:
            from .cycle_destinations import advance as reconcile_destinations
            return reconcile_destinations(app,payload,key)
    rid = required_text(payload, 'run_id', 160);budget = payload.get('lease_seconds', 5)
    if type(budget) not in {int, float} or not 0 < budget <= 5:raise Refusal('invalid_lease', 'Choose an execution window up to five seconds.', 400)
    started = time.monotonic()
    def step(db):
        run = row(db, rid);m = run['manifest'];us = units(db, rid)
        if run['status'] == 'completed_for_scope':return {'ok': True, 'run_id': rid, 'state': run['status'], 'reused': True}
        if run['status'] in TERMINAL or run['status'] == 'paused':raise Refusal('cycle_not_active', 'This cycle is '+run['status']+'.')
        if m.get('deadline') is not None and time.time() >= parse_deadline(m['deadline']):
            db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?', ('deadline_expired', now(), 'Absolute cycle deadline expired', rid))
            app.store.event(db, 'cycle.deadline_expired', {'run_id': rid}, key)
            return {'ok': False, 'run_id': rid, 'state': 'deadline_expired', 'admitted': False}
        required = m['estimated_unit_seconds']+m['commit_reserve_seconds']+m['cleanup_reserve_seconds']
        if min(budget-(time.monotonic()-started), (parse_deadline(m['deadline'])-time.time() if m.get('deadline') else float('inf'))) < required:
            raise Refusal('lease_insufficient', 'No unit admitted: work plus commit reserve does not fit.')
        requested = payload.get('step')
        if requested is not None and (type(requested) is not int or requested not in range(12)):raise Refusal('invalid_stage', 'Use a numbered stage.', 400)
        # Reconciliation accompanies the requested work; it must not consume an
        # authoring payload or force humans to perform an extra bookkeeping click.
        permission(app, db, m, us)
        auto = next((u for u in us if u['stage']=='8' and u['status']=='pending'), None)
        auto_plan = next(p for p in m['stages'] if p['step']==8)
        other_pending = any(u['stage']!='8' and u['status']=='pending' for u in us)
        if auto and auto_plan['action']=='reconcile' and requested!=8 and other_pending and dependencies_ready(auto_plan,us):
            from .attention import snapshot
            receipt=snapshot(app,db)
            result={**auto['result'],'attention':receipt,'attempts':auto['result']['attempts']+1,
                    'outputs':[],'output_digest':digest([]),'origin':'reconciled',
                    'reason':'Owning tasks reconciled; remaining work stays open.',
                    'accepted_meaning':'Task-state reconciliation, not whole-source completion.'}
            db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('accepted',encoded(result),now(),rid,auto['id']))
            app.store.event(db,'cycle.attention_reconciled',{'run_id':rid,'step':8,'fingerprint':receipt['fingerprint'],'changes':receipt['changes']},key+':attention')
            us=units(db,rid)
            # Recheck only when reconciliation changed the state inspected above.
            # Otherwise the same transaction already checked this exact state.
            permission(app, db, m, us)
        candidates = [u for u in us if (u['status'] == 'pending' or requested is not None and u['status'] == 'held' and u['result'].get('owner_progress')) and (requested is None or int(u['stage']) == requested)]
        chosen = None
        for u in candidates:
            plan = next(p for p in m['stages'] if str(p['step']) == u['stage'])
            if dependencies_ready(plan, us):chosen = u;break
        if chosen is None:raise Refusal('no_eligible_stage', 'No pending stage is ready. Inspect dependencies and held native actions.')
        n = int(chosen['stage']);plan = next(p for p in m['stages'] if p['step'] == n)
        from .agent_work import context as author_context
        m = author_context(m, chosen)
        if plan['action'] in {'execute','capture_current'}:
            raise Refusal('coordinator_required', 'Use Start/Continue in the existing Dreamer service for native execution.')
        if _db is None and chosen['result'].get('agent_work',{}).get('state')=='claimed':
            raise Refusal('agent_work_owned','Submit through the named agent work claim or release it first.')
        action = plan['action'];out = [];origin = 'generated';details = {};unit_state = 'accepted'
        if action == 'reuse':out = [record_ref(app, db, r, KINDS[n]) for r in plan['outputs']];origin = 'reused'
        elif action=='compose':
            out=[record_ref(app,db,r,KINDS[n]) for r in plan['outputs']]+plan['owner_runs'];origin='reused'
        elif action == 'author' and payload.get('outputs') is not None:
            refs=payload['outputs']
            if payload.get('records') or not isinstance(refs,list) or not 1<=len(refs)<=8:raise Refusal('invalid_output','Link 1–8 exact editions or submit authored records, not both.',400)
            out=[record_ref(app,db,r,KINDS[n]) for r in refs];origin='reused'
            if len({(r['id'],r['revision']) for r in out})!=len(out):raise Refusal('duplicate_output','An output occurs twice.',400)
        elif action == 'author':
            records = payload.get('records', [])
            if not isinstance(records, list) or not 1 <= len(records) <= 8:raise Refusal('stage_input_required', 'Submit 1–8 authored records through this stage; no model was dispatched.', 400)
            for i, record in enumerate(records):
                if not isinstance(record, dict) or record.get('kind') not in KINDS[n]:raise Refusal('invalid_output_kind', 'Record kind does not belong to this stage.', 400)
                admitted=set(m['source_refs'])
                # An amendment retains its own exact prior citations without
                # reattaching the entire history as a new reading batch.
                if record.get('id') and type(record.get('expected_revision')) is int and record['expected_revision']>0:
                    prior=db.execute('SELECT source_refs,kind FROM records WHERE id=? AND revision=?',(record['id'],record['expected_revision'])).fetchone()
                    if prior and prior['kind']==record['kind']:
                        app.permitted_record(db,record['id'],record['expected_revision'])
                        admitted.update(json.loads(prior['source_refs']))
                if not set(record.get('source_refs', [])) <= admitted:raise Refusal('evidence_outside_scope', 'New authored citations must come from the current cycle input; retained citations must belong to this exact preceding edition.', 400)
                batch_number=len(chosen['result'].get('completed_batches',[]))
                result = app.save_record(record, rid+':'+chosen['id']+':record:'+str(i)+((':batch:'+str(batch_number)) if batch_number else ''), _db=db)
                out.append(record_ref(app, db, result, KINDS[n]))
        elif action == 'mine':
            from .mining import produce
            out, details = produce(app, db, run, payload.get('mining'), rid+':'+chosen['id']+':mining')
            origin = 'agent_assisted'
        elif action == 'lore_cards' and chosen['result'].get('narrative_phase')=='awaiting_proposals':
            from .cultivation import narrative_proposals
            out,details=narrative_proposals(app,db,payload.get('narrative_proposals'),chosen['result']['outputs'],m['source_refs'])
            origin='linked_narrative_proposals'
        elif action == 'lore_cards':
            from .cultivation import produce
            bundle = payload.get('bundle')
            if any(p['action'] == 'mine' for p in m['stages']):
                from .mining import reviewed
                if not isinstance(bundle, dict):raise Refusal('mining_review_required', 'Submit the reviewed mining result with Lore and Cards.', 400)
                ref, accepted = reviewed(app, db, bundle.get('mining_review'), rid)
                concepts = {c['concept_id'] for c in accepted}
                cards = bundle.get('cards')
                if not isinstance(cards, list) or any(not isinstance(c, dict) for c in cards):
                    raise Refusal('invalid_candidate', 'Submit a structured list of considered Cards.', 400)
                for candidate in cards:
                    design = candidate.get('design')
                    if design is None:
                        linked = record_ref(app, db, candidate.get('record'), {'card_design'})
                        design = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (linked['id'], linked['revision'])).fetchone())['body']
                    if not isinstance(design, dict):raise Refusal('invalid_design', 'Supply a structured Card design.', 400)
                    if design.get('concept_id') not in concepts:raise Refusal('unreviewed_mining_concept', 'Only accepted mined concepts enter this cycle’s Card set.', 400)
                if bundle.get('narrative_record') is not None:
                    lore=record_ref(app,db,bundle['narrative_record'],{'narrative_entry'})
                    body=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(lore['id'],lore['revision'])).fetchone())['body']
                    if body.get('mining_review')!=ref or body.get('mining_concepts')!=sorted(concepts):
                        raise Refusal('mining_lineage_required','The selected Lore must retain this exact mined review and accepted concepts.',400)
                else:
                    narrative = bundle.get('narrative', {})
                    bundle = {**bundle, 'narrative': {**narrative, 'body': {**narrative.get('body', {}),
                        'mining_review': ref, 'mining_concepts': sorted(concepts),
                        'targets': [*narrative.get('body', {}).get('targets', []), {**ref, 'kind':'record'}]}}}
            out, details = produce(app, db, bundle, m['source_refs'], rid+':'+chosen['id'],plan.get('maintain_narrative',False))
            if plan.get('maintain_narrative'):
                details['narrative_phase']='awaiting_proposals';unit_state='pending'
            origin = 'authored'
        elif action == 'card_queue':
            queue_plan = dict(plan)
            if 'set_from_stage' in plan:
                prior = next(u for u in us if u['stage'] == str(plan['set_from_stage']))
                sets = [o for o in prior['result']['outputs'] if o.get('kind') == 'card_set']
                if sets:
                    queue_plan.update(set_id=sets[0]['id'], set_revision=sets[0]['revision'])
                else:
                    details['reason'] = 'No Card candidates: '+prior['result']['no_candidate_reason']
                    details['disposition'] = 'no_candidate'
            if 'set_id' in queue_plan:
                out = chosen['result'].get('outputs', [])
                if not out:
                    result = app.prepare_card_run({k: queue_plan[k] for k in ['set_id', 'set_revision', 'model', 'settings']}, rid+':'+chosen['id']+':cards', _db=db)
                    child = unpack(db.execute('SELECT * FROM runs WHERE id=?', (result['run_id'],)).fetchone())
                    out = [{'type': 'run', 'id': child['id'], 'kind': 'illustration', 'manifest_digest': digest(child['manifest']), 'scope': 'Prepared queue; no generation or native custody delivery'}]
        elif action == 'owner_run':out = [plan['owner_run']];origin = 'linked_owner'
        elif action == 'context':out = [record_ref(app, db, context_record(app, db, run, us, key+':context'))]
        elif action == 'dashboard':
            from .cycle_destinations import snapshot
            details['destinations'] = snapshot(app,db,run,us)
            if not details['destinations']['satisfied']: unit_state='held'
            details['reason'] = 'Saved output editions and owner readbacks reconciled; see destination details.'
            out = [{'type': 'projection', 'id': rid, 'route': '/v1/dreamer/runs/detail?id='+rid, 'scope': 'Cycle stages, outputs and retained history are projected from the shared run store.'}]
        if n==8:
            from .attention import snapshot
            details['attention']=snapshot(app,db)
            details['reason']='Attention reconciled against exact owner tasks; remaining work is not marked complete.'
        if action in {'owner_run','compose'} or action == 'card_queue' and out:
            from .cycle_owners import outcome, outcome_digest, composition_outcome
            owner = composition_outcome(app,db,plan) if action=='compose' else outcome(app, db, out[0]);details['owner_progress'] = owner
            if action in {'owner_run','compose'} or plan.get('completion') == 'owner_registered':
                unit_state = 'accepted' if owner['satisfied'] else 'held'
                details['reason'] = owner['reason']
            prior=chosen['result'].get('owner_progress')
            unchanged=unit_state=='held' and prior and outcome_digest(prior)==outcome_digest(owner)
            if unchanged and chosen['result'].get('no_progress'):
                raise Refusal('owner_outcome_unchanged','No new owner receipt or control state. Inspect the linked owner; no observation, attempt or output was appended.')
            details['no_progress']=bool(unchanged)
            if unchanged:details['reason']='No new owner receipt or control state since the previous observation. Accepted outputs are retained; no native work was dispatched.'
            if chosen['result']['attempts'] >= 64:raise Refusal('cycle_observation_limit', 'This stage has 64 saved observations. Inspect the existing owner run; no automatic new cycle or allocation was created.')
        if action == 'author':
            finish=payload.get('finish_stage',not bool(chosen['result'].get('input_batches')))
            if type(finish) is not bool:raise Refusal('invalid_stage_completion','Explicitly choose whether this author stage is complete.',400)
            remaining=payload.get('remaining_work','')
            if not finish:remaining=required_text(payload,'remaining_work',4000);unit_state='pending'
            input_complete=payload.get('finish_input',finish)
            if type(input_complete) is not bool:raise Refusal('invalid_input_completion','Explicitly choose whether this input batch is fully worked.',400)
            if finish and not input_complete:raise Refusal('input_unfinished','An author stage cannot finish with its selected input unfinished.',400)
            from .agent_work import active_input
            batch={'input_batch':(active_input(chosen) or {}).get('id'),
                   'outputs':out,'input_complete':input_complete,'finished_stage':finish,'remaining_work':remaining,'at':now()}
            details['completed_batches']=[*chosen['result'].get('completed_batches',[]),batch]
            details['remaining_work']=remaining
            out=list({(r['id'],r.get('revision')):r for r in chosen['result'].get('outputs',[])+out}.values())
        elapsed = time.monotonic()-started
        if min(budget-elapsed, (parse_deadline(m['deadline'])-time.time() if m.get('deadline') else float('inf'))) < m['commit_reserve_seconds']:
            raise Refusal('lease_exhausted', 'The unit reached its commit reserve; its writes and links were rolled back together.')
        at = now();result = {**chosen['result'], **details, 'attempts': chosen['result']['attempts']+1,
            'outputs': out, 'origin': origin, 'submission_digest': digest(payload), 'duration_seconds': round(elapsed, 6),
            'accepted_meaning': 'Selected local action committed, not full requirement or owner acceptance.'}
        result['output_digest'] = digest(out)
        if unit_state == 'accepted':
            # Historical failures stay in events/earlier reports, not in the
            # current success message after an explicitly repaired stage.
            for field in ('execution_error','execution_blocked','failure_scope'):
                result.pop(field, None)
            if 'reason' not in details:
                result.pop('reason', None)
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?', (unit_state, encoded(result), at, rid, chosen['id']))
        invalidate_context(db, rid, n)
        state = active_state(units(db, rid))
        reason='No new owner result; inspect linked work before advancing again' if state=='no_progress' else 'Requested native actions remain held' if state=='waiting_for_owner' else None
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?', (state, at, reason, rid))
        event_details={k:v for k,v in details.items() if k!='completed_batches'}
        if 'completed_batches' in details:
            event_details.update(completed_batch=details['completed_batches'][-1],completed_batch_count=len(details['completed_batches']))
        app.store.event(db, 'cycle.unit_accepted' if unit_state == 'accepted' else 'cycle.author_batch_saved' if action=='author' else 'cycle.narrative_proposed' if details.get('narrative_phase')=='awaiting_proposals' else 'cycle.no_progress' if details.get('no_progress') else 'cycle.owner_observed', {'run_id': rid, 'step': n, 'origin': origin, 'outputs': out, 'state': state, **event_details}, key)
        return {'ok': True, 'run_id': rid, 'state': state, 'accepted_step': n if unit_state == 'accepted' else None, 'observed_step': n, 'outputs': out, 'native_dispatch': m.get('native_dispatch',False)}
    return step(_db) if _db is not None else app.store.mutation(key, payload, step)


def control(app, payload, key):
    rid = required_text(payload, 'run_id', 160);action = payload.get('action')
    if action not in {'pause', 'resume', 'cancel', 'keep_open', 'retry_stage', 'update_author_stage'}:raise Refusal('invalid_control', 'Choose pause, resume, cancel, keep_open, retry_stage or update_author_stage.', 400)
    def change(db):
        run = row(db, rid);old = run['status']
        if action == 'update_author_stage':
            if old in TERMINAL or old == 'paused':raise Refusal('cycle_not_active','Update an authoring step only while its dream remains active.')
            reason=required_text(payload,'reason',2000)
            step=payload.get('step')
            if type(step) is not int:raise Refusal('invalid_stage','Choose the exact completed authoring step.',400)
            us=units(db,rid)
            unit=next((u for u in us if int(u['stage'])==step),None)
            plan=next((p for p in run['manifest']['stages'] if p['step']==step),None)
            if not unit or not plan or plan['action']!='author' or unit['status']!='accepted':
                raise Refusal('author_update_not_ready','Only a completed authoring step can be opened for an explicit update.',400)
            if unit['result'].get('agent_work',{}).get('state')=='claimed':raise Refusal('agent_work_owned','The current author must submit or release this step first.')
            permission(app,db,run['manifest'],us)
            at=now()
            update={'at':at,'reason':reason,'previous_accepted_at':unit['updated_at'],
                    'previous_output_digest':unit['result'].get('output_digest'),
                    'previous_attempts':unit['result'].get('attempts',0)}
            result={**unit['result'],'author_update':update,'reason':'Update requested: '+reason}
            db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('pending',encoded(result),at,rid,unit['id']))
            invalidate_context(db,rid,step)
            db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=NULL WHERE id=?',('running',at,rid))
            app.store.event(db,'cycle.author_update_requested',{'run_id':rid,'step':step,**update,
                'accepted_outputs_retained':True,'native_dispatch':False},key)
            return {'ok':True,'run_id':rid,'state':'running','step':step,
                    'accepted_outputs_retained':True,'native_dispatch':False}
        if action == 'retry_stage':
            if old in TERMINAL or old == 'paused':raise Refusal('cycle_not_active','A stopped cycle cannot retry a stage.')
            reason=required_text(payload,'reason',2000)
            step=payload.get('step')
            if type(step) is not int:raise Refusal('invalid_stage','Choose the exact failed stage.',400)
            us=units(db,rid);unit=next((u for u in us if int(u['stage'])==step),None)
            if not unit or unit['result'].get('failure_scope')!='stage':raise Refusal('stage_not_failed','Only an isolated failed stage can be explicitly retried.')
            permission(app,db,run['manifest'],us)
            result={**unit['result'],'failure_scope':None,'execution_blocked':False,
                    'execution_error':None,'reason':'Retry requested after repair: '+reason,
                    'retry_reason':reason,'retry_requested_at':now()}
            db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',('pending',encoded(result),now(),rid,unit['id']))
            invalidate_context(db,rid,step)
            db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',('running',now(),rid))
            app.store.event(db,'cycle.stage_retry_requested',{'run_id':rid,'step':step,'reason':reason,'native_intent_and_attempts_preserved':True},key)
            return {'ok':True,'run_id':rid,'state':'running','step':step,'native_dispatch':False}
        if action == 'keep_open':
            if old in {'completed_for_scope','cancelled'}:raise Refusal('terminal_cycle','Completed or cancelled work retains its final state.')
            m=run['manifest'];previous=m.get('deadline');m['original_deadline']=m.get('original_deadline',previous);m['deadline']=None
            state='paused' if old=='paused' else active_state(units(db,rid))
            db.execute('UPDATE runs SET manifest=?,status=?,updated_at=?,stop_reason=? WHERE id=?',(encoded(m),state,now(),run.get('stop_reason') if state=='paused' else None,rid))
            app.store.event(db,'cycle.kept_open',{'run_id':rid,'previous_deadline':previous,'from':old,'to':state,'reason':'Explicitly keep unfinished work open; per-action leases and native controls remain.'},key)
            return {'ok':True,'run_id':rid,'state':state,'accepted_outputs_retained':True}
        if old in TERMINAL:raise Refusal('terminal_cycle', 'Terminal cycles retain their outputs and cannot be resumed.')
        if action == 'resume' and old != 'paused':raise Refusal('not_paused', 'Resume applies only to an explicitly paused cycle.')
        if action == 'pause' and old == 'paused':raise Refusal('already_paused', 'The cycle is already paused.')
        if action == 'resume' and run['manifest'].get('deadline') and time.time() >= parse_deadline(run['manifest']['deadline']):raise Refusal('deadline_expired', 'Resume cannot renew the cycle deadline.')
        state = active_state(units(db,rid)) if action=='resume' else {'pause':'paused','cancel':'cancelled'}[action]
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?', (state, now(), 'Explicit '+action if action!='resume' else None, rid))
        app.store.event(db, 'cycle.'+action, {'run_id': rid, 'from': old, 'to': state}, key)
        return {'ok': True, 'run_id': rid, 'state': state, 'accepted_outputs_retained': True}
    return app.store.mutation(key, payload, change)
