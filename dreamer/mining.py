"""Agent-assisted candidate mining in the existing cycle and revision store."""
import re
from .store import Refusal, digest, encoded
from .service import required_text, unpack

SCHEMA = 'hapa.dreamer.mining.v1'
CATEGORIES = {'decision', 'intention', 'task', 'skill', 'lesson', 'question', 'research_lead', 'lore', 'card'}


def validate(app, db, body, refs, old=None):
    if len(encoded(body).encode()) > 96 * 1024:
        raise Refusal('mining_limit', 'Keep one mined selection within 96 KiB; split larger work explicitly.', 413)
    for field in ['actor', 'method', 'limitations', 'text']:
        required_text(body, field, 4000)
    run = unpack(db.execute('SELECT * FROM runs WHERE id=?', (body.get('run_id'),)).fetchone())
    if not run or run['manifest'].get('kind') != 'dream_cycle' or not any(p['step'] == 0 and p['action'] == 'mine' for p in run['manifest']['stages']):
        raise Refusal('mining_run_required', 'Mining needs its exact producing cycle and stage.', 400)
    if body.get('manifest_digest') != digest(run['manifest']) or refs != run['manifest']['source_refs']:
        raise Refusal('mining_scope_changed', 'Keep the exact frozen mining evidence and cycle manifest.', 400)
    candidates = body.get('candidates')
    if not isinstance(candidates, list) or len(candidates) > 32:
        raise Refusal('mining_candidate_limit', 'Use zero to 32 useful candidates per selection.', 400)
    seen = set()
    for c in candidates:
        if not isinstance(c, dict) or c.get('category') not in CATEGORIES:
            raise Refusal('mining_category', 'Choose a supported candidate category.', 400)
        cid = required_text(c, 'concept_id', 160)
        if not re.fullmatch(r'[a-z0-9][a-z0-9:_.-]{0,159}', cid) or cid in seen:
            raise Refusal('mining_concept', 'Keep distinct stable concept keys; repeated support belongs on one candidate.', 400)
        seen.add(cid)
        for field in ['title', 'text', 'confidence_basis', 'limitations', 'novelty_reason', 'intended_owner']:
            required_text(c, field, 4000 if field == 'text' else 2000)
        if c.get('basis') not in {'source_report', 'source_observation', 'inference', 'creative_lore'} or c.get('confidence') not in {'low', 'medium', 'high'}:
            raise Refusal('mining_basis', 'Label reported claims, observations, inference or creative Lore and the confidence basis.', 400)
        if c.get('novelty') not in {'new_candidate', 'related', 'reuse'}:
            raise Refusal('mining_novelty', 'Record new, related or reused concept status.', 400)
        related = c.get('related_records', [])
        if not isinstance(related, list) or len(related) > 8 or (c['novelty'] != 'new_candidate' and not related):
            raise Refusal('mining_related', 'Related/reused concepts need exact prior record editions.', 400)
        from .cycle import record_ref
        for ref in related:record_ref(app, db, ref)
        anchors = c.get('anchors')
        if not isinstance(anchors, list) or not 1 <= len(anchors) <= 8:
            raise Refusal('mining_anchors', 'Each candidate needs 1–8 exact quoted source anchors.', 400)
        unique = set()
        for a in anchors:
            if not isinstance(a, dict) or a.get('evidence_id') not in refs:
                raise Refusal('mining_anchor_scope', 'Use evidence frozen in this cycle.', 400)
            ev = unpack(db.execute('SELECT * FROM evidence WHERE id=?', (a['evidence_id'],)).fetchone())
            app.check_evidence(ev)
            start, end = a.get('start'), a.get('end')
            if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(ev['excerpt']) or end-start > 2000 or a.get('quote') != ev['excerpt'][start:end]:
                raise Refusal('mining_quote_mismatch', 'Anchor offsets and quote must match the saved evidence exactly (at most 2,000 characters).', 400)
            identity = (a['evidence_id'], start, end)
            if identity in unique:raise Refusal('duplicate_anchor', 'Repeated source anchors do not add independent support.', 400)
            unique.add(identity)
    if not candidates:required_text(body, 'no_candidate_reason', 2000)
    review = body.get('review')
    if old:
        if {k:v for k,v in old.items() if k != 'review'} != {k:v for k,v in body.items() if k != 'review'}:
            raise Refusal('mining_output_frozen', 'Keep the original mined findings immutable; append a review or mine a new scope.', 400)
        if not isinstance(review, dict):raise Refusal('mining_review_required', 'Append an attributed review.', 400)
        required_text(review, 'actor', 200);required_text(review, 'reason', 3000)
        decisions = review.get('decisions')
        if not isinstance(decisions, list) or len(decisions) != len(candidates) or {d.get('concept_id') for d in decisions if isinstance(d, dict)} != seen:
            raise Refusal('mining_review_coverage', 'Review every candidate once, including deferred and rejected ones.', 400)
        for d in decisions:
            if d.get('disposition') not in {'accepted', 'deferred', 'rejected'}:
                raise Refusal('mining_review_disposition', 'Accept, defer or reject each candidate.', 400)
            required_text(d, 'reason', 2000)
    elif review is not None:
        raise Refusal('mining_review_separate', 'Save the mined output before reviewing it.', 400)


def produce(app, db, run, bundle, key):
    if not isinstance(bundle, dict):raise Refusal('mining_input_required', 'Submit the agent/operator mined findings; no model is dispatched.', 400)
    body = {**bundle, 'schema': SCHEMA, 'run_id': run['id'], 'manifest_digest': digest(run['manifest']), 'review': None}
    result = app.save_record({'kind': 'finding', 'title': 'Mined candidates · '+run['purpose'][:450], 'source_refs': run['manifest']['source_refs'], 'body': body}, key, _db=db)
    from .cycle import record_ref
    return [record_ref(app, db, result, {'finding'})], {'mined_candidates': len(body['candidates']), 'no_candidate_reason': body.get('no_candidate_reason'), 'actor': body['actor']}


def reviewed(app, db, ref, run_id):
    from .cycle import record_ref
    exact = record_ref(app, db, ref, {'finding'})
    record = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (exact['id'], exact['revision'])).fetchone())
    body = record['body']
    if body.get('schema') != SCHEMA or body.get('run_id') != run_id or not body.get('review'):
        raise Refusal('mining_review_required', 'Choose an attributed review of this cycle’s mined candidates.', 400)
    unit = unpack(db.execute("SELECT * FROM units WHERE run_id=? AND stage='0'", (run_id,)).fetchone())
    if not unit or unit['status'] != 'accepted' or not any(o['id'] == exact['id'] for o in unit['result'].get('outputs', [])):
        raise Refusal('mining_output_unlinked', 'The reviewed finding must be the accepted output of this cycle’s mining stage.', 400)
    accepted = {d['concept_id'] for d in body['review']['decisions'] if d['disposition'] == 'accepted'}
    return exact, [c for c in body['candidates'] if c['concept_id'] in accepted]
