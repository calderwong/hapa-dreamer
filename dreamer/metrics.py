"""Ecosystem measurements, independent source freshness and durable daily history.

Read native owners; persist only aggregate measurements and bounded numeric rows.
One observer unit runs in the existing HTTP loop. No child, thread or source write.
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
import zlib
from collections import Counter, defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from .store import Refusal, now, encoded

ZONE=ZoneInfo('America/Los_Angeles')
GROUPS={'turns':'Turns','chapters':'Chapters','volumes':'Volumes','nodes':'Nodes',
        'boards':'Boards','cards':'Cards & Avatars','brain':'Second Brain',
        'wiki':'Wiki','protocols':'Protocols & documentation','dreaming':'Dreaming'}
INTERVAL=300
MAX_CACHE=24*1024*1024
SCHEMA='''
CREATE TABLE IF NOT EXISTS metric_current (name TEXT PRIMARY KEY,checked_at TEXT,good_at TEXT,next_at REAL NOT NULL DEFAULT 0,error TEXT,data BLOB);
CREATE TABLE IF NOT EXISTS metric_days (name TEXT,day TEXT,observed_at TEXT,data TEXT,PRIMARY KEY(name,day));
CREATE TABLE IF NOT EXISTS metric_catalogs (digest TEXT PRIMARY KEY,data BLOB);
CREATE TABLE IF NOT EXISTS metric_scan (id TEXT PRIMARY KEY,body TEXT);
'''

def day(value):
    if not value:return None
    try:
        d=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        if d.tzinfo is None:d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(ZONE).date().isoformat()
    except (ValueError,TypeError):return None

def words(text):return len(str(text or '').split())

@contextlib.contextmanager
def dbread(path):
    p=Path(path).resolve(strict=True)
    db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=1)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA query_only=ON');db.execute('PRAGMA temp_store=MEMORY')
    db.create_function('pacific_day',1,day,deterministic=True)
    until=time.monotonic()+12
    db.set_progress_handler(lambda:int(time.monotonic()>until),5000)
    try:yield db
    finally:db.close()

def config(app):
    p=app.store.root/'metrics-config.json'
    if not p.is_file():return {}
    if p.stat().st_size>65536:raise Refusal('metrics_config','Metrics configuration is too large.')
    return json.loads(p.read_text())

def path(app,key):return app.sources.config[key]['path']

def result(metrics,items=(),activity=(),**extra):
    return {'metrics':metrics,'items':list(items),'activity':list(activity),**extra}

def metric(key,label,value,unit='count',**extra):
    return {'key':key,'label':label,'value':value,'unit':unit,**extra}

def enable(app,enabled=True):
    with app.store.connect(write=True) as db:
        app.store.admit_storage(db);db.executescript(SCHEMA)
        db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('metrics_enabled',str(int(enabled))))
        for key in GROUPS:db.execute('INSERT OR IGNORE INTO metric_current(name) VALUES(?)',(key,))
    return {'enabled':enabled,'refresh_seconds':INTERVAL,'groups':list(GROUPS)}

def enabled(app):
    with app.store.connect() as db:
        r=db.execute("SELECT value FROM meta WHERE key='metrics_enabled'").fetchone()
    return bool(r and r[0]=='1')

def save(app,name,value=None,error=None,pending=False):
    at=now();today=day(at)
    raw=encoded(value).encode() if value is not None else None
    if raw and len(raw)>12*1024*1024:raise Refusal('metrics_limit','Numeric detail exceeds the 12 MiB source allowance.')
    packed=zlib.compress(raw) if raw else None
    # History holds measurements, not repeated per-record catalogs.
    summary={k:value[k] for k in ('metrics','scope','source_at','coverage') if k in value} if value else None
    catalog=zlib.compress(encoded(value.get('items',[])).encode()) if value else None
    digest=hashlib.sha256(catalog).hexdigest() if catalog else None
    if summary is not None:summary['catalog_ref']=digest
    with app.store.connect(write=True) as db:
        db.execute('BEGIN IMMEDIATE');app.store.admit_storage(db)
        usage=db.execute('SELECT COALESCE(sum(length(data)),0) FROM metric_current').fetchone()[0]+db.execute('SELECT COALESCE(sum(length(data)),0) FROM metric_days').fetchone()[0]+db.execute('SELECT COALESCE(sum(length(body)),0) FROM metric_scan').fetchone()[0]+db.execute('SELECT COALESCE(sum(length(data)),0) FROM metric_catalogs').fetchone()[0]
        new_catalog=catalog if catalog and not db.execute('SELECT 1 FROM metric_catalogs WHERE digest=?',(digest,)).fetchone() else b''
        if usage+(len(packed or b''))+len(new_catalog or b'')+len(encoded(summary or {}))>MAX_CACHE:
            raise Refusal('metrics_storage','Measurement history reached its 24 MiB allowance; existing observations retained.')
        if value is not None:
            db.execute('INSERT OR IGNORE INTO metric_catalogs VALUES(?,?)',(digest,catalog))
            db.execute('UPDATE metric_current SET checked_at=?,good_at=?,next_at=?,error=NULL,data=? WHERE name=?',(at,at,time.time()+(2 if pending else INTERVAL),packed,name))
            db.execute('INSERT OR REPLACE INTO metric_days VALUES(?,?,?,?)',(name,today,at,encoded(summary)))
        else:db.execute('UPDATE metric_current SET checked_at=?,next_at=?,error=? WHERE name=?',(at,time.time()+INTERVAL,str(error)[:1000],name))
        db.execute("DELETE FROM metric_catalogs WHERE digest NOT IN (SELECT json_extract(data,'$.catalog_ref') FROM metric_days WHERE json_extract(data,'$.catalog_ref') IS NOT NULL)")
        db.commit()

def entity_history(app,name,identity):
    if name not in GROUPS or len(identity)>1200:raise Refusal('metric_query','Invalid measurement identity.',400)
    items=[]
    with app.store.connect() as db:
        for r in db.execute("SELECT d.day,c.data FROM metric_days d JOIN metric_catalogs c ON c.digest=json_extract(d.data,'$.catalog_ref') WHERE d.name=? ORDER BY d.day",(name,)):
            found=next((i for i in json.loads(zlib.decompress(r['data'])) if str(i.get('id') or (i.get('dimension','')+':'+i.get('name','')))==identity),None)
            if found:items.append({'day':r['day'],**found})
    return {'items':items,'basis':'Latest measured values for this record per Pacific calendar day. Missing days have no measurement.'}

def get(app,name=None,query='',after=0,limit=50):
    if name is not None and name not in GROUPS:raise Refusal('unknown_metric','Unknown measurement group.',404)
    if not 0<=after or not 1<=limit<=100 or len(query)>200:raise Refusal('metric_query','Invalid measurement page.',400)
    with app.store.connect() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='metric_current'").fetchone():return {'enabled':False,'groups':[],'timezone':str(ZONE)}
    groups=[]
    with app.store.connect() as db:
        rows=db.execute('SELECT * FROM metric_current'+(' WHERE name=?' if name else ''),(name,) if name else ()).fetchall()
        for row in rows:
            data=json.loads(zlib.decompress(row['data'])) if row['data'] else {'metrics':[],'items':[],'activity':[]}
            items=data.pop('items',[])
            if name:
                matches=[r for r in items if query.casefold() in encoded(r).casefold()]
                data.update(items=matches[after:after+limit],total_items=len(items),matching=len(matches),next_after=after+limit if after+limit<len(matches) else None)
            else:data.update(item_count=len(items),preview=items[:4])
            history=[{'day':r['day'],'observed_at':r['observed_at'],**json.loads(r['data'])} for r in db.execute('SELECT * FROM metric_days WHERE name=? ORDER BY day',(row['name'],))]
            groups.append({'id':row['name'],'label':GROUPS[row['name']],'checked_at':row['checked_at'],'observed_at':row['good_at'],'next_check':datetime.fromtimestamp(row['next_at'],timezone.utc).isoformat(),'error':row['error'],'stale':not row['good_at'] or time.time()-datetime.fromisoformat(row['good_at']).timestamp()>INTERVAL*2,**data,'history':history})
    groups.sort(key=lambda g:list(GROUPS).index(g['id']))
    return {'enabled':enabled(app),'groups':groups,'timezone':str(ZONE),'refresh_seconds':INTERVAL,'server_time':now(),'history_basis':'Latest observation per local calendar day; source activity is a separate series. Missing days are not zero.'}

def turns(app):
    with dbread(path(app,'turns-ledger')) as db:
        edition=dict(db.execute('SELECT * FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone())
        # Native whitespace counts avoid rescanning the captured corpus each refresh.
        rows=db.execute('''SELECT u.ordinal,u.kind_ordinal,u.title,u.source,m.source_time,m.role,
          w.words,CASE WHEN w.words IS NULL THEN m.body ELSE NULL END AS missing_body
          FROM reading_units u JOIN reading_members r ON r.edition=u.edition AND r.unit_ordinal=u.ordinal
          JOIN corpus_messages m ON m.message_id=r.message_id
          LEFT JOIN corpus_text_weights w ON w.message_id=m.message_id
          WHERE u.edition=? AND u.kind='T' AND m.role IN ('user','assistant')
          ORDER BY u.ordinal,r.position''',(edition['edition'],))
        items={};missing_bytes=0
        for row in rows:
            item=items.setdefault(row['ordinal'],{'id':str(row['ordinal']),'turn':row['kind_ordinal'],'name':'Turn '+str(row['kind_ordinal']),'source':row['source'],'date':None,'human_words':0,'ai_words':0,'responses':0})
            # Reading-unit time orders conversations; it is NOT this Turn's time.
            if row['role']=='user' and item['date'] is None:item['date']=day(row['source_time'])
            wc=row['words']
            if wc is None:
                text=row['missing_body'] or '';missing_bytes+=len(text.encode())
                if missing_bytes>96*1024*1024:raise Refusal('word_scan_limit','New message word counts exceed this refresh allowance; prior measurements retained.')
                wc=words(text)
            item['human_words' if row['role']=='user' else 'ai_words']+=wc
            if row['role']=='assistant':item['responses']+=1
    values=list(items.values());daily=defaultdict(Counter)
    for i in values:
        if i['date']:
            daily[i['date']].update(turns=1,human_words=i['human_words'],ai_words=i['ai_words'])
    return result([metric('count','Turns',len(values)),metric('human_words','Human words',sum(i['human_words'] for i in values),'words'),metric('ai_words','AI words',sum(i['ai_words'] for i in values),'words'),metric('human_average','Human words / Turn',round(sum(i['human_words'] for i in values)/max(1,len(values)),1),'words/Turn'),metric('ai_average','AI words / Turn',round(sum(i['ai_words'] for i in values)/max(1,len(values)),1),'words/Turn')],values,[{'day':d,**v} for d,v in sorted(daily.items())],scope='Latest native Ledger reading edition. One human input plus its assistant responses; tools/developer text excluded. Not all uncaptured chats.',source_at=edition['created_at'],coverage={'edition':edition['edition'],'undated':sum(i['date'] is None for i in values),'without_response':sum(not i['responses'] for i in values)},activity_basis='Human message date, Pacific calendar day. Response words are attributed to their Turn’s human input date. Conversation start and import dates are never substituted.',columns=['turn','name','date','source','human_words','ai_words','responses'])

def chapters(app):
    with dbread(path(app,'turns-ledger')) as db:
        ed=db.execute('SELECT edition,recorded_at FROM semantic_editions ORDER BY seq DESC LIMIT 1').fetchone()
        rows=db.execute("SELECT n.key,json_extract(n.value,'$.name') name,json_extract(n.value,'$.summary') summary,json_extract(n.value,'$.first_turn') first_turn,json_extract(n.value,'$.last_turn') last_turn FROM semantic_editions s,json_each(s.document_json,'$.chapters') n WHERE s.edition=?",(ed['edition'],))
        items=[{'id':str(r['key']),'name':'Chapter '+str(int(r['key'])+1),'turns':r['last_turn']-r['first_turn']+1 if r['last_turn'] is not None and r['first_turn'] is not None else None,'words':words(r['summary'])} for r in rows]
    from .metrics_history import chapter_history
    history=chapter_history(app)
    return result([metric('count','Chapters',len(items)),metric('words','Chapter words',sum(i['words'] for i in items),'words'),metric('turn_average','Turns / chapter',round(sum(i['turns'] or 0 for i in items)/max(1,len(items)),1),'Turns/chapter')],items,scope='Latest Ledger semantic chapter edition; provisional summaries/indexes. Word count measures chapter summary prose, excluding source transcripts and metadata.',source_at=ed['recorded_at'],coverage={'edition':ed['edition']},columns=['name','turns','words'],**history)

def text_fields(v):
    if isinstance(v,str):return v
    if isinstance(v,dict):return str(v.get('text',''))
    if isinstance(v,list):return ' '.join(text_fields(x) for x in v)
    return ''

def volumes(app):
    items=[];daily=defaultdict(Counter)
    with dbread(path(app,'turns-library')) as db:
        for row in db.execute("SELECT batch_id,saved_at,json_extract(result,'$.volumes') volumes FROM batches WHERE status='saved'"):
            for v in json.loads(row['volumes'] or '[]'):
                prose=' '.join(text_fields(v.get(k)) for k in ['title','scope','summary','why_read','claims','questions','uncertainties'])
                item={'id':v['edition_ref'],'name':'Volume '+str(len(items)+1),'chapters':len(v.get('chapter_refs',[])),'words':words(prose),'date':day(row['saved_at'])};items.append(item)
                if item['date']:daily[item['date']].update(volumes=1,words=item['words'],chapter_memberships=item['chapters'])
    return result([metric('count','Volume records',len(items)),metric('words','Volume words',sum(i['words'] for i in items),'words'),metric('chapter_average','Chapters / volume',round(sum(i['chapters'] for i in items)/max(1,len(items)),1),'chapters/volume')],items,[{'day':d,**v} for d,v in sorted(daily.items())],scope='Saved native Volume campaign editions. Words count authored prose fields; chapter memberships may overlap. These are synthesis records, not necessarily full-length books.',columns=['name','date','chapters','words'],activity_basis='Native volume save date, Pacific calendar day')

def brain(app):
    p=path(app,'second-brain-chats');metrics=[];items=[];daily=defaultdict(Counter)
    tables=['content_items','content_texts','content_chunks','wiki_articles','ai_chat_threads','ai_chat_messages','ai_chat_turns','hapa_turn_cards','turn_wisdom_cards','entities','information_actors','avatar_profiles','agent_profiles','agent_notes','knowledge_claims','hapa_nodes']
    with dbread(p) as db:
        for t in tables:
            count=db.execute('SELECT count(*) FROM '+t).fetchone()[0];items.append({'name':t,'records':count})
        counts={r['name']:r['records'] for r in items}
        human=db.execute("SELECT count(*) FROM information_actors WHERE actor_type='human'").fetchone()[0]
        external=db.execute("SELECT count(*) FROM content_items WHERE source_system IN ('youtube','youtube_music','reading','prime_video','spotify')").fetchone()[0]
        transcripts=db.execute("SELECT count(*) FROM content_texts WHERE text_type='transcript'").fetchone()[0]
        attributed={}
        for label,where in [('calder',"a.actor_id='actor:34e17cd5454e4ef2'"),('agents',"a.actor_type IN ('agent','ai_agent','agent collective','human agent collective')")]:
            attributed[label]=db.execute("SELECT count(*) FROM (SELECT DISTINCT i.target_type,i.target_id FROM information_attributions i JOIN information_actors a ON a.actor_id=i.actor_id WHERE i.role='information_created' AND "+where+')').fetchone()[0]
        for r in db.execute("SELECT pacific_day(created_at) day,count(*) records FROM content_items GROUP BY 1 HAVING day IS NOT NULL"):
            daily[r['day']]['new_items']=r['records']
    size=Path(p).stat().st_size;sidecars=sum(Path(p+s).stat().st_size for s in ['-wal','-shm'] if Path(p+s).exists())
    metrics=[metric('records','Records in 16 content tables',sum(counts.values())),metric('bytes','Database file',size,'bytes'),metric('sidecar_bytes','WAL / shared memory',sidecars,'bytes'),metric('users','Registered human users',human),metric('avatars','Avatar profiles',counts['avatar_profiles']),metric('entities','Known entities',counts['entities']),metric('external','External knowledge items',external),metric('transcripts','Transcripts',transcripts),metric('calder','Records attributed to Calder',attributed['calder']),metric('agents','Records attributed to agents',attributed['agents'])]
    return result(metrics,items,[{'day':d,**v} for d,v in sorted(daily.items())],scope='Live Second Brain. Record sum counts rows across the named content tables, not unique pieces of knowledge. Creator counts use explicit information_created attribution; co-authored records can occur in both. External knowledge includes YouTube, reading, music and viewing records.',columns=['name','records'],activity_basis='Content-item import dates in Pacific calendar days; not original publication time')

def cards(app):
    items=[];types=Counter();sources=Counter();daily=defaultdict(Counter)
    with dbread(path(app,'second-brain-chats')) as db:
        for table,label in [('hapa_turn_cards','Second Brain Turn Cards'),('turn_wisdom_cards','Second Brain Wisdom Cards')]:
            for r in db.execute('SELECT card_type,pacific_day(created_at) day,count(*) count FROM '+table+' GROUP BY 1,2'):
                types[r['card_type']]+=r['count'];sources[label]+=r['count']
                if r['day']:daily[r['day']]['cards_created']+=r['count']
        for r in db.execute("SELECT kind,count(*) count,sum(CASE WHEN image_url IS NOT NULL AND image_url<>'' THEN 1 ELSE 0 END) images,sum(CASE WHEN medium='video' THEN 1 ELSE 0 END) videos FROM content_items WHERE source_system='hapa_cards' GROUP BY kind"):
            sources['Indexed Hapa Card library']+=r['count'];types[r['kind']]+=r['count']
        assets=dict(db.execute("SELECT count(*) count,sum(CASE WHEN image_url IS NOT NULL AND image_url<>'' THEN 1 ELSE 0 END) images,sum(CASE WHEN medium='video' THEN 1 ELSE 0 END) videos FROM content_items WHERE source_system='hapa_cards'").fetchone())
        avatars=db.execute('SELECT count(*) FROM avatar_profiles').fetchone()[0]
        direct_assets=db.execute("SELECT count(DISTINCT target_id) FROM hapa_visual_assets WHERE target_type IN ('hapa_turn_card','turn_card','wisdom_card','hapa_card','card') AND generation_status='generated'").fetchone()[0]
    with app.store.connect() as db:
        for r in db.execute("SELECT json_extract(r.body,'$.card_type') type,count(*) count FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.kind='card_design' GROUP BY 1"):
            sources['Dreamer designs']+=r['count'];types[r['type'] or 'unspecified design']+=r['count']
    from .metrics_cards import collect as builder_collect
    native,errors,pending=builder_collect(app)
    native_images=native_videos=0;native_avatars=None;native_states=[]
    for key,st in native['stores'].items():
        native_states.append({'source':key,'state':'refreshing' if st.get('job') else 'measured' if 'count' in st else 'unavailable','measured_records':st.get('job',{}).get('count'),'observed_at':st.get('observed_at')})
        if 'count' not in st:continue
        sources['Builder '+key]=st['count'];types.update(st['types']);native_images+=st['images'];native_videos+=st['videos']
        if key=='avatars':native_avatars=st['count']
        for d,n in st['days'].items():daily[d]['builder_created']+=n
    from . import native_cards
    _,hell_root=native_cards.config(app.sources)
    run_files=sorted(hell_root.glob('hw-*/run.json'));read_bytes=0;hell_saved=0
    if len(run_files)>1000:raise Refusal('native_catalog_limit','Hell Week run inventory exceeds its registered bound.')
    for file in run_files:
        read_bytes+=file.stat().st_size
        if read_bytes>16*1024*1024:raise Refusal('native_catalog_limit','Hell Week control metadata exceeds the 16 MiB refresh allowance.')
        run,_=native_cards.run(app.sources,file.parent.name)
        saved=sum(bool(c.get('design')) for c in run.get('cards',[])) if run['schema'].endswith('.v1') else run.get('savedCards')
        if saved is None:errors.append({'source':file.parent.name,'reason':'Saved design count unavailable; planned total is not substituted.'});continue
        hell_saved+=saved;items.append({'id':file.parent.name,'dimension':'native run','name':run.get('name',file.parent.name),'count':saved})
    sources['Hell Week saved designs']=hell_saved;types['Native design (type not indexed)']+=hell_saved
    for name,n in sources.items():items.append({'dimension':'source','name':name,'count':n})
    for name,n in types.items():items.append({'dimension':'type','name':name or 'unspecified','count':n})
    return result([metric('records','Card records across sources',sum(sources.values())),metric('images','Library Cards with image references',assets['images'] or 0),metric('videos','Library Cards marked video',assets['videos'] or 0),metric('generated','Cards with generated visual links',direct_assets),metric('avatars','Second Brain Avatar profiles',avatars),metric('builder_avatars','Builder Avatars',native_avatars),metric('native_images','Builder Cards with image references',native_images if any('count' in x for x in native['stores'].values()) else None),metric('native_videos','Builder Cards with video references',native_videos if any('count' in x for x in native['stores'].values()) else None)],items,[{'day':d,**v} for d,v in sorted(daily.items())],scope='Second Brain Turn/Wisdom Cards, indexed Hapa Card library, Dreamer designs and saved native Hell Week designs (planned totals excluded). Counts retain source identity; cross-store duplicates are not resolved. Image references are not verified local image files. Builder Avatar, Item Manager and Tarot stores are measured directly in resumable chunks; their records remain separately attributed. Media totals count stored references, not file availability.',coverage={'native_builder':native_states,'issues':errors},_pending=pending,columns=['dimension','name','count'],activity_basis='Turn/Wisdom and Builder Card creation dates in Pacific calendar days. Indexed library and Hell Week designs are not included in this activity series')

def boards(app):
    from .ecosystem import portfolio
    p=portfolio(app,limit=1)
    items=[{'id':b['id'],'name':b['name'],'done':b['counts'].get('done',0) if b['state']=='available' else None,'open':sum(v for k,v in b['counts'].items() if k!='done') if b['state']=='available' else None,'state':b['state'],'last_changed':b.get('last_event')} for b in p['boards']]
    return result([metric('count','Boards',len(items)),metric('done','Tasks marked Done',sum(i['done'] or 0 for i in items)),metric('open','Open tasks',sum(i['open'] or 0 for i in items))],items,p['history'],scope=p['scope']+' Boards include node projects and side quests; a board is not proof of a unique node.',coverage={'issues':p['issues']},columns=['name','done','open','state','last_changed'],activity_basis=p['history_meaning'])

def dreaming(app):
    items=[];daily=defaultdict(Counter)
    with app.store.connect() as db:
        for r in db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')='dream_cycle' ORDER BY created_at DESC"):
            units=db.execute('SELECT stage,status,result FROM units WHERE run_id=?',(r['id'],)).fetchall();states=Counter(u['status'] for u in units)
            item={'id':r['id'],'name':r['purpose'],'state':r['status'],'started':r['created_at'],'updated':r['updated_at'],'stages':dict(states),'results':[{'stage':u['stage'],'state':u['status'],'result':json.loads(u['result'])} for u in units]};items.append(item)
            d=day(r['created_at'])
            if d:daily[d].update(dreams=1,completed_started_that_day=int(r['status'] in ('complete','completed','completed_for_scope')))
    return result([metric('count','Dream cycles',len(items)),metric('completed','Completed for selected scope',sum(i['state'] in ('complete','completed','completed_for_scope') for i in items)),metric('last','Last Dream',items[0]['started'] if items else None,'date')],items,[{'day':d,**v} for d,v in sorted(daily.items())],scope='Saved Dreamer cycles and exact stage outcomes. Completion is for each selected scope, not the entire ecosystem.',columns=['name','state','started','updated'],activity_basis='Dream start date, Pacific calendar day')

def legacy_history(app,name):
    """Reuse actual old observations; never recast file mtime buckets as growth."""
    p=Path(path(app,'productivity-metrics'))
    if p.stat().st_size>16*1024*1024:raise Refusal('historical_limit','Historical dashboard exceeds its read allowance.')
    data=json.loads(p.read_text())
    keys={'turns':['hapa_turns'],'nodes':['apps','lines_of_code'],'boards':['boards_configured'],'protocols':['documentation_files','documentation_words']}[name]
    rows=[{'day':r['snapshot_date'],**{k:r['metrics'].get(k) for k in keys}} for r in data.get('ecosystem_snapshot_history',[])]
    return {'legacy_history':rows,'legacy_basis':'Retained productivity dashboard snapshots. The older filesystem inventory spans 88 roots including copies and packaged artifacts; old Turn counts use the earlier dashboard definition. These are shown separately, never spliced into the current series.'}

def control(app,action,group=None):
    if group is not None and group not in GROUPS:raise Refusal('unknown_metric','Unknown measurement group.',400)
    if action in ('enable','pause'):return enable(app,action=='enable')
    if action!='refresh':raise Refusal('metric_action','Choose enable, pause or refresh.',400)
    if not enabled(app):raise Refusal('metrics_paused','Resume measurements before requesting a refresh.')
    with app.store.connect(write=True) as db:
        db.execute('UPDATE metric_current SET next_at=0'+(' WHERE name=?' if group else ''),(group,) if group else ())
        for key in ([group] if group else ['nodes','wiki']):
            if key in ('nodes','wiki'):
                row=db.execute('SELECT body FROM metric_scan WHERE id=?',(key,)).fetchone()
                if row:
                    state=json.loads(row[0])
                    for item in state['items']:item['refresh_requested']=True
                    db.execute('UPDATE metric_scan SET body=? WHERE id=?',(encoded(state),key))
    return {'queued':True,'group':group or 'all','enabled':True}

def collect(app,name):
    if name not in GROUPS:raise Refusal('unknown_metric','Unknown measurement group.',404)
    if name in ('nodes','wiki','protocols'):
        from .metrics_files import collect as files
        value=files(app,name)
    else:value=globals()[name](app)
    if name in ('turns','nodes','boards','protocols'):
        legacy=legacy_history(app,name)
        value.update(legacy)
    save(app,name,value,pending=value.pop('_pending',False))
    return {'ok':True,'group':name,'observed_at':now()}

class Observer:
    def __init__(self,app):self.app=app;self.next_poll=0;self.last_error=None;self.backoff={}
    def poll(self):
        if time.monotonic()<self.next_poll:return
        self.next_poll=time.monotonic()+1
        if not enabled(self.app):return
        with self.app.store.connect() as db:
            row=db.execute('SELECT name FROM metric_current WHERE next_at<=? ORDER BY next_at,name LIMIT 1',(time.time(),)).fetchone()
        if not row:return
        if self.backoff.get(row['name'],0)>time.time():return
        try:collect(self.app,row['name']);self.last_error=None
        except Exception as e:
            self.last_error=str(e)[:1000]
            try:save(self.app,row['name'],error=self.last_error)
            except Exception:self.backoff[row['name']]=time.time()+INTERVAL
