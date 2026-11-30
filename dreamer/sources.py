"""Explicit, bounded read-only native adapters; importing this module does no work."""
from __future__ import annotations
import contextlib
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from .store import Refusal, digest, now

FILE_LIMIT = 16 * 1024 * 1024


def snapshot_schema(kind, data):
    """Validate the owner fields this projection consumes before publishing it."""
    def require(condition):
        if not condition:
            raise Refusal('source_schema_changed', 'Native snapshot fields no longer match this reader; the last good view is retained.', 503)
    require(isinstance(data, dict))
    if kind == 'repository_audit':
        rows = data.get('repositories')
        require(isinstance(rows, list))
        ids = set()
        for row in rows:
            require(isinstance(row, dict))
            require(all(isinstance(row.get(k), str) and row[k] for k in ['id', 'name', 'path']))
            require(row['id'] not in ids)
            ids.add(row['id'])
            for key in ['git', 'docs', 'runtime']:
                require(row.get(key) is None or isinstance(row[key], dict))
            docs = row.get('docs') or {}
            require(isinstance(docs.get('declared_status_evidence', []), list))
    elif kind == 'metrics':
        require(isinstance(data.get('ecosystem_snapshot'), dict))
    elif kind == 'media_status':
        for key in ['cycle', 'counts']:
            require(data.get(key) is None or isinstance(data[key], dict))
    return data


def read_json(path, limit=FILE_LIMIT):
    p = Path(path).resolve(strict=True)
    if p.stat().st_size > limit:
        raise Refusal('source_limit', 'Source exceeds this adapter’s admitted byte ceiling.')
    with p.open('rb') as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise Refusal('source_grew', 'Source grew beyond the admitted ceiling.')
    return json.loads(raw), hashlib.sha256(raw).hexdigest(), p


@contextlib.contextmanager
def readonly(path):
    p = Path(path).resolve(strict=True)
    db = sqlite3.connect(p.as_uri() + '?mode=ro', uri=True, timeout=1)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    deadline = time.monotonic() + 2
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 2000)
    try:
        yield db
    except sqlite3.OperationalError as error:
        message=str(error)
        if 'no such table' in message or 'no such column' in message:
            raise Refusal('source_schema_changed', 'The native owner schema does not match this reader. Saved evidence is retained; review the adapter.',503) from error
        if 'interrupted' in message or 'locked' in message:
            raise Refusal('source_read_timeout', 'The bounded native read could not finish. Keep the last good view and narrow the selection.',503) from error
        raise
    finally:
        db.close()


def evidence(source, native_id, title, kind, body, locator, source_time=None, truth='source_observed'):
    # Body is a bounded useful observation, not a full native corpus copy.
    excerpt = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    if not isinstance(body, str) and len(excerpt) > 12000:
        raise Refusal('source_limit', 'Structured evidence exceeds the 12,000-character projection limit. No partial JSON was saved; the last good view is retained.')
    excerpt = excerpt[:12000]
    revision = digest({'body': body, 'locator': locator, 'source_time': source_time})
    return {'id': 'ev:' + digest([source, native_id, revision])[:32], 'source_id': source,
            'native_id': str(native_id), 'revision': revision, 'kind': kind, 'title': str(title)[:500],
            'excerpt': excerpt, 'locator': locator, 'observed_at': now(), 'source_time': source_time,
            'truth': truth}


