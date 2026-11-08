"""Bounded local discovery. Saved queries and frozen references are distinct."""
import json
import time
from datetime import datetime, timezone
from .store import Refusal, digest, encoded
from .service import unpack, required_text
from .visibility import reason

MAX_BYTES = 8 * 1024 * 1024
FACETS = ('family','project','goal','actor','model','run','media_type','queue_state','tag','priority')
FIELDS = {'q', 'type', 'kind', 'source', 'state', 'date_kind', 'from', 'to', 'sort', *FACETS}
UNKNOWN = '__unknown__'
NATIVE_GROUPS = ('messages', 'media', 'volumes', 'conversations', 'concepts')
NATIVE_FILTER_FIELDS = {'family', 'actor', 'model', 'tag', 'date_kind', 'from', 'to', 'sort'}


def native_filters(value):
    if not isinstance(value, dict) or set(value) - NATIVE_FILTER_FIELDS:
        raise Refusal('invalid_native_search', 'Use declared native metadata filters.', 400)
    out = dict(family='', actor='', model='', tag='', date_kind='source_time', sort='native', **{'from':'', 'to':''})
    out.update(value)
    if any(not isinstance(v, str) or len(v)>1024 for v in out.values()):
        raise Refusal('invalid_native_search', 'Native metadata filters must be bounded text.', 400)
    if out['date_kind'] not in {'source_time', 'recorded_time', 'capture_time'} or out['sort'] not in {'native','title','newest','oldest','relevance'}:
        raise Refusal('invalid_native_search', 'Choose a declared native date meaning and ordering.', 400)
    # Reuse the saved-search UTC range validator without inventing date aliases.
    criteria({'from':out['from'], 'to':out['to']})
    return out


def native_criteria(value):
    """Reusable native query intent, never a result snapshot or dispatch grant."""
    if not isinstance(value, dict) or set(value) - {'groups', 'media_kind', 'concept_level', 'filters'}:
        raise Refusal('invalid_native_search', 'Use declared native search settings.', 400)
    groups = value.get('groups', [])
    if (not isinstance(groups, list) or len(groups) > len(NATIVE_GROUPS) or
        any(not isinstance(g, str) or g not in NATIVE_GROUPS for g in groups) or
        len(set(groups)) != len(groups)):
        raise Refusal('invalid_native_search', 'Choose each supported native source group at most once.', 400)
    kind = value.get('media_kind', '');level = value.get('concept_level', 'topics')
    if kind not in ('', 'image', 'video') or level not in ('topics', 'chapters', 'bodies', 'libraries'):
        raise Refusal('invalid_native_search', 'Choose a supported media type and concept level.', 400)
    out = {'groups': [g for g in NATIVE_GROUPS if g in groups], 'media_kind': kind, 'concept_level': level}
    if 'filters' in value:out['filters'] = native_filters(value['filters'])
    return out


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
                    sort='newest', **{'from': '', 'to': ''}, **{k:'' for k in FACETS})
    out = {**defaults, **value}
    for key, val in out.items():
        if not isinstance(val, str) or len(val) > (1024 if key in FACETS else 300 if key == 'q' else 160):
            raise Refusal('invalid_search', 'Search fields must be bounded text.', 400)
    if out['type'] not in {'', 'evidence', 'record', 'run', 'queue'} or out['sort'] not in {'title', 'newest', 'oldest', 'priority', 'relevance'} or out['date_kind'] not in {'saved_time', 'source_time', 'capture_time', 'discovery_time', 'update_time', 'freshness_time'}:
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
        elif kind == 'knowledge_withdrawal':
            from .knowledge_withdrawal import permission
            permission(app,db,m)
        elif kind in {'capture_preview','capture_execution'}:
            from .capture import read_permission
            read_permission(app.sources,m)
        elif kind in {'media_delivery','media_ingest'}:
            from .media_delivery import permission
            permission(app,m)
        elif kind == 'media_review':
            from .media_review import permission
            permission(app,m,db,row['id'])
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


