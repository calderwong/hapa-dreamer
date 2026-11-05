"""Explicit source declarations, not inferred people or authenticated identities."""
from .store import digest


def profile(*, source, role, author, model, basis, owner, event_time=None, time_basis=None):
    return {'schema':'hapa.dreamer.attribution.v1',
            'human_identity':None,'agent_identity':None,'agent_instance':None,
            'harness':source or None,'provider':None,'model':model or None,
            'source_author':author or None,'native_role':role or None,
            'native_attribution_basis':basis or None,
            'observer':{'software':'hapa-dreamer','agent_identity':None,'agent_instance':None},
            'transforming_process':{'record_owner':owner,'process_identity':None},
            'source_event_time':event_time,'time_basis':time_basis or 'Native source declaration; precision and independent verification unknown.',
            'human_read':None,'human_accepted':None,
            'meaning':'Source labels are declarations. A role, harness or model does not identify a human or agent instance. Ingestion does not prove human reading or acceptance.'}


def ledger_commitment(message):
    """Exact bounded passage plus its native attribution and selected occurrence."""
    return digest({k:message.get(k) for k in ['message_id','source','source_key','native_id',
        'role','actor','attribution','model','source_time','title','recorded_at','evidence',
        'text','characters','offset','limit','selected_placement']})


def citation_scope(source, native_id, start, limit, placement=None):
    p=placement or {}
    return digest([source,native_id,start,limit,p.get('conversation_key'),p.get('edition')])


def recorded_origin(locator, source_time):
    """Compare only fields retained by both original and current citation formats."""
    import json
    loc=json.loads(locator) if isinstance(locator,str) else locator
    if loc.get('kind')=='ledger_message':
        return digest([source_time,{k:loc.get(k) for k in ['message_id','source_id','role','actor','model','native_evidence']}])
    if loc.get('kind')=='secondbrain_message':
        return digest({k:loc.get(k) for k in ['message_id','thread_id','platform','role','author','model','parent_message_id','native_content_sha256','native_recorded_time','source']})
    return None
