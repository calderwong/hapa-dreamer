"""Cited story overlays, actionable gaps and frozen research briefs.

Adapts Graphify's hapa.graph.fragment.v1 shape; does not compile/mirror its atlas.
"""
import json
from .store import Refusal, digest
from .intentions import text, timestamp, citations

KINDS={'story_frame','gap','research_brief'}
RELATIONS={'derived_from','supports','contradicts','qualifies','implements','advances_goal','depends_on','supersedes','investigates','overlaps','narrative_parallel'}
LAYERS={'factual','interpretive','lore'}
ROUTES={'ask_human','local_inspection','authorized_verification','external_research','monitor'}


def target(app,db,ref,refs):
    if not isinstance(ref,dict):raise Refusal('invalid_target','Select an exact saved evidence, record edition or run.',400)
    kind=ref.get('kind');ident=ref.get('id');row=None
    if not isinstance(ident,str):raise Refusal('invalid_target','Target needs an exact ID; labels are not identity.',400)
    if kind=='evidence':
        if ident not in refs:raise Refusal('uncited_target','Evidence targets must be in the saved source selection.',400)
        row=db.execute('SELECT * FROM evidence WHERE id=?',(ident,)).fetchone()
        if not row:raise Refusal('not_found','Exact evidence is unavailable.',404)
        from .service import unpack
        app.check_evidence(unpack(row));identity={'kind':kind,'id':ident,'revision':row['revision']}
        owner=app.sources.config.get(row['source_id'],{}).get('owner',row['source_id']);layer='source';typ=row['kind'];label=row['title']
    elif kind=='record':
        if type(ref.get('revision')) is not int:raise Refusal('exact_edition_required','Select an exact record revision.',400)
        row=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(ident,ref['revision'])).fetchone()
        if not row:raise Refusal('not_found','Exact record edition is unavailable.',404)
        app.permitted_record(db,ident,ref['revision']);identity={'kind':kind,'id':ident,'revision':ref['revision'],'digest':row['digest']}
        owner='hapa-dreamer';body=json.loads(row['body']);layer=body.get('layer','authored');typ=row['kind'];label=row['title']
    elif kind=='run':
        row=db.execute('SELECT * FROM runs WHERE id=?',(ident,)).fetchone()
        if not row:raise Refusal('not_found','Exact run is unavailable.',404)
        body=json.loads(row['manifest']);identity={'kind':kind,'id':ident,'digest':digest(body)}
        # Illustration manifests link immutable designs; finite reviews link saved evidence.
        if body.get('kind')=='illustration':app.permitted_record(db,body['set_id'],body['set_revision'])
        elif body.get('kind')=='board_delivery':
            from .board_delivery import permission
            permission(app,db,body)
        elif body.get('kind')=='knowledge_delivery':
            from .knowledge import permission
            permission(app,db,body)
        elif body.get('kind')=='research':
            from .research import permission,units
            permission(app,db,body,units(db,ident))
        else:
            from .service import unpack
            for source in body.get('sources',[]):
                for ev in source.get('body',{}).get('record_ids',[]):app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ev,)).fetchone()))
        owner='hapa-dreamer';layer='execution';typ='run';label=row['purpose']
    else:raise Refusal('invalid_target','Use evidence, record or run identity.',400)
    if ref.get('digest') and ref['digest']!=identity.get('digest'):raise Refusal('target_changed','Exact target digest differs.',409)
    return {'id':'story-node:'+digest(identity)[:24],'target':identity,'label':label,'type':typ,'record_owner':owner,'privacy':'local-private','layer':layer,'truth_status':'verified_source' if kind=='evidence' else 'derived_or_inferred','source_id':'hapa-dreamer'}


def check_targets(app,db,body,refs):
    for ref in body.get('targets',[]):
        if ref.get('kind')!='record':target(app,db,ref,refs)


