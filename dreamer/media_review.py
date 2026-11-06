"""Saved incremental analysis review. References only; no native dispatch or media copies."""
import time
from . import media
from .sources import readonly
from .service import unpack, required_text
from .store import Refusal, digest, encoded, now

KIND = 'media_review'
SCHEMA = 'hapa.dreamer.media-review.v1'
MAX_ITEMS = 128
SCOPE = ('Review of newly inserted catalog observations, in insertion order, including late/backdated analysis. '
         'Selecting a citation and producing cultivation outputs are separate outcomes. This is not fresh Photos backup/indexing, '
         'complete scene understanding, or monitoring of edits to previously reviewed observations.')
FIELDS = 'rowid AS cursor,id,asset,revision,analysis'


def permission(app, manifest, db=None, run_id=None):
    if digest(app.sources.config.get(media.SOURCE)) != manifest['catalog_config_digest']:
        raise Refusal('media_route_changed', 'The review catalog route changed. Restore its reviewed binding before continuing this checkpoint.')
    if db is not None and run_id:
        for u in units(db,run_id):
            ref=u['result'].get('evidence_id')
            if ref:app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone()))


def latest_row(db):
    return unpack(db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')=? ORDER BY rowid DESC LIMIT 1", (KIND,)).fetchone())


def row(db, rid):
    r = unpack(db.execute('SELECT * FROM runs WHERE id=?', (rid,)).fetchone())
    if not r or r['manifest'].get('kind') != KIND:
        raise Refusal('media_review_missing', 'Select a saved media review.', 404)
    return r


def units(db, rid):
    return [unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=? ORDER BY CAST(id AS INTEGER)', (rid,))]


def describe(run):
    m = run['manifest']; items = run['units']
    selected = sum(x['status'] == 'selected' for x in items)
    no_candidate = sum(x['status'] == 'no_candidate' for x in items)
    run['media_review_progress'] = {'total':len(items), 'selected':selected, 'no_candidate':no_candidate,
        'pending':sum(x['status'] == 'pending' for x in items),
        'checkpoint':m['upper'] if run['status'] in {'reviewed','baseline'} else m['since'],
        'window_end':m['upper'], 'baseline_excluded':m['baseline_excluded'],
        'more_at_prepare':m['more_at_prepare'], 'scope':SCOPE}


def latest(app):
    with app.store.connect() as db:
        r = latest_row(db)
        if not r:return {'run':None, 'scope':SCOPE}
        r['units'] = units(db,r['id']);describe(r)
        result = {'run':{'id':r['id'],'status':r['status'],'updated_at':r['updated_at'], **r['media_review_progress']}, 'scope':SCOPE}
        try:permission(app,r['manifest']);media.config(app.sources)
        except (Refusal,OSError) as exc:result['route_error'] = str(exc)
        return result


def check_anchor(native, manifest):
    anchor = manifest.get('anchor')
    if anchor:
        found = native.execute('SELECT '+FIELDS+' FROM observations WHERE rowid=?', (anchor['cursor'],)).fetchone()
        if not found or dict(found) != anchor:
            raise Refusal('media_checkpoint_changed', 'The checkpoint boundary was removed or replaced. Native catalog continuity needs review; no observations were skipped.')


def prepare(app, payload, key):
    mode = payload.get('start')
    if mode not in {None,'existing','from_now'}:
        raise Refusal('media_review_start', 'Choose existing analysis or an explicit from-now baseline.', 400)
    def save(db):
        prior = latest_row(db)
        if prior:
            permission(app,prior['manifest']);media.config(app.sources)
            if prior['status'] == 'reviewing':
                return {'ok':True, 'run_id':prior['id'], 'reused':True}
            if mode is not None:
                raise Refusal('media_review_started', 'A review checkpoint already exists. Continue it without resetting the starting scope.')
        elif mode is None:
            raise Refusal('media_review_start', 'Choose whether to review existing analysis or explicitly exclude it from a new baseline.', 400)
        cfg,p = media.config(app.sources)
        with readonly(p) as native:
            native.execute('BEGIN')
            if prior:check_anchor(native,prior['manifest'])
            head = native.execute('SELECT '+FIELDS+' FROM observations ORDER BY rowid DESC LIMIT 1').fetchone()
            since = prior['manifest']['upper'] if prior else 0
            baseline = mode == 'from_now'
            picked = [] if baseline else [dict(x) for x in native.execute('SELECT '+FIELDS+' FROM observations WHERE rowid>? ORDER BY rowid LIMIT ?', (since,MAX_ITEMS+1))]
            more = len(picked)>MAX_ITEMS; picked=picked[:MAX_ITEMS]
            if any(not isinstance(x[k],str) or not 1<=len(x[k])<=200 for x in picked for k in ['id','asset','revision','analysis']):
                raise Refusal('source_limit','Native observation identities exceed the supported review boundary.',413)
            if prior and not picked:
                return {'ok':True,'run_id':prior['id'],'reused':True,'no_new_observations':True}
            upper = head['cursor'] if baseline and head else picked[-1]['cursor'] if picked else since
            anchor = dict(head) if baseline and head else picked[-1] if picked else prior['manifest'].get('anchor') if prior else None
        manifest = {'schema':SCHEMA,'kind':KIND,'catalog_config_digest':digest(cfg),'source':media.SOURCE,
            'start':mode if not prior else 'continue','prior_run':prior['id'] if prior else None,
            'since':since,'upper':upper,'anchor':anchor,'items':picked,'more_at_prepare':more,
            'baseline_excluded':{'through_cursor':upper,'meaning':'Earlier observations excluded, not reviewed; still searchable.'} if baseline else prior['manifest']['baseline_excluded'] if prior else None}
        if len(encoded(manifest).encode())>256*1024:
            raise Refusal('source_limit','Review identity manifest exceeds 256 KiB.',413)
        rid='media-review:'+digest([key,manifest])[:24];at=now()
        state='baseline' if baseline else 'reviewing' if picked else 'reviewed'
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,NULL)', (rid,state,'Incremental media analysis review',encoded(manifest),at,at))
        for item in picked:
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)', (rid,str(item['cursor']),'media_review','pending',encoded({}),at))
        app.store.event(db,'media.review_prepared',{'run_id':rid,'state':state,'since':since,'upper':upper,'selected':len(picked),'baseline_excluded':manifest['baseline_excluded'],'manifest_digest':digest(manifest)},key)
        return {'ok':True,'run_id':rid,'state':state,'items':len(picked),'reused':False}
    return app.store.mutation(key,payload,save)


