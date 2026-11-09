"""Keep a compact handoff without discarding a growing cycle's frozen history."""
import math
from .store import encoded, digest, Refusal

SCHEMA = 'hapa.dreamer.cycle-context-part.v1'


def compact(app, db, packet, refs, event_key):
    serialized = encoded(packet)
    if len(serialized.encode()) <= 16000 and len(refs) <= 1024:
        return packet, refs
    # 12,000 Unicode characters fit in 48KiB; pages are ordinary bounded records.
    # Sources and linked targets are distributed, never truncated. The parent
    # checks every page through the same recursive permission path as before.
    targets = packet['targets']
    count = max(math.ceil(len(serialized)/12000), math.ceil(len(refs)/1024), math.ceil(len(targets)/64))
    parts = []
    for i in range(count):
        text = serialized[i*12000:(i+1)*12000]
        body = {'schema': SCHEMA, 'cycle_id': packet['cycle_id'], 'ordinal': i,
                'part_count': count, 'snapshot_digest': digest(packet), 'text': text,
                'targets': targets[i*64:(i+1)*64], 'outputs': [], 'goals': []}
        record = app.save_record({'id': 'context-part:'+digest([event_key,i])[:24],
            'kind': 'context', 'title': 'Dream history page '+str(i+1)+' of '+str(count),
            'source_refs': refs[i*1024:(i+1)*1024], 'body': body},
            event_key+':part:'+str(i), _db=db)
        parts.append({**record, 'kind':'record'})
    summary = {k:v for k,v in packet.items() if k not in {
        'stages','outputs','targets','added_reading_batches','narrative_review_snapshot'}}
    summary['stages'] = [{k:s[k] for k in ('step','name','action','state','reason') if k in s} |
                         {'outputs': [], 'output_count':len(s['outputs'])} for s in packet['stages']]
    summary.update(outputs=[], targets=[{k:r[k] for k in ('id','revision','kind')} for r in parts],
        detail_parts=[{k:r[k] for k in ('id','revision','digest')} for r in parts],
        detail_digest=digest(packet), detail_bytes=len(serialized.encode()),
        output_count=len(packet['outputs']), reading_batch_count=len(packet['added_reading_batches']),
        reference_catalog='Complete frozen stages, output editions, owner receipts and reading batches are preserved in the linked history pages. No entries were omitted.')
    return summary, []


def validate(kind, body, old, internal):
    if kind != 'context' or body.get('schema') != SCHEMA or old is not None or not internal:
        raise Refusal('context_part_immutable', 'History pages are immutable and created only by the cycle compiler.', 400)
    if len(encoded(body).encode()) > 128*1024:
        raise Refusal('context_part_limit', 'History page exceeds its bounded storage allocation.', 413)
