"""Acquisition-to-authoring reconciliation from existing receipts, not a queue.

No writes, new workers or media copies. A saved output is attributed agent work,
not independent acceptance, native delivery, or completion of a whole stage.
"""
import json
from . import agent_work, cycle, cycle_media_backlog as backlog
from .service import unpack
from .store import Refusal, now


def read(app, rid, step=9, offset=0, limit=40):
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100:
        raise Refusal('coverage_page', 'Choose a valid cultivation page.', 400)
    with app.store.connect() as db:
        run, units, stage, unit = agent_work.load(app, db, {'run_id':rid, 'step':step})
        if stage['action'] != 'author':
            raise Refusal('coverage_stage', 'Choose an author stage for media cultivation.', 400)
        ref = next(u for u in units if u['stage'] == '7')['result'].get('media_backlog')
        if not ref: raise Refusal('backlog_missing', 'This dream has no saved acquisition population.', 404)
        plan = backlog.load(app, db, ref, historical=True)
        inputs = unit['result'].get('input_batches', [])
        completed = unit['result'].get('completed_batches', [])
        # A later dream may explicitly continue this acquisition. Credit only
        # its exact receipt-bound inputs; never infer continuity from titles or
        # count a repeated reading as another acquired item.
        continuations = []
        for row in db.execute("""SELECT * FROM units WHERE run_id != ? AND EXISTS
                (SELECT 1 FROM json_each(units.result, '$.input_batches') AS b
                 WHERE json_extract(b.value, '$.acquisition_run_id') = ?)""", (rid, rid)):
            other = unpack(row)
            continuations.append(other)
        # Exact immutable output editions were permission/digest checked by load.
        # Older manually attached work carries an explicit acquisition identity
        # in its authored body; recover that association without rerunning it.
        legacy = {}
        for completion in completed:
            if 'input_complete' in completion: continue
            for output in completion['outputs']:
                if output.get('type') != 'record': continue
                record = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',
                                           (output['id'], output['revision'])).fetchone())
                origin = record['body'].get('acquisition_batch', {})
                if origin.get('run_id') != rid: continue
                identity = (origin.get('child_id'), origin.get('start'), origin.get('end'))
                legacy.setdefault(identity, []).append((completion, output))
        page = []; counts = {'indexed_items':0, 'authored_items':0, 'attached_items':0,
                             'unattached_items':0, 'indexed_batches':0, 'authored_batches':0}
        next_batch = None
        rows=backlog.committed_batches(db,ref,plan)
        for index, batch in enumerate(rows):
            identity = {k:batch[k] for k in ('child_id','receipt_digest')}
            attached = [b for b in inputs if b.get('media_batch') == identity]
            attached_ids = {b['id'] for b in attached}
            associated = [c for c in completed if c['input_batch'] in attached_ids and c['outputs']]
            authored_in = []
            for other in continuations:
                linked = [b for b in other['result'].get('input_batches', [])
                          if b.get('acquisition_run_id') == rid and b.get('media_batch') == identity
                          and b.get('acquisition_start') == batch['start']
                          and b.get('acquisition_end') == batch['end']]
                linked_ids = {b['id'] for b in linked}
                contributions = []
                for completion in other['result'].get('completed_batches', []):
                    if completion.get('input_batch') not in linked_ids: continue
                    compatible = [o for o in completion.get('outputs', [])
                                  if o.get('type') == 'record' and o.get('kind') in cycle.KINDS.get(step, set())]
                    if compatible: contributions.append({**completion, 'outputs':compatible})
                attached.extend(linked)
                associated.extend(contributions)
                if any(c.get('input_complete') is True for c in contributions):
                    authored_in.append({'run_id':other['run_id'], 'step':int(other['stage'])})
            matches = [c for c in associated if c.get('input_complete') is True]
            recovered = legacy.get((batch['child_id'],batch['start'],batch['end']), []) if not matches else []
            outputs = [o for c in associated for o in c['outputs']] + [o for _,o in recovered]
            outputs = list({(o['id'],o['revision']):o for o in outputs}.values())
            state = 'authored' if matches or recovered else 'attached' if attached else 'awaiting_inputs'
            size = batch['end']-batch['start']
            counts['indexed_items'] += size; counts['indexed_batches'] += 1
            counts[{'authored':'authored_items','attached':'attached_items','awaiting_inputs':'unattached_items'}[state]] += size
            if state == 'authored': counts['authored_batches'] += 1
            item = {**batch, 'state':state, 'items':size, 'input_batches':[b['id'] for b in attached],
                    'outputs':outputs, 'association':'completed_input_batch' if matches else 'explicit_output_metadata' if recovered else None,
                    'continued_in':authored_in,
                    'remaining_work':list(dict.fromkeys(c.get('remaining_work','') for c in associated+[c for c,_ in recovered]))}
            if state != 'authored' and next_batch is None: next_batch = item
            if offset <= index < offset+limit: page.append(item)
        counts.update(awaiting_acquisition=len(plan['eligible'])-sum(b['end']-b['start'] for b in rows if not b.get('reused_held')), held_items=len(plan['held'])-len(ref.get('held_resolutions',{})),
                      reused_indexed_items=len(ref.get('held_resolutions',{})),
                      target_items=len(plan['eligible'])+len(plan['held']))
        active = (agent_work.active_input(unit) or {}).get('id')
        work = unit['result'].get('agent_work', {})
        ready = agent_work.packet(app, db, {'run_id':rid,'step':step}, _loaded=(run,units,stage,unit))['ready']
        claimed = work.get('state') == 'claimed'
        return {'ok':True, 'run_id':rid, 'step':step, 'stage_name':stage['name'], 'checked_at':now(),
                'population':ref['id'], 'counts':counts, 'items':page,
                'next_offset':offset+limit if offset+limit < counts['indexed_batches'] else None,
                'next_batch':next_batch, 'active_input_batch':active, 'work':work,
                'can_pick_up':bool(next_batch and ready and not claimed),
                'next_action':'Continue the existing agent claim.' if claimed else
                    'Resume the author stage or resolve its dependencies.' if not ready else
                    'Attach or resume the next unworked batch, read its editions, then submit useful outputs.' if next_batch else
                    'All currently indexed batches have saved outputs for this stage; acquisition and other stages remain separate.',
                'scope':plan['scope'],
                'meaning':'Authored means the agent explicitly finished this input and saved outputs, or older outputs explicitly identify the exact acquisition batch. Draft submissions without finish_input remain unfinished. This is attributed work, not human acceptance, exhaustive interpretation, native delivery or completion of other stages.'}
