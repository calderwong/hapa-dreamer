"""Attributed handoff synthesis; frozen cycle facts remain immutable."""
from .store import Refusal, encoded

SCHEMA = 'hapa.dreamer.cycle-context.v1'


def validate(app, db, kind, body, refs, old, internal):
    if kind != 'context' or body.get('schema') != SCHEMA:
        raise Refusal('context_schema_required', 'Keep the cycle handoff contract on later editions.', 400)
    if old is None:
        if not internal:
            raise Refusal('context_cycle_route', 'Compile the original handoff through its cycle.', 400)
    else:
        if old['body'].get('schema') != SCHEMA:
            raise Refusal('context_cycle_route', 'A cycle handoff starts at its originating cycle.', 400)
        frozen = lambda value: {k: v for k, v in value.items() if k != 'briefing'}
        if refs != old['source_refs'] or frozen(body) != frozen(old['body']):
            raise Refusal('context_snapshot_changed', 'Preserve the original stages, evidence, outputs and dates; amend only the attributed briefing.', 400)
        app.permitted_record(db, old['id'], old['revision'])
    briefing = body.get('briefing')
    if briefing is not None:
        fields = {'summary': 6000, 'remaining': 2000, 'next_action': 2000, 'author': 200}
        if not isinstance(briefing, dict) or set(briefing) != {*fields, 'basis_steps'}:
            raise Refusal('invalid_briefing', 'Supply summary, remaining work, next action, author and supporting stages.', 400)
        for key, maximum in fields.items():
            value = briefing[key]
            if not isinstance(value, str) or not value.strip() or len(value) > maximum:
                raise Refusal('invalid_briefing', 'Use a bounded, nonempty '+key.replace('_', ' ')+'.', 400)
        if len(briefing['summary'].split()) > 500:
            raise Refusal('briefing_too_long', 'Keep the handoff summary within 500 words.', 400)
        steps = briefing['basis_steps']
        available = {s['step'] for s in body['stages'] if s['step'] != 6 and s['state'] != 'not_requested'}
        if not isinstance(steps, list) or not steps or any(type(s) is not int or s not in available for s in steps) or len(set(steps)) != len(steps):
            raise Refusal('invalid_briefing_basis', 'Cite distinct stages included in this saved handoff.', 400)
    if len(encoded(body).encode()) > 24000:
        raise Refusal('context_limit', 'The complete handoff exceeds 24,000 bytes; shorten the briefing without removing qualifications or frozen evidence.', 413)
