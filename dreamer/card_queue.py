"""Read-only, bounded queue discovery over existing design and owner receipts."""
import time
from .discovery import Access, timestamp, criteria
from .service import unpack
from .store import Refusal, digest, encoded
from .visibility import reason
from .queue_control import state as control_state, blocker as control_blocker

MAX_ROWS = 10000
MAX_BYTES = 8 * 1024 * 1024
SORTS = {'updated', 'queued', 'name', 'state'}
FILTERS = ('concept', 'card_type', 'source', 'lore', 'review')
UNKNOWN = '__unknown__'


def browse(app, q='', state='', model='', run='', set_id='', sort='updated', after=0, limit=40, watermark=None,
           concept='', card_type='', source='', lore='', review='', queued_from='', queued_to='', admission='', blocker=''):
    query = dict(q=q, state=state, model=model, run=run, set_id=set_id, sort=sort,
                 concept=concept, card_type=card_type, source=source, lore=lore, review=review,
                 queued_from=queued_from, queued_to=queued_to,admission=admission,blocker=blocker)
    if any(not isinstance(v, str) or len(v)>300 for v in query.values()) or sort not in SORTS:
        raise Refusal('invalid_queue_query', 'Use bounded queue filters and a supported order.', 400)
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=40:
        raise Refusal('query_limit', 'Use a nonnegative cursor and 1–40 queue items.', 400)
    if after and not watermark:raise Refusal('watermark_required', 'Continue with the queue watermark.', 400)
    criteria({'from':queued_from,'to':queued_to})
    access=Access(app);started=time.monotonic();items=[];commitments=[];consumed=0;records={};labels={}
    with app.store.connect() as db:
        db.execute('BEGIN')
        def record(rid, revision):
            nonlocal consumed
            pair=(rid,revision)
            if pair not in records:
                access.permitted_record(db,rid,revision)
                row=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',pair).fetchone())
                consumed+=len(encoded(row).encode())
                if consumed>MAX_BYTES:raise Refusal('queue_scope_limit','Queue metadata exceeds its 8 MiB read bound.',413)
                records[pair]=row
            return records[pair]
        for i, raw in enumerate(db.execute('''SELECT q.*,r.created_at queued_at,
            json_extract(r.manifest,'$.model') model,
            json_extract(r.manifest,'$.set_revision') set_revision FROM queue q
            LEFT JOIN runs r ON r.id=q.run_id ORDER BY q.id LIMIT ?''', (MAX_ROWS+1,))):
            consumed+=len(encoded(dict(raw)).encode())
            if i>=MAX_ROWS or consumed>MAX_BYTES or time.monotonic()-started>5:
                raise Refusal('queue_scope_limit', 'Queue exceeds its 10,000-item, 8 MiB or five-second read bound; no partial result is claimed.', 413)
            item=unpack(raw);commitments.append(digest(item))
            item['controls']=control_state(item['body']);item['admission']=item['controls']['admission']
            item['blocker']=control_blocker(item['controls'])
            try:
                design=record(item['body']['id'],item['body']['revision'])
                cardset=record(item['set_id'],item['set_revision'])
                body=design['body'];refs=set(design['source_refs'])|set(cardset['source_refs']);lores=[]
                for parent in (design,cardset):
                    for target in parent['body'].get('targets',[]):
                        if not isinstance(target,dict) or not target.get('id') or not target.get('revision'):continue
                        linked=record(target['id'],target['revision'])
                        if linked['kind']=='narrative_entry':
                            key=linked['id']+'@'+str(linked['revision'])
                            lores.append(key);labels[key]=linked['title']+' · edition '+str(linked['revision'])
                            refs.update(linked['source_refs'])
                sources=set()
                for ref in refs:
                    ev=db.execute('SELECT source_id FROM evidence WHERE id=?',(ref,)).fetchone()
                    if ev:sources.add(ev['source_id'])
                def declared(key):
                    value=body.get(key)
                    return value if isinstance(value,str) and value else UNKNOWN
                item['metadata']={'concept':[declared('concept_id')],'card_type':[declared('card_type')],
                                  'review':[item['controls']['review'] if item['controls']['review']!='not_recorded' else declared('review_state')],'source':sorted(sources) or [UNKNOWN],
                                  'lore':sorted(set(lores)) or [UNKNOWN]}
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                if isinstance(exc,Refusal) and exc.code=='queue_scope_limit':raise
                issue=reason(exc);item['visibility']={'rule':'inherited_record_guard',**issue,'audit_route':'/v1/dreamer/visibility'}
                item['body']={'name':'Restricted design' if issue['category']=='restriction' else 'Unavailable design','withheld':issue['reason']}
                item['state']='source_restricted' if issue['category']=='restriction' else 'source_unavailable'
                item['model']=None
                item['blocker']=item['state']
                item['metadata']={k:[] for k in FILTERS}
            items.append(item)
        # Bind continuation to queue content, current access and local evidence/review changes.
        if time.monotonic()-started>5:raise Refusal('queue_scope_limit','Queue exceeds its five-second read bound.',413)
        stamp=digest([query,commitments,app.sources.config,
            [(x['id'],x.get('visibility'),x['metadata']) for x in items],
            db.execute('SELECT coalesce(max(seq),0) FROM events').fetchone()[0]])
        if watermark and stamp!=watermark:
            raise Refusal('queue_changed', 'The queue, filters or source access changed. Refresh the queue before continuing.')
        facets={k:sorted({x[k] for x in items if x.get(k)}) for k in ('state','model','run_id','set_id','admission','blocker')}
        facets.update({k:sorted({v for x in items for v in x['metadata'][k]}) for k in FILTERS})
        matches=[x for x in items if all(not v or x[k]==v for k,v in [('state',state),('model',model),('run_id',run),('set_id',set_id),('admission',admission),('blocker',blocker)])
                 and all(not query[k] or query[k] in x['metadata'][k] for k in FILTERS)
                 and (not queued_from or (timestamp(x.get('queued_at')) or '')[:10]>=queued_from)
                 and (not queued_to or bool(timestamp(x.get('queued_at'))) and timestamp(x['queued_at'])[:10]<=queued_to)
                 and q.casefold() in (x['body'].get('name','')+'\n'+x['body'].get('prompt','')).casefold()]
        matches.sort(key=lambda x:x['id'])
        if sort in {'updated','queued'}:
            field='updated_at' if sort=='updated' else 'queued_at'
            known=[x for x in matches if timestamp(x.get(field))];unknown=[x for x in matches if not timestamp(x.get(field))]
            known.sort(key=lambda x:timestamp(x[field]),reverse=sort=='updated');matches=known+unknown
        elif sort=='name':matches.sort(key=lambda x:x['body'].get('name','').casefold())
        else:matches.sort(key=lambda x:(x['state'],x['body'].get('name','').casefold()))
        page=matches[after:after+limit]
        from .lineage import attach
        attach(app,db,page,'queue')
        result={'schema':'hapa.dreamer.card-queue.v2','items':page,'total':len(matches),'queue_total':len(items),
                'next_cursor':after+limit if after+limit<len(matches) else None,'watermark':stamp,'criteria':query,'facets':facets,
                'scope':'Saved illustration queue only; design, artwork, native origin and subscriber delivery remain separate.',
                'labels':{'lore':{k:v for k,v in labels.items() if k in facets['lore']},
                          'source':{sid:app.sources.config.get(sid,{}).get('title',sid) for sid in facets['source'] if sid!=UNKNOWN}},
                'metadata_meaning':'Concept/type are frozen declarations. Review uses an attributed queue decision when present, otherwise the frozen design declaration; neither verifies human identity or authorizes spend. Lore includes original design and this frozen set occurrence. No recorded blocker is not a fresh native eligibility check. Private metadata is excluded from facets when access is withheld.',
                'date_meaning':'Queued = frozen illustration-run creation; date filters use inclusive UTC days and exclude unknown dates. Updated = latest queue receipt or state update. Neither measures provider execution or source age.',
                'coverage':{'inspected':len(items),'serialized_input_bytes':consumed,'restricted_or_unavailable':sum('visibility' in x for x in items)}}
        if len(encoded(result).encode())>1024*1024:raise Refusal('queue_response_limit','This queue page exceeds 1 MiB; request fewer items.',413)
        return result
