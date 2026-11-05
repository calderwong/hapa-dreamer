"""Bounded local discovery. Saved queries and frozen references are distinct."""
import json
import time
from datetime import datetime, timezone
from .store import Refusal, digest, encoded
from .service import unpack, required_text
from .visibility import reason

MAX_BYTES = 8 * 1024 * 1024
FIELDS = {'q', 'type', 'kind', 'source', 'state', 'date_kind', 'from', 'to', 'sort'}


class Access:
    """Reuse exact permission observations only within this single request."""
    def __init__(self, app):
        self.app = app
        self.checked = {}
        self.records = set()

    def __getattr__(self, key):return getattr(self.app, key)

    def check_evidence(self, ev):
        if ev is None:return self.app.check_evidence(ev)
        key = digest(ev)
        if key not in self.checked:
            try:self.checked[key] = (True, self.app.check_evidence(ev))
            except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:self.checked[key] = (False, exc)
        ok, result = self.checked[key]
        if not ok:raise result
        return result

    def permitted_record(self, db, record_id, revision, seen=None):
        from .service import Dreamer
        if (record_id, revision) in self.records:return
        Dreamer.permitted_record(self, db, record_id, revision, seen)
        self.records.add((record_id, revision))


def criteria(value):
    if not isinstance(value, dict) or set(value) - FIELDS:
        raise Refusal('invalid_search', 'Use the declared discovery filters.', 400)
    defaults = dict(q='', type='', kind='', source='', state='', date_kind='saved_time',
                    sort='newest', **{'from': '', 'to': ''})
    out = {**defaults, **value}
    for key, val in out.items():
        if not isinstance(val, str) or len(val) > (300 if key == 'q' else 160):
            raise Refusal('invalid_search', 'Search fields must be bounded text.', 400)
    if out['type'] not in {'', 'evidence', 'record', 'run', 'queue'} or out['sort'] not in {'title', 'newest', 'oldest'} or out['date_kind'] not in {'saved_time', 'source_time'}:
        raise Refusal('invalid_search', 'Choose a supported type, ordering and date meaning.', 400)
    for key in ['from', 'to']:
        if out[key]:
            try:
                if datetime.strptime(out[key], '%Y-%m-%d').strftime('%Y-%m-%d') != out[key]:raise ValueError()
            except ValueError:raise Refusal('invalid_date', 'Dates use YYYY-MM-DD UTC calendar days.', 400)
    if out['from'] and out['to'] and out['from'] > out['to']:
        raise Refusal('invalid_date', 'The start date must precede the end date.', 400)
    return out


def timestamp(value):
    if value is None or value == '':return None
    try:
        if isinstance(value, (float, int)) or str(value).replace('.', '', 1).isdigit():
            return datetime.fromtimestamp(float(value), timezone.utc).isoformat()
        dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        # A date alone or timezone-free source timestamp cannot establish UTC.
        if dt.tzinfo is None:return None
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):return None


def target(item):
    return {k: item[k] for k in ['type', 'id', 'revision', 'digest']}


def excerpt(text):
    """Display an original prose field; matching still inspects full saved text."""
    try:value = json.loads(text)
    except (ValueError, TypeError):value = None
    if isinstance(value, dict):
        text = next((value[k] for k in ['text', 'summary', 'description', 'framing',
                    'question', 'reason', 'objective', 'conclusion', 'purpose',
                    'alternatives_tradeoffs', 'scope'] if isinstance(value.get(k), str)
                    and value[k].strip()), 'Open this result to inspect its structured fields and exact sources.')
    return text[:360] + ('…' if len(text)>360 else '')


def _permit(app, db, typ, row):
    if typ == 'evidence':app.check_evidence(row)
    elif typ == 'record':app.permitted_record(db, row['id'], row['revision'])
    elif typ == 'queue':app.permitted_record(db, row['body']['id'], row['body']['revision'])
    else:
        m = row['manifest'];kind = m.get('kind')
        if kind == 'illustration':app.permitted_record(db, m['set_id'], m['set_revision'])
        elif kind in {'board_delivery', 'knowledge_delivery','card_owner_delivery'}:
            if kind == 'card_owner_delivery':from .card_owner import permission
            elif kind == 'board_delivery':from .board_delivery import permission
            else:from .knowledge import permission
            permission(app, db, m)
        elif kind == 'research':
            from .research import permission, units
            permission(app, db, m, units(db, row['id']))
        elif kind == 'dream_cycle':
            from .cycle import permission, units
            permission(app, db, m, units(db, row['id']))
        elif kind == 'saved_evidence_review':
            for source in m['sources']:
                for ref in source['body'].get('record_ids', []):
                    app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?', (ref,)).fetchone()))
        else:raise Refusal('unknown_run_policy', 'This run has no registered discovery access policy.')


