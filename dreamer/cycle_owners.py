"""Read existing owner journals for cycles; never dispatch, poll or resume owners."""
import re
from .store import Refusal, digest, now

KINDS = {0: {'capture_execution'}, 4: {'research', 'knowledge_delivery'}, 5: {'board_delivery'}, 7: {'media_delivery','media_ingest'}, 10: {'card_owner_delivery'}}
CRITERIA = {'media_ingest':'new_stills_indexed_with_catalog_evidence','media_delivery':'native_indexed_with_catalog_evidence', 'capture_execution':'frozen_capture_indexed', 'research': 'cited_dossier_saved', 'knowledge_delivery': 'knowledge_readback_acknowledged',
            'board_delivery': 'board_event_acknowledged', 'card_owner_delivery': 'artwork_and_custody_recorded'}


def outcome_digest(value):
    """Compare receipt/control evidence, not clocks refreshed by a passive read."""
    def stable(v):
        if isinstance(v,dict):return {k:stable(x) for k,x in v.items() if k not in {'observed_at','owner_updated_at','checked_at','changed_since_recorded'}}
        if isinstance(v,list):return [stable(x) for x in v]
        return v
    return digest(stable(value))


def linked_run(app, db, ref, allowed=None):
    from .service import unpack
    r = unpack(db.execute('SELECT * FROM runs WHERE id=?', (ref.get('id'),)).fetchone())
    if not r or r['manifest'].get('kind') not in (allowed or {'illustration', *CRITERIA}):
        raise Refusal('wrong_child', 'Choose a supported exact run for this cycle stage.', 400)
    if ref.get('manifest_digest') and digest(r['manifest']) != ref['manifest_digest']:
        raise Refusal('child_changed', 'A linked run’s frozen manifest changed.')
    m = r['manifest'];kind = m['kind']
    if kind == 'illustration':app.permitted_record(db, m['set_id'], m['set_revision'])
    elif kind == 'capture_execution':
        # A historical receipt remains readable after a database remount or
        # owner upgrade. Execution checks its live binding at dispatch; reading
        # this saved link only needs the same currently permitted source route.
        from .capture import read_permission
        read_permission(app.sources,m)
    elif kind in {'media_delivery','media_ingest'}:
        from .media_delivery import read_permission
        read_permission(app,m)
    elif kind == 'research':
        from .research import permission, units
        permission(app, db, m, units(db, r['id']))
    else:
        from . import knowledge, board_delivery, card_owner
        {'knowledge_delivery': knowledge, 'board_delivery': board_delivery, 'card_owner_delivery': card_owner}[kind].permission(app, db, m)
    return r


def freeze(app, db, ref, allowed=None):
    if not isinstance(ref, dict) or not isinstance(ref.get('id'), str):
        raise Refusal('owner_run_required', 'Choose an existing owner run.', 400)
    r = linked_run(app, db, ref, allowed)
    return {'type': 'run', 'id': r['id'], 'kind': r['manifest']['kind'], 'manifest_digest': digest(r['manifest'])}


