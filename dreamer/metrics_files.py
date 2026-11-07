"""Resumable, metadata-only source measurements. Never follows media or symlinks."""
import json
import codecs
import base64
import os
from pathlib import Path
import time
from .metrics import config, metric, result, dbread, path
from .store import encoded, now, Refusal

SKIP={'.git','.hg','.svn','node_modules','.venv','venv','env','vendor','dist','build','target','.next','.cache','__pycache__','data','runtime','outputs','backups','backup','artifacts','exports','HapaExports','checkpoints','temp','renders','input','output','models','Library','Raw','public/generated','coverage','Pods','obj','bin','CMakeFiles','site-packages','graphify-out','_build','benchmark_build'}
CODE={'.py','.js','.mjs','.cjs','.jsx','.ts','.tsx','.css','.scss','.html','.vue','.svelte','.rs','.go','.swift','.c','.h','.cpp','.hpp','.cs','.java','.kt','.sh','.zsh','.rb','.php','.sql','.gd'}
DOC={'.md','.mdx','.rst','.txt'}

def read_state(app,key):
    with app.store.connect() as db:r=db.execute('SELECT body FROM metric_scan WHERE id=?',(key,)).fetchone()
    return json.loads(r[0]) if r else None

def write_state(app,key,state):
    raw=encoded(state)
    if len(raw.encode())>2*1024*1024:raise Refusal('scan_limit','File measurement cursor exceeds its 2 MiB allowance.')
    with app.store.connect(write=True) as db:
        db.execute('BEGIN IMMEDIATE');app.store.admit_storage(db)
        usage=sum(db.execute('SELECT COALESCE(sum(length('+column+')),0) FROM '+table).fetchone()[0] for table,column in [('metric_current','data'),('metric_days','data'),('metric_catalogs','data'),('metric_scan','body')])
        old=db.execute('SELECT length(body) FROM metric_scan WHERE id=?',(key,)).fetchone()
        if usage-(old[0] if old else 0)+len(raw.encode())>24*1024*1024:raise Refusal('metrics_storage','Measurement history and cursors reached their shared 24 MiB allowance.')
        db.execute('INSERT OR REPLACE INTO metric_scan VALUES(?,?)',(key,raw));db.commit()

def scan_chunk(root,state,other_roots=()):
    """Continue exact directory cursor; retain completed numeric work across restarts."""
    end=time.monotonic()+0.8;read_bytes=0;handled=0
    if state.get('large_file'):
        read_large_file(root,state)
        return not state['stack'] and not state.get('large_file')
    while state['stack'] and handled<1500 and read_bytes<16*1024*1024 and time.monotonic()<end:
        entry=state['stack'].pop();rel=entry['directory'] if isinstance(entry,dict) else entry;after=entry.get('after','') if isinstance(entry,dict) else '';p=root/rel;handled+=1
        try:
            if p.is_symlink():state['symlinks']+=1;continue
            if p.is_dir():
                if p!=root and (p.name in SKIP or p.name.startswith(('.', 'build-', 'cmake-build-')) or (p/'pyvenv.cfg').is_file() or (p/'CMakeCache.txt').is_file() or p.resolve() in other_roots):continue
                with os.scandir(p) as entries:
                    names=[]
                    for e in entries:
                        if e.name<=after:continue
                        if not e.is_dir(follow_symlinks=False) and Path(e.name).suffix.lower() not in CODE|DOC:continue
                        names.append(e.name)
                names.sort();page=names[:1000]
                if len(names)>1000:state['stack'].append({'directory':rel,'after':page[-1]})
                state['stack'].extend([str(Path(rel)/name) for name in reversed(page)]);continue
            ext=p.suffix.lower()
            if ext not in CODE|DOC:continue
            stat=p.stat()
            if not p.is_file():continue
            if ext in DOC:state['documents']+=1
            else:state['code_files']+=1
            if stat.st_size>2*1024*1024:
                state['large_file']={'rel':rel,'offset':0,'words':0,'lines':0,'tail':False,'previous_word':False,'carry':'','size':stat.st_size,'mtime':stat.st_mtime_ns,'doc':ext in DOC}
                read_large_file(root,state)
                if state.get('large_file'):break
                continue
            b=p.read_bytes();read_bytes+=len(b)
            if b'\0' in b[:4096]:state['binary']+=1;continue
            text=b.decode('utf-8',errors='replace')
            if ext in DOC:state['document_words']+=len(text.split())
            else:state['lines']+=len(text.splitlines())
            if ext in DOC and 'protocol' in p.name.casefold():state['protocol_files']+=1
        except (OSError,ValueError) as e:
            state['errors']+=1
            if len(state['examples'])<3:state['examples'].append(str(e)[:160])
    state['visited']+=handled
    return not state['stack'] and not state.get('large_file')

