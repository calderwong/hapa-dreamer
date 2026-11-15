"""Read native media scope and controls; no owner imports, dispatch or media I/O."""
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from .media_delivery import configuration, controls
from .sources import readonly
from .store import Refusal, digest, now

MAX_SUMMARY = 65536
OWNER = 'hapa-raw-library-intelligence'


def sidecar(folder, name, limit=MAX_SUMMARY):
    path = folder / name
    ref = str(path)
    try:
        if path.resolve(strict=True) != path or not path.is_file():
            raise Refusal('media_scope_redirected', 'Native scope path is redirected or not a regular file.')
        if path.stat().st_size > limit:
            raise Refusal('source_limit', 'Native scope receipt exceeds this bounded reader.')
        with path.open('rb') as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise Refusal('source_limit', 'Native scope receipt grew beyond this bounded reader.')
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise Refusal('media_scope_schema', 'Native scope receipt is not an object.')
        return {'state': 'observed', 'ref': ref, 'sha256': hashlib.sha256(raw).hexdigest(), 'data': data}
    except (OSError, ValueError, Refusal) as error:
        return {'state': 'unavailable', 'ref': ref, 'code': error.code if isinstance(error, Refusal) else 'source_unavailable',
                'reason': str(error) if isinstance(error, Refusal) else 'No readable native receipt at this registered route.'}


def bounded_json(raw):
    if not isinstance(raw, str) or len(raw.encode()) > MAX_SUMMARY:
        raise Refusal('source_limit', 'Native census summary is missing or exceeds 64 KiB.')
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise Refusal('media_scope_schema', 'Native census summary is not an object.')
    return value


def census(summary, lane):
    suffix = 'photos' if lane == 'stills' else 'videos'
    names = ['visible_' + suffix, 'admitted_' + suffix, 'unadmitted_' + suffix]
    if any(type(summary.get(k)) is not int or summary[k] < 0 for k in names):
        raise Refusal('media_scope_schema', 'Native census counts need owner review.')
    if summary[names[1]] > summary[names[0]]:
        raise Refusal('media_scope_schema', 'Native admitted count exceeds its visible census.')
    return {**summary, 'count_basis': 'PhotoKit-visible identities at the recorded census; not complete iCloud or resource coverage.'}


