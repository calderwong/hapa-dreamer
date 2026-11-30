"""Saved whole-journal acquisition continuation through the existing media owner.

One immutable identity plan; compact per-batch receipts. No native journal writes,
timers, new worker type, reset of consumed attempts, or implicit failed-item retry.
"""
import json
from . import cycle, media_delivery, media_ingest, cycle_owners
from .media import config as catalog_config
from .service import required_text, unpack
from .sources import readonly
from .store import Refusal, digest, encoded, now, MAX_RECORD_BYTES

PREFIX = 'cycle.media.backlog:'
BATCH = 8


def revision_exists(db, uid):
    return db.execute("SELECT 1 FROM sqlite_master WHERE name='dreamer_revision_items'").fetchone() and db.execute('SELECT 1 FROM dreamer_revision_items WHERE uuid=? LIMIT 1', (uid,)).fetchone()


def load(app, db, ref, *, historical=False):
    row = db.execute('SELECT value FROM meta WHERE key=?', (PREFIX+ref['id'],)).fetchone()
    if not row: raise Refusal('backlog_missing', 'The saved acquisition population is unavailable.')
    plan = json.loads(row[0])
    if digest(plan) != ref['digest']: raise Refusal('backlog_changed', 'The frozen acquisition population changed.')
    (media_delivery.read_permission if historical else media_delivery.permission)(app, plan)
    return plan