def replay_board(events,version=None):
    if version is not None:
        from .board_projection import VERSION,PRIOR_VERSION,COMPAT_VERSION,replay
        if version not in {VERSION,PRIOR_VERSION,COMPAT_VERSION}:raise Refusal('unsupported_projection','This board citation uses an unknown projection revision.')
        return replay(events,version)
    tasks = {}
    for event in events:
        payload = event.get('payload') or {}
        tid = event.get('task_id') or payload.get('taskId')
        if event.get('type') == 'task_created' and tid:
            tasks[tid] = {'id': tid, **{k: payload.get(k) for k in ['title', 'description', 'column', 'owner', 'priority', 'milestone', 'dependsOn', 'acceptance', 'epic']}, 'updated_at': event.get('ts')}
        elif tid in tasks and event.get('type') == 'task_updated':
            for key in ['title', 'description', 'priority', 'milestone', 'dependsOn', 'acceptance', 'epic']:
                if key in payload:
                    tasks[tid][key] = payload[key]
            tasks[tid]['updated_at'] = event.get('ts')
        elif tid in tasks and event.get('type') == 'task_moved':
            tasks[tid]['column'] = payload.get('to') or payload.get('column') or tasks[tid]['column']
            tasks[tid]['updated_at'] = event.get('ts')
    return list(tasks.values())


