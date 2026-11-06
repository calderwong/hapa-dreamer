"""Read-only, bounded queue discovery over existing design and owner receipts."""
import time
from .discovery import Access, timestamp
from .service import unpack
from .store import Refusal, digest, encoded
from .visibility import reason

MAX_ROWS = 10000
MAX_BYTES = 8 * 1024 * 1024
SORTS = {'updated', 'queued', 'name', 'state'}


def browse(app, q='', state='', model='', run='', set_id='', sort='updated', after=0, limit=40, watermark=None):
    query = dict(q=q, state=state, model=model, run=run, set_id=set_id, sort=sort)
    if any(not isinstance(v, str) or len(v)>300 for v in query.values()) or sort not in SORTS:
        raise Refusal('invalid_queue_query', 'Use bounded queue filters and a supported order.', 400)
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=40:
        raise Refusal('query_limit', 'Use a nonnegative cursor and 1–40 queue items.', 400)
    if after and not watermark:raise Refusal('watermark_required', 'Continue with the queue watermark.', 400)
    access=Access(app);started=time.monotonic();items=[];commitments=[];consumed=0
    with app.store.connect() as db:
        db.execute('BEGIN')
        for i, raw in enumerate(db.execute('''SELECT q.*,r.created_at queued_at,
            json_extract(r.manifest,'$.model') model FROM queue q
            LEFT JOIN runs r ON r.id=q.run_id ORDER BY q.id LIMIT ?''', (MAX_ROWS+1,))):
            consumed+=len(encoded(dict(raw)).encode())
            if i>=MAX_ROWS or consumed>MAX_BYTES or time.monotonic()-started>5:
                raise Refusal('queue_scope_limit', 'Queue exceeds its 10,000-item, 8 MiB or five-second read bound; no partial result is claimed.', 413)
            item=unpack(raw);commitments.append(digest(item))
            try:access.permitted_record(db,item['body']['id'],item['body']['revision'])
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                issue=reason(exc);item['visibility']={'rule':'inherited_record_guard',**issue,'audit_route':'/v1/dreamer/visibility'}
                item['body']={'name':'Restricted design' if issue['category']=='restriction' else 'Unavailable design','withheld':issue['reason']}
                item['state']='source_restricted' if issue['category']=='restriction' else 'source_unavailable'
                item['model']=None
            items.append(item)
        # Bind continuation to queue content, current access and local evidence/review changes.
        stamp=digest([query,commitments,app.sources.config,
            [(x['id'],x.get('visibility')) for x in items],
            db.execute('SELECT coalesce(max(seq),0) FROM events').fetchone()[0]])
        if watermark and stamp!=watermark:
            raise Refusal('queue_changed', 'The queue, filters or source access changed. Refresh the queue before continuing.')
        facets={k:sorted({x[k] for x in items if x.get(k)}) for k in ('state','model','run_id','set_id')}
        matches=[x for x in items if all(not v or x[k]==v for k,v in [('state',state),('model',model),('run_id',run),('set_id',set_id)])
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
                'date_meaning':'Queued = frozen illustration-run creation; updated = latest queue receipt or state update. Neither measures provider execution or source age.',
                'coverage':{'inspected':len(items),'serialized_input_bytes':consumed,'restricted_or_unavailable':sum('visibility' in x for x in items)}}
        if len(encoded(result).encode())>1024*1024:raise Refusal('queue_response_limit','This queue page exceeds 1 MiB; request fewer items.',413)
        return result
