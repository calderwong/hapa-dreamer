"""Bounded handoff covering every requested Dreamer stage, with honest gaps."""
import json
from .store import Refusal,encoded,now

STAGES=[
 (0,'Turn capture and mining','partial','Saved Ledger search, exact message reading and source-family inventory; no new capture or automatic mining dispatch.','/v1/dreamer/coverage'),
 (1,'History against intentions and work','partial','Captured history, native Volume and semantic Chapter/Topic/Body/Library expansion, unique message coverage and cited intention/outcome comparisons; recurring whole-history review remains open.','/v1/dreamer/records?kind=history_review'),
 (2,'Repository review','partial','Three representative owners assessed across protocol/docs/intention/utility/research/work; wider recurring ecosystem assessment remains open.','/v1/dreamer/truth'),
 (3,'Story, graph and knowledge gaps','partial','Cited layered story graphs, explicit conflict/gap routes and exact affected records; systematic cycle discovery and scheduler watches remain open.','/v1/dreamer/records'),
 (4,'Research and knowledge delivery','partial','Finite agent-assisted research retains cited passes, checkpoints, charged windows and local dossiers. Explicit Second Brain delivery retains attempt history and verifies exact article/index readback. Automatic provider dispatch, external-source admission and native retraction remain open.','/v1/dreamer/records?kind=research'),
 (5,'Boards and priorities','partial','Versioned native board replay, dependency/status diagnostics and cited minimal change sets with passive conflict checks; explicit native proposal delivery uses an exact locked owner comparison and separate readback; wider board authority remains unconfigured.','/v1/dreamer/work/boards'),
 (6,'New-context handoff','implemented_projection','This bounded packet preserves selected source versions, controls, output editions and all stage dispositions. Full-cycle comprehension acceptance remains open.','/v1/dreamer/context'),
 (7,'Photos backup, index and cultivation','read_only','Saved still/video coverage and holds; no backup/index resume, delta dispatch or media synthesis.','/v1/dreamer/evidence?kind=media_status'),
 (8,'Maintained Hapa Truth','partial','Prior-view adoption map, independent dimensions and cited overlays; wider impact propagation remains open.','/v1/dreamer/truth/sources'),
 (9,'Narrative ledger and synopsis','partial','Attributed layered editions, exact hierarchy, local review/sealing and accepted <=500-word synopsis selection; native publication and cycle-generated cultivation remain open.','/v1/dreamer/records'),
 (10,'Card design and illustration queue','partial','Six-field candidates, exact sets and model-run preparation; no model dispatch, artwork or native Card custody delivery.','/v1/dreamer/queue'),
 (11,'Dashboard and discovery','partial','Local private UI, source/Library/Truth readers and finite review controls; full discovery, galleries and human usability qualification remain open.','/')]


def compile_packet(app,purpose,max_bytes):
    if max_bytes<1024 or max_bytes>48000:raise Refusal('invalid_budget','Context budget must be 1024–48000 bytes.',400)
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
                'word_count':synopsis['body']['word_count'],'lineage':synopsis.get('lineage',{'state':'unknown'}),'evidence_ids':synopsis['source_refs']} if synopsis else None),
            'synopsis_selection':overview['synopsis_state'],
            'media_controls':media,'card_queue':overview['card_queue'],
            'visibility':{'excluded_authored_records':len(records)-len(visible),'scope':'latest 100 authored records considered by this packet','audit_route':'/v1/dreamer/visibility','reason':'Restricted or unavailable lineage omitted from content; exact rules, causes and observed history are available in Hidden & Restricted.'},
            'recent_runs':[{'id':r['id'],'state':r['effective_state'],'purpose':r['purpose'],'last_change':r['updated_at'],'lineage_state':r.get('lineage',{}).get('state','unknown'),'route':'/v1/dreamer/runs/detail?id='+r['id']} for r in overview['runs']],
            'controls':['Native pauses, deadlines, privacy and owner delivery controls remain binding; this packet grants no new authority.',
                        'No model/capture/media dispatch or paid budget is supplied by this handoff.',
                        'Fresh-read current Hapa grounding and execution instructions before acting.',
                        'Local event integrity is verified separately from independent-device recovery.'],
            'lineage_rule':'Newer source observations and authored editions flag affected frozen descendants; exact historical content is retained. Inspect /v1/dreamer/lineage before new dispatch. This is a saved-observation comparison, not a live-source census.',
            'truth_rule':'Facts, source reports, inference, creative Lore and authored review overlays retain their own status. Original observation time is not current operational proof.',
            'next_action':'Continue exact history/intent comparison and evidence-linked work prioritization using the three-owner review. Qualify passive Graphify reads and preserve exact board proposal receipts; preserve native holds.',
            'latest_by_kind':latest,'record_expansion':'GET /v1/dreamer/records/detail?id=ID&revision=REVISION; exact membership/evidence is checked at read time.',
            'output_refs':refs,'omissions':['Raw corpus/media and full owner records omitted; expand exact cited evidence.',
                'At most 100 latest authored records are considered. Additional records require their native discovery route.',
                'Goal/graph/research records absent from record_counts have no persisted output in this selection; capability plans are not results.'],
            'serialized_bytes':0}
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