def attach(app, payload, key):
    if set(payload) != {'run_id', 'lane'}: raise Refusal('backlog_input', 'Choose the dream and media lane.', 400)
    rid = required_text(payload, 'run_id', 160); lane = payload['lane']
    def save(db):
        run = cycle.row(db, rid); units = cycle.units(db, rid)
        cycle.permission(app, db, run['manifest'], units)
        if run['status'] in cycle.TERMINAL or run['status'] == 'paused': raise Refusal('cycle_not_active', 'Resume this dream before attaching work.')
        stage = next((p for p in run['manifest']['stages'] if p['step'] == 7), {})
        unit = next((u for u in units if u['stage'] == '7'), None)
        if stage.get('action') != 'execute' or not unit or unit['status'] == 'accepted':
            raise Refusal('backlog_stage', 'Choose an unfinished connected media stage.')
        result = unit['result']
        if result.get('media_backlog'):
            old = load(app, db, result['media_backlog'])
            if old['lane'] != lane: raise Refusal('backlog_exists', 'This stage already owns another frozen acquisition population.')
            return {'ok': True, 'run_id': rid, 'backlog': result['media_backlog']}
        if result.get('pending_execution'): raise Refusal('backlog_pending', 'Reconcile the saved native action first.')
        child_id = result.get('child_id') or stage['execution']['input_id']
        child = media_ingest.row(db, child_id)
        child_unit = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (child_id,)).fetchone())['result']
        receipt = child_unit.get('receipt') or {}; launch = receipt.get('launch') or {}
        if child['status'] != 'complete' or launch.get('running') is not False or launch.get('registered') is not False:
            raise Refusal('backlog_owner_busy', 'Finish and release the current native media request before attaching acquisition.')
        owner = media_ingest.configuration(app, lane, 'revisions')
        _, journal = media_delivery.configuration(app, lane); _, catalog = catalog_config(app.sources)
        # Freeze every unfinished journal identity, not a selected page. Refuse an
        # oversized plan explicitly; never silently truncate its scope.
        with readonly(journal) as native, readonly(catalog) as cat:
            native.execute('BEGIN'); cat.execute('BEGIN')
            watermark = native.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]
            total = native.execute('SELECT count(*) FROM items').fetchone()[0]
            eligible = []; held = []; rows = []; row_bytes = 2; plan_bytes = 4
            for row in native.execute("SELECT uuid,state,error IS NOT NULL,backup IS NOT NULL,assets IS NOT NULL FROM items WHERE state NOT IN ('indexed','indexed_partial') ORDER BY uuid"):
                rows.append(tuple(row))
                row_bytes += len(encoded(tuple(row)).encode())+1
                if row_bytes > 240*1024:
                    raise Refusal('backlog_plan_bound', 'The complete unfinished population exceeds this plan allocation; no partial plan was saved.')
            ids = [r[0] for r in rows]
            # One catalog pass, rather than thousands of repeated scans of a
            # legacy table that may not have a UUID index. Only matched IDs leave
            # the native reader; no whole-catalog copy or schema change.
            present_ids = {r[0] for r in cat.execute('SELECT DISTINCT uuid FROM photos_backup_files WHERE uuid IN (SELECT value FROM json_each(?))', (encoded(ids),))}
            attempted_ids = {r[0] for r in native.execute('SELECT id FROM calls WHERE id IN (SELECT value FROM json_each(?))', (encoded([uid+'-backup' for uid in ids]),))}
            revision_ids = {r[0] for r in native.execute('SELECT DISTINCT uuid FROM dreamer_revision_items WHERE uuid IN (SELECT value FROM json_each(?))', (encoded(ids),))} if native.execute("SELECT 1 FROM sqlite_master WHERE name='dreamer_revision_items'").fetchone() else set()
            for row in rows:
                uid, state, error, backup, assets = row
                attempted = uid+'-backup' in attempted_ids
                present = uid in present_ids
                revision = uid in revision_ids
                reason = 'prior_attempt_requires_owner_review' if attempted or error or state == 'failed' else 'reuse_existing_original_or_partial_work' if present or backup or assets or revision or state != 'pending' else None
                if reason: held.append([uid, reason])
                else: eligible.append(uid)
                plan_bytes += len(encoded([uid,reason] if reason else uid).encode())+1
                if plan_bytes > 200*1024:
                    raise Refusal('backlog_plan_bound', 'The complete unfinished population exceeds this plan allocation; no partial plan was saved.')
        plan = {'kind': 'media_acquisition_backlog', 'cycle_id': rid, 'lane': lane, 'created': now(),
                'journal_event_watermark': watermark, 'journal_total': total,
                'eligible': eligible, 'held': held, 'owner_digest': digest(owner),
                'source_config_digest': digest(app.sources.config.get(media_delivery.SOURCE)),
                'catalog_config_digest': digest(app.sources.config.get('photos-catalog')),
                'scope': 'All unfinished identities in the native acquisition journal at the saved watermark. The wider Photos census, new arrivals, cultivation and independent protection remain separate required scope.'}
        if len(encoded(plan).encode()) > MAX_RECORD_BYTES: raise Refusal('backlog_plan_bound', 'Acquisition plan exceeds its allocation.')
        pid = digest(plan)
        ref = {'id': pid, 'digest': pid, 'lane': lane, 'target': len(eligible)+len(held),
               'eligible': len(eligible), 'held': len(held), 'cursor': 0, 'active_child': None,
               'state': 'ready', 'journal_event_watermark': watermark}
        db.execute('INSERT INTO meta VALUES(?,?)', (PREFIX+pid, encoded(plan)))
        result.update(media_backlog=ref, execution_blocked=False, execution_error=None,
                      reason='Unfinished acquisition population saved. Start / continue advances eligible identities; prior attempts remain held by name.')
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?', ('held', encoded(result), now(), rid, unit['id']))
        app.store.event(db, 'cycle.media_backlog_attached', {'run_id': rid, **ref}, key)
        return {'ok': True, 'run_id': rid, 'backlog': ref}
    return app.store.mutation(key, payload, save)




