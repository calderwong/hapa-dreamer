"""Native Raw Library catalog reader. No initialization, media opens or dispatch."""
from pathlib import Path
import json
from .sources import readonly, evidence
from .store import Refusal, digest, encoded

SOURCE = 'photos-catalog'
VERSION = 'hapa.dreamer.media-observation.v1'
LIMIT = 48000
SCOPE = ('Saved native analysis, including historical revisions and review states; '
         'not verified scene truth, human intention, complete Photos coverage or independent backup. '
         'A screenshot of a discussion may repeat the same source as a captured turn.')


def config(sources):
    cfg = sources.config.get(SOURCE)
    if not cfg or cfg.get('kind') != 'media_catalog':
        raise Refusal('source_unavailable', 'Register the existing Raw Library catalog.', 404)
    p = Path(cfg['path']).resolve(strict=True)
    st = p.stat()
    if cfg.get('identity') != [st.st_dev, st.st_ino]:
        raise Refusal('source_replaced', 'The registered media catalog was replaced; review the owner binding.')
    return cfg, p


def search(sources, query='', kind='', after=0, watermark=None, since=0, limit=24):
    if (not isinstance(query,str) or len(query)>200 or kind not in {'','image','video'} or
        any(type(n) is not int or n<0 for n in [after,since]) or type(limit) is not int or not 1<=limit<=50 or
        (watermark is not None and (type(watermark) is not int or watermark<0))):
        raise Refusal('query_limit', 'Use a 200-character query, image/video filter and bounded nonnegative cursors.',400)
    if query.strip() and len(query.strip())<3:
        raise Refusal('query_limit','Native literal search needs at least three characters.',400)
    _,p=config(sources)
    with readonly(p) as db:
        db.execute('BEGIN')
        head=db.execute('SELECT COALESCE(MAX(rowid),0) FROM observations').fetchone()[0]
        watermark=head if watermark is None else watermark
        if watermark>head or since>watermark:
            raise Refusal('invalid_watermark','The selected media observation window is unavailable.',400)
        columns='o.rowid AS observation_cursor,o.id,o.asset,o.revision,o.kind,o.start_us,o.end_us,o.created,substr(COALESCE(json_extract(o.payload,"$.text"),json_extract(o.payload,"$.summary.text"),json_extract(o.payload,"$.analysis.text"),json_extract(o.payload,"$.scope"),"Open the saved analysis and its source references."),1,400) AS excerpt,a.kind AS media_kind,a.rel,a.revision AS current_revision'
        if query.strip():
            # Let FTS walk its own row order; never materialize/sort every match.
            candidates=[dict(r) for r in db.execute('SELECT rowid,observation FROM literal_fts WHERE literal_fts MATCH ? AND rowid<? ORDER BY rowid DESC LIMIT 200',('"'+query.strip().replace('"','""')+'"',after or 9223372036854775807))]
            rows=[];scanned=after
            for c in candidates:
                scanned=c['rowid']
                r=db.execute('SELECT '+columns+' FROM observations o JOIN assets a ON a.id=o.asset WHERE o.id=? AND o.rowid<=? AND o.rowid>?',(c['observation'],watermark,since)).fetchone()
                if r and (not kind or r['media_kind']==kind):rows.append({**dict(r),'cursor':scanned})
                if len(rows)>=limit:break
            next_cursor=scanned if candidates and (len(candidates)==200 or len(rows)>=limit) else None
            sort='native text-index order, newest index row first; current search projection, not a frozen result set'
        elif kind and not since:
            # Browse one latest observation per asset. Avoid walking millions of
            # video observations merely to reach the newest still-image asset.
            rows=[dict(r) for r in db.execute('WITH chosen AS MATERIALIZED (SELECT rowid AS cursor,* FROM assets WHERE kind=? AND rowid<? ORDER BY rowid DESC LIMIT ?) SELECT a.cursor,'+columns+' FROM chosen a JOIN observations o ON o.rowid=(SELECT MAX(rowid) FROM observations WHERE asset=a.id AND rowid<=?) ORDER BY a.cursor DESC',(kind,after or 9223372036854775807,limit+1,watermark))]
            # Unindexed assets must not stop the cursor before older indexed ones.
            candidates=list(db.execute('SELECT rowid FROM assets WHERE kind=? AND rowid<? ORDER BY rowid DESC LIMIT ?',(kind,after or 9223372036854775807,limit+1)))
            next_cursor=rows[limit-1]['cursor'] if len(rows)>limit else candidates[-1][0] if len(candidates)>limit else None
            sort='latest saved observation per asset, newest registered asset first; not capture chronology'
        else:
            rows=[dict(r) for r in db.execute('SELECT o.rowid AS cursor,'+columns+' FROM observations o JOIN assets a ON a.id=o.asset WHERE o.rowid<=? AND o.rowid>? AND o.rowid<? ORDER BY o.rowid DESC LIMIT ?',(watermark,since,after or watermark+1,(200 if kind else limit+1)))]
            if kind:
                scanned=rows[-1]['cursor'] if rows else None;full=len(rows)==200
                rows=[r for r in rows if r['media_kind']==kind]
                next_cursor=rows[limit-1]['cursor'] if len(rows)>limit else scanned if full else None
            else:next_cursor=rows[limit-1]['cursor'] if len(rows)>limit else None
            sort='newest catalog observation first; not capture chronology'
    return {'items':rows[:limit],'next_cursor':next_cursor,
            'watermark':watermark,'since':since,'sort':sort,
            'query_basis':'native literal text index; original analysis and review history open separately', 'scope':SCOPE}


