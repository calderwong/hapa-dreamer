"""Evidence-linked discussion suggestions and versioned local review decisions."""
import json
import time
from .store import Refusal, digest, encoded
from .intentions import text, timestamp
from .service import unpack
from .story import target
from .visibility import reason

SCHEMA='hapa.dreamer.discussion-link.v1'
DISCUSSION_KINDS={'turn_message','secondbrain_message','library_volume','semantic_node'}


def validate(app,db,body,refs,previous=None):
    endpoints=body.get('endpoints')
    if not isinstance(endpoints,list) or len(endpoints)!=2 or any(not isinstance(e,dict) or e.get('kind')!='evidence' for e in endpoints):
        raise Refusal('discussion_endpoints','Choose two exact saved evidence passages.',400)
    nodes=[target(app,db,e,refs) for e in endpoints]
    if any(e.get('revision') is not None and e['revision']!=n['target']['revision'] for e,n in zip(endpoints,nodes)):
        raise Refusal('discussion_source_changed','An endpoint revision differs from its selected evidence.',409)
    if nodes[0]['id']==nodes[1]['id'] or not any(n['type'] in DISCUSSION_KINDS for n in nodes):
        raise Refusal('discussion_endpoints','Connect distinct evidence with at least one captured discussion or Library interpretation.',400)
    if set(refs)!={n['target']['id'] for n in nodes}:raise Refusal('discussion_sources','Cite exactly the two endpoint passages; supporting work retains its own sources.',400)
    if body.get('basis') not in {'co_citation','authored_inference'}:
        raise Refusal('discussion_basis','Name co-citation or authored inference; neither establishes one conversation.',400)
    for k in ['author','reason','uncertainty']:text(body,k,2000)
    if 'authored_at' not in body:raise Refusal('discussion_time','Record authoring time or explicit null.',400)
    timestamp(body['authored_at'])
    supporting=body.get('supporting_records',[])
    if not isinstance(supporting,list) or len(supporting)>8:raise Refusal('discussion_support','Use at most eight exact supporting editions.',400)
    supports=[]
    for ref in supporting:
        if not isinstance(ref,dict) or ref.get('kind')!='record':raise Refusal('discussion_support','Supporting work must name an exact record edition.',400)
        n=target(app,db,ref,refs)
        if n['type']=='discussion_link':raise Refusal('circular_discussion_support','A proposed discussion link cannot corroborate itself or another suggestion.',400)
        supports.append(n)
    if len({n['id'] for n in supports})!=len(supports):raise Refusal('discussion_support','Do not duplicate a supporting edition.',400)
    if body['basis']=='co_citation':
        ids={n['target']['id'] for n in nodes}
        if not supports or not all(ids.issubset(json.loads(db.execute('SELECT source_refs FROM records WHERE id=? AND revision=?',(n['target']['id'],n['target']['revision'])).fetchone()[0])) for n in supports):
            raise Refusal('co_citation_evidence','Each selected supporting edition must actually cite both passages.',400)
    state=body.get('review_state')
    if state not in {'proposed','accepted','rejected'}:raise Refusal('discussion_review','Choose proposed, accepted or rejected.',400)
    if not previous and state!='proposed':raise Refusal('proposal_first','Save the proposal before a separate review decision.',400)
    body['endpoints']=[n['target'] for n in nodes]
    body['supporting_records']=[n['target'] for n in supports]
    if previous:
        if previous.get('schema')!=SCHEMA:raise Refusal('legacy_discussion_link','Create a typed proposal; the legacy record remains readable.',400)
        for k in ['endpoints','supporting_records','basis','author','authored_at','reason','uncertainty']:
            if body.get(k)!=previous.get(k):raise Refusal('discussion_proposal_frozen','A review retains its original proposal and citations; create another proposal to change them.',400)
        if set(refs)!=set(n['target']['id'] for n in nodes):raise Refusal('discussion_sources','Retain the exact endpoint citations.',400)
        review=body.get('review')
        if not isinstance(review,dict):raise Refusal('discussion_review','Attribute this review and explain the decision.',400)
        for k in ['author','reason']:text(review,k,2000)
        if 'at' not in review:raise Refusal('discussion_time','Record review time or explicit null.',400)
        timestamp(review['at']);text(body,'change_reason',2000)
    else:body['review']=None
    body['schema']=SCHEMA;body['layer']='interpretive';body['canon']='not_promoted'
    body['authority']='local relationship review, not factual acceptance or original-chat mutation'
    body['members']=[{'id':n['target']['id'],'revision':n['target']['revision']} for n in supports]
    body['targets']=body['endpoints']+body['supporting_records']
    body['graph']={'schema':'hapa.graph.fragment.v1','nodes':nodes+supports,
        'edges':[{'source':nodes[0]['id'],'target':nodes[1]['id'],'type':'overlaps','basis':'inference','review_state':state,'source_refs':[n['target']['id'] for n in nodes],'reason':body['reason']}],
        'scope':'Selected inferred relationship, not a merged or reconstructed conversation.'}