def whole_scope(db, folder, cycle):
    """Bind the census to its accepted owner, independently of later cycles."""
    complete = sidecar(folder, 'whole-scope/complete.json')
    latest = sidecar(folder, 'whole-scope/latest.json')
    selected = complete if complete['state'] == 'observed' else latest
    if selected['state'] != 'observed':
        return {'state': 'not_recorded', 'receipts': [complete, latest]}
    try:
        first = db.execute('SELECT cycle,state FROM calls WHERE id=?', ('whole-visible-20261029-0',)).fetchone()
        if not first or first['state'] != 'accepted':
            raise Refusal('media_census_unverified', 'The census has no accepted first-page owner.')
        census_cycle = controls(db, first['cycle'])
        inventory = db.execute('SELECT substr(inventory,1,65537) FROM cycles WHERE id=?', (census_cycle['id'],)).fetchone()
        original = census(bounded_json(inventory[0]), 'video')
        ids = sidecar(folder, 'whole-scope/frozen-identifiers.json', 2 * 1024 * 1024)
        if ids['state'] != 'observed':
            raise Refusal('media_census_unverified', 'The extended census has no readable frozen identity receipt.')
        values = ids['data'].get('uuids')
        if not isinstance(values, list) or not 1 <= len(values) <= 50000 or any(not isinstance(x, str) or not 1 <= len(x) <= 200 for x in values) or len(set(values)) != len(values):
            raise Refusal('media_census_unverified', 'Frozen identity membership is duplicate, invalid or beyond this 50,000-item reader.')
        pages = []
        previous_admitted = original['admitted_videos']
        for n in range(10):
            page = sidecar(folder, 'whole-scope/' + str(n) + '/accepted.json')
            if page['state'] != 'observed':
                break
            call = db.execute('SELECT cycle,state,substr(result,1,65537) AS result FROM calls WHERE id=?', ('whole-visible-20261029-' + str(n),)).fetchone()
            if not call or call['cycle'] != census_cycle['id'] or call['state'] != 'accepted':
                raise Refusal('media_census_unverified', 'A census page is not acknowledged by this exact native cycle.')
            native = bounded_json(call['result'])
            summary = census(page['data'], 'video')
            if native != {k: v for k, v in page['data'].items() if k != 'total_admitted'}:
                raise Refusal('media_census_unverified', 'Census page bytes disagree with the accepted native call.')
            if summary.get('total_admitted') != previous_admitted + summary['admitted_videos']:
                raise Refusal('media_census_unverified', 'Census page totals do not preserve the original selection and accepted additions.')
            previous_admitted = summary['total_admitted']
            pages.append(page)
        summary = census(selected['data'], 'video')
        if not pages or pages[-1]['data'] != selected['data'] or ids['data'].get('at') != pages[0]['data'].get('frozen_at'):
            raise Refusal('media_census_unverified', 'The final census summary does not match its frozen membership/page chain.')
        admitted = summary.get('total_admitted')
        if type(admitted) is not int or not 0 <= admitted <= len(values) or summary['visible_videos'] != len(values):
            raise Refusal('media_census_unverified', 'The census totals do not match frozen identity membership.')
        if complete['state'] == 'observed' and (summary['unadmitted_videos'] != 0 or admitted != len(values)):
            raise Refusal('media_census_unverified', 'The complete receipt still has unadmitted identities.')
        # Count correspondences in small SQL batches; no identity list is retained
        # by Dreamer or returned to the UI, and no media files are opened.
        matched = 0
        for start in range(0, len(values), 400):
            batch = values[start:start + 400]
            matched += db.execute('SELECT count(*) FROM items WHERE cycle=? AND uuid IN (' + ','.join('?' for _ in batch) + ')', [census_cycle['id']] + batch).fetchone()[0]
        if matched != admitted:
            raise Refusal('media_census_unverified', 'Frozen membership differs from its owning cycle journal; reconcile the owner.')
        return {'state': 'complete' if complete['state'] == 'observed' else 'partial', 'summary': summary,
                'native_cycle': census_cycle, 'is_latest_cycle': census_cycle['id'] == cycle['id'],
                'initial_admitted': original['admitted_videos'],
                'membership_count': len(values), 'journal_members_matched': matched,
                'membership_frozen_at': ids['data'].get('at'), 'last_page_at': summary.get('frozen_at'),
                'membership_receipt': {k: v for k, v in ids.items() if k != 'data'},
                'summary_receipt': {k: v for k, v in selected.items() if k != 'data'},
                'accepted_pages': len(pages), 'scope': 'Exact saved PhotoKit UUID membership and native call acknowledgement; no current Photos or byte verification.'}
    except (Refusal, ValueError, sqlite3.Error) as error:
        return {'state': 'needs_reconciliation', 'code': error.code if isinstance(error, Refusal) else 'media_scope_schema',
                'reason': str(error), 'summary_receipt': {k: v for k, v in selected.items() if k != 'data'}}


def exclusions(lane):
    rows = [
        ('Live Photo motion', 'Separate paired resource; neither original-only lane covers it.'),
        ('Edited renditions', 'These lanes retain original resources, not edit synchronization.'),
        ('Full Photos library package', 'Original receipts are not a restorable Apple Photos package.'),
        ('iCloud server completeness', 'Only the library visible to PhotoKit on this Mac was enumerated.')]
    if lane == 'stills':
        rows += [('Movie resources', 'Handled by the separate video owner lane.'),
                 ('Known-UUID revisions and metadata edits', 'Outside this new-addition census. Selected known-item checks retain original-resource and available metadata editions in separate requests; captions, keywords and album order remain unavailable.')]
    return [{'resource': label, 'reason': why, 'count': None, 'count_state': 'not_measured',
             'rule_owner': OWNER, 'rule': 'original-resource lane contract', 'author': None, 'at': None} for label, why in rows]


