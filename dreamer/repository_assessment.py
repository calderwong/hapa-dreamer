"""Current, source-backed repository categorization. Never executes inspected projects."""
import hashlib
import json
import os
from pathlib import Path
import re
import time
import zlib
from collections import Counter
from datetime import datetime,timezone
from .repository_census import Census,git_metadata
from .metrics_files import SKIP,CODE

VERSION='protocol-source-assessment-v3'
STANDARD=Path('/Users/calderwong/Desktop/hapa/docs/HAPA_PROTOCOL_STANDARDS.md')
PROVENANCE=STANDARD.with_name('UPSTREAM_PROVENANCE.md')
DOC_NAMES=re.compile(r'readme|agents|interface|parity|protocol|upstream|provenance|ownership|architecture|security|privacy|quickstart|runbook|verification|release_review|implementation_status|build_scope|documentation|^index\.',re.I)
ENTRY_NAMES=re.compile(r'server|router|routes|cli|__main__|main\.|index\.|app\.|auth|session|capabilit|health|command|smoke|contract',re.I)
SOURCE_DIRS={'src','server','api','cli','app','web','ui','public','static','frontend','python','bin','scripts','lib','Sources','cmd','internal','backend','packages'}
RULES=[
 ('ui_entry','UI','Interface source',r'<(?:html|body|main)\b|createRoot\(|createApp\(|SwiftUI|\bQApplication\b'),
 ('ui_docs','UI','Readable documentation surface',r'README|documentation|docs.viewer|Guide & requirements'),
 ('ui_feedback','UI','Working / error feedback',r'loading|aria-busy|fetching|working|error'),
 ('ui_motion','UI','Reduced-motion support',r'prefers-reduced-motion|reduceMotion'),
 ('api_health','API','Health route',r'["\x27`]\/health["\x27`/]'),
 ('api_capabilities','API','Capabilities route',r'["\x27`]\/capabilities["\x27`/]'),
 ('api_version','API','Versioned API routes',r'/v1/'),
 ('api_auth','API','Authentication implementation',r'Authorization|HTTPBearer|compare_digest|timingSafeEqual|requireAuth|authenticate'),
 ('api_loopback','API','Loopback binding',r'127\.0\.0\.1|::1'),
 ('api_session','API','Protected first-party session',r'HttpOnly|httponly'),
 ('api_origin','API','Origin / request checks',r'Sec-Fetch-Site|sec-fetch-site'),
 ('cli_entry','CLI','Command parser / dispatch',r'ArgumentParser|add_parser\(|argparse|commander|process\.argv|click\.(?:group|command)|Typer\(|ParsableCommand|AsyncParsableCommand|clap::|cobra\.|flag\.Parse'),
 ('cli_health','CLI','Health command',r'[\"\x27]health[\"\x27]'),
 ('cli_capabilities','CLI','Capabilities command',r'[\"\x27]capabilities[\"\x27]'),
 ('cli_json','CLI','Structured output',r'json\.dumps|JSON\.stringify|--json|JSONEncoder|serde_json|json\.NewEncoder'),
 ('cli_errors','CLI','Failure exit handling',r'sys\.exit\(|SystemExit|process\.exit(?:Code)?|exit\([1-9]|return [1-9]|ExitCode\.failure|os\.Exit|process::exit'),
 ('cli_dryrun','CLI','Write preview support',r'--dry-run|dry_run|dryRun'),
]
DOC_RULES=[
 ('doc_purpose','Purpose and intended use',r'^#{1,3} .*(?:purpose|overview|hapa)|\b(?:purpose|intention|use.case)\b'),
 ('doc_status','Current status and limitations',r'prototype|limitations|known gaps|release remains open|not.production|stage:'),
 ('doc_setup','Setup / launch instructions',r'quick.?start|getting started|prerequisites|installation|setup|run locally|launch'),
 ('doc_operations','Concrete usage examples',r'```(?:sh|bash|shell|zsh|python|json)\b|^\s*(?:\$\s*)?(?:curl |npm (?:run |test|start)|pnpm |python3? |node |cargo |swift |go run )'),
 ('doc_interfaces','UI / CLI / API contract',r'\bUI\b.*\b(?:API|CLI)\b|\bAPI\b.*\bCLI\b|/capabilities'),
 ('doc_parity','Feature parity / shared contract',r'feature.parity|parity.matrix|UI\s*\|\s*API|canonical contract|shared.*(?:spine|contract)'),
 ('doc_verification','Verification commands / evidence',r'verification|pytest|unittest|npm (?:run )?test|smoke.test|test evidence'),
 ('doc_ownership','Ownership and source attribution',r'ownership and upstream|Hapa relationship:|\bowner\s*[:|]|source.of.truth|upstream attribution'),
 ('doc_safety','Privacy / authorization boundaries',r'privacy|authentication|authorization|secrets|permission|credentials'),
 ('doc_navigation','Documentation navigation',r'\]\((?:\./)?docs/|documentation index|reading order'),
 ('doc_sources','Source links / provenance references',r'https?://|source_ref|source links|\]\([^)]*\.(?:md|py|js)'),
 ('doc_truth','Verified facts separated from claims',r'not verified|not.*proof|unverified|source.built|inference|declared|verified|not.*claim|not.*production'),
 ('doc_writeback','Knowledge / work writeback route',r'Second Brain|writeback|write.back|board_ref|kanban|Overwatch'),
]
COMPILED={key:re.compile(pattern,re.I|re.M) for key,_,_,pattern in RULES}
DOC_COMPILED={key:re.compile(pattern,re.I|re.M) for key,_,pattern in DOC_RULES}