def validate(app,db,kind,body,refs,previous=None):
    if not refs:raise Refusal('evidence_required','Story, gaps and research briefs need exact evidence.',400)
    text(body,'author',200);text(body,'time_note',1000)
    if 'authored_at' not in body:raise Refusal('story_time_required','Record authoring time or explicit null.',400)
    timestamp(body['authored_at'])
    if previous:text(body,'change_reason',2000)
    body['canon']='not_promoted';body['authority']='authored_assessment_not_factual_acceptance_or_dispatch';body['members']=[]
    if kind=='story_frame':
        for key in ['purpose','participants','tensions','causal_hypotheses','milestones','constraints','next_chapters']:text(body,key)
        alternatives=body.get('alternatives')
        if not isinstance(alternatives,list) or not 1<=len(alternatives)<=8:raise Refusal('alternative_required','Preserve 1–8 alternative framings.',400)
        for a in alternatives:text({'value':a},'value',2000)
        if body.get('layer') not in LAYERS:raise Refusal('invalid_layer','Choose factual, interpretive or lore.',400)
        if body.get('review_state','draft') not in {'draft','accepted_creative'}:raise Refusal('invalid_story_review','Only draft or accepted creative framing is supported.',400)
        if body.get('review_state')=='accepted_creative' and body['layer']!='lore':raise Refusal('creative_only','Creative acceptance applies only to the Lore frame.',400)
        raw=body.get('nodes');edges=body.get('edges')
        if not isinstance(raw,list) or not 1<=len(raw)<=64 or not isinstance(edges,list) or len(edges)>128:raise Refusal('graph_limit','Use 1–64 selected nodes and at most 128 edges.',400)
        nodes=[];mapping={};seen=set()
        for n in raw:
            if not isinstance(n,dict):raise Refusal('invalid_node','Use an exact source target.',400)
            alias=text(n,'key',160);node=target(app,db,n.get('target'),refs)
            if alias in mapping or node['id'] in seen:raise Refusal('duplicate_node','Do not duplicate an exact identity or join by display name.',400)
            mapping[alias]=node;seen.add(node['id']);nodes.append({**node,'key':alias})
        graph=[];adj={n['id']:[] for n in nodes};edge_ids=set()
        for e in edges:
            if not isinstance(e,dict) or e.get('source') not in mapping or e.get('target') not in mapping or e.get('relation') not in RELATIONS:raise Refusal('invalid_edge','Select typed relations between exact frame members.',400)
            source=mapping[e['source']];dest=mapping[e['target']];layer=e.get('layer');basis=e.get('basis')
            if layer not in LAYERS or basis not in {'source_report','direct_observation','inference','creative'}:raise Refusal('invalid_edge_basis','Each edge needs layer and evidence basis.',400)
            if (layer=='lore')!=(basis=='creative'):raise Refusal('layer_leak','Creative basis belongs only to the Lore layer.',400)
            if layer=='factual' and (source['layer']=='lore' or dest['layer']=='lore'):raise Refusal('layer_leak','A creative record cannot establish a factual edge.',400)
            for k in ['author','confidence_basis','time_note']:text(e,k,2000)
            if 'at' not in e:raise Refusal('story_time_required','Edge time or null must be explicit.',400)
            timestamp(e['at']);citations(e.get('source_refs'),refs)
            if basis=='direct_observation':
                proof=e.get('verification')
                if not isinstance(proof,dict):raise Refusal('verification_required','Name the observation method and limits.',400)
                for k in ['verifier','method','scope','limitations']:text(proof,k,2000)
            eid=digest([source['id'],dest['id'],e['relation'],layer])
            if eid in edge_ids:raise Refusal('duplicate_edge','The selected relation occurs twice.',400)
            edge_ids.add(eid)
            if e['relation']=='derived_from':adj[source['id']].append(dest['id'])
            graph.append({**e,'id':'story-edge:'+eid[:24],'source':source['id'],'target':dest['id'],'type':e['relation'],'record_owner':'hapa-dreamer','privacy':'local-private','truth_status':'needs_review' if basis=='source_report' else 'derived_or_inferred','canon':'not_promoted'})
        def visit(n,visiting,done):
            if n in visiting:raise Refusal('derivation_cycle','Derivation must be acyclic; related or contradictory links may cycle.',400)
            if n in done:return
            visiting.add(n)
            for child in adj[n]:visit(child,visiting,done)
            visiting.remove(n);done.add(n)
        done=set()
        for n in adj:visit(n,set(),done)
        body['graph']={'schema':'hapa.graph.fragment.v1','source_id':'hapa-dreamer','nodes':nodes,'edges':graph,'scope':'selected authored overlay; native Graphify atlas not mirrored'}
        body['targets']=[n['target'] for n in nodes];body['schema']='hapa.dreamer.story-frame.v1'
    elif kind=='gap':
        for key in ['question','decision','known','closure_evidence','owner','priority_reason']:text(body,key)
        if body.get('route') not in ROUTES or body.get('priority') not in {'P0','P1','P2'}:raise Refusal('invalid_gap_route','Choose an explicit investigation route and provisional priority.',400)
        if body.get('gap_type') not in {'missing_evidence','contradiction','stale_claim','untested_capability','missing_owner_adapter','unexplained_outcome','external_development'}:raise Refusal('invalid_gap_type','Name the kind of uncertainty.',400)
        alternatives=body.get('alternatives')
        if not isinstance(alternatives,list) or not 1<=len(alternatives)<=8:raise Refusal('alternative_required','Retain alternative explanations or an explicit unknown.',400)
        for a in alternatives:text({'value':a},'value',2000)
        conflict=body.get('conflict_refs',[])
        if not isinstance(conflict,list) or any(x not in refs for x in conflict):raise Refusal('uncited_conflict','Conflicting evidence must remain among the saved sources.',400)
        if body['gap_type']=='contradiction' and len(set(conflict))<2:raise Refusal('conflict_sides_required','Preserve at least two distinct evidence references; independence is not assumed.',400)
        if previous and not set(previous.get('conflict_refs',[])).issubset(set(conflict)):raise Refusal('conflict_history_required','Retain earlier contradictory evidence when revising this gap.',400)
        targets=body.get('targets',[])
        if not isinstance(targets,list) or not 1<=len(targets)<=32:raise Refusal('gap_target_required','Link 1–32 exact affected records/evidence/runs.',400)
        body['targets']=[target(app,db,t,refs)['target'] for t in targets]
        if body.get('status') not in {'open','investigating','resolved','inconclusive'}:raise Refusal('invalid_gap_status','Use open, investigating, resolved or inconclusive.',400)
        if body['status']=='resolved':text(body,'resolution');citations(body.get('resolution_refs'),refs)
        body['schema']='hapa.dreamer.gap.v1';body['execution']='not_dispatched'
    else:
        gap=body.get('gap');node=target(app,db,gap,refs)
        if node['type']!='gap':raise Refusal('gap_required','Begin with an exact saved knowledge-gap edition.',400)
        for key in ['question','hypothesis','alternatives','decision','scope','exclusions','privacy','model','quality_bar','stop_conditions']:text(body,key)
        sources=body.get('source_policy')
        if not isinstance(sources,dict) or not isinstance(sources.get('local_sources'),list) or type(sources.get('external_research')) is not bool:raise Refusal('source_policy_required','Declare local source IDs and whether external research is in scope.',400)
        if any(x not in app.sources.config for x in sources['local_sources']):raise Refusal('source_unregistered','Research policy contains an unregistered local source.',400)
        text(sources,'primary_source_rule',2000)
        allowance=body.get('allowance')
        if not isinstance(allowance,dict) or type(allowance.get('seconds')) is not int or not 1<=allowance['seconds']<=86400 or type(allowance.get('max_cost_usd')) not in {int,float} or not 0<=allowance['max_cost_usd']<=1000:raise Refusal('invalid_research_allowance','Declare 1–86400 seconds and a finite USD ceiling; this is a plan, not spending authority.',400)
        if timestamp(allowance.get('deadline')) is None:raise Refusal('deadline_required','A research brief needs an absolute deadline.',400)
        passes=body.get('passes')
        if not isinstance(passes,list) or not 1<=len(passes)<=3:raise Refusal('pass_limit','Freeze one to three finite research passes.',400)
        for p in passes:
            if not isinstance(p,dict):raise Refusal('invalid_pass','Describe each pass.',400)
            for k in ['purpose','uncertainty','useful_stop']:text(p,k,2000)
        if previous:raise Refusal('brief_frozen','A research brief is frozen; create a new brief for changed scope without resetting any run.',409)
        body['targets']=[node['target']];body['schema']='hapa.dreamer.research-brief.v1';body['execution']='prepared_not_dispatched';body['allowance_authority']='planning_ceiling_not_provider_authorization'
    # Existing lineage/visibility machinery follows pinned record members. Run
    # manifests are checked separately because they are not record editions.
    body['members']=[{k:t[k] for k in ['id','revision']} for t in body['targets'] if t['kind']=='record']
    body['target_evidence']=[]
    for t in body['targets']:
        if t['kind']=='run':
            manifest=json.loads(db.execute('SELECT manifest FROM runs WHERE id=?',(t['id'],)).fetchone()[0])
            if manifest.get('kind')=='illustration':body['members'].append({'id':manifest['set_id'],'revision':manifest['set_revision']})
            elif manifest.get('kind')=='research':
                body['members'].append({'id':manifest['brief']['id'],'revision':manifest['brief']['revision']})
                for unit in db.execute('SELECT result FROM units WHERE run_id=?',(t['id'],)):
                    result=json.loads(unit['result'])
                    for out in [result.get('accepted'),*result.get('checkpoints',[])]:
                        if out:body['target_evidence'].extend(out['source_refs'])
            else:body['target_evidence'].extend(ev for source in manifest.get('sources',[]) for ev in source.get('body',{}).get('record_ids',[]))
    body['members']=list({(m['id'],m['revision']):m for m in body['members']}.values())
    body['target_evidence']=list(dict.fromkeys(body['target_evidence']))