def inspected(app, manifest, observation_id):
    permission(app,manifest)
    spec = next((x for x in manifest['items'] if x['id']==observation_id),None)
    if not spec:raise Refusal('media_review_item','Observation is not in this frozen review.',404)
    result = media.read(app.sources,observation_id)
    obs=result['body']['observation']
    if any(obs[k]!=spec[k] for k in ['cursor','id','asset','revision','analysis']):
        raise Refusal('media_review_changed','Frozen observation identity changed. Review its native source before continuing.')
    return spec,result


def inspect(app, run_id, observation_id):
    with app.store.connect() as db:
        r=row(db,run_id);spec,result=inspected(app,r['manifest'],observation_id)
        return {**result,'review_run':run_id,'unit':unpack(db.execute('SELECT * FROM units WHERE run_id=? AND id=?',(run_id,str(spec['cursor']))).fetchone())}


def decide(app,payload,key):
    rid=required_text(payload,'run_id',200);oid=required_text(payload,'observation_id',200)
    actor=required_text(payload,'actor',200);reason=required_text(payload,'reason',2000)
    choice=payload.get('disposition')
    if choice not in {'selected','no_candidate'}:
        raise Refusal('media_review_disposition','Select evidence for cultivation or record why it has no candidate. Undecided items remain pending.',400)
    def save(db):
        r=row(db,rid);m=r['manifest'];spec,native=inspected(app,m,oid)
        if native['digest']!=payload.get('digest'):
            raise Refusal('source_revision_changed','Analysis or review/provenance changed since inspection. Read it again before deciding.')
        uid=str(spec['cursor']);unit=unpack(db.execute('SELECT * FROM units WHERE run_id=? AND id=?',(rid,uid)).fetchone())
        if r['status']!='reviewing' or unit['status']!='pending':
            raise Refusal('media_review_decided','This item already has a durable decision. Reuse its saved citation/history; decisions are not silently overwritten.')
        result={'observation_id':oid,'digest':native['digest'],'actor':actor,'reason':reason,'decided_at':now(),'disposition':choice,'cultivation':'not_requested' if choice=='no_candidate' else 'selected_not_yet_cultivated'}
        pin=media.pin(app,{'observation_id':oid,'digest':native['digest'],'offset':payload.get('offset',0),'limit':payload.get('limit',10000)},key+':evidence',_db=db)
        result['evidence_id']=pin['id']
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',(choice,encoded(result),now(),rid,uid))
        remaining=db.execute("SELECT count(*) FROM units WHERE run_id=? AND status='pending'",(rid,)).fetchone()[0]
        state='reviewing' if remaining else 'reviewed'
        db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',(state,now(),rid))
        app.store.event(db,'media.review_decided',{'run_id':rid,'unit':uid,'result':result,'remaining':remaining,'checkpoint':m['since'] if remaining else m['upper']},key)
        return {'ok':True,'run_id':rid,'state':state,'remaining':remaining,**result}
    return app.store.mutation(key,payload,save)