def now():return datetime.now(timezone.utc).isoformat()
def evidence(path,text,match,digest):
    value=match.group(0);start=match.start()+len(value)-len(value.lstrip())
    return {'file':path,'line':text.count('\n',0,start)+1,'read_sha256':digest,'signal':value.strip()[:140]}

def candidates(root):
    """Entrypoints/contracts, not dependencies, generated content or arbitrary data."""
    result=[];errors=[]
    try:children=list(root.iterdir())
    except OSError as e:return [],[str(e)]
    todo=[]
    for p in children:
        if p.is_symlink():continue
        if p.is_file():
            if (p.suffix.lower() in CODE and not re.search(r'^(test|verify|smoke|proof)[_.-]',p.name,re.I)) or DOC_NAMES.search(p.name) or p.name in {'hapa-node.json','package.json','pyproject.toml','LICENSE','NOTICE','CITATION.cff'}:result.append(p)
        elif p.is_dir() and (p.name in SOURCE_DIRS|{'docs'} or p.name.replace('-','_').startswith('hapa_') or p.name=='dreamer'):
            todo.append((p,0))
    while todo:
        directory,depth=todo.pop()
        try:entries=list(directory.iterdir())
        except OSError as e:errors.append(str(e));continue
        for p in entries:
            if p.is_symlink():continue
            if p.is_dir():
                if depth<4 and p.name not in SKIP|{'vendor','upstream','archive','archives','fixtures','test','tests','generated'} and not p.name.startswith('.') and not (p/'HEAD').is_file():todo.append((p,depth+1))
            elif p.suffix.lower() in {'.md','.mdx','.rst','.txt'} and DOC_NAMES.search(p.name):result.append(p)
            elif p.suffix.lower() in CODE and (ENTRY_NAMES.search(p.name) or p.suffix.lower()=='.swift' or any(v in {'web','ui','frontend','static','public'} for v in p.relative_to(root).parts)):result.append(p)
    return sorted(set(result),key=lambda p:(p.name.lower()!='readme.md',p.name!='hapa-node.json',p.suffix not in {'.md','.rst'},str(p))),errors

def hapa_owner(value):
    """Owner declarations, not project names or a publisher's remote."""
    if isinstance(value,dict):return any(hapa_owner(value.get(k)) for k in ('name','id','organization'))
    if not isinstance(value,str):return False
    return bool(re.fullmatch(r'\s*(?:hapa(?:\.ai)?(?:\s*/\s*Calder\s+Wong)?|Calder\s+Wong|hapa-[\w-]+)\s*',value,re.I))

