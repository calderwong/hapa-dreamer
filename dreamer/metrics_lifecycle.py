"""Four source-item states, with separately counted repeated dream uses.

Read existing owners only. The existing observer runs one phase per unit; no
pipeline execution, new timer, media copies or persistent source-content cache.
"""
import json
import hashlib
import zlib
from collections import Counter, defaultdict
from .metrics import dbread, path, result, metric
from .store import now


def previous(app):
    with app.store.connect() as db:
        r=db.execute("SELECT data FROM metric_current WHERE name='lifecycle'").fetchone()
    return json.loads(zlib.decompress(r[0])) if r and r[0] else {}


def base(key, name, unit, scope):
    return dict(id=key,name=name,unit=unit,scope=scope,known=None,indexed=None,
                analyzed=None,dreamed=None,dream_uses=None,dream_runs=None,
                repeated_uses=None,reused_items=None,analysis_records=None,
                analysis_gap=None,without_dream_link=None,examples=[])


def inventory(app, rows):
    with dbread(path(app,'photos-catalog')) as db:
        for kind,name in [('image','Images'),('video','Videos')]:
            r=base(kind,name,'cataloged files','Raw Library file identities, including registered external media. Photos UUIDs and alternate files are different populations; this is not a fresh whole-disk census.')
            r['known']=r['indexed']=db.execute('SELECT count(*) FROM assets WHERE kind=?',(kind,)).fetchone()[0]
            r['analyzed']=db.execute('''SELECT count(*) FROM assets a WHERE kind=? AND EXISTS
                (SELECT 1 FROM analyses x WHERE x.asset=a.id AND x.revision=a.revision)''',(kind,)).fetchone()[0]
            r['analysis_records']=db.execute('''SELECT count(*) FROM analyses x JOIN assets a
                ON a.id=x.asset AND a.revision=x.revision WHERE a.kind=?''',(kind,)).fetchone()[0]
            r['analysis_basis']='At least one saved analysis of the current file revision. Multiple recipes/intervals count once in the state total; saved analyses are counted separately. Video coverage can be partial.'
            r['source_at']=db.execute("SELECT max(finished) FROM scans WHERE state='complete'").fetchone()[0]
            r['checked_at']=now();rows[kind]={**rows.get(kind,{}),**{k:v for k,v in r.items() if v is not None and k!='examples'}}
    with dbread(path(app,'second-brain-chats')) as db:
        r=base('notes','Notes','registered notes','Second Brain agent_notes. Other note collections and uncaptured notes are not yet reconciled; this is not a total of every note on the Mac.')
        r['known']=r['indexed']=db.execute('SELECT count(*) FROM agent_notes').fetchone()[0]
        # A note's own prose is not proof that the note was subsequently analyzed.
        linked=db.execute('''SELECT count(DISTINCT n.note_id),count(*) FROM agent_notes n
            JOIN agent_notes a ON a.target_id=n.note_id
            WHERE a.target_type IN ('agent_note','note')''').fetchone()
        r.update(analyzed=linked[0],analysis_records=linked[1],analysis_basis='Notes with an explicit subsequent note/enrichment targeting their note ID. The note body itself does not count as analysis of that note.',analysis_partial=True,checked_at=now())
        from .metrics_notes import append_apple_notes
        append_apple_notes(app,r)
        rows['notes']={**rows.get('notes',{}),**{k:v for k,v in r.items() if v is not None and k!='examples'}}


def turn_members(db, edition):
    members=defaultdict(list)
    for r in db.execute('''SELECT u.kind_ordinal,m.message_id FROM reading_units u
        JOIN reading_members m ON m.edition=u.edition AND m.unit_ordinal=u.ordinal
        WHERE u.edition=? AND u.kind='T' ORDER BY u.kind_ordinal,m.position''',(edition,)):
        members[r[0]].append(r[1])
    return {k:tuple(v) for k,v in members.items()}