def _item(typ, row):
    if typ == 'evidence':
        title, text, kind, source, state = row['title'], row['excerpt'], row['kind'], row['source_id'], row['truth']
        revision, commitment = row['revision'], row['revision']
        saved, original = row['observed_at'], row['source_time']
    elif typ == 'record':
        title, text, kind, source, state = row['title'], encoded(row['body']), row['kind'], 'hapa-dreamer', row['body'].get('review_state', row['body'].get('layer', 'authored'))
        revision, commitment = row['revision'], row['digest'];saved, original = row['at'], None
    elif typ == 'run':
        title, text, kind, source, state = row['purpose'], row['purpose'], row['manifest'].get('kind', 'unknown'), 'hapa-dreamer', row['status']
        revision, commitment = row['updated_at'], digest(row);saved, original = row['updated_at'], None
    else:
        title, text, kind, source, state = row['body'].get('name', row['id']), encoded(row['body']), 'illustration_item', 'hapa-dreamer', row['state']
        revision, commitment = row['version'], digest(row);saved, original = row['updated_at'], None
    return dict(type=typ, id=row['id'], revision=revision, digest=commitment, title=title,
                text=text, kind=kind, source=source, state=state, saved_time=timestamp(saved),
                source_time=timestamp(original), run_id=row.get('run_id'))


def _catalog(app, db):
    app = Access(app)
    started = time.monotonic();consumed = 0
    current = set()
    versions = []
    for count, s in enumerate(db.execute('SELECT * FROM sources ORDER BY id LIMIT 129'), 1):
        if count > 128:raise Refusal('discovery_limit', 'Source inventory exceeds this discovery scope.', 413)
        consumed += len(encoded(dict(s)).encode())
        if consumed > MAX_BYTES:raise Refusal('discovery_limit', 'Source metadata exceeds its 8 MiB read bound.', 413)
        current.update(json.loads(s['body']).get('record_ids', []))
        versions.append([s['id'], s['watermark'], s['status']])
    queries = [
        ('evidence', 'SELECT * FROM evidence ORDER BY id LIMIT 4001', 4000),
        ('record', 'SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision ORDER BY r.id LIMIT 1001', 1000),
        ('run', 'SELECT * FROM runs ORDER BY id LIMIT 1001', 1000),
        ('queue', 'SELECT * FROM queue ORDER BY id LIMIT 1001', 1000)]
    rows = [];older = 0
    for typ, sql, cap in queries:
        for count, raw in enumerate(db.execute(sql), 1):
            if count > cap:raise Refusal('discovery_limit', 'The local catalog exceeds its declared row bound.', 413)
            consumed += len(encoded(dict(raw)).encode())
            if consumed > MAX_BYTES:raise Refusal('discovery_limit', 'The local catalog exceeds its 8 MiB read bound.', 413)
            if typ == 'evidence' and raw['id'] not in current and raw['kind'] not in {'turn_message', 'library_volume', 'semantic_node', 'media_observation','secondbrain_message'}:
                older += 1;continue
            rows.append((typ, unpack(raw)))
    commitments = [[typ, row['id'], digest(row)] for typ, row in rows]
    stamp = digest([versions, commitments, app.sources.config])
    items = [];excluded = []
    for typ, row in rows:
        if time.monotonic() - started > 5:raise Refusal('discovery_time_limit', 'Discovery exceeded its read window; use the narrower native readers.')
        try:_permit(app, db, typ, row)
        except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
            excluded.append({'type': typ, 'id': row['id'], 'rule': 'current_source_access', **reason(exc)})
            continue
        items.append(_item(typ, row))
    # Native access can change visible membership without a local event.
    stamp = digest([stamp, excluded])
    return items, dict(content_watermark=stamp, source_watermarks=versions,
                      inspected=len(rows), older_observations_omitted=older,
                      serialized_input_bytes=consumed, excluded=excluded,
                      elapsed_seconds=round(time.monotonic()-started, 6))


def _search(app, db, query, after=0, limit=30, watermark=None, collect=False):
    query = criteria(query)
    if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 40:
        raise Refusal('query_limit', 'Use a nonnegative cursor and 1–40 results.', 400)
    if after and not watermark:raise Refusal('watermark_required', 'Continue with the exact query watermark.', 400)
    rows, coverage = _catalog(app, db)
    stamp = digest([coverage['content_watermark'], query])
    if watermark and stamp != watermark:raise Refusal('search_changed', 'Saved observations or filters changed. Start a new search; existing selections remain saved.')
    facets = {k: sorted({str(r[k]) for r in rows}) for k in ['type', 'kind', 'source', 'state']}
    matches = [];unknown = 0
    for r in rows:
        if any(query[k] and query[k] != r[k] for k in ['type', 'kind', 'source', 'state']):continue
        if query['q'].casefold() not in (r['title']+'\n'+r['text']).casefold():continue
        stamp_time = r[query['date_kind']]
        if stamp_time is None:unknown += 1
        if query['from'] or query['to']:
            if stamp_time is None:continue
            day = stamp_time[:10]
            if (query['from'] and day < query['from']) or (query['to'] and day > query['to']):continue
        matches.append(r)
    matches.sort(key=lambda r: (r['type'], r['id'], str(r['revision'])))
    if query['sort'] == 'title':matches.sort(key=lambda r: r['title'].casefold())
    else:
        known = [r for r in matches if r[query['date_kind']] is not None]
        missing = [r for r in matches if r[query['date_kind']] is None]
        known.sort(key=lambda r: r[query['date_kind']], reverse=query['sort']=='newest')
        matches = known + missing
    page = matches[after:after+limit]
    for r in page:r['excerpt'] = excerpt(r.pop('text'))
    result = dict(schema='hapa.dreamer.discovery.v1', criteria=query, watermark=stamp,
                  items=page, total=len(matches), next_cursor=after+limit if after+limit < len(matches) else None,
                  facets=facets, unknown_dates_before_date_filter=unknown, coverage=coverage,
                  scope='Current saved projections and pinned evidence, latest authored editions, run and queue metadata. Native full discussions and Library remain separate readers.',
                  ranking='Literal Unicode-casefolded title/saved-text match; explicit sort, identity tie-break, unknown dates last. Record/queue text includes serialized field names.',
                  date_meaning='Source time is only native evidence time. Saved time is evidence inspection, record creation, or latest run/queue update; all date filters use UTC days.')
    if len(encoded(result).encode()) > 240*1024:raise Refusal('discovery_response_limit', 'Visibility metadata exceeds the response budget; inspect the visibility audit.', 413)
    return (result, [target(r) for r in matches]) if collect else result