def origin_documents(documents):
    """Repository-level prose; omit boilerplate, examples and fenced commands."""
    for rel,text,digest in documents:
        path=Path(rel.lower())
        if path.parent not in (Path('.'),Path('docs')):continue
        if not re.fullmatch(r'(?:readme(?:\.(?:md|mdx|rst|txt))?|notice|(?:upstream[_-])?provenance\.md|(?:upstream|ownership|attribution)\.md)',path.name):continue
        # Preserve newlines so source line numbers still refer to original bytes.
        blank=lambda m:re.sub(r'[^\n]',' ',m[0])
        prose=re.sub(r'<!-- HAPA_ECOSYSTEM_CONTEXT_START -->.*?<!-- HAPA_ECOSYSTEM_CONTEXT_END -->',blank,text,flags=re.S)
        prose=re.sub(r'^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1\s*$',blank,prose,flags=re.M|re.S)
        prose=re.sub(r'^[ \t]*(?:>|(?:for )?example\b)[^\n]*',blank,prose,flags=re.M|re.I)
        # Ignore Markdown emphasis without changing offsets.
        prose=re.sub(r'[*_]', ' ',prose)
        yield rel,prose,digest

def provenance(root,documents,manifest,git,register):
    statements=[];owned=[];integrated=[];forked=[];hints=[]
    for rel,text,digest in origin_documents(documents):
        m=re.search(r'Hapa relationship\s*:\s*[*_ ]*(Owned|Adapted(?:\s*\+\s*Integrated)?(?: design)?|Integrated|Upstream)',text,re.I)
        if m:statements.append((m[1].lower(),evidence(rel,text,m,digest)))
        m=re.search(r'\b(?:original Hapa|Hapa.brewed|Hapa.authored)\s+(?:application|implementation|project|tool|work|code)\b',text,re.I)
        if m:statements.append(('owned',evidence(rel,text,m,digest)))
        # Require the statement's subject to be this project, not an arbitrary
        # credited dependency. Ownership and original authorship remain separate.
        subject=r'(?:(?:this|the current)\s+(?:Hapa\s+)?(?:[\w-]+\s+){0,3}(?:project|prototype|application|app|tool|studio|repository|implementation)|Hapa(?:[ -](?!(?:is|was|not|never|may|could|should)\b)[\w-]+){0,6})'
        m=re.search(subject+r'\s+(?:is\s+)?(?:attributed to|owned by|authored by|developed by|created by|built by)\s+(?:Hapa(?:\.ai)?(?:\s*/\s*Calder\s+Wong)?|Calder\s+Wong)\b',text,re.I)
        if m:owned.append(evidence(rel,text,m,digest))
        # A model studio/wrapper is an integration; a copied component alone is
        # not evidence that the entire repository is a fork.
        m=re.search(r'(?:^|\n|[.!?]\s+)(?:[Aa] |[Aa]n |[Tt]his (?:project|app|studio) is (?:an? )?|[Hh]apa[\w -]{0,60} is (?:an? )?)(?:local\s+|Hapa\s+)?(?:studio|wrapper|adapter|integration|frontend|front-end)\s+(?:around|for|over|built on|based on)\s+[^\n]{3,120}',text)
        if m and re.search(r'\bupstream\b|https://github\.com/',text,re.I):integrated.append(evidence(rel,text,m,digest))
        m=re.search(r'(?:^|\n|[.!?]\s+)(?:[Tt]his (?:repository|project|app)|[Hh]apa[\w -]{0,60})\s+is\s+(?:an?\s+)?(?:modified\s+)?fork\s+of\s+[^\n.]{3,120}',text)
        if m:forked.append(evidence(rel,text,m,digest))
        m=re.search(r'\b(?:upstream|fork(?:ed)?|attribut(?:ed|ion)|ownership)\b',text,re.I)
        if m:hints.append(evidence(rel,text,m,digest))
    # The central register is matched by exact repository URL, never a similar name.
    remotes={v.lower().rstrip('/') for v in git.get('remotes',[])};registry=[]
    for no,line in enumerate(register.splitlines(),1):
        urls=re.findall(r'https://(?:github|gitlab)\.com/[^)\s|]+',line)
        matches=[u for u in urls if u.removeprefix('https://').removesuffix('.git').lower() in remotes]
        if not matches:continue
        cells=line.split('|');relationship=cells[2].replace('*','').strip() if len(cells)>3 else ''
        # Original URL identifies upstream code, while Hapa publication URL identifies the adaptation.
        is_hapa=any('/calderwong/' in u or '/paramation-group1/' in u for u in matches)
        kind=relationship.lower() if is_hapa else 'upstream'
        registry.append((kind,{'file':str(PROVENANCE),'line':no,'signal':relationship+'; exact remote match','sha256':hashlib.sha256(register.encode()).hexdigest()}))
    statements+=registry
    relationships={s[0].split(' +')[0] for s in statements}
    categories=set()
    for label in relationships:
        categories.add('Hapa Forked' if label.startswith('adapted') and 'design' not in label else 'Hapa Integrated' if label.startswith('integrated') or 'design' in label else 'Hapa Brewed' if label=='owned' else 'Upstream')
    if 'Hapa Forked' in categories and categories<={'Hapa Forked','Hapa Integrated'}:categories={'Hapa Forked'}
    if len(categories)>1:return {'category':'Conflicting provenance','basis':'Conflicting explicit source statements; review required','evidence':[e for _,e in statements]}
    if categories:return {'category':next(iter(categories)),'basis':'Declared source relationship; scope stays with its named authors','evidence':[e for _,e in statements]}
    # Explicit upstream remote relationships are useful even when the README is silent.
    try:config_text=(Path(git['common_directory'])/'config').read_text() if git.get('common_directory') else ''
    except OSError:config_text=''
    if re.search(r'\[remote \"upstream\"\]',config_text,re.I) and any('/calderwong/' in r or '/paramation-group1/' in r for r in remotes) and any('/calderwong/' not in r and '/paramation-group1/' not in r for r in remotes):
        return {'category':'Hapa Forked','basis':'Git declares an upstream remote alongside a Hapa publication remote; local changes are not attributed automatically','evidence':[{'file':str(Path(git.get('common_directory') or root/'.git')/'config'),'line':1,'signal':'Hapa publication + explicit upstream remote'}]}
    if manifest.get('upstream'):
        return {'category':'Hapa Integrated','basis':'Manifest declares an upstream dependency; fork status is not established','evidence':[{'file':'hapa-node.json','line':1,'signal':'upstream declaration'}]}
    if forked:return {'category':'Hapa Forked','basis':'Repository prose declares this project is a fork; component ownership remains with its credited authors.','evidence':forked,'method':'repository declaration'}
    if integrated:return {'category':'Hapa Integrated','basis':'Repository prose describes a wrapper/studio around upstream work. Hapa application work and credited upstream components remain distinct; this does not classify the whole project as a fork.','evidence':integrated,'method':'repository declaration'}
    owner=manifest.get('owner') or manifest.get('owner_id')
    if hapa_owner(owner):owned.append({'file':'hapa-node.json','line':1,'signal':'owner: '+str(owner)})
    if owned:return {'category':'Hapa Brewed · declared','basis':'Repository documentation or manifest attributes this project to Hapa / Calder Wong. This is declared ownership, not independent proof that every component is original.','evidence':owned,'method':'ownership declaration'}
    if remotes and all('/calderwong/' not in r and '/paramation-group1/' not in r and 'hapa' not in r for r in remotes):
        return {'category':'Upstream','basis':'Repository remotes point to external publishers; local Hapa modifications, if any, are not independently attributed','evidence':[{'file':str(Path(git.get('common_directory') or root/'.git')/'config'),'line':1,'signal':r} for r in sorted(remotes)]}
    return {'category':'Origin unresolved','basis':'Origin hints need repository-level review; no supported ownership/fork/integration declaration was recognized.' if hints else 'No supported origin declaration was found in the inspected repository documents or manifest. Source and Git-history investigation is still pending, not proven impossible.',
            'evidence':hints[:4],'reason':'origin_hints_need_review' if hints else 'declaration_not_found',
            'next_action':'Review the cited attribution in context and inspect native history to establish this project’s relationship.' if hints else 'Inspect project creation/history and upstream relationships; record the supported ownership or adaptation, with source references.',
            'method':'declaration scan; no Git-history investigation'}

