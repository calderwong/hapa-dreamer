"""Bounded handoff covering every requested Dreamer stage, with honest gaps."""
import json
from .store import Refusal,encoded,now

STAGES=[
 (0,'Turn capture and mining','partial','Finite native Codex capture, exact source reading and agent-assisted candidate mining connect to Lore/Card queues and context. Other harness acquisition and unattended model mining remain open.','/v1/dreamer/coverage'),
 (1,'History against intentions and work','partial','Captured history, native Volume and semantic Chapter/Topic/Body/Library expansion, unique message coverage and cited intention/outcome comparisons; recurring whole-history review remains open.','/v1/dreamer/records?kind=history_review'),
 (2,'Repository review','partial','Current filesystem discovery and recurring source assessments cover UI/CLI/API indicators, origin and documentation across discovered repositories; semantic utility/intention review and runtime compliance remain separate.','/v1/dreamer/truth'),
 (3,'Story, graph and knowledge gaps','partial','Cited layered story graphs, explicit conflict/gap routes and exact affected records; systematic cycle discovery and scheduler watches remain open.','/v1/dreamer/records'),
 (4,'Research and knowledge delivery','partial','Finite agent-assisted research retains cited passes, checkpoints, charged windows and local dossiers. Explicit Second Brain delivery retains attempt history and verifies exact article/index readback. External citations and explicit native article withdrawal are connected. Autonomous provider dispatch and full-cycle acceptance remain open.','/v1/dreamer/records?kind=research'),
 (5,'Boards and priorities','partial','Versioned native board replay, dependency/status diagnostics and cited minimal change sets with passive conflict checks; explicit native proposal delivery uses an exact locked owner comparison and separate readback; wider board authority remains unconfigured.','/v1/dreamer/work/boards'),
 (6,'New-context handoff','implemented_projection','This bounded packet preserves selected source versions, controls, output editions and all stage dispositions. Full-cycle comprehension acceptance remains open.','/v1/dreamer/context'),
 (7,'Photos backup, index and cultivation','partial','Native catalog search, exact media evidence, selected media-plus-turn cultivation and saved delivery receipts are connected. Finite new-photo/video backup and indexing, selected revision checks, known-ID discovery and persistent media reviews are connected. Broader discovery and media coverage remain open; existing native holds remain binding.','/v1/dreamer/evidence?kind=media_status'),
 (8,'Maintained Hapa Truth','partial','Prior-view adoption map, independent dimensions and cited overlays; wider impact propagation remains open.','/v1/dreamer/truth/sources'),
 (9,'Narrative ledger and synopsis','partial','Attributed layered editions, exact hierarchy, local review/sealing and accepted <=500-word synopsis selection; cycle Lore/Card co-production, source-linked fidelity review and correction editions are connected. Autonomous model cultivation and native publication remain open.','/v1/dreamer/records'),
 (10,'Card design and illustration queue','partial','Six-field candidates, exact sets, saved artwork gallery and model comparisons; explicit Builder design import, bounded paid allocation and dated artwork/custody readback. Cycles can follow exact owner outcomes. Live paid qualification and full acceptance remain open.','/v1/dreamer/queue'),
 (11,'Dashboard and discovery','partial','Integrated overview connects synopsis, intentions, exact outcome evidence, work, outputs and native queue states. Saved discovery and selected-context handoffs share exact identities; global scope, complete galleries and full-cycle usability remain open.','/')]


def selected_context(app, selection_id):
    from .discovery import detail, target
    if not isinstance(selection_id, str) or not 1 <= len(selection_id) <= 160:
        raise Refusal('invalid_selection', 'Use one exact saved selection ID.', 400)
    view = detail(app, selection_id)
    if view['mode'] != 'cohort':
        raise Refusal('frozen_selection_required', 'Run the saved query and freeze selected results before preparing selected context.', 400)
    items = []
    for item in view['items']:
        entry = target(item)
        if item.get('visibility'):
            entry['visibility'] = item['visibility']
            if item.get('current_reference'):entry['current_reference'] = item['current_reference']
        else:
            entry.update({k: item.get(k) for k in ('kind', 'title', 'excerpt', 'state', 'source', 'source_time', 'saved_time', 'run_id')})
        items.append(entry)
    return {'id': view['id'], 'title': view['title'], 'saved_by': view['author'], 'saved_at': view['saved_at'],
            'criteria': view['criteria'], 'watermark': view['watermark'],
            'source_watermarks': view['source_watermarks'], 'items': items,
            'selected_count': len(items), 'available_count': sum('visibility' not in x for x in items),
            'meaning': 'Exact frozen membership; access rechecked now. Changed mutable items retain the original commitment without substituting new content. Selection labels are user-authored, not authority.'}


