"""Current declared node/board relationships. Exact paths and explicit IDs, never name joins."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from .metrics import config, path, dbread, metric, result
from .store import Refusal


def expand(raw, bindings):
    value=re.sub(r'\$\{?(HAPA_[A-Z0-9_]+)\}?',lambda m:bindings.get(m[1],m[0]),raw)
    if '$' in value or not Path(value).is_absolute():return None
    return str(Path(value).resolve())


def parse_map(text):
    group='Unclassified';rows=[]
    for line in text.splitlines():
        if line.startswith('## '):group=line[3:].strip()
        if not line.startswith('|'):continue
        cells=[v.strip() for v in re.split(r'(?<!\\)\|',line)[1:-1]]
        if len(cells)<5 or not cells[1].startswith('`$HAPA_'):continue
        match=re.search(r'`([^`]+)`',cells[1])
        rows.append({'name':re.sub(r'\[([^]]+)\]\([^)]*\)',lambda m:m[1],cells[0]).replace('`',''),'raw_path':match[1], 'related_source':'related integration source' in cells[1], 'group':group,'declared_stage':cells[2], 'purpose':cells[3], 'description':cells[4], 'board_ids':re.findall(r'\b[Bb]oard\s*:?\s*`((?:hapa-|sailing-)[a-z0-9-]+)`',cells[4]),'source':'Current Node Map'})
    return rows


def board_kind(pid,registered):
    if pid.startswith('avatar-'):return 'Avatar work'
    if pid.startswith('hapa-protocol-'):return 'Protocol work'
    if pid.startswith('hapa-app-'):return 'Application projects'
    return 'Programs & side quests' if registered else 'Other live boards'


def catalog(app):
    from .ecosystem import owner
    cfg=config(app);audit=json.loads(Path(path(app,'repository-observatory')).read_text());projects={}
    for file in sorted((owner(app)/'config/projects').glob('*.json')):
        if file.stat().st_size>256*1024:raise Refusal('board_limit','Oversized board configuration.')
        value=json.loads(file.read_text());q=value.get('protocol',{}).get('questKeeper',{})
        projects[file.stem]={'raw_path':q.get('nodePath'),'node_id':q.get('nodeId'),'name':value.get('name',file.stem),'purpose':value.get('summary','')}
    bindings={'HAPA_DESKTOP_ROOT':str(Path.home()/'Desktop'),'HAPA_CODEX_ROOT':str(Path.home()/'Documents/Codex'),'HAPA_SECOND_BRAIN_ROOT':str(Path(path(app,'second-brain-chats')).parent)}
    bindings.update(cfg.get('node_path_roots',{}))
    # The audit carries original macro paths alongside their resolved owner paths.
    for repo in audit['repositories']:
        for entry in repo.get('node_map',[]):
            raw=entry.get('path','');match=re.fullmatch(r'\$(HAPA_[A-Z0-9_]+)(/.*)?',raw)
            if match and match[1] not in bindings:
                suffix=match[2] or '';resolved=repo['path']
                if not suffix or resolved.endswith(suffix):bindings[match[1]]=resolved[:-len(suffix)] if suffix else resolved
    map_path=Path(cfg.get('node_map_path',str(Path.home()/'Desktop/hapa/docs/NODE_MAP.md')))
    if map_path.stat().st_size>1024*1024:raise Refusal('node_limit','Node Map exceeds its read allowance.')
    mapped=parse_map(map_path.read_text())
    # A named board link is explicit evidence; it can resolve an otherwise unknown macro.
    for entry in mapped:
        if expand(entry['raw_path'],bindings):continue
        candidates={expand(projects[b]['raw_path'],bindings) for b in entry['board_ids'] if b in projects and projects[b]['raw_path']}
        candidates.discard(None)
        if len(candidates)==1 and re.fullmatch(r'\$HAPA_[A-Z0-9_]+',entry['raw_path']):bindings[entry['raw_path'][1:]]=candidates.pop()
    nodes={};explicit={}
    def add(root,entry):
        key=root or 'unresolved:'+hashlib.sha256(entry['raw_path'].encode()).hexdigest()[:16]
        n=nodes.setdefault(key,{'id':key,'path':root,'name':entry['name'],'group':entry.get('group','Other declared repositories'),'purpose':entry.get('purpose',''),'description':entry.get('description',''),'declared_stage':entry.get('declared_stage','Not declared'),'declarations':[],'board_ids':[]})
        if n['declarations'] and all(d.get('related_source') for d in n['declarations']) and not entry.get('related_source'):
            n.update({k:entry[k] for k in ('name','group','purpose','description','declared_stage') if k in entry})
        n['declarations'].append(entry)
        n.setdefault('declared_board_ids',[])
        n['declared_board_ids']=sorted(set(n['declared_board_ids']+entry.get('board_ids',[])))
        return n
    for entry in mapped:
        n=add(expand(entry['raw_path'],bindings),entry)
        for b in entry['board_ids']:
            if b in projects:explicit.setdefault(b,set()).add(n['id'])
    census=None
    census_root=cfg.get('repository_census_root')
    if census_root and (Path(census_root)/'current.json').is_file():
        publication=Path(census_root)/'current.json'
        if publication.stat().st_size>12*1024*1024:raise Refusal('census_limit','Census publication is larger than its declared allowance.')
        census=json.loads(publication.read_text())
        for found in census['items']:
            # All findings remain in the paged census. Node inventory adds Hapa source
            # boundaries; nested dependency components are not counted as new apps.
            if not found['hapa_association'] or found['kind'] in {'project component','bare repository','Git metadata marker (unresolved)'}:continue
            root=found['path']
            n=add(root,{'name':found['name'],'raw_path':root,'purpose':found['purpose'],'source':'Current filesystem census','group':found['context'],'description':'; '.join(found['association_reasons'])})
            n['filesystem']=found
        census={k:v for k,v in census.items() if k not in {'items','aliases'}}
    else:
        # Historical routing contributes context only, not proof of exhaustive discovery.
        census={'state':'not scanned','counts':{},'issues_detail':[]}
    for entry in cfg.get('additional_node_roots',[]):
        root=str(Path(entry['path']).resolve())
        if root not in nodes:add(root,{**entry,'raw_path':entry['path'],'source':'Dreamer explicit source configuration'})
    for pid,b in projects.items():
        root=expand(b['raw_path'],bindings) if b['raw_path'] else None
        matches=set(explicit.get(pid,set()))
        if root:
            if root not in nodes:add(root,{'name':Path(root).name,'raw_path':b['raw_path'],'purpose':b['purpose'],'source':'Board-declared repository','group':'Board-declared workspaces'})
            matches.add(root)
        b['node_ids']=sorted(matches)
        b['mapping']='Board repository declaration'+(' + Node Map board link' if pid in explicit else '') if root else 'Node Map board link' if matches else 'No explicit repository link'
        for node_id in matches:nodes[node_id]['board_ids'].append(pid)
    for n in nodes.values():
        p=Path(n['path']) if n['path'] else None
        n['exists']=p.is_dir() if p else None
        n['repository_kind']='Unresolved path' if not p else 'Unavailable directory' if not n['exists'] else 'Git checkout' if (p/'.git').exists() else 'Source / work folder'
        n['readme']=any(p.glob('README*')) if p and n['exists'] else None
        n['agent_guide']=(p/'AGENTS.md').is_file() if p and n['exists'] else None
        n['measurement_note']=cfg.get('non_source_node_roots',{}).get(n['path'],'')
        if n.get('filesystem',{}).get('kind')=='bare repository':
            n['measurement_note']='Bare Git history store; no checked-out source tree. Counted separately in the filesystem census.'
        elif n.get('filesystem',{}).get('kind')=='Git metadata marker (unresolved)':
            n['measurement_note']='Git marker could not be resolved to a readable repository. Retained in the census; source measurement is unknown.'
        n['measure_source']=not bool(n['measurement_note'])
        if not n['measure_source']:
            n['repository_kind']='Artifact / reference store'
            n['group']='Artifacts, exports & reference stores'
        n['runtime']='Not probed'
        n['group_basis']='Current Node Map section' if any(d['source']=='Current Node Map' for d in n['declarations']) else 'Unclassified additional source'
        manifest=p/'hapa-node.json' if p else None
        if manifest and manifest.is_file() and manifest.stat().st_size<128*1024:
            try:
                declaration=json.loads(manifest.read_text())
                n['capabilities']=[v for v in declaration.get('capabilities',[]) if isinstance(v,str)][:30]
                n['manifest_stage']=declaration.get('status')
                if n['group'] in {'Board-declared workspaces','Other declared repositories'}:
                    n['purpose']=declaration.get('role') or n['purpose']
                    n['declared_stage']=declaration.get('status') or n['declared_stage']
            except (OSError,ValueError):pass
        if n['group_basis']=='Unclassified additional source' and n['measure_source']:
            text=(n['name']+' '+n['purpose']).casefold().replace('app-specific hapa protocol board for','')
            for category,terms in [
                ('Primary app and work surfaces',('godot','unity','island','game','spatial','janus')),
                ('AI, generation, music, and media',('avatar','music','video','voice','creative','writer','photo','visual','tarot','qwen','blender')),
                ('Cards, indexes, protocol, and world state',('card','lance','wiki','brain','documentation','knowledge','comic','marlin')),
                ('Front door and operations',('overwatch','dev-proto','install','telemetry','maintenance','accelerator','protocol')),
                ('Artifacts, exports & reference stores',('artifact','export','staging','reference','engine'))]:
                if any(term in text for term in terms):n['group']=category;n['group_basis']='Inferred from declared name / purpose';break
        n['unavailable_board_ids']=[bid for bid in n.get('declared_board_ids',[]) if bid not in projects]
    from .repository_assessment import attach
    if census_root:attach(app,list(nodes.values()))
    return {'nodes':list(nodes.values()),'projects':projects,'map_path':str(map_path),'census':census}


def enrich(app,measurements,portfolio,inventory=None):
    inv=inventory if inventory is not None else catalog(app);stats={r['id']:r for r in measurements};boards=[]
    for b in portfolio['boards']:
        p=inv['projects'].get(b['id'],{});ids=p.get('node_ids',[])
        s=[stats.get(i,{}) for i in ids];available=b['state']=='available'
        boards.append({**b,'group':board_kind(b['id'],b.get('registered')), 'purpose':b.get('summary','') or ('Recorded Avatar tasks and decisions' if b['id'].startswith('avatar-') else 'Purpose not declared in project configuration'), 'node_ids':ids,'mapping':p.get('mapping','No project configuration / repository link'),'lines':sum(r['lines'] for r in s) if s and all(r.get('lines') is not None for r in s) else None,'words':sum(r['words'] for r in s) if s and all(r.get('words') is not None for r in s) else None,'documents':sum(r['documents'] for r in s) if s and all(r.get('documents') is not None for r in s) else None,'footprint_at':min((r.get('observed_at') or '' for r in s),default=None),'done':b['counts'].get('done',0) if available else None,'open':sum(v for k,v in b['counts'].items() if k!='done') if available else None})
    by_board={b['id']:b for b in boards};nodes=[]
    for n in inv['nodes']:
        linked=[by_board[i] for i in n['board_ids'] if i in by_board];s=stats.get(n['id'],{})
        counts=Counter()
        for b in linked:counts.update(b['counts'])
        nodes.append({**n,**s,'name':n['name'],'group':n['group'],'state':s.get('state','unresolved' if not n['path'] else 'queued') if n.get('measure_source',True) else 'not a source repository','boards':len(linked),'done':sum(b['done'] for b in linked) if linked and all(b['done'] is not None for b in linked) else None,'open':sum(b['open'] for b in linked) if linked and all(b['open'] is not None for b in linked) else None,'counts':dict(counts)})
    registry=[]
    with dbread(path(app,'second-brain-chats')) as db:
        for r in db.execute('SELECT node_id id,label name,node_type,source_path,description FROM hapa_nodes ORDER BY label'):registry.append(dict(r))
    gap={'nodes':len(nodes),'resolved_roots':sum(bool(n['path']) for n in nodes),'nodes_with_boards':sum(bool(n['boards']) for n in nodes),'nodes_without_boards':sum(not n['boards'] for n in nodes),'unresolved_nodes':sum(not n['path'] for n in nodes),'boards':len(boards),'mapped_boards':sum(bool(b['node_ids']) for b in boards),'unmapped_boards':sum(not b['node_ids'] for b in boards),'empty_boards':sum(b['state']=='available' and b.get('total')==0 for b in boards),'shared_roots':sum(n['boards']>1 for n in nodes),'non_source_locations':sum(not n.get('measure_source',True) for n in nodes),'catalog_records':len(registry),'catalog_types':dict(Counter(r['node_type'] for r in registry))}
    return {'nodes':nodes,'boards':boards,'gap':gap,'catalog':registry,'map_path':inv['map_path'],'board_read_at':portfolio['read_at'],'census':inv.get('census')}


def board_metrics(app):
    from .metrics_files import read_state
    from .ecosystem import portfolio
    p=portfolio(app,limit=1);state=read_state(app,'nodes') or {};measurements=[{**i,'words':i.get('document_words')} for i in state.get('items',[])]
    data=enrich(app,measurements,p);rows=data['boards']
    measured=[n for n in data['nodes'] if n['boards'] and n.get('lines') is not None]
    return result([metric('count','Work boards (including empty)',len(rows)),metric('with_tasks','Boards with recorded tasks',sum(b['state']=='available' and bool(b.get('total')) for b in rows)),metric('done','Tasks marked Done',sum(i['done'] or 0 for i in rows)),metric('open','Open tasks',sum(i['open'] or 0 for i in rows)),metric('mapped','Boards linked to repositories',data['gap']['mapped_boards']),metric('lines','Code lines in linked roots (once each)',sum(i['lines'] for i in measured) if measured else None),metric('words','Documentation words in linked roots',sum(i.get('words') or 0 for i in measured) if measured else None,'words')],rows,p['history'],directory=rows,related_nodes=data['nodes'],census=data['census'],gap=data['gap'],board_read_at=p['read_at'],definition_version='board-filesystem-census-v2',scope=p['scope']+' Multiple boards can share a repository. Per-board code/docs describe linked roots, not code written by that board. Aggregate footprint counts each root once; only measured roots contribute.',coverage={'issues':p['issues']},columns=['name','group','done','open','lines','words','mapping'],activity_basis=p['history_meaning'])