def inspect(root,name=None,reviews=None):
    root=Path(root);files,errors=candidates(root);hits={};dhits={};documents=[];manifest={};scanned=0;truncated=[];fingerprint=hashlib.sha256();code_count=0;doc_count=0
    try:git=git_metadata(root) if (root/'.git').exists() else {}
    except (ValueError,OSError):git={}
    for p in files:
        rel=str(p.relative_to(root));is_doc=p.suffix.lower() in {'.md','.mdx','.rst','.txt'} or p.name in {'LICENSE','NOTICE','CITATION.cff'} or p.name.lower()=='readme'
        try:
            with p.open('rb') as f:raw=f.read(512*1024+1)
            if len(raw)>512*1024:truncated.append(rel);raw=raw[:512*1024]
            if b'\0' in raw[:4096]:continue
            text=raw.decode('utf-8',errors='replace');digest=hashlib.sha256(raw).hexdigest();fingerprint.update((rel+digest).encode());scanned+=1
        except OSError as e:errors.append(str(e));continue
        if p.name=='hapa-node.json' and p.parent==root:
            try:manifest=json.loads(text);manifest=manifest if isinstance(manifest,dict) else {}
            except ValueError:pass
        if is_doc:
            doc_count+=1;documents.append((rel,text,digest))
            for key,pat in DOC_COMPILED.items():
                if key not in dhits and (m:=pat.search(text)):dhits[key]=evidence(rel,text,m,digest)
        elif p.suffix.lower() in CODE:
            code_count+=1
            parts=set(p.relative_to(root).parts);is_ui=bool(parts&{'web','ui','public','static','frontend'}) or p.suffix in {'.html','.jsx','.tsx','.vue','.svelte','.swift'};is_cli=bool(re.search(r'cli|command|__main__',rel,re.I)) or bool(re.search(r'ParsableCommand|AsyncParsableCommand|clap::|cobra\.|flag\.Parse',text)) or p.name in {'main.py','main.rs','main.go'}
            is_api=not is_ui and not is_cli and bool(re.search(r'FastAPI|BaseHTTPRequestHandler|http\.createServer|(?:app|router)\.(?:get|post|route)|RequestHandler|def do_GET|def serve|Authorization|HTTPBearer|http\.HandleFunc|gin\.Default|Flask\(',text))
            for key,section,label,_ in RULES:
                if section=='API' and not is_api:continue
                if key in hits or (section=='UI' and not is_ui) or (section=='CLI' and not is_cli):continue
                if m:=COMPILED[key].search(text):hits[key]=evidence(rel,text,m,digest)
    try:register=PROVENANCE.read_text()
    except OSError:register=''
    origin=provenance(root,documents,manifest,git,register)
    if origin['category']=='Origin unresolved' and (errors or truncated):
        origin.update(reason='inspection_incomplete',basis='Origin inspection was incomplete because source files were unreadable or truncated. This is an inspection gap, not a finding of ambiguous ownership.',next_action='Resolve the listed read/truncation gaps, then inspect the remaining source/history evidence.')
    from .origin_reviews import apply
    origin=apply(root,git,origin,reviews)
    checks=[]
    for key,section,label,_ in RULES:checks.append({'id':key,'section':section,'label':label,'state':'Source indicator' if key in hits else 'Not established','evidence':[hits[key]] if key in hits else [],'next_action':'Verify actual behavior and parity' if key in hits else 'Locate the implementation or add the required surface'})
    for key,label,_ in DOC_RULES:checks.append({'id':key,'section':'Documentation','label':label,'state':'Documented indicator' if key in dhits else 'Not established','evidence':[dhits[key]] if key in dhits else [],'next_action':'Review accuracy against the implementation' if key in dhits else 'Add a substantive section or link to the owning document'})
    for key,label,filename in [('doc_readme','README entry','README.md'),('doc_agents','Agent guide','AGENTS.md')]:
        exists=any((p.name.lower()==filename.lower() or (key=='doc_readme' and p.name.lower() in {'readme.rst','readme.txt','readme'})) and p.parent==root for p in files);checks.append({'id':key,'section':'Documentation','label':label,'state':'Present' if exists else 'Missing','evidence':[{'file':filename,'line':1,'signal':'File exists'}] if exists else [],'next_action':'Review content' if exists else 'Add '+filename})
    parity=bool(dhits.get('doc_parity'));checks.append({'id':'parity_verified','section':'Shared contract','label':'UI / CLI / API behavioral parity','state':'Not verified','evidence':[dhits['doc_parity']] if parity else [],'next_action':'Review a current, reproducible parity report for this revision; declarations and keywords are insufficient'})
    sections={}
    for section in ['UI','CLI','API','Documentation']:
        group=[c for c in checks if c['section']==section];found=sum(bool(c['evidence']) for c in group);sections[section]={'found':found,'total':len(group),'state':'Source coverage present' if found==len(group) else 'Partial coverage' if found else 'Not established'}
    entrypoints={'UI':'Source found' if 'ui_entry' in hits else 'Not established','CLI':'Source found' if all(k in hits for k in ('cli_entry','cli_health','cli_capabilities')) else 'Partial source' if 'cli_entry' in hits else 'Not established','API':'Source found' if all(k in hits for k in ('api_health','api_capabilities','api_version')) else 'Partial source' if any(k in hits for k in ('api_health','api_capabilities','api_version')) else 'Not established'}
    return {'path':str(root),'name':name or root.name,'version':VERSION,'checked_at':now(),'revision':git.get('revision'),'fingerprint':fingerprint.hexdigest(),'origin':origin,'sections':sections,'entrypoints':entrypoints,'protocol_state':'Source coverage present · verification needed' if all(sections[s]['found']==sections[s]['total'] for s in ['UI','CLI','API']) and parity else 'UI / CLI / API found · gaps remain' if all(v=='Source found' for v in entrypoints.values()) else 'Incomplete surface evidence','documentation_state':'Documented coverage present · review needed' if sections['Documentation']['found']==sections['Documentation']['total'] else 'Documentation gaps','checks':checks,'coverage':{'files_read':scanned,'code_files':code_count,'documents':doc_count,'truncated_files':truncated,'errors':errors,'scope':'Root source files and conventional source directories and Hapa-named module entrypoints; contract/documentation files within five directory levels. Dependencies, generated/runtime data, archives, tests and nested upstream code excluded. 512 KiB per file; truncated files are listed. This is structural source assessment, not execution or whole-program certification.'},'standard':{'path':str(STANDARD),'sha256':hashlib.sha256(STANDARD.read_bytes()).hexdigest() if STANDARD.exists() else None},'runtime':'Not executed or probed'}

