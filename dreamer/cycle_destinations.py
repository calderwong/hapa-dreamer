"""Read back a dream's actual outputs. No publication, generation or owner writes.

One explicit/native check per continuation, through existing bounded adapters.
Stable per-binding checks survive restart; failed checks do not auto-repeat.
"""
import json
import time
from .store import Refusal, digest, encoded, now
from .service import unpack

OWNERS = {'research': 'knowledge_delivery', 'board_proposal': 'board_delivery',
          'card_set': 'card_owner_delivery'}
LABELS = {'knowledge_delivery': 'Second Brain', 'board_delivery': 'Kanban board',
          'card_owner_delivery': 'Avatar Builder · exact designs'}


def inventory(app, db, run, units):
    # Retain every historical edition in the cycle. Check the latest committed
    # edition of each output, not an obsolete edition against a newer delivery.
    heads = {}
    for unit in units:
        if unit['stage'] in {'6', '11'}: continue
        for ref in unit['result'].get('outputs', []):
            if ref.get('type') == 'record' and ref.get('revision', 0) > heads.get(ref['id'], {}).get('revision', 0):
                heads[ref['id']] = ref
    local, owners = [], []
    for ref in heads.values():
        saved = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (ref['id'], ref['revision'])).fetchone())
        app.permitted_record(db, ref['id'], ref['revision'])
        head = db.execute('SELECT MAX(revision) FROM records WHERE id=?', (ref['id'],)).fetchone()[0]
        state = 'current' if saved and saved['digest'] == ref['digest'] and head == ref['revision'] else 'changed'
        local.append({'destination': 'Dreamer · '+ref['kind'].replace('_',' '), 'record': ref,
            'title': saved['title'] if saved else ref['id'], 'state': state,
            'reason': 'Exact saved edition is readable and remains the current head.' if state == 'current' else 'A newer or different edition needs reconciliation.', 'head_revision': head})
        kind = OWNERS.get(ref['kind'])
        # Only native research dossiers have this delivery contract; other
        # research notes are local, not silently presented as delivered articles.
        if kind == 'knowledge_delivery' and saved['body'].get('schema') != 'hapa.dreamer.research-dossier.v1': continue
        if not kind: continue
        exact = {'id': ref['id'], 'revision': ref['revision'], 'digest': ref['digest']}
        matches = [unpack(r) for r in db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')=? AND json_extract(manifest,'$.record.id')=? AND json_extract(manifest,'$.record.revision')=? ORDER BY created_at DESC", (kind, ref['id'], ref['revision']))]
        match = next((r for r in matches if r['manifest']['record'] == exact), None)
        item = {'destination': LABELS[kind], 'kind': kind, 'record': exact, 'title': saved['title'],
                'state': 'waiting', 'reason': 'No exact native handoff exists for this edition.'}
        if match:
            from .cycle_owners import linked_run, outcome
            linked_run(app, db, {'id': match['id']})
            u = unpack(db.execute("SELECT * FROM units WHERE run_id=? AND stage='owner_delivery'", (match['id'],)).fetchone())
            result = u['result']; receipt = result.get('receipt') or {}
            satisfied = outcome(app, db, {'id': match['id']})['satisfied']
            if kind == 'card_owner_delivery':
                # Design freshness is distinct from separately authorized image
                # generation, local origin custody, and fleet publication.
                satisfied = match['status'] == 'acknowledged' and receipt.get('fresh') is True and receipt.get('imported', {}).get('set') == exact
            if kind == 'card_owner_delivery':
                origins=[]
                for q in db.execute('SELECT body FROM queue WHERE run_id=? ORDER BY id',(match['manifest']['illustration_run'],)):
                    body=json.loads(q[0]); custody=body.get('custody_receipt') or {}
                    exact_source={k:body[k] for k in ('id','revision')};exact_source['digest']=body['design_digest']
                    verified=custody.get('ok') is True and custody.get('exists') is True and custody.get('source')==exact_source and bool((custody.get('receipt') or {}).get('cardCoreKey'))
                    origins.append({'source':exact_source,'state':'origin_verified' if verified else 'waiting','observed_at':custody.get('observed_at'),'publication':(custody.get('publication') or {}).get('state','not_checked')})
                item['origins']=origins
                satisfied=satisfied and len(origins)==match['manifest']['cards'] and all(o['state']=='origin_verified' for o in origins)
            item.update(run_id=match['id'], binding=digest(match['manifest']), checked_at=result.get('checked_at'),
                        receipt_digest=digest(receipt) if receipt else None,
                        state='current' if satisfied else 'failed' if result.get('last_error') else 'waiting',
                        reason='Exact owner content readback acknowledged.' if satisfied else (result.get('last_error') or {}).get('reason', 'Owner has not acknowledged this exact edition.'))
        owners.append(item)
    sources = {}
    for source in run['manifest'].get('sources', []): sources[source['id']] = source
    for unit in units:
        for batch in unit['result'].get('input_batches', []):
            for source in batch.get('sources', []): sources[source['id']] = source
    source_rows = []
    for sid, frozen in sources.items():
        current = unpack(db.execute('SELECT * FROM sources WHERE id=?', (sid,)).fetchone())
        source_rows.append({'id':sid, 'target_watermark':frozen.get('watermark'),
            'current_watermark':current.get('watermark') if current else None,
            'state':'unavailable' if not current or current['status'] != 'available' else 'current' if current['watermark'] == frozen.get('watermark') else 'changed',
            'observed_at':current.get('observed_at') if current else None})
    basis = digest({'local':local, 'owners':[{k:v for k,v in r.items() if k not in {'checked_at'}} for r in owners], 'sources':source_rows})
    return {'schema':'hapa.dreamer.destination-readback.v1', 'checked_at':now(), 'basis':basis,
            'local':local, 'owners':owners, 'sources':source_rows,
            'source_meaning':'Compared with the latest registered observations; changed arrivals belong to the next delta. This is not a fresh scan of every native source.'}


def snapshot(app, db, run, units):
    report = inventory(app, db, run, units)
    unit = next(u for u in units if u['stage'] == '11')
    checks = unit['result'].get('destination_checks', {})
    for item in report['owners']:
        check = checks.get(item.get('binding'))
        if item.get('run_id') and not check:
            item.update(state='needs_check', reason='Read this exact owner destination during the dream before accepting delivery.')
        elif check and check.get('error') and (item.get('checked_at') or 0) <= check.get('checked_seconds',float('inf')):
            item.update(state='failed', reason=check['error'])
    rows = report['local']+report['owners']
    report['counts'] = {state:sum(r['state']==state for r in rows) for state in ('current','changed','waiting','failed','needs_check')}
    report['satisfied'] = all(r['state']=='current' for r in rows)
    report['state'] = 'current' if report['satisfied'] else 'waiting'
    return report


def advance(app, payload, key):
    """At most one owner read; subsequent continuations check the next owner."""
    from . import cycle, knowledge, board_delivery, card_owner
    if set(payload)-{'run_id','step','lease_seconds'}: raise Refusal('invalid_destination_check','Destination readback takes the dream ID and step 11.',400)
    rid = payload.get('run_id')
    with app.store.connect() as db:
        old = db.execute('SELECT input_digest,response FROM requests WHERE id=?', (key,)).fetchone()
        if old:
            if old[0] != digest(payload): raise Refusal('request_key_conflict','Request key has different content.')
            return json.loads(old[1])
        run = cycle.row(db,rid); units = cycle.units(db,rid)
        if run['status'] in cycle.TERMINAL or run['status']=='paused': raise Refusal('cycle_not_active','This dream is '+run['status']+'.')
        cycle.permission(app,db,run['manifest'],units)
        report = snapshot(app,db,run,units)
        candidate = next((r for r in report['owners'] if r['state']=='needs_check'), None)
    check = None
    if candidate:
        adapter = {'knowledge_delivery':knowledge,'board_delivery':board_delivery,'card_owner_delivery':card_owner}[candidate['kind']]
        try:
            result = adapter.advance(app, {'run_id':candidate['run_id'],'action':'check'}, key+':owner-check')
            check = {'at':now(), 'checked_seconds':time.time(), 'run_id':candidate['run_id'], 'error':(result.get('error') or {}).get('reason')}
        except Refusal as exc:
            check = {'at':now(), 'checked_seconds':time.time(), 'run_id':candidate['run_id'], 'error':str(exc)}
    def save(db):
        run = cycle.row(db,rid); units = cycle.units(db,rid)
        cycle.permission(app,db,run['manifest'],units)
        if run['status'] in cycle.TERMINAL or run['status']=='paused': raise Refusal('cycle_not_active','Dream stopped; native readback remains in its owner journal.')
        unit = next(u for u in units if u['stage']=='11')
        result = unit['result']; checks = result.get('destination_checks', {})
        if candidate: checks[candidate['binding']] = check
        result['destination_checks'] = checks
        report = snapshot(app,db,run,units)
        result.update(destinations=report, attempts=result['attempts']+1,
            reason='Destination readbacks match committed outputs.' if report['satisfied'] else 'Destination work remains; inspect the named missing or changed output.',
            outputs=[{'type':'projection','id':rid,'route':'/v1/dreamer/runs/detail?id='+rid,
                      'scope':'Exact local editions, native destination receipts and source watermarks reconciled.'}])
        state = 'accepted' if report['satisfied'] else 'pending' if report['counts']['needs_check'] else 'held'
        at=now()
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND stage=\'11\'', (state,encoded(result),at,rid))
        cycle.invalidate_context(db,rid,11)
        state_run=cycle.active_state(cycle.units(db,rid))
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=NULL WHERE id=?',(state_run,at,rid))
        output={'ok':True,'run_id':rid,'state':state_run,'accepted_step':11 if state=='accepted' else None,'observed_step':11,'destinations':report}
        app.store.event(db,'cycle.destinations_reconciled',output,key)
        return output
    return app.store.mutation(key,payload,save)
