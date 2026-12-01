"""Coverage first: read owner inventories and compare identities, never start work.

One existing metrics-observer unit; metadata only, no media copies or child/GUI
processes. Counts with different units/owners are deliberately never summed.
"""
import json
import fnmatch
import os
import sqlite3
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path
from .metrics import dbread, path, result, metric
from .store import now, Refusal
from .coverage import ROUTES


def stamp(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat() if isinstance(value, (int, float)) else value


def row(key, name, family, unit, known=None, indexed=None, **fields):
    if known is not None and indexed is not None and not 0 <= indexed <= known:
        raise ValueError('Coverage intersection exceeds its source population: '+key)
    return dict(id=key, name=name, family=family, unit=unit, known=known,
                indexed=indexed, gap=known-indexed if known is not None and indexed is not None else None,
                checked_at=now(), source_at=None, index_at=None, discovery='saved',
                basis='', index_basis='', next_action='', route='search', **fields)


def media(app):
    rows=[]
    with dbread(path(app,'photos-catalog')) as db:
        scan=db.execute("SELECT max(finished) FROM scans WHERE state='complete'").fetchone()[0]
        # EXISTS counts an asset once despite multiple recipes, intervals or retries.
        for r in db.execute('''SELECT a.kind,count(*) known,
            sum(EXISTS(SELECT 1 FROM analyses x WHERE x.asset=a.id AND x.revision=a.revision)) covered,
            sum(EXISTS(SELECT 1 FROM analyses x WHERE x.asset=a.id) AND NOT EXISTS(
                SELECT 1 FROM analyses x WHERE x.asset=a.id AND x.revision=a.revision)) old_revision
            FROM assets a GROUP BY a.kind'''):
            rows.append(row('media:'+r['kind'], 'Raw Library · '+('images' if r['kind']=='image' else 'videos'),
                'Media', 'cataloged file identities', r['known'],r['covered']))
            rows[-1].update(source_at=scan, discovery='catalog', route='media',
                basis='All file identities in the registered Raw Library catalog, including external media. Different files/occurrences remain separate; not unique Photos assets. Last complete filesystem scan is shown below.',
                index_basis='At least one saved analysis for the cataloged file revision. This is analysis availability, not proof of full video/time coverage or every search index.',
                next_action='Discover new files since the source scan; index missing/changed revisions.'+(' Video analysis remains separately paused.' if r['kind']=='video' else ''),
                details={'analysis_for_old_revision_only':r['old_revision']})
        roots=[dict(r) for r in db.execute('SELECT path FROM roots')]
        for r in rows:r['locations']=[x['path'] for x in roots]
    # The native census and processing journal have different populations. Never
    # subtract a historical census from today's queue or count a queue as a census.
    return rows


def photos(app, only_lane):
    rows=[]
    for lane,label,suffix in [('stills','Apple Photos · photos','photos'),('video','Apple Photos · videos','videos')]:
        if lane != only_lane:continue
        from .media_delivery import configuration
        _,journal=configuration(app,lane)
        with dbread(journal) as db:
            c=db.execute('SELECT inventory,created FROM cycles WHERE inventory IS NOT NULL ORDER BY created DESC LIMIT 1').fetchone()
            inv=json.loads(c['inventory']) if c else {}
            counts=dict(db.execute('SELECT state,count(*) FROM items GROUP BY state').fetchall())
            last=db.execute('SELECT max(updated) FROM items').fetchone()[0]
        r=row('photos:'+lane,label,'Media','Photos asset identities',inv.get('visible_'+suffix))
        r.update(source_at=stamp(inv.get('frozen_at')),index_at=stamp(last),route='media',discovery='saved',
            basis='Latest saved PhotoKit census. Current arrivals and iCloud-only completeness are unknown until the native owner completes a new census.',
            index_basis='Whole-census identity-to-index comparison is not yet available. Selected processing jobs are shown separately and cannot establish library coverage.',
            next_action='Refresh the native Photos inventory and reconcile UUIDs against existing backups/indexes; preserve the video-analysis pause.',
            details={'processing_queue_states':counts,'queue_total':sum(counts.values()),'census_scope':inv.get('scope'),
                     'census_icloud_complete':inv.get('icloud_server_complete')})
        rows.append(r)
        from .backup_coverage import read as read_backup_coverage
        source=next((v for v in read_backup_coverage(Path(journal).parent.parent) if v['id']==suffix),None)
        if source and source.get('known') is not None:
            r.update(known=source['known'],source_at=stamp(source['inventory_at']),
                     backed_up=source['backed_up'],backup_gap=source['backup_gap'])
            r['details']['backup_coverage']=source
            r['basis']=source['basis']+' Later source arrivals require another native census. Backup does not imply indexing or analysis.'
    return rows


def local_files(root,pattern):
    """Full declared-root metadata enumeration. Bound failure is explicit, never a cap count."""
    root=Path(root)
    if not root.is_dir():raise OSError('Registered source directory is unavailable: '+str(root))
    start=time.monotonic();found=[];visited=0
    recursive=pattern.startswith('**/');name_pattern=pattern.removeprefix('**/')
    def failed(error):raise error
    for folder,dirs,files in os.walk(root,onerror=failed,followlinks=False):
        visited+=1
        if len(found)>=100000 or visited>100000 or time.monotonic()-start>8:
            raise RuntimeError('Source enumeration unfinished; metadata read budget reached. No partial total published.')
        dirs[:]=[d for d in dirs if not (Path(folder)/d).is_symlink()] if recursive else []
        for name in files:
            p=Path(folder)/name
            if fnmatch.fnmatchcase(name,name_pattern) and not p.is_symlink():
                # stat must raise on unreadable entries, rather than silently omit them.
                p.stat();found.append(p)
    return found


def ledger(app):
    rows=[]
    with dbread(path(app,'turns-ledger')) as db:
        # FTS5 docsize row IDs are source-message row IDs. Count the intersection,
        # not FTS rows minus messages (duplicates/orphans must not hide omissions).
        for r in db.execute('''SELECT m.source,count(*) known,
            sum(EXISTS(SELECT 1 FROM corpus_fts_docsize f WHERE f.id=m.row_id)) covered,
            max(m.recorded_at) at FROM corpus_messages m GROUP BY m.source'''):
            x=row('ledger:'+r['source'],r['source']+' · captured messages','Chats','messages',r['known'],r['covered'])
            x.update(source_at=r['at'],index_at=r['at'],discovery='catalog',route='discussions',
                basis='Messages already captured in the Turn Ledger. The live interface/account may contain more; see its discovery row.',
                index_basis='Exact message-row membership in the native full-text index; not human+AI pairs.',
                next_action='Capture outstanding source material, then add any missing message IDs to the native index.')
            rows.append(x)
        edition=db.execute('SELECT * FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone()
        if edition:
            members={r[0] for r in db.execute('SELECT DISTINCT message_id FROM reading_members WHERE edition=?',(edition['edition'],))}
            r={'known':0,'indexed':0}
            for message in db.execute('SELECT message_id FROM corpus_messages'):
                r['known']+=1;r['indexed']+=message[0] in members
            x=row('turn-reading','Hapa Turns · reading edition','History','captured messages represented',r['known'],r['indexed'])
            x.update(source_at=edition['created_at'],index_at=edition['created_at'],route='library',discovery='derived',
                basis='Captured messages versus message IDs included in the latest reading edition. Excluded tool/system material can be intentional; this gap is not automatically missing human Turns.',
                index_basis='Distinct corpus messages represented by reading membership, not the number of memberships or Turns.',
                next_action='Classify unrepresented messages as intentional exclusions or material needing an updated Turn edition.',
                details={'hapa_turns':edition['turns'],'edition':edition['edition'],'conversations':edition['conversations']})
            rows.append(x)
        registrations=[dict(r) for r in db.execute('SELECT s.source_id,s.adapter,l.locator FROM registered_sources s JOIN source_locator_claims l USING(source_id)')]
        for reg in registrations:
            if reg['adapter']!='codex_rollout':continue
            # Compare existing projected chunks to fresh file sizes. No ingestion,
            # body reads or expensive repeated prefix hashing in the dashboard.
            try:
                cursors=dict(db.execute('''SELECT c.source_locator,max(c.end_offset) FROM codex_stream_chunks c
                    JOIN corpus_projected_chunks p ON p.chunk_id=c.chunk_id WHERE c.source_id=? GROUP BY c.source_locator''',(reg['source_id'],)))
                paths=local_files(reg['locator'],'**/rollout-*.jsonl');complete=0;pending=0;changed=0;unseen=0
                for p in paths:
                    size=p.stat().st_size;cursor=cursors.get(str(p));unseen+=cursor is None
                    if cursor==size:complete+=1
                    elif cursor is not None and cursor>size:changed+=1
                    pending+=max(0,size-(cursor or 0))
                x=row('files:'+reg['source_id'],'Codex · live local rollouts','Chats','rollout files',len(paths),complete)
                x.update(source_at=now(),discovery='live_metadata',route='discussions',locations=[reg['locator']],
                    basis='Fresh enumeration of every rollout file under the registered root; source files compared with projected chunk cursors.',
                    index_basis='Projected through the observed byte length. Same-size rewrites are not detected by this metadata check; this is not a fresh content-hash verification.',
                    next_action='Incrementally capture and project the new/growing files. Investigate rewound files without replacing history.',
                    details={'unseen_files':unseen,'rewound_files':changed,'bytes_beyond_projected_cursor':pending})
                rows.append(x)
            except (OSError,RuntimeError,sqlite3.Error) as exc:
                x=row('files:'+reg['source_id'],'Codex · live local rollouts','Chats','rollout files')
                x.update(error=str(exc)[:400],discovery='unknown',route='discussions',locations=[reg['locator']],
                    basis='Enumeration could not finish; a partial file count is not published.',
                    next_action='Restore read access to the registered rollout inventory and resume the comparison.')
                rows.append(x)
        saved=db.execute('SELECT recorded_at,manifest_json FROM source_coverage_runs ORDER BY recorded_at DESC LIMIT 1').fetchone()
        manifest=json.loads(saved['manifest_json']) if saved else {}
        observations=manifest.get('sources',[])
        witnesses={x['locator']:x for x in manifest.get('items',[]) if x.get('locator')}
        patterns={'openai_export':('OpenAI','conversations-*.json'),'pi_session':('Pi','**/*.jsonl'),
                  'grok_export':('Grok','*.json'),'windsurf_markdown':('Windsurf','*.md'),
                  'chatgpt_connector':('ChatGPT connector inbox','**/*.json')}
        for reg in registrations:
            if reg['adapter'] not in patterns:continue
            label,pattern=patterns[reg['adapter']]
            try:
                paths=local_files(reg['locator'],pattern)
                unseen=sum(str(p) not in witnesses for p in paths)
                changed=sum(str(p) in witnesses and witnesses[str(p)].get('bytes') is not None
                            and p.stat().st_size!=witnesses[str(p)]['bytes'] for p in paths)
                x=row('files:'+reg['source_id'],label+' · local source files','Chats','files',len(paths))
                x.update(discovery='live_metadata',source_at=now(),details={'files_not_in_last_owner_census':unseen,
                    'files_changed_size_since_owner_census':changed,'last_owner_census':saved['recorded_at'] if saved else None})
            except (OSError,RuntimeError) as exc:
                x=row('files:'+reg['source_id'],label+' · local source files','Chats','files')
                x.update(discovery='unknown',error=str(exc)[:400])
            x.update(route='discussions',locations=[reg['locator']],
                basis='Fresh enumeration of the registered local export/session root. This is a file count, not a message or account total.',
                index_basis='Existing owner receipts are retained. Current full-file index correspondence needs the native digest/snapshot comparison; matching file size alone is insufficient.',
                next_action='Reconcile new/changed source files through the existing native capture owner; reuse prior digest receipts.')
            rows.append(x)
        indexed_sources={x['id'].split(':',1)[1] for x in rows if x['id'].startswith('ledger:')}
        for family,label,owner,route,limit in ROUTES:
            if family=='Codex':continue
            matches=[x for x in observations if x['source']==family or x['source'].startswith(family+' ')]
            x=row('discovery:'+family,label+' · source discovery','Chats','source records')
            x.update(source_at=saved['recorded_at'] if matches else None,route='discussions',discovery='unknown',
                basis=limit,index_basis='Captured message totals are separate. No complete current account/source denominator is established.',
                next_action=route,
                details={'saved_owner_observations':matches,'ledger_has_captured_messages':family in indexed_sources})
            rows.append(x)
    return rows


def brain(app):
    rows=[]
    with dbread(path(app,'second-brain-chats')) as db:
        # Materialize index identity sets in memory once, avoiding a quadratic
        # correlated scan of unindexed FTS identifier columns. No text is loaded.
        for key,name,table,identity,fts,fts_id,at in [
            ('articles','Second Brain · articles & protocols','wiki_articles','article_id','article_fts','article_id','updated_at'),
            ('knowledge','Second Brain · knowledge items','content_items','item_id','item_fts','item_id','updated_at'),
            ('turns','Second Brain · chat Turns','ai_chat_turns','turn_id','ai_turn_fts','turn_id','updated_at')]:
            ids={r[0] for r in db.execute('SELECT '+fts_id+' FROM '+fts)}
            known=0;indexed=0;latest=None
            for r in db.execute('SELECT '+identity+','+at+' FROM '+table):
                known+=1;indexed+=r[0] in ids
                if r[1] and (latest is None or r[1]>latest):latest=r[1]
            x=row('brain:'+key,name,'Knowledge' if key!='turns' else 'Chats','records',known,indexed)
            x.update(source_at=latest,index_at=latest,discovery='catalog',
                basis='All current records in '+table+'. These can overlap other Hapa stores and are not added to their totals.',
                index_basis='Exact source identity present in '+fts+'. Membership does not prove the indexed text matches the newest source revision.',
                next_action='Index missing identities; retain source links and assess changed-text freshness separately.')
            rows.append(x)
        n,at=db.execute('SELECT count(*),max(created_at) FROM agent_notes').fetchone()
        x=row('agent-notes','Second Brain · agent notes','Knowledge','notes',n)
        x.update(source_at=at,basis='Saved agent notes in Second Brain. Other note apps and unregistered files are not included.',
            index_basis='No verified note-to-search-index identity mapping.',next_action='Connect notes to the search index and enumerate other note sources.')
        rows.append(x)
    x=row('other-notes','Other notes & interfaces','Knowledge','notes / documents')
    x.update(discovery='unknown',basis='Apple Notes, custom harnesses and unregistered local/cloud sources have no complete inventory in Dreamer.',
        index_basis='Unknown scope must not appear as zero or complete.',next_action='Register and enumerate the remaining source locations; compare their stable IDs against existing imports.')
    rows.append(x)
    return rows


def documents(app):
    rows=[]
    with app.store.connect() as db:
        for key,label,metric_key in [('wiki','Wiki · article files','count'),('documentation','Repository documentation','files')]:
            saved=db.execute('SELECT data,good_at,error FROM metric_current WHERE name=?',(key,)).fetchone()
            data=json.loads(zlib.decompress(saved['data'])) if saved and saved['data'] else {}
            n=next((m['value'] for m in data.get('metrics',[]) if m['key']==metric_key),None)
            x=row('documents:'+key,label,'Knowledge','document files',n)
            x.update(source_at=saved['good_at'] if saved else None,discovery='saved',
                basis=data.get('scope','No source file census is available yet.'),
                index_basis='File/word inventory is measured by the existing resumable scanner. Complete file-to-search-index correspondence is not established.',
                next_action='Compare each discovered document identity with existing imported/search records; avoid counting copies as unique knowledge.',
                details={'scan':data.get('coverage',{}),'source_group':key})
            if saved and saved['error']:x['error']=saved['error']
            rows.append(x)
    return rows


def dream_progress(app, previous=None):
    """Reuse the existing exact acquisition-to-authorship reconciliation.

    This is one explicitly named population and one output stage, never a
    percentage of the entire Photos library or a count of generated artifacts.
    Unchanged immutable input/output receipts reuse their prior measurement.
    """
    with app.store.connect() as db:
        selected=db.execute("""SELECT r.id,r.purpose,r.updated_at,s.updated_at source_updated,
            a.updated_at author_updated FROM runs r
            JOIN units s ON s.run_id=r.id AND s.stage='7'
            JOIN units a ON a.run_id=r.id AND a.stage='9'
            WHERE json_extract(r.manifest,'$.kind')='dream_cycle'
              AND json_extract(s.result,'$.media_backlog.id') IS NOT NULL
            ORDER BY r.updated_at DESC LIMIT 1""").fetchone()
    if not selected:return {'state':'unmeasured','reason':'No dream with an explicit indexed-media population is available.'}
    fingerprint=[selected[k] for k in ('id','updated_at','source_updated','author_updated')]
    if previous and previous.get('fingerprint')==fingerprint and not previous.get('error'):
        return {**previous,'checked_at':now()}
    from .cultivation_coverage import read
    try:
        native=read(app,selected['id'],step=9,limit=1)
        c=native['counts'];known=c['target_items'];indexed=c['indexed_items'];dreamed=c['authored_items']
        if not 0<=dreamed<=indexed<=known:raise ValueError('Dream coverage does not reconcile within the selected population.')
        samples=native['items'][0]['outputs'][:3] if native['items'] else []
        with app.store.connect() as db:
            for output in samples:
                title=db.execute('SELECT title FROM records WHERE id=? AND revision=?',(output['id'],output['revision'])).fetchone()
                output['title']=title[0] if title else output['kind']
        return {'state':'measured','fingerprint':fingerprint,'run_id':selected['id'],
            'purpose':selected['purpose'],'population':native['population'],'step':9,
            'stage':'Narrative & Lore','known':known,'indexed':indexed,'dreamed':dreamed,
            'index_gap':known-indexed,'dream_gap':indexed-dreamed,'unit':'media inputs',
            'source_updated':selected['source_updated'],'author_updated':selected['author_updated'],
            'measured_at':now(),'checked_at':now(),'scope':native['scope'],'meaning':native['meaning'],
            'outputs':samples,'next_action':native['next_action']}
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,Refusal) as exc:
        if previous and previous.get('run_id')==selected['id']:
            return {**previous,'error':str(exc)[:400],'checked_at':now()}
        return {'state':'unmeasured','run_id':selected['id'],'error':str(exc)[:400],
                'reason':'The latest dream population could not be reconciled; no zero or completed value inferred.'}


def collect(app):
    previous={};prior_snapshot={}
    with app.store.connect() as db:
        old=db.execute("SELECT data FROM metric_current WHERE name='coverage'").fetchone()
        if old and old[0]:
            prior_snapshot=json.loads(zlib.decompress(old[0]));previous=prior_snapshot.get('owner_rows',{})
    dream_phase=bool(prior_snapshot.get('dream_pending'))
    owners=dict(previous) if dream_phase else {};issues=list(prior_snapshot.get('coverage',{}).get('issues',[])) if dream_phase else []
    readers=[] if dream_phase else [('media',media),('photos',lambda a:photos(a,'stills')),('videos',lambda a:photos(a,'video')),('ledger',ledger),('brain',brain),('documents',documents)]
    for name,reader in readers:
        try:owners[name]=reader(app)
        except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,RuntimeError,Refusal) as exc:
            error=str(exc)[:400];issues.append({'source':name,'reason':error})
            owners[name]=[dict(r,error=error,last_good_at=r.get('checked_at'),checked_at=now()) for r in previous.get(name,[])]
            if not owners[name]:
                r=row('unavailable:'+name,name.title()+' · unavailable',name.title(),'records')
                r.update(error=error,discovery='unknown',next_action='Restore access to the registered owner inventory.');owners[name]=[r]
    rows=[r for group in owners.values() for r in group]
    measured=sum(r['gap'] is not None and not r.get('error') for r in rows)
    unknown=sum(r['gap'] is None or bool(r.get('error')) for r in rows)
    # Separate source enumeration and permission-checked dream reconciliation
    # into two existing observer units. Both retain progress within its 5s budget.
    progress=dream_progress(app,prior_snapshot.get('dream_progress')) if dream_phase else prior_snapshot.get('dream_progress',{'state':'pending','reason':'Source inventory measured; matching indexed inputs to dream outputs next.'})
    history_rows=list(rows)
    if progress.get('state')=='measured':
        history_rows.append({'id':'dream:'+progress['population'],'name':'Narrative & Lore · selected media population',**{k:progress[k] for k in ('known','indexed','dreamed','index_gap','dream_gap')}})
    return result([metric('sources','Source comparisons',len(rows)),metric('measured','Measured comparisons',measured),
        metric('unknown','Comparisons with unknown coverage',unknown)],history_rows,
        _pending=not dream_phase,dream_pending=not dream_phase,dream_progress=progress,coverage_rows=rows,owner_rows=owners,coverage={'issues':issues},definition_version='source-coverage-v1',
        scope='Source inventory → exact known index membership → remaining gap. Sources overlap; counts with different units are never summed. Saved-work completion is not fresh source discovery.',
        columns=['name','known','indexed','gap','unit','source_at','discovery'])
