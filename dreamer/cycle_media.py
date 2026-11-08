"""Continue a frozen media population using the existing native window owner.

No launcher, timer or retry loop: the cycle coordinator commits one action per
Continue. A completed window is released before another is prepared. Metadata
completion never accepts the full media stage.
"""
from . import media_ingest, media_deltas
from .media_delivery import configuration
from .sources import readonly
from .store import Refusal, digest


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