def schema(c):c.db.execute('CREATE TABLE IF NOT EXISTS repository_assessments(path TEXT PRIMARY KEY,checked_at TEXT,body BLOB)')
def summary(v):return {k:v[k] for k in ('path','name','checked_at','origin','sections','entrypoints','protocol_state','documentation_state','revision','version')}
def targets(app,inventory):
    from .metrics import config
    cfg=config(app);p=Path(cfg['repository_census_root'])/'current.json';items=json.loads(p.read_text()).get('items',[]) if p.exists() else []
    result={i['path']:i['name'] for i in items if i['kind']=='Git checkout / worktree'}
    for n in inventory['nodes']:
        if n['path'] and n.get('measure_source',True):result[n['path']]=n['name']
    return result

def advance(app,inventory,seconds=.5):
    from .metrics import config
    from .origin_reviews import load
    cfg=config(app)
    if not cfg.get('repository_census_root'):return False
    reviews,review_digest=load(app)
    assessment_version=VERSION+':'+review_digest
    with app.store.connect(write=True) as db:
        version=db.execute("SELECT value FROM meta WHERE key='repository_assessment_version'").fetchone()
        if not version or version[0]!=assessment_version:
            app.store.admit_storage(db)
            db.execute("INSERT OR REPLACE INTO meta VALUES('repository_assessment_version',?)",(assessment_version,))
            db.execute("INSERT OR REPLACE INTO meta VALUES('repository_assessment_refresh_at',?)",(now(),))
        r=db.execute("SELECT value FROM meta WHERE key='repository_assessment_refresh_at'").fetchone();refresh_at=r[0] if r else ''
    try:c=Census(cfg['repository_census_root'])
    except BlockingIOError:return True
    try:
        schema(c);wanted=targets(app,inventory);saved={r[0]:r[1] for r in c.db.execute('SELECT path,checked_at FROM repository_assessments')};due=[p for p in wanted if p not in saved or saved[p]<refresh_at or time.time()-datetime.fromisoformat(saved[p]).timestamp()>21600];due.sort(key=lambda p:(p in saved,p));until=time.monotonic()+seconds
        for p in due:
            value=inspect(p,wanted[p],reviews);raw=zlib.compress(json.dumps(value).encode())
            if sum(f.stat().st_size for f in c.root.glob('census.sqlite*'))+len(raw)*3>480*1024*1024:raise RuntimeError('Shared census storage allowance reached; previous assessments retained.')
            c.db.execute('INSERT OR REPLACE INTO repository_assessments VALUES(?,?,?)',(p,value['checked_at'],raw));c.db.commit();c.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            if time.monotonic()>=until:break
        return any(p not in saved for p in wanted) if not due else len(due)>1
    finally:c.close()