def read_large_file(root,state):
    job=state['large_file'];p=root/job['rel'];stat=p.stat()
    if stat.st_size!=job['size'] or stat.st_mtime_ns!=job['mtime']:
        raise Refusal('file_changed','A large document changed during measurement; completed roots retained. Refresh this root to measure the new revision.')
    with p.open('rb') as f:
        f.seek(job['offset']);raw=f.read(4*1024*1024)
    if job['offset']==0 and b'\0' in raw[:4096]:
        state['binary']+=1;state.pop('large_file');return
    decoder=codecs.getincrementaldecoder('utf-8')(errors='replace');decoder.setstate((base64.b64decode(job['carry']),0))
    final=job['offset']+len(raw)>=job['size'];text=decoder.decode(raw,final=final)
    count=len(text.split())
    if text and job['previous_word'] and not text[0].isspace():count-=1
    job['words']+=count;job['lines']+=text.count('\n');job['tail']=bool(text and not text.endswith('\n'))
    if text:job['previous_word']=not text[-1].isspace()
    job['offset']+=len(raw);job['carry']=base64.b64encode(decoder.getstate()[0]).decode()
    if final:
        state['document_words' if job['doc'] else 'lines']+=job['words'] if job['doc'] else job['lines']+int(job['tail'])
        state.pop('large_file')

def start_scan():return {'stack':['.'],'lines':0,'documents':0,'document_words':0,'protocol_files':0,'code_files':0,'errors':0,'oversized':0,'binary':0,'symlinks':0,'visited':0,'examples':[]}

def roots(app,inventory=None):
    from .metrics_inventory import catalog
    return [{'id':n['path'],'name':n['name']} for n in (inventory if inventory is not None else catalog(app))['nodes'] if n['path'] and n.get('measure_source',True)]

