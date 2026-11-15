"""Local narrative curation; acceptance is not truth, canon or owner delivery."""
import json
from datetime import timezone
from .store import Refusal, digest, encoded
from .service import unpack, required_text
from .intentions import timestamp

SCHEMA = 'hapa.dreamer.narrative.v1'
KINDS = {'narrative_entry', 'chapter', 'book', 'volume', 'synopsis'}
RELATIONS = {'related_goal', 'research_context', 'inspired_card', 'disputes', 'related_history', 'grounded_sibling'}
COMMON = ['organizing_question', 'scope', 'omissions', 'why_matters', 'caveats', 'disagreements']
ENTRY = ['actors', 'expressed_ideas', 'tensions', 'decisions', 'outcome', 'open_questions']
FIDELITY_CATEGORIES={'caveat','disagreement','negative_result','open_question','intention_change','source_dependence','material_claim'}


def bounded(result):
    if len(encoded(result).encode()) > 240*1024:raise Refusal('narrative_response_limit', 'Narrow this narrative selection before expanding it.', 413)
    return result


def validate(app, db, kind, body, refs, previous=None):
    if not refs and kind in {'narrative_entry','synopsis'}:raise Refusal('evidence_required', 'Narrative prose needs exact source evidence.', 400)
    for key in COMMON:required_text(body, key, 4000)
    attribution = body.get('attribution')
    if not isinstance(attribution, dict):raise Refusal('attribution_required', 'Record author and separate generation/narrator attribution.', 400)
    required_text(attribution, 'author', 200)
    for key in ['agent_instance','model','recipe','prompt_ref','narrator']:
        if key not in attribution or (attribution[key] is not None and (not isinstance(attribution[key], str) or len(attribution[key])>500)):
            raise Refusal('invalid_attribution', 'Each attribution field needs bounded text or explicit null.', 400)
    period = body.get('period')
    if not isinstance(period, dict) or any(k not in period for k in ['start','end','uncertainty']):
        raise Refusal('narrative_time_required', 'Record the event/coverage interval or explicit unknown, plus uncertainty.', 400)
    start, end = timestamp(period['start']), timestamp(period['end'])
    if start and end and start>end:raise Refusal('invalid_period', 'The interval ends before it starts.', 400)
    period['start']=start.astimezone(timezone.utc).isoformat() if start else None
    period['end']=end.astimezone(timezone.utc).isoformat() if end else None
    required_text(period, 'uncertainty', 2000)
    body['authority'] = 'local_narrative_curation_not_factual_verification_or_native_publication'
    body['canon'] = 'not_promoted'
    body['custody'] = 'dreamer_private_authored_record'
    body['amends'] = None
    if previous:
        required_text(body, 'change_reason', 4000)
        body['amends'] = {k:previous[k] for k in ['id','revision','digest']}
    else:body.pop('change_reason', None)
    if kind == 'narrative_entry':
        for key in ENTRY:required_text(body, key, 4000)
    if kind == 'synopsis':
        # Service validates the exact body text and word ceiling before commit.
        body['text_digest'] = digest(body.get('text'))
        body['rendering'] = 'plain_text_body_including_visible_headings_captions_and_citations'
        members = body.get('members', [])
        if not isinstance(members, list) or len(members)>64:raise Refusal('invalid_members', 'Synopsis may pin at most 64 narrative editions.', 400)
        seen=set()
        for m in members:
            if not isinstance(m, dict) or type(m.get('revision')) is not int:raise Refusal('exact_edition_required','Pin exact narrative editions.',400)
            required_text(m,'id',160)
            pair=(m.get('id'),m['revision'])
            if pair in seen:raise Refusal('duplicate_member','Repeated synopsis member.',400)
            seen.add(pair)
            row=db.execute('SELECT kind FROM records WHERE id=? AND revision=?',pair).fetchone()
            if not row or row['kind'] not in KINDS-{'synopsis'}:raise Refusal('invalid_member_kind','Synopsis membership points to narrative entries/collections.',400)
            app.permitted_record(db,*pair)
    from .story import target
    links = body.get('links', [])
    if not isinstance(links,list) or len(links)>32:raise Refusal('narrative_links_limit','Use at most 32 exact related editions.',400)
    canonical=[];seen=set()
    for link in links:
        if not isinstance(link,dict) or link.get('relation') not in RELATIONS or link.get('kind')!='record':
            raise Refusal('invalid_narrative_link','Choose a declared relation and exact record edition.',400)
        item=target(app,db,link,refs)
        pair=(link['relation'],link['id'],link['revision'])
        if pair in seen:raise Refusal('duplicate_link','Related edition occurs twice.',400)
        seen.add(pair)
        if link['relation']=='related_goal' and item['type']!='goal':raise Refusal('invalid_goal_link','A goal link must point to an intention/goal record.',400)
        if link['relation']=='grounded_sibling' and (item['type']!='narrative_entry' or item['layer']=='lore'):
            raise Refusal('invalid_grounded_sibling','Lore requires a factual or interpretive narrative sibling.',400)
        canonical.append({**item['target'],'relation':link['relation']})
    if kind=='narrative_entry' and body.get('layer')=='lore' and not any(x['relation']=='grounded_sibling' for x in canonical):
        raise Refusal('grounded_sibling_required','Link this Lore to an exact source-grounded narrative entry.',400)
    body['links']=canonical;body['targets']=[{k:v for k,v in x.items() if k!='relation'} for x in canonical]
    mappings=[]
    for ref in refs:
        ev=db.execute('SELECT source_id,native_id,kind FROM evidence WHERE id=?',(ref,)).fetchone()
        native={'turn_message':'native message passage','library_volume':'Ledger campaign Volume','semantic_node':'HTLS1 semantic node (exact level in source pointer)'}.get(ev['kind'],ev['kind'])
        mappings.append({'evidence_id':ref,'owner_source':ev['source_id'],'native_id':ev['native_id'],'native_level':native,'dreamer_level':kind,'relationship':'cited_evidence_not_renamed_membership'})
    body['native_mappings']=mappings