def lane_coverage(app, lane):
    binding, path = configuration(app, lane)
    folder = path.parent
    with readonly(path) as db:
        db.execute('BEGIN')
        cycle = controls(db)
        row = db.execute('SELECT substr(inventory,1,65537) FROM cycles WHERE id=?', (cycle['id'],)).fetchone()
        initial = census(bounded_json(row[0]), lane)
        counts = dict(db.execute('SELECT state,count(*) FROM items WHERE cycle=? GROUP BY state', (cycle['id'],)))
        all_counts = dict(db.execute('SELECT state,count(*) FROM items GROUP BY state'))
        watermark = db.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]
        extended = whole_scope(db, folder, cycle) if lane == 'video' else None
    receipts = {name: sidecar(folder, filename) for name, filename in [
        ('controls', 'control.json'), ('status', 'status.json'), ('permission', 'access.json'),
        ('recovery', 'evidence-recovery.json'), ('archive_inventory', 'archive-inventory.json')]}
    status = receipts['status'].get('data', {})
    continuation = None
    task = status.get('task_continuation')
    if lane == 'video' and isinstance(task, dict) and task.get('schema') == 'hapa.video-task-continuation.v1' and task.get('cycle') == status.get('owning_cycle'):
        with readonly(path) as db:
            owning = db.execute('SELECT config_sha,deadline FROM cycles WHERE id=?', (task['cycle'],)).fetchone()
            members = db.execute('SELECT count(*) FROM items WHERE cycle=?', (task['cycle'],)).fetchone()[0]
        if owning and dict(owning) == task.get('original') and members == task.get('frozen_membership', {}).get('count'):
            heartbeat = status.get('coordinator', {}).get('heartbeat')
            age = max(0, time.time()-heartbeat) if isinstance(heartbeat, (int,float)) else None
            continuation = {'cycle': task['cycle'], 'state': status.get('state'), 'error': status.get('error'),
                'task_expires': task.get('task_expires'), 'original_deadline': owning['deadline'],
                'frozen_items': members, 'heartbeat': heartbeat, 'observation_age_seconds': age,
                'observation_current': age is not None and age < 120 and not status.get('coordinator', {}).get('finished'),
                'isolated_failed_items': len(task.get('isolated_holds', {})),
                'forecast': task.get('forecast'), 'allocation': task.get('allocation'), 'dependency_wait': status.get('dependency_wait'),
                'scope': 'Explicit continuation of the frozen video inventory. Earlier deadlines, failed calls and saved analysis remain in history; excluded and newer items remain separate.'}
    # Do not attach an old status body to a newer native cycle.
    if not continuation and status.get('cycle', {}).get('id') != cycle['id']:
        receipts['status'].pop('data', None)
        receipts['status'].update(state='needs_reconciliation', reason='Saved status belongs to a different or unknown native cycle.')
        status = {}
    controls_data = receipts['controls'].get('data', {})
    holds = []
    if cycle['deadline_expired'] and not continuation: holds.append({'code': 'deadline_expired', 'reason': 'Unfinished media work is still open. The previous processing window ended; completed backups and analysis are retained. Review the remaining items and owner controls before continuing processing.'})
    for key in ['pause', 'index_paused', 'stop_now']:
        if controls_data.get(key) is True: holds.append({'code': key, 'reason': 'Native ' + key.replace('_', ' ') + ' is set.'})
    if continuation and continuation['error']: holds.append({'code': 'native_task_hold', 'reason': continuation['error']})
    elif cycle['error'] and not continuation: holds.append({'code': 'native_cycle_hold', 'reason': cycle['error']})
    if continuation and not continuation['observation_current']: holds.append({'code':'continuation_observation_not_current','reason':'The saved continuation heartbeat is old or the owner has exited; inspect the existing service before continuing.'})
    if receipts['controls']['state'] != 'observed': holds.append({'code': 'controls_unknown', 'reason': 'Current owner controls could not be read.'})
    return {'lane': lane, 'state': 'held' if holds else continuation['state'] if continuation else cycle['state'], 'owner': OWNER,
            'continuation': continuation,
            'route': {'journal': str(path), 'journal_identity': binding['identity'],
                      'status': str(folder / 'status.json'), 'control': str(folder / 'control.json'),
                      'permission_receipt': str(folder / 'access.json'),
                      'permission_checker': 'scripts/get_current_photos.py:gates' if lane == 'stills' else 'video_current/photos.py:gates',
                      'permission_behavior': 'Owner checks the macOS PhotoKit grant at execution. Optional access.json is historical evidence, not current authorization; Dreamer never requests Photos access.',
                      'operation': 'scripts/get_current.py' if lane == 'stills' else 'scripts/video_pipeline.py',
                      'status_reader': 'scripts/get_current.py status' if lane == 'stills' else 'scripts/video_dashboard.py status',
                      'contract': 'docs/GET_CURRENT.md' if lane == 'stills' else 'docs/VIDEO_SEMANTIC_QUEUE.md'},
            'cycle': cycle, 'initial_census': initial, 'extended_census': extended,
            'current_cycle_counts': counts, 'current_cycle_items': sum(counts.values()), 'event_watermark': watermark,
            'all_work_counts': all_counts, 'work_state': 'open' if any(k not in {'indexed','complete'} and v for k,v in all_counts.items()) else 'complete', 'task_expires': False, 'next_action': 'Review remaining items, then continue through the media owner after resolving explicit pauses or failures. The old execution window does not close this work.', 'holds': holds, 'receipts': receipts, 'excluded_resources': exclusions(lane),
            'progress': {k: status.get(k) for k in ['source_coverage', 'last_durable_advance', 'semantic_progress', 'video_progress', 'lanes', 'index_recovery']},
            'gaps': ['Saved permission and status are dated observations, not current process liveness or authority to resume.',
                     'Original backup, analysis/search coverage and independent protection are separate outcomes.',
                     'Recovery receipts describe their old cutoff; they do not protect all newer accepted work.',
                     'Source-built recipes do not prove that every frozen item or excluded resource was processed.']}