def collect(app,name):
    if name=='protocols':
        with dbread(path(app,'second-brain-chats')) as db:
            ps=[dict(r) for r in db.execute("SELECT slug id,title name,updated_at FROM wiki_articles WHERE article_type='protocol' ORDER BY title")]
        return result([metric('count','Indexed protocol articles',len(ps))],ps,scope='Current Second Brain articles tagged protocol, including operating guides and agent instructions. One current catalog article per entry; not unique standards or every protocol-bearing file.',columns=['name','updated_at'])
    if name=='documentation':
        nodes=read_state(app,'nodes') or {};items=nodes.get('items',[])
        measured=[i for i in items if 'documents' in i]
        rows=[{'id':i['id'],'name':i['name'],'path':i['id'],'documents':i.get('documents'),'words':i.get('document_words'),'state':i.get('state','unknown'),'observed_at':i.get('observed_at'),'error':i.get('error')} for i in items]
        return result([metric('files','Documentation files',sum(i['documents'] for i in measured) if measured else None),metric('words','Documentation words',sum(i['document_words'] for i in measured) if measured else None,'words')],rows,scope='Documentation footprint across measured source roots, including the Wiki: .md, .mdx, .rst and .txt files. Distinct copies count separately; nested roots are not counted again through parents. Configured dependency, generated, runtime and archive folders are excluded. File counts are not unique authored documents.',coverage={'measured_roots':len(measured),'known_roots':len(items),'scan_in_progress':bool(nodes.get('job')) or any(i.get('state') in ('queued','measuring','refreshing','waiting for Wiki measurement') for i in items),'nontext_files':sum(i.get('binary',0) for i in measured)},columns=['name','path','documents','words','state','observed_at'],definition_version='documentation-footprint-v1')
    cfg=config(app);key=name;inventory=None;census_pending=False;assessment_pending=False
    if name=='nodes':
        from .repository_census import observer_step
        census_pending=observer_step(app)
    if name=='nodes':
        from .metrics_inventory import catalog
        inventory=catalog(app)
        from .repository_assessment import advance
        assessment_pending=advance(app,inventory)
    wanted=[{'id':str(Path(cfg['wiki_root']).resolve()),'name':'Hapa Wiki'}] if name=='wiki' else roots(app,inventory)
    state=read_state(app,key) or {'items':[],'round_started':now(),'job':None}
    existing={i['id']:i for i in state['items']}
    new_paths={Path(r['id']) for r in wanted if r['id'] not in existing}
    for i in existing.values():
        if any(Path(i['id']) in p.parents for p in new_paths):i['refresh_requested']=True
    state['items']=[{**existing.get(r['id'],{'state':'queued'}),**r} for r in wanted]
    for i in state['items']:
        if name=='nodes' and i.get('scan_policy')!='assets-v2' and (Path(i['id'])/'Assets').is_dir():i['refresh_requested']=True
    wiki_id=str(Path(cfg['wiki_root']).resolve()) if cfg.get('wiki_root') else None
    waiting_for_wiki=False
    if name=='nodes' and wiki_id:
        ws=read_state(app,'wiki') or {}
        wi=next((i for i in ws.get('items',[]) if i['id']==wiki_id and 'lines' in i),None)
        own=next((i for i in state['items'] if i['id']==wiki_id),None)
        if own:
            if wi:own.update(wi)
            else:waiting_for_wiki=True;own['state']='waiting for Wiki measurement'
        if state.get('job',{} ) and state['job']['id']==wiki_id:state['job']=None
    if state.get('job') and state['job']['id'] not in {r['id'] for r in wanted}:state['job']=None
    # Every root is remeasured at least once per six-hour round while running.
    candidates=[i for i in state['items'] if not (name=='nodes' and i['id']==wiki_id) and (i.get('refresh_requested') or not i.get('observed_at') or time.time()-__import__('datetime').datetime.fromisoformat(i['observed_at']).timestamp()>21600)]
    candidates.sort(key=lambda i:('lines' in i,i['name'].casefold()))
    if state.get('job'):
        target=next((i for i in state['items'] if i['id']==state['job']['id']),None)
    else:
        target=candidates[0] if candidates else None
        if target:state['job']={'id':target['id'],'scan':start_scan()}
    if target:
        root=Path(target['id'])
        if not root.is_dir():target.update(state='unavailable',error='Registered source directory unavailable',observed_at=now());state['job']=None
        else:
            target.pop('error',None)
            try:
                finished=scan_chunk(root,state['job']['scan'],{Path(r['id']) for r in wanted if r['id']!=target['id']})
                target['state']='refreshing' if target.get('observed_at') else 'measuring'
                if finished:
                    target.update({k:v for k,v in state['job']['scan'].items() if k!='stack'},state='measured',observed_at=now(),refresh_requested=False,scan_policy='assets-v2');state['job']=None
            except Refusal as e:
                target.update(state='unavailable',error=str(e));state['job']['scan']['stack'].append('.') if not state['job']['scan']['stack'] else None
    write_state(app,key,state)
    measured=[i for i in state['items'] if 'lines' in i]
    pending=(waiting_for_wiki or bool(state.get('job')) or len(candidates)>1) and not (target and target.get('error'))
    rows=[{'id':i['id'],'name':i['name'],'lines':i.get('lines'),'documents':i.get('documents'),'words':i.get('document_words'),'state':i['state'],'observed_at':i.get('observed_at'),'unread_files':i.get('errors',0)+i.get('oversized',0),'nontext_files':i.get('binary',0),'error':i.get('error')} for i in state['items']]
    if name=='wiki':
        metrics=[metric('count','Wiki articles',sum(i['documents'] for i in measured) if measured else None),metric('words','Wiki words',sum(i['document_words'] for i in measured) if measured else None,'words')]
    else:
        from .metrics_inventory import enrich
        from .ecosystem import portfolio
        data=enrich(app,rows,portfolio(app,limit=1),inventory);rows=data['nodes']
        metrics=[metric('count','Hapa-associated / declared source locations',len(rows)),metric('mapped','Roots with work boards',data['gap']['nodes_with_boards']),metric('lines','Source lines measured',sum(i['lines'] for i in measured) if measured else None,'lines'),metric('words','Documentation words measured',sum(i['document_words'] for i in measured) if measured else None,'words')]
    return result(metrics,rows,scope='Live source-file measurements, resumed in bounded chunks. LOC is physical lines in declared code extensions, not a quality or progress score. Symlinks, dependencies, build/runtime/media/raw archives are excluded. Locations come from current filesystem discovery and explicit Node Map/board declarations, merged by canonical path. Census coverage and errors are shown separately; this is not a count of unique applications. Groups use Node Map sections plus labeled inferences for additional declared sources. Nested declared roots are counted separately, excluded from their parent. Runtime is not probed. Source/docs include Unity Assets text; external media is never copied.',coverage={'measured_roots':len(measured),'known_roots':len(wanted),'declared_locations':len(rows),'scan_in_progress':pending,'active_root':target['name'] if target else None,'visited':state['job']['scan']['visited'] if state.get('job') else None,'unread_files':sum(i.get('unread_files',0) for i in rows),'nontext_files':sum(i.get('nontext_files',0) for i in rows),'scan_interval_hours':6},columns=['name','group','boards','lines','documents','words','state','observed_at'],_pending=pending or census_pending or assessment_pending,**({'directory':rows,'census':data['census'],'related_boards':data['boards'],'gap':data['gap'],'catalog':data['catalog'],'board_read_at':data['board_read_at'],'definition_version':'filesystem-census-v2'} if name=='nodes' else {}))