def reviews(db):
    rows=[];size=0
    for row in db.execute("SELECT seq,at,payload FROM events WHERE type='narrative.reviewed' ORDER BY seq DESC LIMIT 1001"):
        size+=len(row['payload'].encode())
        if len(rows)>=1000 or size>4*1024*1024:raise Refusal('narrative_history_limit','Narrative review history exceeds this bounded selection.',413)
        rows.append({'seq':row['seq'],'at':row['at'],**json.loads(row['payload'])})
    return rows


def disposition(history, record_id, revision):
    exact=[r for r in history if r['record']['id']==record_id and r['record']['revision']==revision]
    review=next((r for r in exact if r['decision']!='seal'),None)
    return {'state':review['decision'] if review else 'unreviewed', 'sealed':any(r['decision']=='seal' for r in exact),
            'review_seq':exact[0]['seq'] if exact else 0, 'history':exact}


def selected(db, history):
    seen=set()
    for r in history:
        pair=(r['record']['id'],r['record']['revision'])
        if r['kind']!='synopsis' or r['decision']=='seal' or pair in seen:continue
        seen.add(pair)
        if r['decision']=='accept':return r['record']
    return None


def current(app):
    with app.store.connect() as db:
        history=reviews(db);ref=selected(db,history)
        pending=db.execute("SELECT count(*) FROM heads h JOIN records r ON r.id=h.id AND r.revision=h.revision WHERE r.kind='synopsis'").fetchone()[0]
        if ref:
            raw=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(ref['id'],ref['revision'])).fetchone()
            if not raw:raise Refusal('narrative_selection_missing','Accepted synopsis reference is missing; inspect its retained history.')
            row=unpack(raw)
            try:app.permitted_record(db,row['id'],row['revision'])
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                from .visibility import reason
                return {'items':[],'selection':ref,'state':'accepted_unavailable','visibility':reason(exc),'candidate_heads':pending}
            from .lineage import attach
            attach(app,db,[row],'record')
            row['curation']=disposition(history,row['id'],row['revision'])
            row['fidelity']=fidelity_state(db,row['id'],row['revision'])
            return {'items':[row],'selection':ref,'state':'accepted_local_narrative','candidate_heads':pending}
        # Compatibility is explicit: existing drafts remain readable, never accepted.
        for raw in db.execute("SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.kind='synopsis' ORDER BY r.at DESC LIMIT 100"):
            row=unpack(raw)
            if row['body'].get('schema')==SCHEMA or disposition(history,row['id'],row['revision'])['state']!='unreviewed':continue
            try:app.permitted_record(db,row['id'],row['revision'])
            except (Refusal,OSError,ValueError,KeyError,TypeError):continue
            from .lineage import attach
            attach(app,db,[row],'record');row['curation']={'state':'legacy_unreviewed','sealed':False,'review_seq':0,'history':[]}
            return {'items':[row],'selection':None,'state':'legacy_unreviewed','candidate_heads':pending}
        return {'items':[],'selection':None,'state':'no_accepted_synopsis','candidate_heads':pending}


