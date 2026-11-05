"""Atomic agent/operator Lore and Card co-production on the existing record spine."""
import re
from .store import Refusal
from .service import required_text, unpack

DESIGN_SCHEMA = 'hapa.dreamer.card-design.v1'
SET_SCHEMA = 'hapa.dreamer.lore-card-set.v1'


def validate_design(app, db, body, rid, old=None):
    concept = required_text(body, 'concept_id', 160)
    if not re.fullmatch(r'[a-z0-9][a-z0-9:_.-]{0,159}', concept):
        raise Refusal('invalid_concept', 'Use a stable lowercase concept key, independent of the display name.', 400)
    if old and old.get('concept_id') and old['concept_id'] != concept:
        raise Refusal('concept_changed', 'An existing design retains its concept identity; branch a different concept.', 400)
    found = db.execute("SELECT id FROM records WHERE kind='card_design' AND json_extract(body,'$.concept_id')=? AND id<>? LIMIT 1", (concept, rid)).fetchone()
    if found:
        raise Refusal('concept_exists', 'This concept already has a saved design. Select its exact edition to preserve the new occurrence.', 409)
    targets = body.get('targets')
    if not isinstance(targets, list) or len(targets) != 1:
        raise Refusal('lore_required', 'A co-produced design needs its exact originating Lore edition.', 400)
    from .cycle import record_ref
    record_ref(app, db, targets[0], {'narrative_entry'})
    required_text(body, 'actor', 200)


def produce(app, db, bundle, source_refs, key):
    """No inference or owner dispatch. All writes share the caller's transaction."""
    from .cycle import record_ref
    if not isinstance(bundle, dict):
        raise Refusal('bundle_required', 'Submit authored Lore and its Card consideration together.', 400)
    actor = required_text(bundle, 'actor', 200)
    narrative = bundle.get('narrative')
    cards = bundle.get('cards')
    if not isinstance(narrative, dict) or narrative.get('kind') != 'narrative_entry' or narrative.get('id') or not isinstance(narrative.get('body'), dict):
        raise Refusal('new_lore_required', 'Supply a new narrative entry; prior editions remain unchanged.', 400)
    refs = narrative.get('source_refs', [])
    if not isinstance(refs, list) or not refs or any(not isinstance(r, str) for r in refs) or not set(refs) <= set(source_refs):
        raise Refusal('evidence_outside_scope', 'Lore needs evidence from the frozen cycle selection.', 400)
    if not isinstance(cards, list) or len(cards) > 128:
        raise Refusal('candidate_limit', 'Submit all candidates for this bounded selection, up to 128; split a larger selection explicitly.', 400)
    if not cards:
        reason = required_text(bundle, 'no_candidate_reason', 2000)
    else:
        reason = None
        required_text(bundle, 'set_title', 500)
    narrative = {**narrative, 'body': {**narrative.get('body', {}),
        'card_consideration': {'actor': actor, 'candidate_count': len(cards),
            'disposition': 'candidates' if cards else 'no_candidate', 'reason': reason}}}
    lore = record_ref(app, db, app.save_record(narrative, key+':lore', _db=db), {'narrative_entry'})
    members = []; occurrences = []; concepts = set()
    for i, candidate in enumerate(cards):
        if not isinstance(candidate, dict) or ('design' in candidate) == ('record' in candidate):
            raise Refusal('invalid_candidate', 'Each candidate supplies a new design or an exact existing edition.', 400)
        if 'record' in candidate:
            ref = record_ref(app, db, candidate['record'], {'card_design'})
            saved = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (ref['id'], ref['revision'])).fetchone())
            concept = saved['body'].get('concept_id') or ref['id']
            origin = 'reused'
        else:
            design = candidate['design']
            if not isinstance(design, dict):raise Refusal('invalid_design', 'Supply the six-field design object.', 400)
            concept = required_text(design, 'concept_id', 160)
            body = {**design, 'schema': DESIGN_SCHEMA, 'actor': actor, 'targets': [{**lore, 'kind': 'record'}]}
            ref = record_ref(app, db, app.save_record({'kind': 'card_design', 'title': required_text(body, 'name', 500),
                'source_refs': refs, 'body': body}, key+':card:'+str(i), _db=db), {'card_design'})
            origin = 'authored'
        if concept in concepts:raise Refusal('duplicate_concept', 'A concept occurs twice in this selection; retain it once with the shared evidence.', 400)
        concepts.add(concept);members.append(ref)
        occurrences.append({'concept_id': concept, 'design': ref, 'origin': origin})
    out = [lore]
    if members:
        saved_set = app.save_record({'kind': 'card_set', 'title': bundle['set_title'], 'source_refs': refs,
            'body': {'schema': SET_SCHEMA, 'actor': actor, 'members': members, 'targets': [{**lore, 'kind': 'record'}], 'occurrences': occurrences}}, key+':set', _db=db)
        out.append(record_ref(app, db, saved_set, {'card_set'}))
    return out, {'candidate_count': len(cards), 'new_designs': sum(o['origin']=='authored' for o in occurrences),
        'reused_designs': sum(o['origin']=='reused' for o in occurrences), 'no_candidate_reason': reason, 'actor': actor}