def search(app, query, after=0, limit=30, watermark=None):
    with app.store.connect() as db:
        db.execute('BEGIN')
        return _search(app, db, query, after, limit, watermark)


def save(app, payload, key):
    title = required_text(payload, 'title', 200);author = required_text(payload, 'author', 160)
    mode = payload.get('mode');query = criteria(payload.get('criteria', {}))
    if mode not in {'query', 'cohort'}:raise Refusal('invalid_view', 'Choose a saved query or frozen selection.', 400)
    def commit(db):
        view = dict(id='discovery:'+digest(key)[:24], title=title, author=author, mode=mode, criteria=query)
        if mode == 'cohort':
            selected = payload.get('members')
            if not isinstance(selected, list) or not 1 <= len(selected) <= 100:raise Refusal('selection_limit', 'Choose 1–100 exact result identities.', 400)
            requested = [encoded(x) for x in selected]
            if len(set(requested)) != len(selected):raise Refusal('duplicate_member', 'Selection contains duplicate identities.', 400)
            if not payload.get('watermark'):raise Refusal('watermark_required', 'Freeze the search watermark.', 400)
            report, references = _search(app, db, query, 0, 40, payload['watermark'], collect=True)
            found = {encoded(ref):ref for ref in references}
            if any(x not in found for x in requested):raise Refusal('selection_changed', 'Select exact members from this search result.', 400)
            view.update(members=[found[x] for x in requested], watermark=report['watermark'], source_watermarks=report['coverage']['source_watermarks'])
        app.store.event(db, 'discovery.saved', view, view['id'])
        return {'ok': True, **view}
    return app.store.mutation(key, payload, commit)


def saved(app, before=None):
    if before is not None and (type(before) is not int or before < 1):raise Refusal('query_limit', 'Invalid saved-view cursor.', 400)
    with app.store.connect() as db:
        rows = list(db.execute("SELECT seq,at,payload FROM events WHERE type='discovery.saved' AND seq<? ORDER BY seq DESC LIMIT 41", (before or 2**63-1,)))
    items = []
    for row in rows[:40]:
        v = json.loads(row['payload']);v.pop('members', None);v.pop('source_watermarks', None)
        items.append({**v, 'saved_at': row['at'], 'seq': row['seq']})
    return {'items': items, 'next_cursor': rows[39]['seq'] if len(rows)>40 else None}


def detail(app, view_id):
    app = Access(app)
    with app.store.connect() as db:
        row = db.execute("SELECT at,payload FROM events WHERE id=? AND type='discovery.saved'", (view_id,)).fetchone()
        if not row:raise Refusal('not_found', 'Saved discovery view is unavailable.', 404)
        view = json.loads(row['payload']);view['saved_at'] = row['at']
        if view['mode'] == 'query':return view
        items = []
        for ref in view['members']:
            typ = ref['type'];table = {'evidence':'evidence', 'record':'records', 'run':'runs', 'queue':'queue'}[typ]
            sql = 'SELECT * FROM '+table+' WHERE id=?';args = [ref['id']]
            if typ == 'record':sql += ' AND revision=?';args.append(ref['revision'])
            item = unpack(db.execute(sql, args).fetchone())
            try:
                if not item:raise Refusal('not_found', 'Selected identity is unavailable.', 404)
                _permit(app, db, typ, item)
                current = _item(typ, item)
                if target(current) != ref:
                    items.append({**ref, 'visibility': {'code':'selection_changed', 'reason':'Mutable item changed after selection; its original commitment is retained.', 'rule':'frozen_selection'}, 'current_reference':target(current)})
                else:
                    current['excerpt'] = excerpt(current.pop('text'));items.append(current)
            except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
                items.append({**ref, 'visibility': {'rule':'current_source_access', **reason(exc)}})
        view['items'] = items
        if len(encoded(view).encode()) > 240*1024:raise Refusal('discovery_response_limit', 'Frozen selection metadata exceeds the response budget.', 413)
        return view