def resolve_held(app, payload, key):
    """Reuse one exact accepted owner result; never retry a held acquisition."""
    if set(payload) != {'run_id','action','uuid','child_id','reason'}:
        raise Refusal('backlog_resolution_input', 'Name the held identity and its accepted owner result.', 400)
    rid=required_text(payload,'run_id',160); uid=required_text(payload,'uuid',100)
    reason=required_text(payload,'reason',2000); child_id=required_text(payload,'child_id',160)
    def save(db):
        run=cycle.row(db,rid);us=cycle.units(db,rid);cycle.permission(app,db,run['manifest'],us)
        if run['status'] in cycle.TERMINAL or run['status']=='paused':raise Refusal('cycle_not_active','This dream is stopped.')
        u=next(x for x in us if x['stage']=='7');ref=u['result'].get('media_backlog')
        if not ref:raise Refusal('backlog_missing','No saved acquisition population exists.')
        plan=load(app,db,ref)
        if uid not in dict(plan['held']):raise Refusal('backlog_resolution_identity','This identity is not in the saved held population.')
        child=media_ingest.row(db,child_id);m=child['manifest']
        if m.get('lane')!=plan['lane'] or m.get('mode')!='revisions' or uid not in m.get('uuids',[]):
            raise Refusal('backlog_resolution_owner','The owner request does not include this exact held Photos identity.')
        value=cycle_owners.outcome(app,db,{'id':child_id})
        state=unpack(db.execute('SELECT * FROM units WHERE run_id=?',(child_id,)).fetchone())['result']
        receipt=state.get('receipt') or {};launch=receipt.get('launch') or {}
        item=next((i for i in receipt.get('items',[]) if i['uuid']==uid),None)
        if not value['satisfied'] or launch.get('running') is not False or not item or item['state']!='indexed' or not (item.get('result') or {}).get('edition'):
            raise Refusal('backlog_resolution_unfinished','Inspect the exact completed owner request and indexed edition before linking it.')
        entry={'uuid':uid,'child_id':child_id,'edition':item['result']['edition'],'receipt_digest':value['receipt_digest'],'at':now(),'reason':reason}
        resolutions=ref.get('held_resolutions',{})
        if uid in resolutions:
            if (resolutions[uid]['child_id'],resolutions[uid]['edition'])!=(child_id,entry['edition']):raise Refusal('backlog_resolution_conflict','This identity already links another accepted result.')
            return {'ok':True,'run_id':rid,'resolution':resolutions[uid],'reused':True}
        revised={**ref,'held_resolutions':{**resolutions,uid:entry},'held_remaining':len(plan['held'])-len(resolutions)-1}
        result={**u['result'],'media_backlog':revised}
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id=?',(encoded(result),now(),rid,u['id']))
        cycle.invalidate_context(db,rid,7)
        app.store.event(db,'cycle.media_backlog_held_resolved',{'run_id':rid,**entry},key)
        return {'ok':True,'run_id':rid,'resolution':entry,'backlog':revised}
    return app.store.mutation(key,payload,save)


def reconcile_owner(app, payload, key):
    """Adopt reviewed code for future batches, preserving the immutable plan."""
    if set(payload) != {'run_id', 'action', 'previous_digest', 'current_digest', 'reason'}:
        raise Refusal('backlog_revision_input', 'Name the previous and reviewed owner revisions and the repair reason.', 400)
    rid = required_text(payload, 'run_id', 160)
    reason = required_text(payload, 'reason', 2000)
    def save(db):
        run = cycle.row(db, rid); us = cycle.units(db, rid)
        cycle.permission(app, db, run['manifest'], us)
        if run['status'] in cycle.TERMINAL or run['status'] == 'paused':
            raise Refusal('cycle_not_active', 'This dream is stopped.')
        u = next(x for x in us if x['stage'] == '7')
        ref = u['result'].get('media_backlog')
        if not ref or ref.get('active_child') or u['result'].get('pending_execution') or ref['cursor'] < BATCH:
            raise Refusal('backlog_owner_busy', 'Finish and checkpoint the active native batch before adopting a reviewed owner.')
        plan = load(app, db, ref)
        previous = ref.get('owner_digest', plan['owner_digest'])
        current = media_ingest.configuration(app, plan['lane'], 'revisions')
        if payload['previous_digest'] != previous or payload['current_digest'] != digest(current):
            raise Refusal('backlog_revision_changed', 'Owner revisions differ from the reviewed transition.')
        last = db.execute("SELECT value FROM meta WHERE key LIKE ? ORDER BY CAST(json_extract(value,'$.start') AS INTEGER) DESC LIMIT 1", (PREFIX+ref['id']+':batch:%',)).fetchone()
        old = media_ingest.row(db, json.loads(last[0])['child_id'])['manifest']['owner_config']
        if digest(old) != previous or set(old['files']) != set(current['files']) or {k:v for k,v in old.items() if k != 'files'} != {k:v for k,v in current.items() if k != 'files'}:
            raise Refusal('backlog_owner_retarget', 'Only reviewed code changes on the same owner, interpreter and entrypoint can be adopted.')
        changes = {k: {'before':old['files'][k], 'after':current['files'][k]} for k in old['files'] if old['files'][k] != current['files'][k]}
        if not changes: raise Refusal('backlog_revision_unchanged', 'There is no owner code change to reconcile.')
        transition = {'previous_digest':previous, 'current_digest':digest(current), 'changes':changes, 'reason':reason, 'at':now(), 'cursor':ref['cursor']}
        revised = {**ref, 'owner_digest':digest(current), 'owner_revisions':[ *ref.get('owner_revisions', []), transition]}
        result = {**u['result'], 'media_backlog':revised, 'execution_blocked':False, 'execution_error':None,
                  'reason':'Reviewed owner code adopted for future acquisition; completed batches and frozen native requests retained.'}
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id=?', (encoded(result), now(), rid, u['id']))
        app.store.event(db, 'cycle.media_backlog_owner_reconciled', {'run_id':rid, **transition}, key)
        return {'ok':True, 'run_id':rid, 'backlog':revised}
    return app.store.mutation(key, payload, save)