def passage(row):
    loc=row['locator']
    return {k:row[k] for k in ['id','revision','kind','title','source_id','native_id','source_time','truth']} | {
        'role':loc.get('role'),'actor':loc.get('actor',loc.get('author')),'model':loc.get('model'),
        'attribution_profile':loc.get('attribution_profile'),
        'source_class':loc.get('evidence_class') or ('captured message with original attribution' if row['kind']=='turn_message' else 'captured export or task artifact' if row['kind']=='secondbrain_message' else 'provisional derived Library interpretation' if row['kind'] in {'library_volume','semantic_node'} else 'saved source evidence')}


def suggestions(app,anchor_id,after=0,limit=20,watermark=None):
    from .discovery import Access
    app=Access(app);started=time.monotonic()
    if not isinstance(anchor_id,str) or len(anchor_id)>200 or type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=30:
        raise Refusal('discussion_query','Use an exact saved anchor, nonnegative cursor and 1–30 suggestions.',400)
    if after and not watermark:raise Refusal('watermark_required','Continue with the exact suggestion watermark.',400)
    with app.store.connect() as db:
        db.execute('BEGIN')
        anchor=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(anchor_id,)).fetchone());app.check_evidence(anchor)
        # Relevant record metadata only; no historical bodies or native corpus load.
        sql="SELECT r.id,r.revision,r.kind,r.title,r.source_refs,r.digest FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.kind!='discussion_link' AND EXISTS (SELECT 1 FROM json_each(r.source_refs) j WHERE j.value=?) ORDER BY r.id LIMIT 201"
        rows=[dict(r) for r in db.execute(sql,(anchor_id,))]
        if len(rows)>200 or len(encoded(rows).encode())>2*1024*1024:raise Refusal('discussion_scope','Supporting work exceeds200 records/2MiB; use a narrower saved passage.',413)
        items=[];excluded=[];checked={};signatures=[];pairs={}
        for r in rows:
            if time.monotonic()-started>5:raise Refusal('discussion_time_limit','Suggestion reading exceeded five seconds; choose a narrower saved passage.')
            try:app.permitted_record(db,r['id'],r['revision'])
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                excluded.append({'kind':'record','id':r['id'],'revision':r['revision'],'rule_owner':'Dreamer inherited-record access','inspected_scope':'work citing this anchor',**reason(exc)});continue
            for ref in json.loads(r['source_refs']):
                if ref==anchor_id:continue
                if ref not in checked:
                    ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone())
                    if ev is None or ev['kind'] not in DISCUSSION_KINDS:checked[ref]=None;continue
                    app.check_evidence(ev);checked[ref]=ev
                ev=checked[ref]
                if ev is None:continue
                endpoints=[{'kind':'evidence','id':x['id'],'revision':x['revision']} for x in [anchor,ev]]
                support={'kind':'record','id':r['id'],'revision':r['revision'],'digest':r['digest']}
                ident='discussion:'+digest(['co_citation',sorted((e['id'],e['revision']) for e in endpoints)])[:24]
                supporting={**support,'title':r['title'],'record_kind':r['kind']}
                if ident in pairs:
                    item=pairs[ident]
                    if len(item['additional_supporting_records'])<7:item['additional_supporting_records'].append(supporting)
                    else:item['additional_supporting_records_omitted']+=1
                    continue
                old=db.execute('SELECT r.id,r.revision,r.body FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.id=? AND r.kind=?',(ident,'discussion_link')).fetchone()
                review=None
                if old:
                    app.permitted_record(db,old['id'],old['revision'])
                    review={'id':old['id'],'revision':old['revision'],'review_state':json.loads(old['body']).get('review_state','legacy')}
                item={'id':ident,'anchor':passage(anchor),'related':passage(ev),'supporting_record':supporting,
                    'additional_supporting_records':[],'additional_supporting_records_omitted':0,
                    'basis':'co_citation','reason':'Both saved passages are cited by this exact '+r['kind'].replace('_',' ')+' edition.',
                    'uncertainty':'Co-citation suggests a useful connection; it does not prove a shared conversation, causal relationship or independent corroboration.',
                    'existing_review':review}
                items.append(item);pairs[ident]=item
                signatures.append([ident,ev['revision'],review])
                if len(items)>1000:raise Refusal('discussion_scope','More than1000 candidate links; choose a narrower source.',413)
        stamp=digest([anchor['revision'],rows,signatures,excluded])
        if watermark and watermark!=stamp:raise Refusal('search_changed','Citations, review decisions or source access changed. Start again.')
        result={'anchor':passage(anchor),'items':items[after:after+limit],'total':len(items),'next_cursor':after+limit if after+limit<len(items) else None,'watermark':stamp,
            'scope':'Exact co-citations in at most200 current saved work editions; not whole-account semantic similarity or a reconstructed chat.',
            'visibility':{'excluded':excluded,'inspected_records':len(rows),'rule_owner':'Dreamer source-access reader','source_owner':anchor['source_id'],'decision_author':None,'decision_time':None},
            'mode':'inferred related-discussion suggestions based on exact saved co-citation'}
        if len(encoded(result).encode())>192*1024:raise Refusal('discussion_scope','Suggestion metadata exceeds192KiB.',413)
        return result