def review(app,payload,key):
    author=required_text(payload,'author',200);why=required_text(payload,'reason',4000)
    decision=payload.get('decision');ref=payload.get('record')
    if decision not in {'accept','defer','reject','seal'} or not isinstance(ref,dict) or type(ref.get('revision')) is not int:
        raise Refusal('invalid_narrative_review','Review an exact edition with accept, defer, reject or seal.',400)
    required_text(ref,'id',160)
    if type(payload.get('expected_review_seq')) is not int:raise Refusal('review_cursor_required','Supply the exact review sequence.',400)
    def commit(db):
        row=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(ref.get('id'),ref['revision'])).fetchone())
        if not row or row['kind'] not in KINDS:raise Refusal('not_found','Exact narrative edition unavailable.',404)
        if ref.get('digest')!=row['digest']:raise Refusal('edition_changed','Review the exact displayed edition digest.')
        app.permitted_record(db,row['id'],row['revision'])
        history=reviews(db);state=disposition(history,row['id'],row['revision'])
        if payload.get('expected_review_seq')!=state['review_seq']:raise Refusal('review_changed','Another review was saved; inspect it before deciding.')
        if decision in {'accept','seal'} and row['body'].get('schema')!=SCHEMA:
            raise Refusal('narrative_upgrade_required','Prepare a complete attributed edition before accepting or sealing this legacy draft.')
        if decision=='seal' and (row['kind'] not in {'chapter','book','volume'} or state['state']!='accept'):
            raise Refusal('seal_requires_accepted_collection','Seal an accepted exact Chapter, Book or Volume.',400)
        if row['kind']=='synopsis' and decision=='accept' and payload.get('expected_synopsis')!=selected(db,history):
            raise Refusal('synopsis_selection_changed','The current synopsis changed; compare before accepting this replacement.')
        event={'record':{k:row[k] for k in ['id','revision','digest']},'kind':row['kind'],'decision':decision,
               'author':author,'reason':why,'authority':'local_curation_not_truth_canon_or_native_delivery',
               'prior_review_seq':state['review_seq']}
        app.store.event(db,'narrative.reviewed',event,key)
        seq=db.execute('SELECT seq FROM events WHERE id=?',(key,)).fetchone()[0]
        return {'ok':True,'seq':seq,**event}
    return app.store.mutation(key,payload,commit)


