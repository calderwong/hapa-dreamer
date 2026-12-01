"""Explicit cycle continuation; native children belong to the existing server.

No timers, threads, subprocesses, automatic retries or GUI launches here. Each
Continue performs at most one native action. Local commits can advance together.
An external action has a durable intent and a stable owner idempotency key before
it is called; a lost response reuses that intent, never allocates a new child.
"""
import json
import os
from . import cycle, cycle_owners
from .service import unpack, required_text
from .store import Refusal, digest, encoded, now

OWNER = 'cycle.execution.owner'


def freeze(app, db, step, request):
    if not isinstance(request, dict) or set(request) - {'run_id', 'preview_id', 'seconds','publish_reading','refresh_sources','continue_round'}:
        raise Refusal('invalid_execution', 'Choose an exact capture preview/run or media request.', 400)
    if step == 0:
        if 'continue_round' in request:raise Refusal('invalid_execution','Media population continuation belongs to step 7.',400)
        if bool(request.get('run_id')) == bool(request.get('preview_id')):
            raise Refusal('invalid_execution', 'Choose one capture preview or existing capture run.', 400)
        seconds = request.get('seconds', 600)
        if type(seconds) is not int or not 30 <= seconds <= 1800:
            raise Refusal('invalid_execution', 'Capture execution windows are 30–1800 seconds.', 400)
        kind = 'capture_execution' if request.get('run_id') else 'capture_preview'
    elif step == 7 and set(request) <= {'run_id','continue_round'} and 'run_id' in request:
        kind = 'media_ingest'
    else:
        raise Refusal('invalid_execution', 'Native dispatch supports capture at step 0 and media at step 7.', 400)
    if type(request.get('publish_reading',False)) is not bool:raise Refusal('invalid_execution','Choose whether to publish the reading edition.',400)
    rid = request.get('run_id') or request.get('preview_id')
    r = unpack(db.execute('SELECT * FROM runs WHERE id=?', (rid,)).fetchone())
    if not r or r['manifest'].get('kind') != kind:
        raise Refusal('invalid_execution', 'The selected run does not belong to this native action.', 400)
    if kind == 'capture_preview' and r['status'] != 'preview_observed':
        raise Refusal('capture_preview_required', 'Choose a successfully observed capture preview.')
    if type(request.get('continue_round',False)) is not bool:raise Refusal('invalid_execution','Choose whether to continue the saved population.',400)
    if type(request.get('refresh_sources',False)) is not bool:raise Refusal('invalid_execution','Choose whether to refresh registered sources.',400)
    frozen = {'refresh_sources':request.get('refresh_sources',False),'publish_reading':request.get('publish_reading',False),'request': {k:v for k,v in request.items() if k not in {'publish_reading','refresh_sources','continue_round'}}, 'input_id': rid, 'input_kind': kind,
              'input_digest': digest(r['manifest'])}
    if request.get('continue_round'):
        from .cycle_media import freeze as freeze_population
        frozen['media_population'] = freeze_population(app,r)
    return frozen


def freeze_current(app, request):
    from . import capture_plan
    if not isinstance(request,dict) or set(request)-{'source','seconds','publish_reading','refresh_sources'}:
        raise Refusal('invalid_execution','Choose a registered capture source and execution window.',400)
    source=request.get('source','turns-ledger');seconds=request.get('seconds',600)
    if not isinstance(source,str) or type(seconds) is not int or not 30<=seconds<=1800:
        raise Refusal('invalid_execution','Choose a registered source and 30–1800 second execution window.',400)
    if type(request.get('publish_reading',True)) is not bool:raise Refusal('invalid_execution','Choose whether to publish the reading edition.',400)
    if type(request.get('refresh_sources',True)) is not bool:raise Refusal('invalid_execution','Choose whether to refresh registered sources.',400)
    owner=capture_plan.configuration(app,source)
    return {'source':source,'seconds':seconds,'owner_digest':digest(owner),'refresh_sources':request.get('refresh_sources',True),'publish_reading':request.get('publish_reading',True)}


