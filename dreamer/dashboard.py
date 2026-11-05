"""Read-only product overview over existing records and saved native boards."""
from collections import Counter
from .store import Refusal


def pointer(record):
    return {k: record[k] for k in ('id', 'revision', 'digest', 'kind', 'title', 'at')}


def preview(record):
    body = record['body']
    text = next((body[k] for k in ('text', 'description', 'question', 'rationale', 'selection')
                 if isinstance(body.get(k), str)), '')
    return {**pointer(record), 'text': text[:360], 'excerpt_truncated': len(text) > 360,
            'state': body.get('review_state') or body.get('status') or body.get('disposition') or body.get('layer') or 'authored',
            'lineage_state': record.get('lineage', {}).get('state'),
            'source_refs': record['source_refs']}


def project(app, counts, sources, runs):
    # Separate bounded selections keep a burst of outputs from displacing goals.
    batches = {kind: app.records(kind, limit=100)['items']
               for kind in ('goal', 'history_review', '')}
    visible = {kind: [r for r in rows if not r.get('restricted_sources')]
               for kind, rows in batches.items()}
    intentions = []
    for goal in visible['goal']:
        exact, earlier = [], []
        for review in visible['history_review']:
            for target in review['body'].get('objectives', []):
                if target['id'] != goal['id']:
                    continue
                if target['revision'] == goal['revision'] and target.get('digest') == goal['digest']:
                    exact.append(review)
                else:
                    earlier.append(review)
        latest = exact[0] if exact else None
        sections = latest['body'].get('sections', {}) if latest else {}
        outcomes = {}
        for key in ('attempted', 'reported_results', 'observed_results', 'remaining_work', 'evidence_gaps'):
            section = sections.get(key, {})
            claims = section.get('claims', [])
            outcomes[key] = {'disposition': section.get('disposition', 'not_assessed'),
                             'reason': section.get('reason'), 'claims_count': len(claims),
                             'claims': claims[:2], 'claims_omitted': max(0, len(claims) - 2)}
        intentions.append({**preview(goal), 'basis': goal['body'].get('basis'),
                           'assessment': 'exact_edition_review' if latest else 'earlier_edition_only' if earlier else 'no_review_in_selection',
                           'review': pointer(latest) if latest else None,
                           'earlier_review': pointer(earlier[0]) if earlier else None,
                           'outcomes': outcomes, 'acceptance': 'not_established_by_history_review'})

    from .work import snapshot
    work, board_scope, attention = [], [], []
    for source in sources:
        body = source['body']
        if source['status'] != 'available' or body.get('error') or body.get('state') == 'needs_review':
            attention.append({'kind': 'source', 'id': source['id'], 'title': source['id'],
                              'state': body.get('state') or source['status'],
                              'reason': body.get('last_error') or body.get('error') or 'Inspect the saved owner controls.',
                              'page': 'media' if 'media' in source['kind'] else 'overview'})
        if source['kind'] != 'board':
            continue
        try:
            saved, entries, omitted = snapshot(app, source['id'])
        except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
            attention.append({'kind': 'source', 'id': source['id'], 'title': source['id'],
                              'state': 'unavailable', 'reason': getattr(exc, 'code', type(exc).__name__), 'page': 'work'})
            continue
        tasks = {entry['task']['id']: entry['task'] for entry in entries}
        board_scope.append({'source_id': source['id'], 'project_id': saved['body'].get('project_id'),
                            'watermark': saved['watermark'], 'read_at': saved['observed_at'],
                            'source_time': saved['body'].get('last_event_at'), 'status': saved['status'],
                            'visible_tasks': len(entries), 'omitted_evidence': len(omitted),
                            'native_tasks': saved['body'].get('tasks'),
                            'columns': dict(Counter(t.get('column', 'unknown') for t in tasks.values()))})
        for entry in entries:
            task = entry['task']
            if task.get('column') == 'done':
                continue
            unmet = [dep for dep in (task.get('dependsOn') or [])
                     if dep not in tasks or tasks[dep].get('column') != 'done']
            work.append({'id': task['id'], 'title': task.get('title'), 'priority': task.get('priority'),
                         'state': task.get('column'), 'owner': task.get('owner'),
                         'source_id': source['id'], 'evidence_id': entry['evidence_id'],
                         'unmet_dependencies': unmet, 'watermark': saved['watermark']})
    work.sort(key=lambda t: ({'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}.get(t['priority'], 4),
                             bool(t['unmet_dependencies']), t['source_id'], t['id']))
    for run in runs:
        state = run.get('effective_state') or run.get('status', 'unknown')
        if state in {'failed', 'paused', 'held', 'partial', 'waiting_for_owner', 'needs_review', 'expired'}:
            attention.append({'kind': 'run', 'id': run['id'], 'title': run.get('purpose') or run['id'],
                              'state': state, 'reason': 'Inspect retained progress and the next permitted action.', 'page': 'dreaming'})
    return {'contract': 'hapa.dreamer.dashboard.v1', 'intentions': intentions[:8],
            'recent_outputs': [preview(r) for r in visible[''][:12]],
            'next_work': work[:8], 'boards': board_scope, 'attention': attention,
            'scope': {'records': {kind or 'all': {'examined': len(rows),
                        'outside_selection': max(0, (counts.get(kind, 0) if kind else sum(counts.values())) - len(rows)),
                        'unavailable': len(rows) - len(visible[kind])} for kind, rows in batches.items()},
                      'intentions_not_shown': max(0, len(intentions) - 8),
                      'outputs_not_shown': max(0, len(visible['']) - 12),
                      'open_tasks_not_shown': max(0, len(work) - 8),
                      'work_order': 'Recorded priority, then completed dependencies, then exact source/task identity; no automatic reprioritization.',
                      'acceptance': 'Board status and authored observations do not prove human acceptance.',
                      'selection': 'Registered saved source views; up to 100 current records in each named selection. No native execution or writes.'}}