def coverage(app,db,root,after=None,limit=40):
    # The shared permission traversal validates the whole pinned graph once.
    # The response page is not the population being counted.
    app.permitted_record(db,root['id'],root['revision'])
    todo=[root];seen=set();refs=set();members=[]
    while todo:
        r=todo.pop();pair=(r['id'],r['revision'])
        if pair in seen:continue
        seen.add(pair);refs.update(r['source_refs'])
        if pair!=(root['id'],root['revision']):members.append({k:r[k] for k in ['id','revision','kind','title','digest']})
        for m in r['body'].get('members',[]):
            child=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(m['id'],m['revision'])).fetchone())
            if not child:raise Refusal('missing_member','A pinned narrative member is missing.',404)
            todo.append(child)
    origins=set();sources=set();citations=[]
    for ref in refs:
        ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone());app.check_evidence(ev)
        origins.add((ev['source_id'],ev['native_id']));sources.add(ev['source_id'])
        citations.append({k:ev[k] for k in ['id','title','source_id','native_id','revision','kind']})
    citations.sort(key=lambda c:c['id'])
    result={'unique_record_editions':len(seen),'unique_evidence_ids':len(refs),'unique_native_identities':len(origins),
            'source_ids':sorted(sources),'evidence_ids':sorted(refs),'citations':citations,'members':members,
            'count_rule':'Union of pinned membership and exact citations. Native identity is source ID plus native ID. Different interpretations may share underlying origins; these counts are not independent evidence or full-corpus coverage.'}
    if after is not None:
        if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=40:raise Refusal('narrative_query','Invalid coverage page.',400)
        result.update(members=members[after:after+limit],citations=citations[after:after+limit],evidence_ids=sorted(refs)[after:after+limit],
                      after=after,next_cursor=after+limit if after+limit<max(len(members),len(refs)) else None,
                      record={k:root[k] for k in ['id','revision','digest']})
    return result


def coverage_page(app,record_id,revision,after=0,limit=40):
    if type(revision) is not int or revision<1:raise Refusal('exact_edition_required','Coverage pages require an exact edition.',400)
    with app.store.connect() as db:
        root=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(record_id,revision)).fetchone())
        if not root or root['kind'] not in KINDS:raise Refusal('not_narrative','Choose a narrative edition.',404)
        return bounded(coverage(app,db,root,after,limit))


def fidelity_state(db,record_id,revision,details=False):
    row=db.execute("SELECT seq,at,payload FROM events WHERE type='narrative.fidelity_reviewed' AND json_extract(payload,'$.record.id')=? AND json_extract(payload,'$.record.revision')=? ORDER BY seq DESC LIMIT 1",(record_id,revision)).fetchone()
    if not row:return {'state':'not_assessed','seq':0,'meaning':'Schema validity and local acceptance do not establish compression fidelity.'}
    p=json.loads(row['payload'])
    result={k:p[k] for k in ['state','author','scope','sample_count','critical_failures','unresolved','categories_checked','meaning']}
    result.update(seq=row['seq'],at=row['at'])
    if details:result.update(record=p['record'],checks=p['checks'])
    return result