def outcome(app, db, ref):
    from .service import unpack
    r = linked_run(app, db, ref);m = r['manifest'];kind = m['kind']
    base = {'run': freeze(app, db, ref), 'observed_at': now(), 'owner_updated_at': r['updated_at'],
            'state': r['status'], 'criterion': CRITERIA.get(kind, 'prepared_queue'), 'satisfied': False,
            'basis': 'Saved owner journal; no new native check or independent acceptance.'}
    if kind == 'illustration':
        child = db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.kind')='card_owner_delivery' AND json_extract(manifest,'$.illustration_run')=?", (r['id'],)).fetchone()
        if child:
            receipt = outcome(app, db, {'id': child['id']})
            receipt['illustration_run'] = base['run']
            return receipt
        return {**base, 'criterion': CRITERIA['card_owner_delivery'], 'reason': 'Queue prepared; no exact Builder handoff yet.'}
    if kind == 'capture_execution':
        from .capture_execution import unit
        u=unit(db,r['id']);receipt=u.get('receipt') or {};native=receipt.get('latest') or {};scope=u.get('admitted_scope') or {}
        count=receipt.get('processed_bytes');total=scope.get('captured_bytes')
        base.update(native_run=m['native_run'],processed_bytes=count,captured_bytes=total,
                    receipt_digest=digest(receipt) if receipt else None,
                    reason='The frozen native capture still needs a complete index receipt; mining and other harnesses remain separate.')
        base['satisfied']=(r['status']=='observed' and native.get('run_id')==m['native_run'] and native.get('status')=='complete'
            and type(total) is int and type(count) is int and count==total and receipt.get('captured_bytes')==total)
        if base['satisfied']:base['reason']='Frozen Codex scope indexed. Reading publication, Turn derivation, mining and other harnesses remain separate.'
        return base
    if kind == 'media_ingest':
        unit=unpack(db.execute('SELECT * FROM units WHERE run_id=?',(r['id'],)).fetchone())['result']
        receipt=unit.get('receipt') or {};counts=receipt.get('counts') or {};total=sum(counts.values())
        if m.get('mode')=='discovery':
            return {**base,'criterion':'metadata_discovery_only','satisfied':False,'selected':total,'accepted':0,
                    'native_request':m['native_request'],'receipt_digest':digest(receipt),
                    'reason':'A saved metadata sweep is not backup/index acceptance. Follow selected candidates through their revision requests.'}
        accepted=sum(x.get('satisfied') is True for x in unit.get('resources',[]))
        finished=(receipt.get('cycle') or {}).get('state') in {'complete','complete_with_exceptions'}
        video=m.get('lane')=='video'
        revisions=m.get('mode')=='revisions'
        return {**base,'criterion':'selected_Photos_revisions_indexed_with_catalog_evidence' if revisions else 'new_videos_indexed_with_catalog_evidence' if video else base['criterion'],
                'lane':m.get('lane','stills'),'selected':total,'accepted':accepted,'native_request':m['native_request'],
                'receipt_digest':digest(receipt),'satisfied':finished and accepted==total and not unit.get('error'),
                'reason':('Selected known Photos original-resource/metadata editions; missing sources remain explicit. Edited renditions, Live Photo motion and independent recovery remain separate.' if revisions else ('Finite new video scope with sampled semantic coverage; known-ID edits, Live Photo motion and independent recovery remain separate. ' if video else 'Finite new still-image scope only; videos, known-ID edits and independent recovery remain separate. ')+'No-new-additions cycles may finish without outputs.')}
    if kind == 'media_delivery':
        units=[unpack(u) for u in db.execute('SELECT * FROM units WHERE run_id=? ORDER BY id',(r['id'],))]
        accepted=sum(u['status']=='accepted' and u['result'].get('satisfied') is True for u in units)
        base.update(selected=len(m['items']),accepted=accepted,lane=m['lane'],native_cycle=m['native_cycle']['id'],
                    receipt_digest=digest([u['result'] for u in units]),
                    satisfied=r['status']=='observed' and accepted==len(units)==len(m['items']),
                    reason='Selected native receipt/catalog correspondence only; saved coverage may be partial. No native dispatch or fresh original readback.')
        return base
    if kind == 'research':
        dossier = unpack(db.execute("SELECT * FROM records WHERE id=? AND revision=1", ('record:'+digest(['research-dossier', r['id']])[:24],)).fetchone())
        if r['status'] == 'completed' and dossier and dossier['body'].get('run_id') == r['id'] and dossier['body'].get('schema') == 'hapa.dreamer.research-dossier.v1':
            app.permitted_record(db, dossier['id'], dossier['revision'])
            base.update(satisfied=True, dossier={k: dossier[k] for k in ('id', 'revision', 'digest')}, disposition=dossier['body']['disposition'], reason='Cited local dossier saved; gap closure and knowledge delivery remain separate.')
        else:base['reason'] = 'Research needs its completed cited dossier.'
        return base
    u = unpack(db.execute("SELECT * FROM units WHERE run_id=? AND id='delivery'", (r['id'],)).fetchone())
    result = u['result'] if u else {};receipt = result.get('receipt') or {}
    base.update(receipt_digest=digest(receipt) if receipt else None, checked_at=result.get('checked_at'),
                reason='Exact owner readback acknowledgement is still required.')
    acknowledged = r['status'] == 'acknowledged' and result.get('last_action') == 'check' and not result.get('last_error') and receipt.get('fresh') is True
    if kind == 'knowledge_delivery':
        docs = receipt.get('documents', [])
        exact = len(docs) == 1 and all(docs[0].get(k) == v for k, v in m['article'].items())
        base['satisfied'] = acknowledged and receipt.get('ok') is True and exact
        from .knowledge_withdrawal import linked
        withdrawal = linked(db, r['id'])
        if withdrawal:
            # Keep the original receipt as dated evidence, but never count it
            # as an unqualified current outcome once withdrawal is requested.
            base.update(satisfied=False, withdrawal=withdrawal,
                        state='withdrawn' if withdrawal['status']=='acknowledged' else 'withdrawal_pending',
                        reason='The current knowledge article is withdrawn; the original delivery receipt is historical.'
                        if withdrawal['status']=='acknowledged' else
                        'Withdrawal is requested but not acknowledged. The original delivery is historical; inspect the withdrawal before relying on the current article.')
    elif kind == 'board_delivery':
        exact = {'schema': 'hapa.board-proposal-apply.v1', 'project_id': m['baseline']['project_id'], 'event_id': m['event_id'], 'event_digest': m['event_digest'], 'proposal': {'owner': 'hapa-dreamer', **m['record']}}
        base['satisfied'] = acknowledged and receipt.get('ok') is True and receipt.get('state') == 'acknowledged' and all(receipt.get(k) == v for k, v in exact.items())
    else:
        from .card_owner import verify_files, validate_report
        execution = result.get('execution') or {};control = result.get('control') or {}
        base['execution'] = {k: execution[k] for k in ('state', 'deadline', 'image_limit') if k in execution}
        base['execution']['permits_consumed'] = len(execution.get('permits', []))
        base.update(expected_cards=m['cards'], saved_images=0, registered_cards=0,
                    reason='Design import is separate from artwork and custody. Read back the exact owner outputs.')
        if acknowledged:
            verify_files(m);validate_report(m, receipt, False)
            cards = receipt['cards']
            base['saved_images'] = sum(isinstance(c.get('image'), dict) and isinstance(c['image'].get('sha256'), str) and bool(re.fullmatch(r'[a-f0-9]{64}', c['image']['sha256'])) for c in cards)
            base['registered_cards'] = sum(isinstance(c.get('registration'), dict) and c['registration'].get('cardId') == c['id'] and bool(c['registration'].get('custody')) for c in cards)
            # A saved receipt predating an execution intent cannot establish that allocation's outcome.
            from .review import parse_deadline
            last_execution = execution.get('reconciled_at') or execution.get('updated_at') or execution.get('created_at')
            current = not execution or execution.get('state') == 'observed' and bool(last_execution) and result.get('checked_at', 0) >= parse_deadline(last_execution)
            base['satisfied'] = current and base['saved_images'] == base['registered_cards'] == m['cards'] and receipt.get('workerActive') is not True
        if control:base['control'] = {**{k: control[k] for k in ('observed_at', 'state') if k in control}, **{k: control['receipt'][k] for k in ('workerActive', 'pauseRequested') if k in (control.get('receipt') or {})}}
    if base['satisfied']:base['reason'] = 'Exact saved owner receipt meets this stage criterion; human review and broader acceptance remain separate.'
    return base


