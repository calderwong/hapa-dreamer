"""Continue a frozen media population using the existing native window owner.

No launcher, timer or retry loop: the cycle coordinator commits one action per
Continue. A completed window is released before another is prepared. Metadata
completion never accepts the full media stage.
"""
from . import media_ingest, media_deltas
from .media_delivery import configuration
from .sources import readonly
from .store import Refusal, digest


def repair(app, payload, key):
    """Bind a reviewed code-only successor; no launch or failed-attempt reset.

    The failed job must first be inspected and released through its native owner.
    A separately prepared, unused request keeps the same population and budgets.
    Original manifests, failures and committed pages stay immutable.
    """
    from . import cycle
    from .service import required_text, unpack
    from .store import encoded, now
    if set(payload) != {'run_id', 'predecessor', 'successor', 'reason'}:
        raise Refusal('media_repair_input', 'Name the cycle, failed request, prepared replacement and repair reason.', 400)
    rid = required_text(payload, 'run_id', 160)
    predecessor = required_text(payload, 'predecessor', 160)
    successor = required_text(payload, 'successor', 160)
    reason = required_text(payload, 'reason', 2000)
    def save(db):
        run = cycle.row(db, rid); units = cycle.units(db, rid)
        cycle.permission(app, db, run['manifest'], units)
        if run['status'] in cycle.TERMINAL or run['status'] == 'paused':
            raise Refusal('cycle_not_active', 'Resume the existing cycle before binding a repair.')
        plan = next((p for p in run['manifest']['stages'] if p['step'] == 7), {})
        unit = next((u for u in units if u['stage'] == '7'), None)
        target = (plan.get('execution') or {}).get('media_population')
        if not target or not unit or unit['status'] == 'accepted':
            raise Refusal('media_repair_scope', 'Only an unfinished saved media population can receive this repair.')
        result = unit['result']; target = result.get('media_population_revision') or target
        if result.get('child_id', plan['execution']['input_id']) != predecessor or result.get('pending_execution'):
            raise Refusal('media_repair_pending', 'Reconcile the exact current child and pending action before binding a repair.')
        old = media_ingest.row(db, predecessor); new = media_ingest.row(db, successor)
        a, b = old['manifest'], new['manifest']
        media_ingest.permission(app, a); media_ingest.permission(app, b)
        previous = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (predecessor,)).fetchone())['result']
        replacement = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (successor,)).fetchone())['result']
        receipt = previous.get('receipt') or {}; launch = receipt.get('launch') or {}
        if (previous.get('pending') or previous.get('error') or receipt.get('stop_requested') or
                receipt.get('execution', {}).get('state') != 'needs_review' or
                launch.get('running') is not False or launch.get('registered') is not False):
            raise Refusal('media_repair_cleanup', 'Inspect and release the failed native job first; stopped or ambiguous work cannot be replaced.')
        if new['status'] != 'planned' or any(replacement.get(k) for k in ('receipt', 'pending', 'error')):
            raise Refusal('media_repair_used', 'The replacement must be a prepared, unused Dreamer request.')
        for field in ('mode', 'lane', 'round_id', 'max_items', 'max_pages', 'source_config_digest', 'catalog_config_digest'):
            if a.get(field) != b.get(field):
                raise Refusal('media_repair_scope', 'Repair cannot change the population, source or window budgets.')
        ac, bc = a['owner_config'], b['owner_config']
        if (ac == bc or set(ac['files']) != set(bc['files']) or
                {k:v for k,v in ac.items() if k != 'files'} != {k:v for k,v in bc.items() if k != 'files'} or
                media_ingest.route(app, b) != bc):
            raise Refusal('media_repair_owner', 'Register a reviewed code-only repair for the same native owner first.')
        if (a['round_id'], a['lane'], digest(ac)) != (target['round_id'], target['lane'], target['owner_digest']):
            raise Refusal('media_repair_scope', 'The predecessor does not match this cycle population.')
        current = population(app, b)
        if current['target'] != target['target']:
            raise Refusal('media_round_changed', 'A repair cannot change the frozen population target.')
        revision = {**target, **current, 'owner_digest': digest(bc)}
        note = {'predecessor': predecessor, 'successor': successor, 'reason': reason,
                'previous_owner_digest': digest(ac), 'owner_digest': digest(bc), 'cursor': current['cursor'], 'at': now()}
        outputs = list(result.get('outputs', []))
        for child in (old, new):
            if not any(x['id'] == child['id'] for x in outputs):
                outputs.append({'type': 'run', 'id': child['id'], 'kind': 'media_ingest', 'manifest_digest': digest(child['manifest'])})
        result.update(child_id=successor, outputs=outputs, media_population_revision=revision,
                      media_population=current, media_repairs=[*result.get('media_repairs', []), note],
                      execution_error=None, execution_blocked=False, reason='Reviewed repair attached. Continue resumes the same population from its committed cursor.')
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',
                   ('held', encoded(result), now(), rid, unit['id']))
        app.store.event(db, 'cycle.media_repair', {'run_id': rid, **note}, key)
        return {'ok': True, 'run_id': rid, 'state': 'held', 'successor': successor, 'population': revision}
    return app.store.mutation(key, payload, save)