def review_fidelity(app,payload,key):
    author=required_text(payload,'author',200);scope=required_text(payload,'scope',2000)
    ref=payload.get('record');checks=payload.get('checks')
    if not isinstance(ref,dict) or type(ref.get('revision')) is not int or not isinstance(checks,list) or not 1<=len(checks)<=24:
        raise Refusal('invalid_fidelity_review','Review one exact narrative edition with1–24 source-linked checks.',400)
    required_text(ref,'id',160)
    if type(payload.get('expected_fidelity_seq')) is not int:raise Refusal('fidelity_cursor_required','Supply the inspected fidelity sequence.',400)
    def commit(db):
        r=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(ref['id'],ref['revision'])).fetchone())
        if not r or r['kind'] not in KINDS:raise Refusal('not_found','Exact narrative edition unavailable.',404)
        if ref.get('digest')!=r['digest']:raise Refusal('edition_changed','Assess the exact displayed narrative digest.')
        app.permitted_record(db,r['id'],r['revision'])
        if fidelity_state(db,r['id'],r['revision'])['seq']!=payload['expected_fidelity_seq']:raise Refusal('fidelity_changed','A newer fidelity assessment exists; inspect it before saving.')
        allowed=set(coverage(app,db,r)['evidence_ids']);verified=[]
        for c in checks:
            if not isinstance(c,dict) or c.get('category') not in FIDELITY_CATEGORIES or c.get('outcome') not in {'preserved','omitted','distorted','unresolved'} or type(c.get('critical')) is not bool:
                raise Refusal('invalid_fidelity_check','Choose a fidelity category, outcome and critical flag.',400)
            evidence_id=required_text(c,'evidence_id',160);source_quote=required_text(c,'source_quote',2000);why=required_text(c,'reason',2000)
            if evidence_id not in allowed:raise Refusal('uncited_fidelity_source','Checks must use evidence cited by this exact edition or its pinned members.',400)
            ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(evidence_id,)).fetchone());app.check_evidence(ev)
            if source_quote not in ev['excerpt']:raise Refusal('fidelity_quote_changed','The source quote must occur verbatim in its exact saved evidence.',400)
            field=c.get('field');quote=c.get('summary_quote','')
            if field not in ['text']+COMMON+ENTRY or not isinstance(quote,str) or len(quote)>2000:raise Refusal('invalid_fidelity_target','Select a narrative prose field and bounded exact quote.',400)
            prose=r['body'].get(field,'')
            if not isinstance(prose,str):raise Refusal('invalid_fidelity_target','The selected field is not narrative prose.',400)
            if c['outcome'] in {'preserved','distorted'} and (not quote or quote not in prose):
                raise Refusal('fidelity_quote_changed','The assessed summary quote must occur verbatim in the selected field.',400)
            if c['outcome']=='omitted' and quote:raise Refusal('invalid_fidelity_target','An omission has no summary quote; explain what is missing.',400)
            if c['outcome']=='unresolved' and quote and quote not in prose:raise Refusal('fidelity_quote_changed','The unresolved quote does not match this edition.',400)
            verified.append({'category':c['category'],'outcome':c['outcome'],'critical':c['critical'],'evidence_id':evidence_id,'evidence_revision':ev['revision'],'source_quote':source_quote,'field':field,'summary_quote':quote,'reason':why})
        failures=sum(c['outcome'] in {'omitted','distorted'} for c in verified);unknown=sum(c['outcome']=='unresolved' for c in verified)
        event={'record':{k:r[k] for k in ['id','revision','digest']},'author':author,'scope':scope,'checks':verified,'sample_count':len(verified),
               'state':'needs_revision' if failures else 'inconclusive' if unknown else 'preserved_in_reviewed_sample','critical_failures':sum(c['critical'] and c['outcome'] in {'omitted','distorted'} for c in verified),
               'unresolved':unknown,'categories_checked':sorted({c['category'] for c in verified}),
               'meaning':'Attributed fidelity judgment for these selected checks only. Exact quotes are machine-checked; semantic support is reviewer-assessed. Not factual verification, independent human acceptance, a whole-corpus score or independent evidence from model agreement.'}
        app.store.event(db,'narrative.fidelity_reviewed',event,key)
        return {'ok':True,'seq':db.execute('SELECT seq FROM events WHERE id=?',(key,)).fetchone()[0],**event}
    return app.store.mutation(key,payload,commit)


def detail(app,record_id,revision=None):
    row=app.record(record_id,revision)
    if row['kind'] not in KINDS:raise Refusal('not_narrative','Select a narrative entry, collection or synopsis.',400)
    with app.store.connect() as db:
        history=reviews(db);row['curation']=disposition(history,row['id'],row['revision'])
        row['fidelity']=fidelity_state(db,row['id'],row['revision'],details=True)
        row['current_synopsis_selection']=selected(db,history)
        row['coverage']=coverage(app,db,row,0)
        row['direct_members']=[dict(db.execute('SELECT id,revision,title,kind FROM records WHERE id=? AND revision=?',(m['id'],m['revision'])).fetchone()) for m in row['body'].get('members',[])]
        # Exact references, not title matches or inferred causal relationships.
        backlinks=[]
        for raw in db.execute("SELECT r.id,r.revision,r.title,r.kind,r.body,r.source_refs FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE instr(r.body,?)>0 ORDER BY r.at DESC LIMIT 101",(record_id,)):
            other=unpack(raw)
            linked=any(m.get('id')==record_id and m.get('revision')==row['revision'] for m in other['body'].get('members',[])+other['body'].get('targets',[]))
            if not linked:continue
            item={k:other[k] for k in ['id','revision','kind']}
            try:app.permitted_record(db,other['id'],other['revision']);item['title']=other['title']
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                from .visibility import reason
                item['visibility']=reason(exc)
            backlinks.append(item)
        row['backlinks']={'items':backlinks[:100],'scope':'At most101 matching current record bodies inspected; historical and outside-owner references are not a complete backlink census.'}
    return bounded(row)