def capture_with_reading(app,db,ref,refresh_sources=False):
    base=outcome(app,db,ref)
    from .capture_execution import load,unit
    from .reading_publication import native_receipt,source_watermark
    publication=unit(db,ref['id']).get('reading') or {}
    saved=native_receipt(load(db,ref['id']),publication) if publication else None
    base.update(criterion='frozen_capture_and_reading_edition',reading=publication,
        satisfied=base['satisfied'] and publication.get('state')=='observed' and bool(saved) and saved.get('source_watermark',0)>=source_watermark(unit(db,ref['id'])))
    base['reason']='Capture indexed and its native reading edition verified; semantic mining remains separate.' if base['satisfied'] else 'Capture and native reading publication must both reach their saved targets.'
    phase=unit(db,ref['id']).get('source_refresh')
    if refresh_sources or phase:
        from .source_refresh import receipt
        saved_sources=receipt(load(db,ref['id']),phase) if phase else None
        base['source_refresh']=phase
        base['satisfied']=base['satisfied'] and bool(phase and phase.get('state')=='observed' and saved_sources and saved_sources.get('status')=='complete')
        base['reason']='Registered local sources and the reading edition are current for this capture; remote-only acquisition and semantic mining remain separate.' if base['satisfied'] else 'Registered local source refresh or reading publication remains unfinished; completed source checkpoints are retained.'
    return base