def next_action(app, run, unit):
    ref = unit['result']['media_backlog']
    with app.store.connect() as db:
        plan = load(app, db, ref)
        if acquisition_complete(db, ref, plan):
            return {'complete': True, 'reason': 'All '+str(ref['target'])+' identities in this acquisition backlog are indexed or reused from accepted owner results. Historical video analysis and further cultivation are separate work.',
                    'progress': {**ref, 'state': 'complete'}}
        if not ref.get('active_child') and digest(media_ingest.configuration(app, plan['lane'], 'revisions')) != ref.get('owner_digest', plan['owner_digest']):
            raise Refusal('backlog_owner_changed', 'Reconcile the acquisition owner revision before continuing.')
        if ref['cursor'] >= len(plan['eligible']):
            return {'reason': 'Eligible acquisition work is indexed. '+str(len(plan['held'])-len(ref.get('held_resolutions',{})))+' identities still require owner review/reuse; wider census coverage and cultivation remain open.', 'progress': {**ref, 'state': 'eligible_complete'}}
        uuids = plan['eligible'][ref['cursor']:ref['cursor']+BATCH]
        if not ref.get('active_child'):
            # State changes at the owner must not cause a second acquisition.
            _, journal = media_delivery.configuration(app, plan['lane']); _, catalog = catalog_config(app.sources)
            with readonly(journal) as native, readonly(catalog) as cat:
                for uid in uuids:
                    item = native.execute('SELECT state,error,backup,assets FROM items WHERE uuid=?', (uid,)).fetchone()
                    if not item or item[0] != 'pending' or any(item[i] for i in (1,2,3)) or revision_exists(native,uid) or native.execute('SELECT 1 FROM calls WHERE id=?', (uid+'-backup',)).fetchone() or cat.execute('SELECT 1 FROM photos_backup_files WHERE uuid=?', (uid,)).fetchone():
                        return {'reason': 'Native work changed for '+uid+'. Reconcile and reuse its result before dispatch; this population remains saved.'}
            return {'operation': 'media_prepare', 'args': {'mode': 'revisions', 'lane': plan['lane'], 'uuids': uuids,
                    'purpose': 'Continue the whole saved unfinished Photos journal for dream '+run['id']+'; preserve historical attempts.'}}
        child = media_ingest.row(db, ref['active_child'])
        m = child['manifest']
        if m.get('uuids') != uuids or m.get('lane') != plan['lane'] or m.get('mode') != 'revisions' or digest(m['owner_config']) != ref.get('owner_digest', plan['owner_digest']):
            raise Refusal('backlog_child_changed', 'The native request does not match this saved acquisition batch.')
        state = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (child['id'],)).fetchone())['result']
        receipt = state.get('receipt') or {}; launch = receipt.get('launch') or {}
        if state.get('error') or receipt.get('stop_requested') or child['status'] in {'held','stopped','stop_requested','needs_attention','needs_review','complete_with_exceptions'}:
            return {'reason': state.get('error') or 'This exact acquisition batch needs owner review. No automatic retry or replacement was allocated.'}
        if launch.get('running'): return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': 'inspect'}}
        if child['status'] == 'complete':
            outcome = cycle_owners.outcome(app, db, {'id': child['id']})
            if not outcome['satisfied'] or outcome['accepted'] != len(uuids): return {'reason': 'The finished batch has not established exact original/catalog/search correspondence for every identity.'}
            if launch.get('registered'): return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': 'release'}}
            if launch.get('registered') is not False or launch.get('running') is not False: return {'reason': 'Verify native job release before advancing acquisition.'}
            return {'operation': 'backlog_checkpoint', 'args': {'run_id': run['id'], 'child_id': child['id'], 'cursor': ref['cursor']}}
        action = 'reconcile' if state.get('pending') else 'prepare' if not receipt else 'dispatch' if child['status'] in {'prepared','yielded'} else 'reconcile'
        return {'operation': 'media_advance', 'args': {'run_id': child['id'], 'action': action}}