def catalog(app,kind='',layer='',after=0,limit=30,watermark=None):
    if kind and kind not in KINDS or layer and layer not in {'factual','interpretive','lore'} or type(after) is not int or after<0 or not 1<=limit<=40:
        raise Refusal('narrative_query','Invalid narrative filter or page.',400)
    with app.store.connect() as db:
        history=reviews(db);items=[];excluded=[];raws=[];size=0
        for raw in db.execute("SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.kind IN ('narrative_entry','chapter','book','volume','synopsis') ORDER BY r.at DESC LIMIT 1001"):
            size+=len(encoded(dict(raw)).encode())
            if len(raws)>=1000 or size>4*1024*1024:raise Refusal('narrative_catalog_limit','Narrative catalog exceeds its bounded selection.',413)
            raws.append(unpack(raw))
        for r in raws:
            try:app.permitted_record(db,r['id'],r['revision'])
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                from .visibility import reason
                excluded.append({'id':r['id'],'revision':r['revision'],**reason(exc)});continue
            if kind and r['kind']!=kind or layer and r['body'].get('layer')!=layer:continue
            state=disposition(history,r['id'],r['revision'])
            items.append({**{k:r[k] for k in ['id','revision','kind','title','digest','at']},
                          'layer':r['body'].get('layer','collection' if r['kind']!='synopsis' else 'synthesis'),
                          'period':r['body'].get('period',{'start':None,'end':None,'uncertainty':'Legacy record has no structured chronology.'}),
                          'text':r['body'].get('text','')[:500], 'curation':{k:v for k,v in state.items() if k!='history'},
                          'schema':r['body'].get('schema','legacy'), 'member_count':len(r['body'].get('members',[]))})
        items.sort(key=lambda r:(r['period']['start'] is None,r['period']['start'] or '',r['at'],r['id']))
        stamp=digest([[[r['id'],r['revision'],r['digest']] for r in raws],history,excluded,kind,layer])
        if after and not watermark:raise Refusal('watermark_required','Continue the same narrative snapshot.',400)
        if watermark and watermark!=stamp:raise Refusal('narrative_changed','Narrative or review state changed. Start a new page selection.')
        return bounded({'items':items[after:after+limit],'next_cursor':after+limit if after+limit<len(items) else None,
                        'watermark':stamp,'total':len(items),'excluded':excluded,'scope':'Current editions; interval start order, unknown times last. Ordering does not infer causation.'})


def changes(app,after=0,limit=30):
    if type(after) is not int or after<0 or not 1<=limit<=40:raise Refusal('query_limit','Invalid narrative change cursor.',400)
    with app.store.connect() as db:
        rows=list(db.execute("SELECT * FROM events WHERE seq>? AND (type IN ('narrative.reviewed','narrative.fidelity_reviewed') OR (type='record.saved' AND json_extract(payload,'$.kind') IN ('narrative_entry','chapter','book','volume','synopsis'))) ORDER BY seq LIMIT ?",(after,limit+1)))
        items=[]
        for raw in rows[:limit]:
            p=json.loads(raw['payload']);ref=p.get('record',p);item={'seq':raw['seq'],'at':raw['at'],'type':raw['type'],'record':{k:ref[k] for k in ['id','revision','digest']}}
            try:app.permitted_record(db,ref['id'],ref['revision']);item['detail']=p
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                from .visibility import reason
                item['visibility']=reason(exc)
            items.append(item)
        return bounded({'items':items,'next_cursor':rows[limit-1]['seq'] if len(rows)>limit else None,
                        'read_through':rows[min(len(rows),limit)-1]['seq'] if rows else after,
                        'scope':'Changes after the supplied local journal cursor; no read marker or acceptance is written by browsing.'})