def composition_outcome(app,db,plan):
    """Retain every selected owner result; composing never dispatches or clones it."""
    import json
    members=[]
    for ref in plan['owner_runs']:
        if ref['kind']!='illustration':members.append(outcome(app,db,ref));continue
        run=linked_run(app,db,ref);m=run['manifest'];rows=list(db.execute('SELECT id,set_id,body,state FROM queue WHERE run_id=? ORDER BY id LIMIT 129',(run['id'],)))
        by_id={row['id']:row for row in rows};exact=len(rows)==len(m['members'])
        for member in m['members']:
            row=by_id.get(run['id']+':'+member['id']);body=json.loads(row['body']) if row else {}
            exact=exact and bool(row) and row['set_id']==m['set_id'] and all(body.get(k)==v for k,v in member.items())
        native=[]
        for row in rows:
            saved=json.loads(row['body']).get('custody_receipt')
            if saved:
                publication=saved.get('publication') or {}
                native.append({'card_id':saved.get('nativeCardId'),'observed_at':saved.get('observed_at'),
                               'origin_verified':saved.get('exists') is True,
                               'publication':{k:publication.get(k) for k in ['state','durableAcknowledgement','precedingUnacknowledged','firstUnacknowledgedSequence']}})
        members.append({'run':ref,'observed_at':now(),'state':'prepared_queue_verified' if exact else 'queue_mismatch',
                        'criterion':'existing_frozen_queue','satisfied':bool(exact),'selected':len(m['members']),
                        'saved_native_observations':native,
                        'queue_commitment':digest([{'id':run['id']+':'+member['id'],'body':member} for member in m['members']]) if exact else None,
                        'reason':'Exact saved designs/prompts and queue membership; no new queue, artwork, custody or publication acceptance.',
                        'basis':'Current Dreamer queue compared with the immutable illustration manifest; no native action.'})
    satisfied=all(m['satisfied'] for m in members)
    return {'state':'composed_results_verified' if satisfied else 'waiting_for_owner','criterion':'all_selected_saved_results',
            'satisfied':satisfied,'members':members,'observed_at':now(),
            'reason':'Exact selected records and owner criteria retained.' if satisfied else 'Some selected owner results remain incomplete; accepted members and exact records are retained.',
            'basis':'Reused saved results with independent per-owner criteria. This is not fresh execution or whole-requirement acceptance.'}


def stage_outcome(app, db, plan, unit):
    if plan['action'] in {'execute','capture_current'}:
        refs=unit['result'].get('outputs',[])
        if unit['result'].get('media_backlog'):
            from .cycle_media_backlog import load, acquisition_complete
            backlog=unit['result']['media_backlog'];frozen=load(app,db,backlog,historical=True)
            child=backlog.get('active_child')
            value=outcome(app,db,{'id':child}) if child else {}
            return {**value,'criterion':'whole_unfinished_acquisition_journal',
                    'satisfied':acquisition_complete(db,backlog,frozen),'selected':backlog['target'],'accepted':backlog['cursor']+len(backlog.get('held_resolutions',{})),
                    'state':backlog['state'],'media_backlog':backlog,
                    'media_population':unit['result'].get('media_population'),
                    'reason':str(backlog['cursor']+len(backlog.get('held_resolutions',{})))+' identities indexed or reused from accepted results; '+str(backlog['held']-len(backlog.get('held_resolutions',{})))+' retained for owner review/reuse. Acquisition, wider source coverage and cultivation remain distinct.',
                    'basis':'Frozen native journal membership and exact completed-batch receipts.'}
        if plan.get('execution',{}).get('media_population'):
            from .cycle_media import population
            ref=next((r for r in refs if r['id']==unit['result'].get('child_id')),None)
            if ref:
                child=linked_run(app,db,ref)
                return {**outcome(app,db,ref),'media_population':population(app,child['manifest'])}
        return (capture_with_reading(app,db,refs[0],plan.get('execution',{}).get('refresh_sources',False)) if plan.get('execution',{}).get('publish_reading') else outcome(app,db,refs[0])) if refs else None
    if plan['action']=='compose':return composition_outcome(app,db,plan)
    if plan['action'] == 'owner_run':return outcome(app, db, plan['owner_run'])
    if plan['action'] == 'card_queue':
        refs = [r for r in unit['result'].get('outputs', []) if r.get('kind') == 'illustration']
        if refs:return outcome(app, db, refs[0])
    return None


def project(app, db, run):
    """Current passive view is separate from each immutable stage/context receipt."""
    observed = []
    for unit in run['units']:
        plan = next(p for p in run['manifest']['stages'] if str(p['step']) == unit['stage'])
        try:value = stage_outcome(app, db, plan, unit)
        except (Refusal, OSError, ValueError) as exc:
            ref = plan.get('owner_run') or next((o for o in unit['result'].get('outputs', []) if o.get('type') == 'run'), None)
            value = {'run': ref, 'observed_at': now(), 'state': 'needs_reconciliation', 'satisfied': False,
                     'reason': str(exc), 'basis': 'Saved receipt could not be verified; no new owner action.'}
        if value:
            prior=unit['result'].get('owner_progress')
            observed.append({'step': plan['step'], **value, 'changed_since_recorded':not prior or outcome_digest(prior)!=outcome_digest(value)})
    run['owner_progress'] = observed
    individual=[member for o in observed for member in o.get('members',[o])]
    run['cycle_telemetry']['owner_outcomes_met'] = sum(o['satisfied'] for o in individual)
    run['cycle_telemetry']['owner_outcomes_linked'] = len(individual)