def coverage(app):
    lanes = []
    for lane in ['stills', 'video']:
        try: lanes.append(lane_coverage(app, lane))
        except (Refusal, OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
            lanes.append({'lane': lane, 'owner': OWNER, 'state': 'unavailable', 'code': error.code if isinstance(error, Refusal) else 'source_unavailable',
                          'reason': str(error) if isinstance(error, Refusal) else 'The registered journal or census schema could not be read; no fallback or owner launch.',
                          'excluded_resources': exclusions(lane)})
    result = {'schema': 'hapa.dreamer.media-coverage.v1', 'lanes': lanes, 'dispatch': False,
              'scope': 'Saved native census, controls and receipts; no fresh Photos census, original download, index or recovery execution.'}
    result['revision'] = digest(result)
    result['observed_at'] = now()
    return result


def open_work(app,lane='stills',state='open',after='',limit=30):
    if lane not in {'stills','video'} or len(state)>80 or len(after)>200 or not 1<=limit<=100:raise Refusal('query_limit','Invalid media work selection.',400)
    _,path=configuration(app,lane)
    with readonly(path) as db:
        counts=dict(db.execute('SELECT state,count(*) FROM items GROUP BY state'))
        where='uuid>?';args=[after]
        if state=='open':where+=" AND state NOT IN ('indexed','complete')"
        elif state:where+=' AND state=?';args.append(state)
        rows=[dict(r) for r in db.execute('SELECT uuid,cycle,state,substr(metadata,1,16000) AS metadata,substr(error,1,2000) AS error,updated FROM items WHERE '+where+' ORDER BY uuid LIMIT ?',(*args,limit+1))]
    for r in rows:
        try:m=json.loads(r.pop('metadata') or '{}')
        except ValueError:m={}
        r['title']=m.get('original_filename') or m.get('filename') or r['uuid']
    return {'lane':lane,'items':rows[:limit],'counts':counts,'next_cursor':rows[limit-1]['uuid'] if len(rows)>limit else None,'observed_at':now(),'scope':'Latest saved state of every journaled Photos identity across all processing windows. Existing work is never closed because its execution window ended.'}