def export(app,payload):
    selected_refs=payload.get('records');scope=payload.get('privacy_scope')
    if scope!='local-private' or not isinstance(selected_refs,list) or not 1<=len(selected_refs)<=16:
        raise Refusal('narrative_export_scope','Choose1–16 exact editions for local-private export.',400)
    after=payload.get('after',0);limit=payload.get('limit',32)
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=32:raise Refusal('narrative_query','Invalid export page.',400)
    records=[];evidence=set();seen=set();included=set();todo=list(reversed(selected_refs));size=0;next_cursor=None
    with app.store.connect() as db:
        for ref in selected_refs:
            if not isinstance(ref,dict) or not isinstance(ref.get('id'),str) or type(ref.get('revision')) is not int or ref['revision']<1:
                raise Refusal('invalid_export_reference','Use exact record IDs and positive revisions.',400)
            app.permitted_record(db,ref['id'],ref['revision'])
        while todo:
            ref=todo.pop()
            if not isinstance(ref,dict):raise Refusal('invalid_export_reference','Use exact record references.',400)
            if not isinstance(ref.get('id'),str) or type(ref.get('revision')) is not int or ref['revision']<1:
                raise Refusal('invalid_export_reference','Use exact record IDs and positive revisions.',400)
            pair=(ref.get('id'),ref.get('revision'))
            if pair in seen:continue
            r=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',pair).fetchone())
            if not r or r['kind'] not in KINDS:raise Refusal('not_narrative','A selected narrative edition is unavailable.',404)
            if len(seen)>=after:
                r['fidelity']=fidelity_state(db,*pair,details=True);record_bytes=len(encoded(r).encode())
                if records and (len(records)>=limit or size+record_bytes>96*1024):
                    next_cursor=len(seen);break
                if record_bytes>128*1024:raise Refusal('narrative_export_limit','One edition exceeds128 KiB; split its content into linked editions.',413)
                records.append(r);included.add(pair);size+=record_bytes;evidence.update(r['source_refs'])
            seen.add(pair);todo.extend(reversed(r['body'].get('members',[])))
        citations=[]
        for ref in sorted(evidence):
            ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone());app.check_evidence(ev)
            citations.append({k:ev[k] for k in ['id','source_id','native_id','revision','locator','truth','source_time','observed_at']})
        review_history=[r for r in reviews(db) if (r['record']['id'],r['record']['revision']) in included]
    # Budget the complete response, including citation locators and readable
    # prose, not just raw record bodies. Repacking uses already-read data only.
    for _ in range(max(1,len(records))):
        refs={ref for r in records for ref in r['source_refs']}
        pairs={(r['id'],r['revision']) for r in records}
        page_citations=[c for c in citations if c['id'] in refs]
        page_reviews=[r for r in review_history if (r['record']['id'],r['record']['revision']) in pairs]
        prose=['Hapa Narrative — private selected editions', 'Local narrative curation does not establish factual verification, canon or native publication.']
        for r in records:
            b=r['body'];prose.extend(['\n'+r['title'],r['kind'].replace('_',' ')+' · edition '+str(r['revision'])+' · '+b.get('layer','synthesis / collection')])
            if b.get('text'):prose.append(b['text'])
            prose.append('Compression fidelity: '+r['fidelity']['state']+' (separate from local acceptance).')
            for key in COMMON+ENTRY:
                if b.get(key):prose.append(key.replace('_',' ').capitalize()+': '+b[key])
            if b.get('period'):prose.append('Chronology: '+encoded(b['period']))
            prose.append('Exact citations: '+', '.join(r['source_refs']))
        result={'schema':'hapa.dreamer.narrative-export.v1','privacy_scope':scope,'selected':selected_refs,
                'after':after,'next_cursor':next_cursor,'page_complete':next_cursor is None,
                'records':records,'citations':page_citations,'reviews':page_reviews,'readable_text':'\n\n'.join(prose),'manifest_digest':digest([records,page_citations,page_reviews]),
                'scope':'Authorized selected narrative and citation manifests only; no raw source/media, public publication or independent backup.'}
        if len(encoded(result).encode())<=240*1024:return result
        if len(records)<=1:return bounded(result)
        records.pop();next_cursor=after+len(records)