def check_input(db, plan):
    ref = plan['execution']
    r = unpack(db.execute('SELECT * FROM runs WHERE id=?', (ref['input_id'],)).fetchone())
    if not r or digest(r['manifest']) != ref['input_digest']:
        raise Refusal('execution_input_changed', 'The exact native input changed; reconcile it before execution.')


class Coordinator:
    def __init__(self, app, capture, artwork):
        self.app, self.capture, self.artwork = app, capture, artwork

    def claim(self, rid):
        def save(db):
            r = cycle.row(db, rid)
            if r['status'] in cycle.TERMINAL or r['status'] == 'paused':
                raise Refusal('cycle_not_active', 'This cycle is ' + r['status'] + '.')
            old = db.execute('SELECT value FROM meta WHERE key=?', (OWNER,)).fetchone()
            if old and old[0] != rid:
                other = cycle.row(db, old[0])
                if other['status'] not in cycle.TERMINAL:
                    raise Refusal('cycle_already_owned', 'Continue or cancel the existing supervised cycle: ' + old[0])
            db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)', (OWNER, rid))
            return {'ok': True}
        # Not a replayable request: ownership is checked on every explicit call.
        with self.app.store.connect(write=True) as db:
            db.execute('BEGIN IMMEDIATE')
            self.app.store.admit_storage(db)
            save(db)
            db.commit()

    def continue_run(self, payload, key):
        from .dream_hold import require_released
        require_released(self.app)
        if os.environ.get('HAPA_DREAMER_ROLE'):
            raise Refusal('worker_recursion', 'A worker cannot coordinate another dream.')
        if set(payload) != {'run_id'}:
            raise Refusal('invalid_execution', 'Continue takes one cycle run ID.', 400)
        rid = required_text(payload, 'run_id', 160)
        # Same request returns its response; it must not advance another stage.
        request = {'operation': 'cycle_continue', **payload}
        with self.app.store.connect() as db:
            old = db.execute('SELECT input_digest,response FROM requests WHERE id=?', (key,)).fetchone()
            if old:
                if old[0] != digest(request):
                    raise Refusal('request_key_conflict', 'Key belongs to another continuation.')
                return json.loads(old[1])
        self.claim(rid)
        with self.app.store.connect() as db:
            current_digest = digest(cycle.units(db, rid))
        admitted = self.app.store.mutation(key + ':admit', request,
            lambda db: {'units_digest': current_digest})
        if admitted['units_digest'] != current_digest:
            # An interrupted request already changed durable state. Read it back;
            # never spend another native action under the same request key.
            response = {'ok': True, 'run_id': rid, 'state': self.app.run(rid)['status'],
                        'recovered': True, 'reason': 'Prior continuation changed saved state; inspect it before a new continuation.'}
            return self.app.store.mutation(key, request, lambda db: response)
        progressed = []
        # Bounded traversal of the twelve stages. No native action repeats here.
        for _ in range(12):
            with self.app.store.connect() as db:
                run = cycle.row(db, rid); us = cycle.units(db, rid)
                cycle.permission(self.app, db, run['manifest'], us)
                if run['status'] in cycle.TERMINAL or run['status'] == 'paused':
                    response = {'state': run['status']}; break
                candidate = None
                waiting = []
                for p in run['manifest']['stages']:
                    u = next(x for x in us if x['stage'] == str(p['step']))
                    if u['status'] not in {'pending', 'held'} or not cycle.dependencies_ready(p, us):
                        continue
                    if p['action'] in {'dashboard','context'} and any(x['status']=='pending' and x['stage'] not in {'11','6'} for x in us):
                        # Coalesce automatic reports. Explicit cycle.advance
                        # still permits a requested partial handoff.
                        waiting.append(p['step']); continue
                    if u['result'].get('failure_scope') == 'stage':
                        waiting.append(p['step']); continue
                    if u['result'].get('execution_blocked'):
                        child=u['result'].get('child_id')
                        if not child or not cycle_owners.outcome(self.app,db,{'id':child})['satisfied']:
                            waiting.append(p['step']); continue
                    if u['result'].get('media_backlog',{}).get('state')=='eligible_complete':
                        from .cycle_media_backlog import load, acquisition_complete
                        backlog = u['result']['media_backlog']
                        if not acquisition_complete(db, backlog, load(self.app, db, backlog)):
                            waiting.append(p['step']); continue
                    if not u['result'].get('media_backlog') and p.get('execution',{}).get('media_population') and u['result'].get('media_population',{}).get('state')=='complete':
                        waiting.append(p['step']); continue
                    if p['action']=='dashboard' and u['status']=='held':
                        from .cycle_destinations import inventory
                        prior=u['result'].get('destinations',{})
                        if prior.get('basis')==inventory(self.app,db,run,us)['basis']:
                            waiting.append(p['step']); continue
                    if p['action'] in {'author', 'mine', 'lore_cards'}:
                        waiting.append(p['step']); continue
                    if p['action'] == 'native':
                        continue
                    candidate = (p, u); break
            if candidate is None:
                response = {'state': 'waiting_for_agent' if waiting else run['status'],
                            'waiting_steps': waiting, 'reason': 'Supply stage work or resolve the exact held dependency; accepted results are retained.'}
                break
            plan, unit = candidate
            if plan['action'] in {'execute','capture_current'}:
                raise Refusal('independent_queue_required','This legacy cycle cannot dispatch acquisition. Use its existing native owner independently and prepare a new snapshot dream.',400)
            if plan['action'] in {'execute','capture_current'}:
                try:
                    response = self.current_capture(run,plan,unit) if plan['action']=='capture_current' else self.native(run, plan, unit)
                except Refusal as exc:
                    response = {'state': 'held', 'step': plan['step'], 'error': exc.code, 'reason': str(exc)}
                if response.get('state') == 'held':
                    response = self.hold_stage(rid, plan, unit, response, key)
                if response.get('accepted_step') is not None:
                    progressed.append(response['accepted_step'])
                break
            try:
                result = cycle.advance(self.app, {'run_id': rid, 'step': plan['step']},
                                       'coordinator-local:' + digest([rid, unit['id'], unit['result'],
                                           digest(us) if plan['action'] == 'context' else None]))
            except Refusal as exc:
                response = {'state': 'held', 'step': plan['step'], 'error': exc.code, 'reason': str(exc)}
                response = self.hold_stage(rid, plan, unit, response, key)
                break
            if result.get('accepted_step') is not None:
                progressed.append(result['accepted_step'])
            else:
                response = result; break
        else:
            response = {'state': self.app.run(rid)['status']}
        result = {'ok': True, 'run_id': rid, 'progressed_steps': progressed, **response}
        return self.app.store.mutation(key, request, lambda db: result)

    def hold_stage(self, rid, plan, unit, response, key):
        # The rejected/ambiguous native intent remains untouched. A subsequent
        # tick can do independent work, but cannot replay this failed stage.
        changes = {'failure_scope': 'stage', 'execution_blocked': True,
                   'reason': response.get('reason', 'Stage needs review.'),
                   'execution_error': response.get('error'),
                   'failure_request': key}
        self.save_native(rid, unit['id'], changes, key + ':stage-held')
        return {**response, 'step': plan['step'], 'failure_scope': 'stage'}

    def current_capture(self, run, plan, unit):
        from . import capture_plan
        config=plan['execution'];rid=run['id']
        current_owner=capture_plan.configuration(self.app,config['source'])
        if digest(current_owner)!=config['owner_digest']:
            # A repaired, completed capture can publish through reviewed current
            # code. Keep its original manifest and target; never recapture it or
            # silently accept a different source/database after a code repair.
            from .capture_execution import load,unit as capture_unit
            child_id=unit['result'].get('child_id')
            with self.app.store.connect() as db:
                child=load(db,child_id) if child_id else None
                receipt=capture_unit(db,child_id).get('receipt',{}) if child else {}
            if (not child or receipt.get('latest',{}).get('status')!='complete' or
                any(current_owner[k]!=child['owner'][k] for k in ('root','database','database_identity','native_source'))):
                raise Refusal('capture_owner_changed','The capture owner changed since this dream was prepared.')
        preview_id=unit['result'].get('capture_preview')
        if not preview_id:
            # Stable key freezes this dream's target once. It never re-plans on a
            # timeout, repeated Continue or a later source arrival.
            preview=capture_plan.preview(self.app,{'source':config['source']},'cycle-preview:'+digest([rid,unit['id']]))
            if not preview['ok']:
                self.save_native(rid,unit['id'],{'capture_preview_error':preview['run_id'],
                    'reason':preview['manifest']['error']['message'],'execution_error':preview['manifest']['error']['code']},
                    'cycle-preview-failed:'+digest([rid,unit['id']]))
                return {'state':'held','step':0,'error':preview['manifest']['error']['code'],
                        'reason':preview['manifest']['error']['message'],'preview_id':preview['run_id']}
            self.save_native(rid,unit['id'],{'capture_preview':preview['run_id'],
                'target_inventory':preview['manifest']['inventory'],
                'reason':'Current registered inventory frozen; Continue will execute this same scope.'},
                'cycle-preview-bound:'+digest([rid,unit['id']]))
            return {'state':'capture_planned','step':0,'preview_id':preview['run_id'],
                    'inventory':preview['manifest']['inventory']}
        with self.app.store.connect() as db:
            execution=freeze(self.app,db,0,{'preview_id':preview_id,'seconds':config['seconds'],'publish_reading':config.get('publish_reading',False),'refresh_sources':config.get('refresh_sources',False)})
        return self.native(run,{**plan,'execution':execution},unit)

    def save_native(self, rid, uid, changes, event_key, accepted=False):
        def save(db):
            r = cycle.row(db, rid); us = cycle.units(db, rid)
            u = next(x for x in us if x['id'] == uid)
            result = {**u['result'], **changes}
            status = 'accepted' if accepted else 'held'
            db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',
                       (status, encoded(result), now(), rid, uid))
            cycle.invalidate_context(db, rid, u['stage'], destinations=accepted)
            if r['status'] not in cycle.TERMINAL and r['status'] != 'paused':
                db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',
                           (cycle.active_state(cycle.units(db, rid)), now(), None if accepted else result.get('reason'), rid))
            self.app.store.event(db, 'cycle.execution_result', {'run_id': rid, 'step': int(u['stage']), **changes}, event_key)
            return {'ok': True}
        return self.app.store.mutation(event_key, changes, save)

    def native(self, run, plan, unit):
        rid = run['id']; result = unit['result']; request = plan['execution']['request']
        with self.app.store.connect() as db:
            check_input(db, plan)
            child_id = result.get('child_id') or request.get('run_id')
            child = unpack(db.execute('SELECT * FROM runs WHERE id=?', (child_id,)).fetchone()) if child_id else None
            if child:
                if plan['step']==0:
                    from .capture_execution import unit as capture_unit
                    receipt=capture_unit(db,child_id).get('receipt') or {}
                    if (receipt.get('latest') or {}).get('status')=='complete_with_gaps':
                        changes={'child_id':child_id,'execution_blocked':True,'pending_execution':None,
                            'reason':'Native capture finished with gaps: '+str(receipt.get('file_states',{}))+'. Accepted captures are retained. Resolve the named native issues; this stage remains incomplete.',
                            'capture_issues':receipt.get('issues',[])}
                        self.save_native(rid,unit['id'],changes,'cycle-capture-gaps:'+digest([rid,unit['id'],changes]))
                        return {'state':'held','step':0,**changes}
                owner = cycle_owners.capture_with_reading(self.app, db, {'id': child_id},plan['execution'].get('refresh_sources',False)) if plan['step']==0 and plan['execution'].get('publish_reading') else cycle_owners.outcome(self.app, db, {'id': child_id})
                if owner['satisfied'] and not plan['execution'].get('media_population') and not result.get('media_backlog'):
                    changes = {'child_id': child_id, 'outputs': [owner['run']], 'owner_progress': owner,
                               'pending_execution': None, 'reason': owner['reason'],
                               'origin': 'executed_owner' if result.get('launched_by_cycle') else 'reused_owner'}
                    self.save_native(rid, unit['id'], changes, 'cycle-owner-complete:' + digest([rid, unit['id'], owner['run']]), True)
                    return {'state': 'advanced', 'accepted_step': plan['step'], 'child_id': child_id}
        pending = result.get('pending_execution')
        if pending:
            operation, args, owner_key = pending['operation'], pending['args'], pending['key']
        else:
            if plan['step'] == 0:
                if self.artwork.child:
                    return {'state': 'waiting_for_owner', 'reason': 'The existing artwork process owns execution.'}
                if self.capture.child:
                    if self.capture.context['run_id'] != child_id:
                        raise Refusal('capture_active', 'Another capture owns the native execution handle.')
                    return {'state': 'waiting_for_owner', 'child_id': child_id, 'reason': 'The same capture is still running; no new process was started.'}
                reading=None;sources=None;captured=False
                if child:
                    from .capture_execution import unit as capture_unit
                    with self.app.store.connect() as db:
                        sources=capture_unit(db,child_id).get('source_refresh');reading=capture_unit(db,child_id).get('reading');captured=cycle_owners.outcome(self.app,db,{'id':child_id})['satisfied']
                if child and plan['execution'].get('refresh_sources') and captured and not (sources and sources.get('state')=='observed' and (sources.get('receipt') or {}).get('status')=='complete'):
                    if sources and sources.get('reason') in {'operator_stopped','cycle_paused','cycle_cancelled'}:
                        return {'state':'held','child_id':child_id,'reason':'Source refresh was explicitly stopped; its completed checkpoints are preserved.'}
                    operation='sources_reconcile' if sources and sources['state'] in {'starting','running','awaiting_receipt'} else 'sources_refresh'
                    args={'run_id':child_id}
                elif child and plan['execution'].get('publish_reading') and captured:
                    if reading and reading.get('reason') in {'operator_stopped','cycle_paused','cycle_cancelled'}:
                        return {'state':'held','child_id':child_id,'reason':'Reading publication was explicitly stopped; its saved capture is retained.'}
                    operation='reading_reconcile' if reading and reading['state'] in {'starting','running','awaiting_receipt'} else 'reading_publish'
                    args={'run_id':child_id}
                elif child and child['status'] in {'starting', 'running', 'awaiting_receipt'}:
                    operation, args = 'capture_reconcile', {'run_id': child_id}
                elif child and child.get('stop_reason') in {'operator_stopped', 'cycle_paused', 'cycle_cancelled'}:
                    return {'state': 'held', 'child_id': child_id, 'reason': 'Capture was explicitly stopped. Resolve its native control before continuing.'}
                else:
                    operation = 'capture_start'
                    args = {'run_id': child_id, 'seconds': request.get('seconds', 600)} if child else request
            else:
                from .media_ingest import row
                with self.app.store.connect() as db:
                    child = row(db, child_id)
                    u = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (child_id,)).fetchone())['result']
                receipt = u.get('receipt') or {}
                population = result.get('media_population_revision') or plan['execution'].get('media_population')
                if result.get('media_backlog'):
                    from .cycle_media_backlog import next_action
                    next_ = next_action(self.app, run, unit)
                    if next_.get('complete'):
                        changes = {'reason': next_['reason'], 'media_backlog': next_['progress'],
                                   'failure_scope': None, 'execution_blocked': False,
                                   'execution_error': None, 'pending_execution': None}
                        self.save_native(rid, unit['id'], changes,
                                         'cycle-backlog-complete:'+digest([rid,changes]), True)
                        return {'state': 'advanced', 'accepted_step': 7, 'child_id': child_id}
                    if not next_.get('operation'):
                        changes = {'reason': next_['reason'], 'media_backlog': next_.get('progress',result['media_backlog'])}
                        self.save_native(rid,unit['id'],changes,'cycle-backlog-held:'+digest([rid,unit['id'],changes]))
                        return {'state':'held','child_id':child_id,**changes}
                    operation,args = next_['operation'],next_['args']
                elif population:
                    from .cycle_media import next_action
                    next_ = next_action(self.app, population, child, u)
                    if not next_.get('operation'):
                        changes = {'reason': next_['reason'], 'media_population': next_.get('progress',population)}
                        self.save_native(rid,unit['id'],changes,'cycle-media-held:'+digest([rid,unit['id'],changes]))
                        return {'state':'held','child_id':child_id,**changes}
                    operation,args = next_['operation'],next_['args']
                else:
                    operation,args = self.media_action(child,u,receipt,child_id)
                    if operation is None:return args
            serial = result.get('execution_actions', 0)
            # A failed action may be superseded after owner-side repair (capture
            # -> publication). Preserve any pending key, but give a genuinely
            # different operation its own identity instead of colliding with the
            # earlier rejected request at the same success count.
            owner_key = 'cycle-native:' + digest([rid, unit['id'], serial, operation, args])
            pending = {'operation': operation, 'args': args, 'key': owner_key}
            self.save_native(rid, unit['id'], {'pending_execution': pending, 'reason': 'Native action intent saved before dispatch.'}, owner_key + ':intent')
        try:
            if operation == 'capture_start':
                response = self.capture.start(args, owner_key)
            elif operation == 'capture_reconcile':
                response = self.capture.reconcile(args, owner_key)
            elif operation == 'sources_refresh':
                response = self.capture.refresh_sources(args, owner_key)
            elif operation == 'sources_reconcile':
                response = self.capture.sources_reconcile(args, owner_key)
            elif operation == 'reading_publish':
                response = self.capture.publish(args, owner_key)
            elif operation == 'reading_reconcile':
                response = self.capture.publication_reconcile(args, owner_key)
            elif operation == 'media_advance':
                from .media_ingest import advance
                response = advance(self.app, args, owner_key)
            elif operation == 'media_prepare':
                from .media_ingest import prepare
                response = prepare(self.app,args,owner_key)
            elif operation == 'backlog_checkpoint':
                from .cycle_media_backlog import checkpoint
                response = checkpoint(self.app,args,owner_key)
            else:
                raise Refusal('invalid_execution', 'Unsupported saved native operation.')
        except Refusal as exc:
            # A rejection is visible; preserve the same pending key for inspection.
            self.save_native(rid, unit['id'], {'reason': str(exc), 'execution_error': exc.code}, owner_key + ':refused:' + digest(exc.code))
            return {'state': 'held', 'step': plan['step'], 'error': exc.code, 'reason': str(exc)}
        child_id = response['run_id']
        with self.app.store.connect() as db:
            child = unpack(db.execute('SELECT * FROM runs WHERE id=?', (child_id,)).fetchone())
            ref = {'type': 'run', 'id': child_id, 'kind': child['manifest']['kind'], 'manifest_digest': digest(child['manifest'])}
        outputs = [ref]
        backlog_changes = {}
        if result.get('media_backlog'):
            backlog = response.get('backlog') or result['media_backlog']
            if operation == 'media_prepare': backlog = {**backlog,'active_child':child_id,'state':'running'}
            backlog_changes['media_backlog'] = backlog
            # Keep metadata outputs and the latest acquisition child here. All
            # completed acquisition batches have compact durable entries in the
            # backlog, avoiding a quadratic copy of every receipt per poll.
            outputs = [x for x in result.get('outputs',[]) if x['id'] != result['media_backlog'].get('active_child') and x['id'] != child_id]+[ref]
            if operation == 'backlog_checkpoint': outputs = [x for x in outputs if x['id'] != child_id]
        elif plan['execution'].get('media_population'):
            outputs = [x for x in result.get('outputs',[]) if x['id']!=child_id]+[ref]
            first = plan['execution']['input_id']
            if not any(x['id']==first for x in outputs):outputs.insert(0,{'type':'run','id':first,'kind':'media_ingest','manifest_digest':plan['execution']['input_digest']})
        self.save_native(rid, unit['id'], {**backlog_changes, 'child_id': child_id, 'outputs': outputs, 'pending_execution': None,
                         'execution_actions': result.get('execution_actions', 0) + 1, 'execution_error': None,
                         'launched_by_cycle': result.get('launched_by_cycle',False) or operation in {'capture_start','reading_publish','sources_refresh'} or operation=='media_advance' and args.get('action')=='dispatch',
                         'origin': 'executed_owner', 'reason': 'Native action ' + operation + ' returned ' + response['state'] + '. Readback must satisfy the stage before it completes.'}, owner_key + ':result')
        return {'state': 'waiting_for_owner', 'child_id': child_id, 'operation': operation,
                'owner_action': args.get('action'), 'owner_state': response['state']}

    @staticmethod
    def media_action(child,u,receipt,child_id):
        if u.get('error') or child['status'] in {'held', 'stopped', 'stop_requested', 'needs_attention', 'complete_with_exceptions'}:
            return None, {'state': 'held', 'child_id': child_id, 'reason': u.get('error') or 'Resolve the existing media request in its owner before another dispatch.'}
        action = 'reconcile' if u.get('pending') else 'prepare' if not receipt else 'inspect' if receipt.get('launch', {}).get('running') else 'dispatch' if child['status'] in {'prepared','yielded'} else 'reconcile'
        return 'media_advance', {'run_id': child_id, 'action': action}

    def media_repair(self, payload, key):
        from .cycle_media import repair
        self.claim(required_text(payload, 'run_id', 160))
        return repair(self.app, payload, key)

    def media_backlog(self, payload, key):
        from .cycle_media_backlog import attach, reconcile_owner, resolve_held
        self.claim(required_text(payload, 'run_id', 160))
        return {'reconcile_owner':reconcile_owner,'resolve_held':resolve_held}.get(payload.get('action'),attach)(self.app, payload, key)

    def control(self, payload, key):
        rid = required_text(payload, 'run_id', 160)
        result = cycle.control(self.app, payload, key)
        if payload.get('action') not in {'pause', 'cancel'}:
            return result
        from .cycle_driver import suspend
        suspend(self.app, rid, key + ':driver-stop', 'Cycle ' + payload['action'] + ' requested.')
        # Parent pause is durable before stopping its exact owned child.
        with self.app.store.connect() as db:
            us = cycle.units(db, rid)
            plans = cycle.row(db,rid)['manifest']['stages']
        for u in us:
            plan=next(p for p in plans if str(p['step'])==u['stage'])
            req=(plan.get('execution') or {}).get('request',{})
            if plan['action']=='capture_current' and u['result'].get('capture_preview'):req={'preview_id':u['result']['capture_preview']}
            child_id = u['result'].get('child_id') or req.get('run_id')
            if not child_id and req.get('preview_id'):child_id='capture:'+digest(req['preview_id'])[:24]
            if child_id and self.capture.child and self.capture.context['run_id'] == child_id:
                self.capture.close('cycle_' + ('paused' if payload['action'] == 'pause' else 'cancelled'))
            if child_id and u['stage']=='7' and (u['result'].get('launched_by_cycle') or (u['result'].get('pending_execution') or {}).get('args',{}).get('action')=='dispatch'):
                from . import media_ingest
                media_ingest.advance(self.app, {'run_id':child_id,'action':'stop'}, key+':media-stop')
        return result