def declared_facets(typ, row):
    """Exact declared fields only; no actor/goal inference from prose or links."""
    body=row.get('body') or row.get('manifest') or {}
    loc=row.get('locator') or {}
    attribution=loc.get('attribution_profile') if isinstance(loc.get('attribution_profile'),dict) else {}
    if typ=='evidence':
        try:body=json.loads(row['excerpt'])
        except (ValueError,TypeError):body={}
        if not isinstance(body,dict):body={}
    def values(*entries):
        out=[]
        for entry in entries:
            for value in entry if isinstance(entry,list) else [entry]:
                if isinstance(value,str) and value and value not in out:out.append(value)
        return out
    goals=[r.get('id') for r in body.get('objectives',[]) if isinstance(r,dict)] if isinstance(body.get('objectives'),list) else []
    if row.get('kind')=='goal':goals.append(row['id'])
    event=body.get('latest_event') if isinstance(body.get('latest_event'),dict) else {}
    return {
        'family':values(loc.get('platform'),loc.get('source'),attribution.get('harness')),
        'project':values(body.get('project_id'),(body.get('baseline') or {}).get('project_id') if isinstance(body.get('baseline'),dict) else None),
        'goal':values(goals),'actor':values(loc.get('actor'),loc.get('author'),body.get('author'),body.get('actor'),event.get('actor')),
        'model':values(loc.get('model'),body.get('model')),
        'run':values(row.get('run_id'),row['id'] if typ=='run' else None,body.get('run_id')),
        'media_type':values(loc.get('media_kind'),body.get('media_kind')),
        'queue_state':values(row.get('state') if typ=='queue' else None),
        'tag':values(body.get('tags'),loc.get('tags')),
        'priority':values(body.get('priority')),
    }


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
                source_time=timestamp(original), run_id=row.get('run_id'), facets=declared_facets(typ,row),
                discovery_time=timestamp(saved) if typ=='evidence' else None,
                update_time=timestamp(saved) if typ in {'run','queue','record'} else None,
                freshness_time=timestamp(saved),freshness_basis='Saved observation time' if typ=='evidence' else 'Saved edition or run/queue update time',
                capture_dates=(row.get('locator') or {}).get('capture_dates'),
                capture_time=timestamp((row.get('locator') or {}).get('captured_at')))