def read(sources, observation_id):
    if not isinstance(observation_id,str) or not 1<=len(observation_id)<=200:
        raise Refusal('invalid_observation','Select an exact native observation.',400)
    _,p=config(sources)
    with readonly(p) as db:
        db.execute('BEGIN')
        row=db.execute('SELECT rowid AS cursor,id,analysis,asset,revision,kind,stream,start_us,end_us,substr(bbox,1,12001) AS bbox,substr(payload,1,?) AS payload,length(payload) AS characters,substr(artifact,1,12001) AS artifact,substr(producer,1,12001) AS producer,substr(uncertainty,1,12001) AS uncertainty,created FROM observations WHERE id=?',(LIMIT+1,observation_id)).fetchone()
        if not row:raise Refusal('not_found','Native media observation is unavailable.',404)
        obs=dict(row)
        if obs.pop('characters')>LIMIT:raise Refusal('source_limit','This observation exceeds the 48,000-character read boundary.',413)
        if any(len(obs[k] or '')>12000 for k in ['bbox','artifact','producer','uncertainty']):raise Refusal('source_limit','Observation provenance exceeds the bounded read.',413)
        asset=db.execute('SELECT id,root,rel,kind,size,revision,availability FROM assets WHERE id=?',(obs['asset'],)).fetchone()
        analysis=db.execute('SELECT id,asset,revision,recipe,created,substr(coverage,1,12001) AS coverage,substr(metadata,1,12001) AS metadata FROM analyses WHERE id=?',(obs['analysis'],)).fetchone()
        if not asset or not analysis:raise Refusal('source_incomplete','Native observation has an unresolved asset or analysis.')
        analysis=dict(analysis)
        if any(len(analysis[k] or '')>12000 for k in ['coverage','metadata']):raise Refusal('source_limit','Analysis provenance exceeds this read boundary.',413)
        reviews=[dict(r) for r in db.execute('SELECT id,previous,state,substr(text,1,12001) AS text,actor,actor_type,substr(note,1,12001) AS note,created FROM reviews WHERE observation=? ORDER BY rowid LIMIT 33',(observation_id,))]
        if len(reviews)>32 or any(len(r[k] or '')>12000 for r in reviews for k in ['text','note']):raise Refusal('source_limit','Review history exceeds this read boundary; inspect at the native owner.',413)
        backup=db.execute('SELECT uuid,expected_sha,expected_bytes FROM photos_backup_files WHERE asset=?',(obs['asset'],)).fetchone()
        occurrences=[]
        if backup:occurrences.append(backup['uuid'])
        # Existing-video reconciliation can map several logical Photos occurrences to one file.
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='video_original_occurrences'").fetchone():
            extra=[r[0] for r in db.execute('SELECT uuid FROM video_original_occurrences WHERE asset=? ORDER BY uuid LIMIT 129',(obs['asset'],))]
            if len(extra)>128:raise Refusal('source_limit','Occurrence membership exceeds this bounded reader.',413)
            occurrences=sorted(set(occurrences+extra))
        editions=[]
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='photos_edition_resources'").fetchone():
            rows=db.execute('SELECT DISTINCT e.id,e.uuid,e.metadata_pin,substr(e.metadata,1,16385) metadata,e.created FROM photos_edition_resources r JOIN photos_resource_editions e ON e.id=r.edition WHERE r.asset=? AND r.revision=? ORDER BY e.created DESC,e.id LIMIT 17',(obs['asset'],obs['revision'])).fetchall()
            for r in rows[:16]:
                if len(r['metadata'].encode())>16384:raise Refusal('source_limit','Photos edition metadata exceeds its bound.',413)
                m=json.loads(r['metadata']);editions.append({'id':r['id'],'uuid':r['uuid'],'metadata_pin':r['metadata_pin'],'recorded_at':r['created'],
                    'metadata':{k:m[k] for k in ['creation_date','modification_date','original_filename','favorite','hidden','width','height','duration_seconds','resources','live_motion_deferred'] if k in m}})
                if r['uuid'] not in occurrences:occurrences.append(r['uuid'])
            more_editions=len(rows)>16
        photos=[]
        for uuid in occurrences:
            r=db.execute('SELECT substr(metadata,1,48001),length(metadata) FROM photos_backup_assets WHERE uuid=?',(uuid,)).fetchone()
            if not r:photos.append({'uuid':uuid,'metadata_state':'missing'});continue
            if r[1]>48000:raise Refusal('source_limit','Photos metadata exceeds the read boundary.',413)
            m=json.loads(r[0]);photos.append({'uuid':uuid,**{k:m[k] for k in ['date','date_added','date_modified','creationDate','modificationDate','creation_date','modification_date','original_filename','filename','screenshot','hidden','intrash','ismissing','media_kind'] if k in m}})
    obs['payload']=json.loads(obs['payload'])
    body={'schema':VERSION,'observation':obs,'asset':dict(asset),'analysis':analysis,'photos_occurrences':photos,
          'original_receipt':dict(backup) if backup else None,'reviews':reviews,'scope':SCOPE,
          'protection':'Original receipt mapping only; no fresh byte verification or independent protection claim.',
          'revision_state':'current_asset_revision' if asset['revision']==obs['revision'] else 'historical_asset_revision'}
    if editions:body.update(photos_editions=editions,more_photos_editions=more_editions)
    if len(encoded(body).encode())>96000:raise Refusal('source_limit','Combined media evidence exceeds 96 KiB.',413)
    return {'body':body,'text':encoded(body),'characters':len(encoded(body)),'digest':digest(body),'path':str(p),'owner':'hapa-raw-library-intelligence'}