class Sources:
    def __init__(self, config):
        if len(config) > 64:
            raise Refusal('source_limit', 'At most 64 explicit source adapters per configuration.')
        self.config = config

    def inspect(self, source_id):
        try:
            return self._inspect(source_id)
        except (KeyError, TypeError, AttributeError) as error:
            raise Refusal('source_schema_changed', 'The registered source structure no longer matches this adapter; retain the last good view and review the owner contract.', 503) from error

    def _inspect(self, source_id):
        if source_id not in self.config:
            raise Refusal('unknown_source', 'Source is not registered.', 404)
        cfg = self.config[source_id]
        kind = cfg['kind']
        records = []
        if kind == 'repository_audit':
            data, sha, p = read_json(cfg['path'])
            snapshot_schema(kind, data)
            repos = data.get('repositories', [])
            for row in repos[:800]:
                git = row.get('git') or {}; docs = row.get('docs') or {}; runtime = row.get('runtime') or {}
                body = {'name': row['name'], 'owner_root': row['path'], 'known_inventory': row.get('known'),
                        'association': row.get('association'), 'root_kind': row.get('root_kind'), 'exists': row.get('exists'),
                        'source_revision': git.get('head'), 'git_state': git.get('state'), 'documentation_score': docs.get('score'),
                        'score_meaning': docs.get('score_kind', 'structural only'), 'runtime_observation': runtime.get('state'),
                        'source_observed_at': row.get('observed_at'), 'runtime_observed_at': data.get('runtime_observed_at'),
                        'intention': docs.get('declared_status_evidence', [])[:5], 'acceptance': 'unknown',
                        'note': 'Dated native audit; no fresh process/remote check by Dreamer.'}
                records.append(evidence(source_id, row['id'], row['name'], 'capability', body, {'kind': kind, 'path': str(p), 'sha256': sha, 'native_id': row['id']}, row.get('observed_at'), 'dated_owner_observation'))
            summary = {'repositories': len(repos), 'selected': len(records), 'coverage': data.get('coverage'), 'limitations': data.get('limitations'), 'observed_at': data.get('generated_at')}
        elif kind == 'builder_cards':
            from .native_cards import catalog
            summary=catalog(self);sha=digest(summary)
            records.append(evidence(source_id,'catalog','Builder native design catalog','native_card_catalog',summary,{'kind':kind,'path':cfg['path']},truth='saved_native_controls'))
        elif kind == 'metrics':
            data, sha, p = read_json(cfg['path'])
            snapshot_schema(kind, data)
            snapshot = data.get('ecosystem_snapshot') or {}
            summary = {k: snapshot.get(k) for k in ['schema', 'snapshot_date', 'generated_at', 'metrics', 'definitions']}
            records.append(evidence(source_id, 'ecosystem-snapshot', 'Productivity Metrics ecosystem snapshot', 'truth_view', summary, {'kind': kind, 'path': str(p), 'sha256': sha}, snapshot.get('generated_at'), 'dated_owner_observation'))
        elif kind == 'document':
            p = Path(cfg['path']).resolve(strict=True)
            if p.stat().st_size > 1024 * 1024:
                raise Refusal('source_limit', 'Document exceeds 1 MiB.')
            with p.open('rb') as f:
                raw = f.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise Refusal('source_limit', 'Document exceeds 1 MiB.')
            sha = hashlib.sha256(raw).hexdigest()
            records.append(evidence(source_id, str(p), cfg.get('title', p.stem), 'document', raw.decode('utf8')[:12000], {'kind': kind, 'path': str(p), 'sha256': sha}, None, 'source_document'))
            summary = {'bytes': len(raw), 'scope': 'document source, not runtime proof', 'excerpt_truncated': len(raw.decode('utf8')) > 12000}
        elif kind == 'apple_notes':
            from .apple_notes import search
            page=search(self,limit=1);summary={'known':page['total_known'],'scope':page['scope']};sha=digest(summary)
        elif kind == 'secondbrain_chats':
            from .secondbrain_chats import summary as chat_summary
            summary=chat_summary(self);sha=digest(summary)
        elif kind == 'media_delivery':
            summary={'scope':'Registered native media delivery routes; availability is checked when selecting or reading items','lanes':sorted(cfg.get('journals',{})),'activity':'explicit query-only selection; no native dispatch'};sha=digest(cfg)
        elif kind == 'media_catalog':
            from .media import config,SCOPE
            _,p=config(self)
            with readonly(p) as db:
                head=db.execute('SELECT COALESCE(MAX(rowid),0) FROM observations').fetchone()[0]
            summary={'observation_watermark':head,'scope':SCOPE,'activity':'passive catalog lookup; no media fetch or pipeline dispatch'}
            sha=digest(summary)
        elif kind == 'media_status':
            data, sha, p = read_json(cfg['path'], 256 * 1024)
            snapshot_schema(kind, data)
            allowed = ['schema', 'state', 'counts', 'coverage_note', 'error', 'source_coverage', 'last_durable_advance', 'observed_at', 'index_recovery', 'semantic_progress', 'video_progress', 'queue_metrics', 'exceptions']
            summary = {k: data.get(k) for k in allowed if k in data}
            cycle = data.get('cycle') or {}
            if isinstance(cycle, dict):
                summary['cycle'] = {k: cycle[k] for k in ['id', 'state', 'deadline', 'created', 'updated'] if k in cycle}
            summary['activity'] = 'saved owner status; process identity not probed'
            source_time = data.get('observed_at')
            records.append(evidence(source_id, 'status', cfg.get('title', source_id), 'media_status', summary, {'kind': kind, 'path': str(p), 'sha256': sha}, str(source_time) if source_time is not None else None, 'saved_owner_status'))
        elif kind == 'board':
            p = Path(cfg['path']).resolve(strict=True)
            if p.stat().st_size > FILE_LIMIT:
                raise Refusal('source_limit', 'Board log exceeds the admitted ceiling.')
            with p.open('rb') as f:
                raw = f.read(FILE_LIMIT + 1)
            if len(raw) > FILE_LIMIT:
                raise Refusal('source_grew', 'Board grew beyond its admitted ceiling.')
            sha = hashlib.sha256(raw).hexdigest()
            if raw and not raw.endswith(b'\n'):
                raise Refusal('partial_tail', 'Board event tail is incomplete; retain the prior snapshot.')
            events = [json.loads(line) for line in raw.splitlines() if line.strip()]
            from .board_projection import VERSION,SUPPORTED
            tasks = replay_board(events,VERSION)
            for task in tasks[:3000]:
                records.append(evidence(source_id, task['id'], task.get('title') or task['id'], 'task', task,
                    {'kind': kind, 'path': str(p), 'sha256': sha, 'byte_length': len(raw), 'task_id': task['id'], 'projection_version':VERSION}, task.get('updated_at'), 'recorded_work_state'))
            summary = {'tasks': len(tasks), 'selected': len(records), 'events': len(events), 'project_id': cfg.get('project_id'), 'watermark': sha, 'last_event_at': events[-1].get('ts') if events else None}
            summary.update(projection_version=VERSION,unprojected_event_types=sorted({e.get('type','unknown') for e in events if e.get('task_id') and e.get('type') not in SUPPORTED}),omissions=['Only latest comment/review/status receipts, 8 links and 16 blocker records per task; full native history is retained at the owner.','Completion memorials, inherited project-specific gates, estimates and acceptance are not runtime qualification.'])
            sha=digest([sha,VERSION])
        elif kind == 'volume_campaign':
            from .library import inventory
            summary=inventory(self,source_id);sha=digest(summary)
            records.append(evidence(source_id,'coverage','Native Volume Library coverage','history_library',summary,{'kind':'volume_library_coverage','source_id':source_id,'summary_digest':sha},None,'saved_owner_status'))
        elif kind == 'ledger':
            p = Path(cfg['path']).resolve(strict=True)
            with readonly(p) as db:
                stats = [dict(r) for r in db.execute('SELECT * FROM corpus_source_stats ORDER BY source LIMIT 32')]
                edition = db.execute('SELECT * FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone()
                summary = {'sources': stats, 'edition': dict(edition) if edition else None, 'scope': 'indexed owner corpus; not complete acquisition or factual acceptance'}
                sha = digest(summary)
            records.append(evidence(source_id, 'coverage', 'Turns Ledger source coverage', 'history_coverage', summary, {'kind': 'ledger_coverage', 'path': str(p), 'summary_digest': sha}, summary['edition'].get('created_at') if summary['edition'] else None))
        else:
            raise Refusal('unsupported_adapter', 'This source adapter is not implemented.', 400)
        return {'id': source_id, 'kind': kind, 'status': 'available', 'watermark': sha, 'observed_at': now(), 'body': summary, 'records': records}

    def ledger_search(self, source_id, query, after=0, limit=30):
        cfg = self.config.get(source_id)
        if not cfg or cfg['kind'] != 'ledger':
            raise Refusal('source_unavailable', 'Register the native Turns Ledger first.', 404)
        if len(query) > 300 or limit < 1 or limit > 50 or after < 0:
            raise Refusal('query_limit', 'Search accepts 300 characters and 1–50 results.', 400)
        conditions = ['m.row_id>?']; params = [after]; join = ''
        if query.strip():
            join = ' JOIN corpus_fts ON corpus_fts.rowid=m.row_id'
            conditions.append('corpus_fts MATCH ?')
            params.append('"' + query.strip().replace('"', '""') + '"')
        with readonly(cfg['path']) as db:
            rows = [dict(r) for r in db.execute('SELECT m.row_id,m.message_id,m.source,m.native_id,m.role,m.actor,m.attribution,m.model,m.source_time,m.title,substr(m.body,1,1600) AS excerpt FROM corpus_messages m' + join + ' WHERE ' + ' AND '.join(conditions) + ' ORDER BY m.row_id LIMIT ?', params + [limit + 1])]
        more = len(rows) > limit
        return {'items': rows[:limit], 'next_cursor': rows[limit-1]['row_id'] if more else None, 'sort': 'native row order', 'mode': 'literal phrase in owner FTS', 'scope': 'native indexed messages; full text expands only on selection'}

    def ledger_message(self, source_id, message_id):
        cfg = self.config.get(source_id)
        if not cfg or cfg['kind'] != 'ledger':
            raise Refusal('source_unavailable', 'Ledger is not registered.', 404)
        with readonly(cfg['path']) as db:
            row = db.execute('SELECT message_id,source,source_key,native_id,role,actor,attribution,model,source_time,title,substr(body,1,48000) AS body,length(body) AS full_characters,evidence_json,recorded_at FROM corpus_messages WHERE message_id=?', (message_id,)).fetchone()
            if not row:
                raise Refusal('not_found', 'Message is unavailable.', 404)
            result = dict(row)
        result['truncated'] = result['full_characters'] > 48000
        result['owner'] = 'hapa-turns-ledger'
        return result