def checkpoint(app, payload, key):
    def save(db):
        run = cycle.row(db, payload['run_id']); us = cycle.units(db, run['id'])
        cycle.permission(app, db, run['manifest'], us)
        if run['status'] in cycle.TERMINAL or run['status'] == 'paused': raise Refusal('cycle_not_active', 'This dream is stopped.')
        u = next(x for x in us if x['stage'] == '7'); ref = u['result']['media_backlog']; plan = load(app, db, ref)
        if (ref['cursor'], ref['active_child']) != (payload['cursor'], payload['child_id']): raise Refusal('backlog_cursor_changed', 'The acquisition cursor changed.')
        outcome = cycle_owners.outcome(app, db, {'id': payload['child_id']})
        size = min(BATCH, len(plan['eligible'])-ref['cursor'])
        if not outcome['satisfied'] or outcome['accepted'] != size: raise Refusal('backlog_incomplete', 'The batch is not fully indexed.')
        child_unit = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (payload['child_id'],)).fetchone())['result']
        launch = (child_unit.get('receipt') or {}).get('launch') or {}
        if launch.get('registered') is not False or launch.get('running') is not False: raise Refusal('backlog_owner_busy', 'Release the completed native job first.')
        entry = {'child_id': payload['child_id'], 'start': ref['cursor'], 'end': ref['cursor']+size, 'receipt_digest': outcome['receipt_digest']}
        db.execute('INSERT INTO meta VALUES(?,?)', (PREFIX+ref['id']+':batch:'+str(ref['cursor']), encoded(entry)))
        ref = {**ref, 'cursor': entry['end'], 'active_child': None, 'state': 'ready'}
        result = {**u['result'], 'media_backlog': ref}
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=? AND id=?', (encoded(result), now(), run['id'], u['id']))
        app.store.event(db, 'cycle.media_backlog_checkpoint', {'run_id': run['id'], **entry}, key)
        return {'ok': True, 'run_id': payload['child_id'], 'state': 'batch_indexed', 'backlog': ref}
    return app.store.mutation(key, payload, save)


def committed_batches(db, ref, plan):
    regular=[json.loads(r[0]) for r in db.execute("SELECT value FROM meta WHERE key LIKE ? ORDER BY CAST(json_extract(value,'$.start') AS INTEGER)",(PREFIX+ref['id']+':batch:%',))]
    recovered=[{**entry,'start':len(plan['eligible'])+i,'end':len(plan['eligible'])+i+1,'reused_held':True}
               for i,(uid,_) in enumerate(plan['held']) if (entry:=ref.get('held_resolutions',{}).get(uid))]
    return regular+recovered


def acquisition_complete(db, ref, plan):
    """Use durable accepted checkpoints; never equate an exhausted cursor with success."""
    eligible = len(plan['eligible'])
    held = {uid for uid, _ in plan['held']}
    if (ref.get('active_child') or ref.get('cursor') != eligible or
            ref.get('target') != eligible+len(held) or
            set(ref.get('held_resolutions', {})) != held):
        return False
    cursor = 0
    for batch in committed_batches(db, ref, plan):
        if not batch.get('child_id') or not batch.get('receipt_digest'):
            return False
        if batch.get('reused_held'):
            if not batch.get('edition'):
                return False
            continue
        if batch['start'] != cursor or batch['end'] != min(cursor+BATCH, eligible):
            return False
        cursor = batch['end']
    return cursor == eligible