def _catalog(app, db):
    app = Access(app)
    started = time.monotonic();consumed = 0
    versions = [];freshness={}
    for count, s in enumerate(db.execute('SELECT * FROM sources ORDER BY id LIMIT 129'), 1):
        if count > 128:raise Refusal('discovery_limit', 'Source inventory exceeds this discovery scope.', 413)
        consumed += len(encoded(dict(s)).encode())
        if consumed > MAX_BYTES:raise Refusal('discovery_limit', 'Source metadata exceeds its 8 MiB read bound.', 413)
        versions.append([s['id'], s['watermark'], s['status']])
        body=json.loads(s['body']);maintenance=body.get('maintenance',{})
        freshness[s['id']]={'at':maintenance.get('last_good_read_at') or (s['observed_at'] if s['status']=='available' else None),
                            'status':s['status'],'record_ids':body.get('record_ids',[])}
    queries = [
        ('evidence', "SELECT * FROM evidence WHERE id IN (SELECT j.value FROM sources s,json_each(s.body,'$.record_ids') j) OR kind IN ('turn_message','library_volume','semantic_node','media_observation','media_edition','secondbrain_message','external_research') ORDER BY id LIMIT 4001", 4000),
        ('record', 'SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision ORDER BY r.id LIMIT 1001', 1000),
        ('run', 'SELECT * FROM runs ORDER BY id LIMIT 1001', 1000),
        ('queue', 'SELECT * FROM queue ORDER BY id LIMIT 1001', 1000)]
    rows = [];older = db.execute('SELECT count(*) FROM evidence').fetchone()[0]
    for typ, sql, cap in queries:
        for count, raw in enumerate(db.execute(sql), 1):
            if count > cap:raise Refusal('discovery_limit', 'The local catalog exceeds its declared row bound.', 413)
            consumed += len(encoded(dict(raw)).encode())
            if consumed > MAX_BYTES:raise Refusal('discovery_limit', 'The local catalog exceeds its 8 MiB read bound.', 413)
            if typ == 'evidence':older -= 1
            rows.append((typ, unpack(raw)))
    commitments = [[typ, row['id'], digest(row)] for typ, row in rows]
    stamp = digest([versions, commitments, app.sources.config, freshness])
    items = [];excluded = []
    for typ, row in rows:
        if time.monotonic() - started > 5:raise Refusal('discovery_time_limit', 'Discovery exceeded its read window; use the narrower native readers.')
        try:_permit(app, db, typ, row)
        except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
            excluded.append({'type': typ, 'id': row['id'], 'rule': 'current_source_access', **reason(exc)})
            continue
        item=_item(typ, row)
        if typ=='evidence':
            cfg=app.sources.config.get(row['source_id'],{})
            if isinstance(cfg.get('project_id'),str):item['facets']['project']=[cfg['project_id']]
            f=freshness.get(row['source_id'],{})
            if row['id'] in f.get('record_ids',[]):
                item['freshness_time']=timestamp(f.get('at'))
                item['freshness_basis']='Last successful source snapshot read; current source status: '+f['status']
        items.append(item)
    # Queue model facets come only from a run admitted by the same access pass.
    run_facets={r['id']:r['facets'] for r in items if r['type']=='run'}
    for r in items:
        if r['type']=='queue' and r['run_id'] in run_facets:r['facets']['model']=run_facets[r['run_id']]['model']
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
    facets.update({k:sorted({v for r in rows for v in (r['facets'][k] or [UNKNOWN])}) for k in FACETS})
    matches = [];unknown = 0
    for r in rows:
        if any(query[k] and query[k] != r[k] for k in ['type', 'kind', 'source', 'state']):continue
        if any(query[k] and query[k] not in (r['facets'][k] or [UNKNOWN]) for k in FACETS):continue
        phrase=query['q'].casefold();title=r['title'].casefold();text=r['text'].casefold()
        if phrase not in title+'\n'+text:continue
        r['relevance']=0 if not phrase else (100 if phrase==title else 50 if phrase in title else 0)+min(text.count(phrase),20)
        stamp_time = r[query['date_kind']]
        if stamp_time is None:unknown += 1
        if query['from'] or query['to']:
            if stamp_time is None:continue
            day = stamp_time[:10]
            if (query['from'] and day < query['from']) or (query['to'] and day > query['to']):continue
        matches.append(r)
    matches.sort(key=lambda r: (r['type'], r['id'], str(r['revision'])))
    if query['sort']=='priority':matches.sort(key=lambda r:min([int(v[1]) for v in r['facets']['priority'] if v.upper() in {'P0','P1','P2','P3'}] or [99]))
    elif query['sort']=='relevance':matches.sort(key=lambda r:r['relevance'],reverse=True)
    elif query['sort'] == 'title':matches.sort(key=lambda r: r['title'].casefold())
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
                  scope='Current saved projections and pinned evidence, latest authored editions, run and queue metadata. Native indexes are searched in separately scoped groups on this screen.',
                  ranking='Entire admitted current saved scope. Literal relevance: exact title100/contained title50 plus at most20 text occurrences; no semantic similarity. Priority P0–P3 then unknown. Exact identity tie-break; unknown dates last. Record/queue text includes field names.',
                  date_meaning='Source time: native evidence declaration. Discovery: evidence inspection. Capture: explicit captured_at or qualified media precision-interval lower bound only. Freshness: last successful snapshot read, pinned observation, or saved edition/run/queue update; not proof the underlying source is current. Update: saved record edition or run/queue update. Saved: existing mixed inspection/creation/update field. UTC days; missing fields remain unknown.', facet_meaning='Declared metadata only; actor is a declaration, not proven human authorship. Goal uses exact declared objective IDs, not inferred relevance. __unknown__ selects absent metadata. Filters do not infer missing associations.')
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
    native = native_criteria(payload['native']) if 'native' in payload else None
    if native is not None and mode != 'query':
        raise Refusal('invalid_native_search', 'Native query settings belong to reusable queries, not frozen saved identities.', 400)
    if native and native['groups'] and len(query['q']) > 200:
        raise Refusal('invalid_native_search', 'Native search phrases are limited to 200 characters.', 400)
    def commit(db):
        view = dict(id='discovery:'+digest(key)[:24], title=title, author=author, mode=mode, criteria=query)
        if native is not None:view['native'] = native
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