def population(app, manifest):
    media_ingest.permission(app, manifest)
    _, journal = configuration(app, manifest['lane'])
    with readonly(journal.parent / 'dreamer-deltas.sqlite') as db:
        row = db.execute('SELECT id,upper_seq,cursor,state FROM rounds WHERE id=?',
                         (manifest['round_id'],)).fetchone()
    if not row:
        raise Refusal('media_round_missing', 'The saved native population is unavailable.')
    return dict(zip(('round_id', 'target', 'cursor', 'state'), row))


def freeze(app, run):
    m = run['manifest']
    if m.get('mode') != 'discovery' or 'max_pages' not in m:
        raise Refusal('media_round_required', 'Choose a saved metadata window to continue its whole known population.', 400)
    return {**population(app, m), 'lane': m['lane'], 'max_items': m['max_items'],
            'max_pages': m['max_pages'], 'owner_digest': digest(m['owner_config'])}


def next_action(app, target, child, result):
    """Return one typed operation, or an explicit hold; never dispatch here."""
    m = child['manifest']; receipt = result.get('receipt') or {}
    if (m.get('round_id'), m.get('lane'), digest(m['owner_config'])) != (
            target['round_id'], target['lane'], target['owner_digest']):
        raise Refusal('media_round_changed', 'This window is not part of the frozen media population.')
    current = population(app, m)
    if current['target'] != target['target']:
        raise Refusal('media_round_changed', 'The native population target changed; new arrivals belong to another delta.')
    if media_ingest.route(app,m) != m['owner_config']:
        raise Refusal('media_ingest_owner_changed', 'The native owner changed; reconcile its registration before continuing this population.')
    if result.get('error') or receipt.get('stop_requested') or (receipt.get('execution') or {}).get('state')=='needs_review' or child['status'] in {
            'held', 'stopped', 'stop_requested', 'needs_attention', 'needs_review', 'complete_with_exceptions'}:
        return {'reason': result.get('error') or 'Resolve this exact stopped or unsuccessful native window before continuing.'}
    launch = receipt.get('launch') or {}
    if launch.get('running'):
        return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': 'inspect'}}
    if child['status'] != 'complete':
        action = 'reconcile' if result.get('pending') else 'prepare' if not receipt else 'dispatch' if child['status'] in {'prepared', 'yielded'} else 'reconcile'
        return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': action}}
    media_deltas.verify_window(app, m, receipt)
    window = receipt.get('window') or {}
    if not window.get('window_complete'):
        return {'reason': 'The native window has no verified completion receipt.'}
    if launch.get('registered'):
        return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': 'release'}}
    progress = {**current, 'lane': target['lane'], 'window_cursor': window['cursor']}
    if window['round_complete']:
        return {'progress': progress, 'reason': 'Known-population metadata comparison is complete. Original preservation, indexing and cultivation are still required; this media stage remains open.'}
    if window['cursor'] <= window['start_cursor']:
        return {'progress': progress, 'reason': 'This window made no cursor progress. Resolve its cause before creating another window.'}
    if current['cursor'] != window['cursor']:
        return {'progress': progress, 'reason': 'Another native window advanced this population. Attach its verified result before continuing; do not repeat its work.'}
    return {'progress': progress, 'operation': 'media_prepare', 'args': {
        'purpose': 'Continue this dream’s frozen known-media population; reuse committed metadata pages.',
        'mode': 'discovery', 'lane': target['lane'], 'round_id': target['round_id'],
        'max_items': target['max_items'], 'max_pages': target['max_pages']}}
