"""Read indexed Apple Notes through their native owner; no capture or media copy."""
from pathlib import Path
from .sources import readonly, evidence
from .store import Refusal, digest, encoded

SOURCE = 'apple-notes'
SCOPE = 'Saved Apple Notes plain text from Second Brain. Rich text and attachments remain at the native owner. This reader does not capture, analyze or alter a Note.'


def configuration(sources):
    cfg = sources.config.get(SOURCE)
    if not cfg or cfg.get('kind') != 'apple_notes':
        raise Refusal('source_unavailable', 'Apple Notes reader is not registered.', 404)
    p = Path(cfg['path'])
    if p.resolve(strict=True) != p or [p.stat().st_dev, p.stat().st_ino] != cfg.get('identity'):
        raise Refusal('source_replaced', 'Apple Notes owner identity changed.')
    return p


def search(sources, query='', after=0, limit=20):
    if not isinstance(query, str) or len(query)>200 or type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=40:
        raise Refusal('query_limit', 'Use a bounded Notes search page.', 400)
    with readonly(configuration(sources)) as db:
        rows=[dict(r) for r in db.execute('''SELECT s.id, r.title,
            substr(r.text, max(1,instr(lower(r.text),lower(?))-160),1200) excerpt
            FROM sources s JOIN revisions r ON r.source_id=s.id AND r.id=s.current_revision
            WHERE instr(lower(r.title||' '||r.text),lower(?))>0
            AND COALESCE(json_extract(r.metadata_json,'$.source.locked'),0)=0
            ORDER BY s.id LIMIT ? OFFSET ?''',(query,query,limit+1,after))]
        total=db.execute('SELECT count(*) FROM sources').fetchone()[0]
    return dict(items=rows[:limit], next_cursor=after+limit if len(rows)>limit else None,
                total_known=total, group='notes', scope=SCOPE)


def read(sources, identifier, offset=0, limit=12000):
    if not isinstance(identifier,str) or len(identifier)>200 or type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=12000:
        raise Refusal('query_limit', 'Select a Note and a valid text page.',400)
    p=configuration(sources)
    with readonly(p) as db:
        row=db.execute('''SELECT s.id,s.current_revision revision,r.title,
            substr(r.text,?,?) text,length(r.text) characters,
            json_extract(r.metadata_json,'$.bodies."body.txt"') text_sha256,
            json_extract(r.metadata_json,'$.source.modified_at') modified_at,
            json_extract(r.metadata_json,'$.source.locked') locked
            FROM sources s JOIN revisions r ON r.source_id=s.id AND r.id=s.current_revision
            WHERE s.id=?''',(offset+1,limit,identifier)).fetchone()
    if not row:raise Refusal('not_found','This Note is not in the registered owner.',404)
    r=dict(row)
    if r.pop('locked'):raise Refusal('source_locked','The native source is locked.',403)
    if offset>r['characters']:raise Refusal('query_limit','Offset exceeds the Note.',400)
    # A later HTML/attachment capture must not invalidate unchanged text.
    r['native_digest']=digest({k:r[k] for k in ('id','title','text','characters','text_sha256','modified_at')})
    return dict(r,offset=offset,limit=limit,next_offset=offset+limit if offset+limit<r['characters'] else None,
                source_id=SOURCE,group='notes',path=str(p),scope=SCOPE)


def pin(app,payload,key):
    def save(db):
        r=read(app.sources,payload.get('native_id'),payload.get('offset',0),payload.get('limit',12000))
        if r['native_digest']!=payload.get('native_digest'):
            raise Refusal('source_revision_changed','The Note text changed; read the current passage before pinning.')
        if not r['text']:raise Refusal('empty_passage','This Note has no text in the selected page.',400)
        loc={k:r[k] for k in ('path','id','revision','text_sha256','modified_at','native_digest','offset','limit','characters')}
        loc.update(kind='apple_note',note_id=r['id'],owner='hapa-second-brain',scope=SCOPE,
                   attribution='Native personal note; embedded quotations and copied conversations are not inferred to be authored by the account holder.')
        ev=evidence(SOURCE,r['id'],r['title'],'apple_note',r['text'],loc,r['modified_at'],'saved_native_note')
        fields=['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']
        db.execute('INSERT OR IGNORE INTO evidence('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',
                   tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in fields))
        app.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':SOURCE,'native_id':r['id']},key)
        return dict(ok=True,id=ev['id'],scope=SCOPE)
    return app.store.mutation(key,payload,save)