def turns(app, rows):
    with dbread(path(app,'turns-ledger')) as db:
        e=db.execute('SELECT edition,created_at FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone()
        r=base('turns','Turns','Hapa Turn records','Latest Ledger reading edition. A Turn groups its human input and associated response messages; separate conversation branches can repeat the same messages. Uncaptured chats and separate Second Brain Turn copies are not added to this total.')
        if not e:rows['turns']=r;return
        current=turn_members(db,e[0]);signatures=defaultdict(set);by_message=defaultdict(set)
        for ordinal,members in current.items():
            signatures[members].add(ordinal)
            for message in members:by_message[message].add(ordinal)
        r.update(known=len(current),indexed=len(current),edition=e[0],source_at=e[1])
        work=defaultdict(Counter)
        for pointer,count in db.execute('''SELECT w.pointer,count(*) FROM corpus_enrichment_results r
            JOIN corpus_enrichment_work w USING(run_id,ordinal)
            WHERE r.error_code IS NULL AND r.output_json IS NOT NULL AND r.output_json NOT IN ('{}','null','')
            GROUP BY w.pointer'''):
            try:
                _,edition,number=pointer.split('/');work[edition][int(number.removeprefix('T'))]+=count
            except (ValueError,AttributeError):continue
        counts=Counter();unmatched=0;matched_records=0;overlap=set();editions={e[0]:current}
        for edition,pointers in work.items():
            if edition not in editions:editions[edition]=turn_members(db,edition)
            old=editions[edition]
            for ordinal,count in pointers.items():
                members=old.get(ordinal,());targets=signatures.get(members,set())
                if targets:
                    for target in targets:counts[target]+=count
                    matched_records+=count
                else:unmatched+=count
                for message in members:overlap.update(by_message.get(message,()))
        states=defaultdict(set)
        for pointer,state in db.execute('SELECT DISTINCT pointer,state FROM corpus_enrichment_work'):
            try:
                _,edition,number=pointer.split('/')
                if not number.startswith('T'):continue
                if edition not in editions:editions[edition]=turn_members(db,edition)
                members=editions[edition].get(int(number[1:]))
                for target in signatures.get(members,()):states[target].add(state)
            except (ValueError,AttributeError):continue
        categories=Counter();source_gaps=Counter()
        meta={x['kind_ordinal']:dict(x) for x in db.execute("SELECT kind_ordinal,source,source_time,title FROM reading_units WHERE edition=? AND kind='T'",(e[0],))}
        for ordinal in set(current)-set(counts):
            reason='changed_membership' if ordinal in overlap else 'quarantined' if 'quarantined' in states[ordinal] else 'pending' if 'pending' in states[ordinal] else 'other_work' if states[ordinal] else 'no_matching_work'
            categories[reason]+=1;source_gaps[meta[ordinal]['source']]+=1
        attempt=db.execute('SELECT recorded_at,elapsed_seconds,error_code FROM corpus_enrichment_results ORDER BY recorded_at DESC LIMIT 1').fetchone()
        event=db.execute('SELECT kind,recorded_at FROM corpus_enrichment_events ORDER BY seq DESC LIMIT 1').fetchone()
        success=db.execute("""SELECT max(r.recorded_at) FROM corpus_enrichment_results r JOIN corpus_enrichment_work w USING(run_id,ordinal)
            WHERE r.error_code IS NULL AND r.output_json IS NOT NULL AND w.pointer LIKE '%/T%'""").fetchone()[0]
        r.update(analyzed=len(counts),analysis_records=matched_records,unmatched_analysis_records=unmatched,
                 distinct_message_sets=len(signatures),repeated_branch_projections=len(current)-len(signatures),
                 analysis_gap_reasons=dict(categories),analysis_gap_sources=dict(source_gaps),
                 analysis_process={'name':'Ledger Turn enrichment','last_attempt':dict(attempt) if attempt else None,'last_event':dict(event) if event else None,'last_success_at':success,
                     'schedule':'Separate owner-run enrichment jobs; the dashboard observer does not dispatch them.','state':'Historical owner receipts; current worker liveness is not probed.'},
                 analysis_basis='Successful saved Turn enrichment, including provisional work. Older editions match only when the complete ordered message membership is identical. Unmatched older results are retained separately.',checked_at=now())
        rows['turns']={**rows.get('turns',{}),**{k:v for k,v in r.items() if v is not None and k!='examples'}}


def completion_events(db):
    """One use per item per distinct completed submission, not per output/citation."""
    seen=set();events=[];unresolved=Counter()
    for u in db.execute("""SELECT u.run_id,u.stage,u.status,u.updated_at,u.result FROM units u JOIN runs r ON r.id=u.run_id
        WHERE json_extract(r.manifest,'$.kind')='dream_cycle'"""):
        body=json.loads(u['result']);inputs={b['id']:b for b in body.get('input_batches',[])}
        completions=list(body.get('completed_batches',[]))
        if not completions and body.get('outputs') and u['status']=='accepted':
            # Older cycles have one accepted stage receipt instead of batches.
            # Reconstruct the same unit of use from its exact saved outputs.
            completions=[{'input_batch':'accepted-stage','at':u['updated_at'],'outputs':body['outputs']}]
        for c in completions:
            if c.get('input_complete') is False:continue
            outputs=c.get('outputs',[])
            if not outputs:continue
            key=(u['run_id'],u['stage'],c.get('input_batch'),tuple(sorted({(o.get('id',''),o.get('revision',0)) for o in outputs})))
            if key in seen:continue
            seen.add(key);refs=set();links=[]
            for o in outputs:
                if o.get('type')!='record':continue
                record=db.execute('SELECT title,source_refs,digest FROM records WHERE id=? AND revision=?',(o['id'],o['revision'])).fetchone()
                if not record or record['digest']!=o.get('digest'):continue
                refs.update(x for x in json.loads(record['source_refs']) if isinstance(x,str))
                links.append({**o,'title':record['title']})
            if not links:
                if any(o.get('type')=='record' for o in outputs):unresolved['missing_output']+=1
                continue
            # Explicitly finished inputs can establish use even when an output
            # links to an intermediate record; legacy work requires direct refs.
            if c.get('input_complete') is True:
                refs.update(inputs.get(c.get('input_batch'),{}).get('source_refs',[]))
            events.append(dict(run=u['run_id'],stage=u['stage'],at=c.get('at'),refs=refs,outputs=links))
        if not completions and body.get('outputs'):unresolved['unfinished_stage_with_outputs']+=1
    return events,dict(unresolved)


def usage_counts(events):
    counts=Counter();runs=set();examples=[]
    for e in events:
        ids=set(e['ids'])
        counts.update(ids)
        if ids:runs.add(e['run'])
        if ids and len(examples)<8:examples.append({k:v for k,v in e.items() if k not in ('ids','refs')}|{'items':len(ids),'sample_ids':sorted(ids)[:3]})
    return dict(dreamed=len(counts),dream_uses=sum(counts.values()),dream_runs=len(runs),
                repeated_uses=sum(counts.values())-len(counts),reused_items=sum(n>1 for n in counts.values()),examples=examples)


def dreams(app, rows):
    with app.store.connect() as db:
        events,issues=completion_events(db)
        evidence={r['id']:(r['kind'],json.loads(r['locator'])) for r in db.execute('SELECT id,kind,locator FROM evidence')}
    mapped={};missing=Counter();names={};item_rows=[]
    with dbread(path(app,'photos-catalog')) as db:
        for ref in set().union(*(e['refs'] for e in events)) if events else set():
            kind,loc=evidence.get(ref,('',{}));ids=[]
            if kind=='media_edition':
                native=db.execute('''SELECT a.kind,a.id,a.rel FROM photos_edition_resources r
                    JOIN assets a ON a.id=r.asset WHERE r.edition=?''',(loc.get('edition'),))
            elif kind=='media_observation':
                native=db.execute('SELECT kind,id,rel FROM assets WHERE id=?',(loc.get('asset_id'),))
            else:native=[]
            for r in native:ids.append((r[0],r[1]));names[(r[0],r[1])]=r[2]
            if ids:mapped[ref]=ids
            elif kind in ('media_edition','media_observation'):missing[kind]+=1
    with dbread(path(app,'turns-ledger')) as db:
        edition=db.execute('SELECT edition FROM reading_editions ORDER BY created_at DESC LIMIT 1').fetchone()
        members=turn_members(db,edition[0]) if edition else {}
        if edition:
            for r in db.execute("SELECT kind_ordinal,title FROM reading_units WHERE edition=? AND kind='T'",(edition[0],)):
                names[('turns',str(r[0]))]=r[1] or 'Turn '+str(r[0])
        by_message=defaultdict(set)
        for ordinal,messages in members.items():
            for message in messages:by_message[message].add(str(ordinal))
        for ref,(kind,loc) in evidence.items():
            if kind=='turn_message':mapped[ref]=[('turns',i) for i in by_message.get(loc.get('message_id'),())]
    with dbread(path(app,'second-brain-chats')) as db:
        notes={r[0] for r in db.execute('SELECT note_id FROM agent_notes')}
        for ref,(kind,loc) in evidence.items():
            if kind in ('agent_note','note') and loc.get('note_id') in notes:mapped[ref]=[('notes',loc['note_id'])]
    if 'apple-notes' in app.sources.config:
        from .apple_notes import configuration
        with dbread(configuration(app.sources)) as db:
            apple_ids={r[0] for r in db.execute('SELECT id FROM sources')}
        for ref,(kind,loc) in evidence.items():
            if kind=='apple_note' and loc.get('note_id') in apple_ids:
                mapped[ref]=[('notes','apple:'+loc['note_id'])]
    for family in ('turns','image','video','notes'):
        family_events=[]
        for e in events:
            ids={i for ref in e['refs'] for f,i in mapped.get(ref,[]) if f==family}
            if ids:family_events.append({**e,'ids':ids})
        r=rows.setdefault(family,base(family,family,'items',''))
        r.update(usage_counts(family_events),dream_checked_at=now(),dream_partial=True)
        if family=='notes':
            for collection in r.get('note_collections',[]):
                ids={i for e in family_events for i in e['ids']}
                apple=sum(i.startswith('apple:') for i in ids)
                if collection['id']=='agent-notes':collection['dreamed']=len(ids)-apple
                elif collection['id']=='apple-notes':
                    collection['dreamed']=apple
                    r['dream_unmeasured']=max(0,collection['known']-apple)
        r['dream_basis']='Unique registered items linked to saved outputs in completed Dreamer submissions across all saved cycles. A Turn counts when an original message from it was used. Multiple citations and outputs in one submission count as one use per item. Other tools and older unlinked work are not assumed absent.'
        item_events=defaultdict(list)
        for e in family_events:
            for item in e['ids']:item_events[item].append(e)
        for item,uses in item_events.items():
            latest=max(uses,key=lambda e:e.get('at') or '')
            stable=hashlib.sha256(json.dumps(members[int(item)]).encode()).hexdigest() if family=='turns' else item
            item_rows.append(dict(id='usage:'+family+':'+stable,name=names.get((family,item),item),family=family,
                source_id=item,dream_uses=len(uses),dream_runs=len({e['run'] for e in uses}),
                last_used=latest['at'],run_id=latest['run'],output=latest['outputs'][0]))
    return {'events':len(events),'unmapped_media_references':dict(missing),'receipt_gaps':issues,'checked_at':now()},item_rows


def collect(app):
    old=previous(app);rows={r['id']:r for r in old.get('rows',[])};phase=old.get('next_phase','inventory')
    status=old.get('reconciliation',{});item_rows=[r for r in old.get('items',[]) if r['id'].startswith('usage:')]
    if phase=='inventory':inventory(app,rows);next_phase='turns'
    elif phase=='turns':turns(app,rows);next_phase='dreams'
    else:status,item_rows=dreams(app,rows);next_phase='inventory'
    for r in rows.values():
        r['analysis_gap']=r['indexed']-r['analyzed'] if not r.get('analysis_unmeasured') and r.get('indexed') is not None and r.get('analyzed') is not None else None
        r['without_dream_link']=r['indexed']-r['dreamed'] if not r.get('dream_unmeasured') and r.get('indexed') is not None and r.get('dreamed') is not None else None
    ordered=[rows.get(k,base(k,n,'items','Awaiting owner measurement.')) for k,n in [('turns','Turns'),('image','Images'),('video','Videos'),('notes','Notes')]]
    return result([metric('families','Source types',4)],ordered+item_rows,rows=ordered,next_phase=next_phase,
        reconciliation=status,_pending=next_phase!='inventory',definition_version='four-state-source-items-v2-apple-notes',
        scope='Known → Indexed → Analyzed/enriched → Dreamed. Unique items and repeat uses are separate. Indexed means registered with the native Hapa owner; search/vector readiness is a separate detailed comparison. State populations can overlap rather than forming an exclusive funnel.',
        columns=['name','known','indexed','analyzed','dreamed','dream_uses','reused_items','repeated_uses'])