def freeze_cultivation(app, db, rid, refs):
    """Bind selected review citations without changing decisions or their checkpoint."""
    if not isinstance(rid,str) or not 1 <= len(rid) <= 200:
        raise Refusal('media_review_missing','Choose the originating saved review.',400)
    r=row(db,rid);permission(app,r['manifest'])
    selected={u['result'].get('evidence_id'):u for u in units(db,rid) if u['status']=='selected'}
    matches=[{'unit':selected[e]['id'],'evidence_id':e} for e in refs if e in selected]
    if not matches:
        raise Refusal('review_citation_required','Keep at least one exact selected citation from this media review.',400)
    return {'id':rid,'manifest_digest':digest(r['manifest']),'selections':matches}


def cultivation_cycles(app, rid, after=0, watermark=None, limit=16):
    """Paged exact-citation matches, including cycles predating explicit backlinks."""
    from . import cycle
    if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 16:
        raise Refusal('invalid_page','Use a nonnegative cursor and 1–16 cycles per page.',400)
    with app.store.connect() as db:
        r=row(db,rid);permission(app,r['manifest'],db,rid)
        refs=sorted({u['result']['evidence_id'] for u in units(db,rid) if u['status']=='selected'})
        head=db.execute('SELECT coalesce(max(rowid),0) FROM runs').fetchone()[0]
        upper=head if watermark is None else watermark
        if type(upper) is not int or not 0 <= after <= upper <= head:
            raise Refusal('invalid_page','The saved-cycle watermark or cursor is invalid.',400)
        rows=db.execute("""SELECT r.rowid AS cursor,r.* FROM runs r
          WHERE r.rowid>? AND r.rowid<=? AND json_extract(r.manifest,'$.kind')='dream_cycle'
          AND (json_extract(r.manifest,'$.media_review.id')=? OR EXISTS
            (SELECT 1 FROM json_each(r.manifest,'$.source_refs') e
             JOIN json_each(?) selected ON selected.value=e.value))
          ORDER BY r.rowid LIMIT ?""",(after,upper,rid,encoded(refs),limit+1)).fetchall()
        items=[]
        for raw in rows[:limit]:
            c=unpack(raw);m=c['manifest'];us=cycle.units(db,c['id'])
            item={'id':c['id'],'cursor':c['cursor'],'status':c['status'],'updated_at':c['updated_at'],
                  'association':'originating_review' if m.get('media_review',{}).get('id')==rid else 'shared_exact_citation'}
            try:cycle.permission(app,db,m,us)
            except Refusal as exc:
                item['visibility']={'reason':str(exc),'code':exc.code}
            else:
                item.update(purpose=c['purpose'],evidence_ids=sorted(set(refs)&set(m['source_refs'])),
                    stages=[{'step':int(u['stage']),'state':u['status'],'action':u['result']['action'],
                             'output_count':len(u['result'].get('outputs',[])),
                             'no_candidate_reason':u['result'].get('no_candidate_reason')}
                            for u in us if u['status']!='not_requested'])
                item['effective_state']='deadline_expired' if c['status'] not in cycle.TERMINAL and m.get('deadline') and cycle.parse_deadline(m['deadline'])<=time.time() else c['status']
            items.append(item)
        result={'run_id':rid,'items':items,'watermark':upper,
                'next_cursor':items[-1]['cursor'] if len(rows)>limit else None,
                'scope':'Exact selected citations in saved cycles. Shared citations do not prove every source was interpreted. Stage acceptance, Card queue preparation and native delivery remain separate. Review decisions and checkpoints are unchanged.'}
        if len(encoded(result).encode())>128*1024:
            raise Refusal('source_limit','Cultivation history exceeds 128 KiB; request fewer cycles.',413)
        return result