def pin(app,payload,key,_db=None):
    def save(db):
        observation_id=payload.get('observation_id');expected=payload.get('digest')
        native=read(app.sources,observation_id)
        if expected!=native['digest']:raise Refusal('source_revision_changed','The native observation or its review/provenance changed; inspect it again.')
        offset=payload.get('offset',0);limit=payload.get('limit',10000)
        text=encoded(native['body'])
        if type(offset) is not int or offset<0 or offset>=len(text) or type(limit) is not int or not 1<=limit<=10000:
            raise Refusal('query_limit','Select a nonempty media evidence page of at most 10,000 characters.',400)
        obs=native['body']['observation'];asset=native['body']['asset']
        from .media_dates import capture_dates
        dates=capture_dates(app.sources,[(asset['id'],obs['revision'])])[(asset['id'],obs['revision'])]
        ev=evidence(SOURCE,observation_id,asset['rel'].rsplit('/',1)[-1]+' · '+obs['kind'],'media_observation',text[offset:offset+limit],
            {'kind':'media_observation','path':native['path'],'observation_id':observation_id,'content_digest':native['digest'],
             'asset_id':asset['id'],'asset_revision':obs['revision'],'analysis_id':obs['analysis'],'start_us':obs['start_us'],'end_us':obs['end_us'],
             'captured_at':dates['capture_time'],'capture_dates':dates,
             'selector':{'start':offset,'end':min(offset+limit,len(text)),'unit':'unicode_codepoints'},'truncated':offset>0 or offset+limit<len(text)},obs['created'],'native_analysis_observation')
        db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
        app.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':SOURCE,'native_id':observation_id},key)
        return {'ok':True,'id':ev['id'],'scope':SCOPE}
    return save(_db) if _db is not None else app.store.mutation(key,payload,save)