def detail(app, rid, offset=0, limit=50):
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100: raise Refusal('backlog_page', 'Invalid acquisition page.', 400)
    with app.store.connect() as db:
        run = cycle.row(db, rid); us = cycle.units(db, rid); cycle.permission(app, db, run['manifest'], us)
        ref = next(u for u in us if u['stage']=='7')['result'].get('media_backlog')
        if not ref: raise Refusal('backlog_missing', 'Attach the unfinished acquisition population first.', 404)
        plan = load(app, db, ref, historical=True); all_items = [{'uuid':uid, 'state':'indexed' if i < ref['cursor'] else 'active' if ref.get('active_child') and i < ref['cursor']+BATCH else 'pending'} for i,uid in enumerate(plan['eligible'])]+[{'uuid':uid,'state':'indexed' if uid in ref.get('held_resolutions',{}) else 'held','reason':reason, 'resolution':ref.get('held_resolutions',{}).get(uid)} for uid,reason in plan['held']]
        batches = committed_batches(db,ref,plan)[offset//BATCH:offset//BATCH+limit]
        return {'run_id': rid, 'backlog': ref, 'scope': plan['scope'], 'journal_total': plan['journal_total'], 'items': all_items[offset:offset+limit], 'next_offset': offset+limit if offset+limit < len(all_items) else None, 'batches':batches}


def reading_batch(app, rid, start=0):
    """Resolve committed acquisition membership to native reading editions.

    No latest-by-filename matching: each edition comes from the exact child
    receipt. Reading/attaching material is not cultivation completion.
    """
    if type(start) is not int or start < 0:
        raise Refusal('backlog_page', 'Choose the start of a completed acquisition batch.', 400)
    with app.store.connect() as db:
        run = cycle.row(db, rid); us = cycle.units(db, rid)
        cycle.permission(app, db, run['manifest'], us)
        ref = next(u for u in us if u['stage'] == '7')['result'].get('media_backlog')
        if not ref: raise Refusal('backlog_missing', 'This dream has no saved acquisition population.', 404)
        plan = load(app, db, ref, historical=True)
        batch=next((b for b in committed_batches(db,ref,plan) if b['start']==start),None)
        if not batch: raise Refusal('batch_unfinished', 'This acquisition batch has not committed its indexed result.', 409)
        child = media_ingest.row(db,batch['child_id'])
        media_delivery.read_permission(app, child['manifest'])
        unit = unpack(db.execute('SELECT * FROM units WHERE run_id=?', (child['id'],)).fetchone())
        items = (unit['result'].get('receipt') or {}).get('items', [])
        expected = [batch['uuid']] if batch.get('reused_held') else plan['eligible'][batch['start']:batch['end']]
        if batch.get('reused_held'): items=[i for i in items if i['uuid']==batch['uuid']]
        if (len(items) != len(expected) or sorted(i['uuid'] for i in items) != sorted(expected) or
            any(i.get('state') != 'indexed' or not (i.get('result') or {}).get('edition') for i in items)):
            raise Refusal('batch_reading_unavailable', 'The exact completed batch does not expose every resource edition; inspect its native receipt.')
        editions = []; _, catalog = catalog_config(app.sources)
        with readonly(catalog) as native:
            for item in items:
                edition = item['result']['edition']
                row = native.execute('SELECT uuid,substr(metadata,1,16385) metadata FROM photos_resource_editions WHERE id=?', (edition,)).fetchone()
                if not row or row['uuid'] != item['uuid']:
                    raise Refusal('batch_reading_changed', 'The resource edition does not match the committed Photos identity.')
                if len(row['metadata'].encode()) > 16384: raise Refusal('source_limit', 'Edition metadata exceeds the reading allocation.', 413)
                metadata = json.loads(row['metadata'])
                editions.append({'uuid': item['uuid'], 'edition': edition,
                                 'title': metadata.get('original_filename') or item['uuid'],
                                 'captured_at': metadata.get('creation_date')})
        return {'run_id': rid, 'batch': batch, 'items': editions,
                'scope': 'All identities in this committed acquisition batch. Open every edition and its continuation pages; attached citations and saved outputs remain separate from full-source completion.'}