def compile_packet(app,purpose,max_bytes,selection_id=None,next_action=None):
    if max_bytes<1024 or max_bytes>48000:raise Refusal('invalid_budget','Context budget must be 1024–48000 bytes.',400)
    if not isinstance(purpose,str) or not purpose.strip() or len(purpose)>500:raise Refusal('invalid_purpose','Describe the next context in 1–500 characters.',400)
    if next_action is not None and (not isinstance(next_action,str) or not next_action.strip() or len(next_action)>2000):raise Refusal('invalid_next_action','Use 1–2000 characters for the proposed next action.',400)
    selection=selected_context(app,selection_id) if selection_id is not None else None
    overview=app.overview();coverage=app.source_coverage();sources=[];media=[]
    for s in overview['sources']:
        b=s['body'];sources.append({'id':s['id'],'state':s['status'],'watermark':s['watermark'],'dreamer_read_at':s['observed_at'],
            'source_observed_at':b.get('observed_at') or b.get('generated_at') or b.get('last_event_at') or (b.get('edition') or {}).get('created_at')})
        if s['kind']=='media_status':
            media.append({'source_id':s['id'],'state':b.get('state','unknown'),'error':b.get('error'),'last_durable_advance':b.get('last_durable_advance'),
                          'cycle':b.get('cycle'),'protection':b.get('index_recovery','not qualified by this receipt'),
                          'scope':b.get('source_coverage','See exact owner evidence for exclusions.'),
                          'execution':'read-only; existing holds and deadlines are unchanged'})
    # Record readers enforce inherited source restrictions before returning bodies.
    records=app.records(limit=100)['items'];visible=[r for r in records if not r.get('restricted_sources')]
    refs=[{'id':r['id'],'revision':r['revision'],'kind':r['kind'],'title':r['title'][:180],'digest':r['digest'],
           'evidence_ids':r['source_refs'],'lineage':{'state':r.get('lineage',{}).get('state','unknown'),'impact_digest':r.get('lineage',{}).get('impact_digest')},'route':'/v1/dreamer/records/detail?id='+r['id']+'&revision='+str(r['revision'])} for r in visible]
    latest={}
    for r in visible:
        if r['kind'] not in latest:latest[r['kind']]={k:r[k] for k in ['id','revision','digest']}
    synopsis=overview['synopsis'][0] if overview['synopsis'] else None
    if synopsis:latest['synopsis']={k:synopsis[k] for k in ['id','revision','digest']}
    else:latest.pop('synopsis',None)
    packet={'schema':'hapa.dreamer.context.v2','purpose':purpose[:500],'generated_at':now(),
            'executive_brief':'Dreamer has a usable private review and authoring app. The complete 0–11 process and board drain remain in progress. Existing evidence is useful independently of held native execution.',
            'stages':[{'step':n,'name':title,'disposition':state,'scope':scope,'route':route} for n,title,state,scope,route in STAGES],
            'sources':sources,'capture_coverage':{'denominators':coverage['denominators'],'count_rule':coverage['count_rule'],
                'missing_families':[r['label'] for r in coverage['items'] if not r['observations']],
                'limit':'Known source families and saved observations are not a complete account/window census.'},
            'record_counts':overview['record_counts'],'latest_synopsis':({'id':synopsis['id'],'revision':synopsis['revision'],'text':synopsis['body']['text'],
                'word_count':synopsis['body']['word_count'],'lineage':synopsis.get('lineage',{'state':'unknown'}),'evidence_ids':synopsis['source_refs'],
                'qualifications':{k:synopsis['body'][k] for k in ['scope','omissions','caveats','disagreements','open_questions','decisions','outcome'] if k in synopsis['body']},
                'fidelity':synopsis.get('fidelity',{'state':'not_assessed'}),'qualification_rule':'These full qualifications are mandatory context, separate from the <=500-word synopsis body; insufficient budget refuses rather than truncating them.'} if synopsis else None),
            'synopsis_selection':overview['synopsis_state'],
            'media_controls':media,'card_queue':overview['card_queue'],
            'visibility':{'excluded_authored_records':len(records)-len(visible),'scope':'latest 100 authored records considered by this packet','audit_route':'/v1/dreamer/visibility','reason':'Restricted or unavailable lineage omitted from content; exact rules, causes and observed history are available in Hidden & Restricted.'},
            'recent_runs':[{'id':r['id'],'state':r['effective_state'],'purpose':r['purpose'],'last_change':r['updated_at'],'lineage_state':r.get('lineage',{}).get('state','unknown'),'route':'/v1/dreamer/runs/detail?id='+r['id'],**({'owner_progress':r['owner_progress']} if 'owner_progress' in r else {}),**({'media_review':r['media_review_progress']} if 'media_review_progress' in r else {})} for r in overview['runs']],
            'controls':['Native pauses, deadlines, privacy and owner delivery controls remain binding; this packet grants no new authority.',
                        'No model/capture/media dispatch or paid budget is supplied by this handoff.',
                        'Fresh-read current Hapa grounding and execution instructions before acting.',
                        'Local event integrity is verified separately from independent-device recovery.'],
            'lineage_rule':'Newer source observations and authored editions flag affected frozen descendants; exact historical content is retained. Inspect /v1/dreamer/lineage before new dispatch. This is a saved-observation comparison, not a live-source census.',
            'truth_rule':'Facts, source reports, inference, creative Lore and authored review overlays retain their own status. Original observation time is not current operational proof.',
            'next_action':next_action or ('Continue the selected review from its exact editions. Inspect unresolved evidence and proposed work, check current user direction and owner state, and complete the next useful outcome without repeating accepted work.' if selection else 'Choose the intention, review or work item to continue. Reuse its current evidence and completed outputs; recover the latest user direction, then finish the next coherent deliverable.'),
            'next_action_basis':'caller_proposed_not_execution_authority' if next_action else 'application_continuation_guidance',
            'latest_by_kind':latest,'record_expansion':'GET /v1/dreamer/records/detail?id=ID&revision=REVISION; exact membership/evidence is checked at read time.',
            'output_refs':refs,'omissions':['Raw corpus/media and full owner records omitted; expand exact cited evidence.',
                'At most 100 latest authored records are considered. Additional records require their native discovery route.',
                'Goal/graph/research records absent from record_counts have no persisted output in this selection; capability plans are not results.'],
            'serialized_bytes':0}
    if selection:
        packet['selection']=selection
        packet['selection_scope']='Focus is the frozen selection below; stage/source/hold summaries remain ecosystem context, not findings generated from that selection.'
        packet['omissions'].append('Selected items include bounded previews, not full source contents; every selected identity remains mandatory in this packet.')
    def size():
        for _ in range(8):
            n=len(encoded(packet).encode())
            if n==packet['serialized_bytes']:return n
            packet['serialized_bytes']=n
        raise Refusal('context_size','Could not stabilize context byte accounting.')
    # Optional output titles are removed before exact references, then oldest refs;
    # all omissions remain explicit. Mandatory stage/control/source fields survive.
    if size()>max_bytes:
        for ref in refs:ref.pop('title',None)
        packet['omissions'].append('Output titles omitted for budget; exact revisions and digests retained where listed.')
    omitted=0
    while size()>max_bytes and refs:
        refs.pop();omitted+=1
    if omitted:
        packet['omissions'].append(str(omitted)+' older output references omitted for budget; inspect records with their own source restrictions.')
        while size()>max_bytes and refs:
            refs.pop();omitted+=1
            packet['omissions'][-1]=str(omitted)+' older output references omitted for budget; inspect records with their own source restrictions.'
    if size()>max_bytes:raise Refusal('insufficient_budget','Mandatory all-stage context and controls exceed this budget; request a larger packet.',413)
    return packet