def read(app,query='',origin='',protocol='',documentation='',after=0,limit=50,detail=None):
    from .metrics import config,dbread
    from .store import Refusal
    if after<0 or not 1<=limit<=100 or len(query)>300 or len(detail or '')>4096:raise Refusal('assessment_query','Invalid assessment page.',400)
    root=config(app).get('repository_census_root')
    if not root:return {'items':[],'matching':0,'total':0,'next_after':None,'counts':{}}
    values=[]
    with dbread(Path(root)/'census.sqlite') as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='repository_assessments'").fetchone():return {'items':[],'matching':0,'total':0,'next_after':None,'counts':{}}
        if detail:
            r=db.execute('SELECT body FROM repository_assessments WHERE path=?',(detail,)).fetchone()
            if not r:raise Refusal('assessment_missing','Assessment not yet available for this location.',404)
            return json.loads(zlib.decompress(r[0]))
        for r in db.execute('SELECT body FROM repository_assessments ORDER BY path'):values.append(summary(json.loads(zlib.decompress(r[0]))))
    counts={k:dict(Counter(v['origin']['category'] if k=='origin' else v[k] for v in values)) for k in ['origin','protocol_state','documentation_state']}
    filtered=[v for v in values if (not query or query.casefold() in json.dumps(v).casefold()) and (not origin or v['origin']['category']==origin) and (not protocol or v['protocol_state']==protocol) and (not documentation or v['documentation_state']==documentation)]
    return {'items':filtered[after:after+limit],'matching':len(filtered),'total':len(values),'next_after':after+limit if after+limit<len(filtered) else None,'counts':counts,'basis':'Current source indicators and declared provenance. Source coverage is not a verified protocol pass. No inspected project code is executed.'}

def attach(app,nodes):
    from .metrics import config,dbread
    root=config(app).get('repository_census_root')
    if not root:return
    with dbread(Path(root)/'census.sqlite') as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='repository_assessments'").fetchone():return
        for n in nodes:
            r=db.execute('SELECT body FROM repository_assessments WHERE path=?',(n['path'],)).fetchone()
            if r:n['assessment']=summary(json.loads(zlib.decompress(r[0])))
