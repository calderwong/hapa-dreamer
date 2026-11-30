"""Versioned evidence, review and authoring operations shared by every surface."""
from __future__ import annotations
import json
import re
import sqlite3
import uuid
from pathlib import Path
from .store import Store, Refusal, digest, encoded, now
from .sources import Sources, replay_board

KINDS = {'card_comparison_review','card_candidate','story_frame','research_brief','goal','finding','gap','watch','research','board_proposal','context','narrative_entry','chapter','book','volume','synopsis','card_design','card_set','discussion_link','truth_review','history_review'}
LAYERS = {'factual','interpretive','lore'}


def unpack(row):
    if row is None:
        return None
    r = dict(row)
    for key in ['body', 'source_refs', 'locator', 'manifest', 'result']:
        if key in r and isinstance(r[key], str):
            r[key] = json.loads(r[key])
    return r


def required_text(obj, field, maximum=12000):
    value = obj.get(field)
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise Refusal('invalid_field', f'{field} must be nonempty text of at most {maximum} characters.', 400)
    return value


class Dreamer:
    def __init__(self, root):
        self.store = Store(root)
        config = self.store.root / 'sources.json'
        self.sources = Sources(json.loads(config.read_text()) if config.is_file() else {})

    def capabilities(self):
        return {'owner': 'hapa-dreamer', 'version': 'hapa.dreamer.v1', 'stage': 'prototype-in-development',
                'implemented': ['named agent work pickup, retained checkpoints and atomic typed result submission on cycle stages through UI/API/CLI', 'federated Card Library over 14 connected collections with source counts, full descriptive-text search, facets, sorting, media references and native readers through shared UI/API/CLI', 'four-source Hapa Protocols inventory, presentation families, purpose/application guide and naming review via shared UI/API/CLI', 'passive execution flow with canonical stage order, capability explanations and saved-cycle dependencies', 'current repository UI/API/CLI source assessment, provenance categories and documentation checklist through shared UI/API/CLI readers', 'finite saved-source watches with meaningful-change history, limits and durable stop controls', 'persistent incremental media review with cited decisions, checkpoints and cultivation selection', 'captured NotebookLM/Antigravity source reading, exact citations and shared mining/Lore/context continuation', 'exact native media selection, saved original/catalog/index readback and cycle/context linkage', 'native media observation search, exact provenance, review history and evidence-to-mining continuation', 'cited agent-assisted mining candidates with immutable output, attributed reviews and Lore/Card continuation', 'explicit finite native Codex capture and reading-edition publication with preserved cursors, exact owner readback and one shared managed execution handle', 'unified saved/native discovery, concept membership, declared metadata facets, typed dates and frozen selections', 'bounded native snapshots', 'restriction visibility and durable impact telemetry', 'observed-change lineage, review propagation and exact historical editions', 'owner Ledger search/reader', 'native Volume Library and source tracing', 'native semantic hierarchy and unique source coverage', 'layered story graph, routed knowledge gaps and frozen research briefs', 'finite agent-assisted research, retained external citations, checkpoints and cited dossiers', 'scoped Second Brain delivery with exact readback and visible reconciliation', 'atomic native board proposal delivery with exact conflict and receipt checks', 'dimensioned Truth projection and review overlays', 'versioned authored records', 'cited intentions and history comparisons', 'native board diagnostics and typed priority proposals', 'source-linked narrative hierarchy', 'maintained Narrative proposals and dated review snapshots in Lore/Card cycles', '500-word synopsis validation', 'six-field Card designs', 'paged Card queue with literal search, state/model/run/set filters and stable receipt-aware ordering', 'explicit design-only native Card origin creation with exact readback and durable queue linkage', 'saved owner artwork gallery with exact digest reads and native model/custody receipts', 'native Hell Week design review with preserved owner output and six-field adaptation', 'immutable Card sets', 'frozen model/settings/subset comparison and attributed output reviews', 'selected Builder batches and cooperative native pause with separate readback', 'explicit bounded native artwork execution with durable per-request permits and responsive HTTP', 'exact illustration queue with Builder design intake and dated owner receipts', 'context preparation', 'explicit coordinated native capture/media execution with durable action intent, single-cycle ownership and parent stop controls', 'finite cycle composition with atomic authored outputs, queue preparation and handoff', 'exact owner outcome linkage with dated cycle observations and receipt completion criteria'],
                'not_qualified': ['live all-source capture coverage', 'live paid execution through Dreamer; synthetic integration qualified', 'automatic research', 'whole-library media backup/index coverage', 'canon/Overwind delivery', 'recurring operation'],
                'startup': 'passive', 'record_owner': 'Dreamer records; source reads query-only; explicit knowledge delivery uses the Second Brain owner CLI'}

    def source_coverage(self):
        from .coverage import inventory
        return inventory(self)

    def overview(self):
        with self.store.connect() as db:
            sources = [unpack(r) for r in db.execute('SELECT * FROM sources ORDER BY id')]
            counts = {r[0]: r[1] for r in db.execute('SELECT r.kind,count(*) FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision GROUP BY r.kind')}
            runs = [self.run_summary(db,unpack(r)) for r in db.execute('SELECT * FROM runs ORDER BY updated_at DESC LIMIT 10')]
            from .lineage import attach
            attach(self,db,runs,'run')
            queue = {r[0]: r[1] for r in db.execute('SELECT state,count(*) FROM queue GROUP BY state')}
            last = db.execute('SELECT at FROM events ORDER BY seq DESC LIMIT 1').fetchone()
            storage = self.store.storage_budget(db)
        for source in sources:
            source['body'].pop('record_ids', None)
        from .narrative import current
        narrative_current=current(self)
        from .dashboard import project
        dashboard=project(self,counts,sources,runs)
        return {'owner': 'hapa-dreamer', 'observed_at': now(), 'sources': sources, 'record_counts': counts,
                'dashboard': dashboard,
                'runs': runs, 'card_queue': queue, 'last_durable_advance': last[0] if last else None,
                'synopsis': narrative_current['items'], 'synopsis_state':{k:v for k,v in narrative_current.items() if k!='items'}, 'capabilities': self.capabilities(),
                'limits': storage,
                'note': 'Saved source observations retain their own dates; opening this view starts no work.'}

    def refresh(self, selected, request_key):
        if not isinstance(request_key, str) or not 8 <= len(request_key) <= 200:
            raise Refusal('request_key_required', 'Use a stable request key of 8–200 characters.', 400)
        if not isinstance(selected, list) or not selected or len(selected) > 16 or any(not isinstance(s, str) for s in selected) or len(set(selected)) != len(selected):
            raise Refusal('selection_limit', 'Choose 1–16 distinct registered sources.', 400)
        if any(s not in self.sources.config for s in selected):
            raise Refusal('unknown_source', 'Every selected source must be registered before refresh.', 404)
        outcomes = []
        for source_id in selected:
            if source_id not in self.sources.config:
                raise Refusal('unknown_source', 'Source is not registered.', 404)
            try:
                snap = self.sources.inspect(source_id)
                records = snap.pop('records')
                for index in range(0, len(records), 12):
                    batch = records[index:index+12]
                    def save_batch(db, batch=batch):
                        for ev in batch:
                            db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                                       tuple(encoded(ev[k]) if k == 'locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
                        return {'ok': True, 'saved': len(batch)}
                    self.store.mutation('snapshot:' + digest([source_id, snap['watermark'], index]), {'source':source_id,'watermark':snap['watermark'],'batch':index}, save_batch)
                snap['body']['record_ids'] = [r['id'] for r in records]
                def publish(db):
                    previous=unpack(db.execute('SELECT * FROM sources WHERE id=?',(source_id,)).fetchone())
                    changed=previous is None or previous['watermark']!=snap['watermark']
                    previous_body=previous['body'] if previous else {}
                    snap['body']['maintenance']={'last_checked_at':snap['observed_at'],'last_good_read_at':snap['observed_at'],
                        'content_change_observed_at':snap['observed_at'] if changed else previous_body.get('maintenance',{}).get('content_change_observed_at'),
                        'stale_since':None,'changed_on_last_check':changed}
                    db.execute('INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?)', (source_id, snap['kind'], 'available', snap['watermark'], snap['observed_at'], encoded(snap['body'])))
                    self.store.event(db, 'source.snapshot', {'source': source_id, 'watermark': snap['watermark'], 'previous_watermark':previous['watermark'] if previous else None, 'changed':changed, 'checked_at':snap['observed_at'], 'source_observed_at':snap['body'].get('observed_at') or snap['body'].get('generated_at'), 'records': len(records)}, 'source:' + digest([request_key,source_id,snap['watermark']]))
                    return {'ok':True,'source':source_id,'records':len(records),'watermark':snap['watermark']}
                outcome = self.store.mutation('source:' + digest([request_key,source_id,snap['watermark']]), {'source':source_id,'watermark':snap['watermark']}, publish)
                outcomes.append(outcome)
            except (OSError, ValueError, sqlite3.Error, Refusal) as exc:
                error = exc.code if isinstance(exc, Refusal) else type(exc).__name__
                def failed(db):
                    old = db.execute('SELECT body,watermark,status,observed_at FROM sources WHERE id=?',(source_id,)).fetchone()
                    body = json.loads(old['body']) if old else {}
                    had_good=old is not None and old['watermark'] is not None
                    failed_at=now();prior=body.get('maintenance',{})
                    body['maintenance']={**prior,'last_checked_at':failed_at,'last_good_read_at':prior.get('last_good_read_at') or (old['observed_at'] if old and old['status']=='available' else None),
                        'stale_since':prior.get('stale_since') or failed_at,'changed_on_last_check':None}
                    body['last_error'] = error; body['failed_refresh_at'] = failed_at
                    self.store.event(db,'source.refresh_failed',{'source':source_id,'watermark':old['watermark'] if old else None,'error':error,'retained_last_good':had_good,'checked_at':failed_at},request_key+':failure:'+source_id)
                    db.execute('INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?)',(source_id,self.sources.config[source_id]['kind'],'stale' if had_good else 'unavailable',old['watermark'] if old else None,now(),encoded(body)))
                    return {'ok':False,'source':source_id,'error':error,'retained_last_good':had_good}
                outcomes.append(self.store.mutation(request_key+':failure:'+source_id, {'source':source_id,'error':error}, failed))
        from .visibility import observe,reason
        try:audit=observe(self,request_key+':visibility')
        except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:audit={'state':'not_recorded',**reason(exc)}
        return {'ok': all(x['ok'] for x in outcomes), 'results': outcomes, 'visibility_observation':audit,'scope': 'explicit source projection refresh; no native writes or workers'}

    def evidence(self, query='', kind='', source='', after=0, limit=40):
        if limit < 1 or limit > 100 or after < 0 or len(query) > 300:
            raise Refusal('query_limit', 'Invalid query bounds.', 400)
        with self.store.connect() as db:
            current = set()
            for row in db.execute('SELECT body FROM sources'):
                current.update(json.loads(row[0]).get('record_ids', []))
            where = ['rowid>?']; args = [after]
            if kind: where.append('kind=?'); args.append(kind)
            if source: where.append('source_id=?'); args.append(source)
            if query:
                where.append("(title LIKE ? ESCAPE '\\' OR excerpt LIKE ? ESCAPE '\\')")
                value = '%' + query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_') + '%'; args += [value,value]
            # Bounded local projection. Stale revisions remain detail-addressable, not mixed into latest results.
            rows = list(db.execute('SELECT rowid,* FROM evidence WHERE '+' AND '.join(where)+' ORDER BY rowid LIMIT 501',args))
            items=[];excluded=[];older=0;cursor=after;examined=0
            for row in rows[:500]:
                cursor=row['rowid'];examined+=1
                if row['id'] in current or row['kind'] in {'turn_message','library_volume','semantic_node','native_card','media_observation','media_edition','secondbrain_message','apple_note','external_research'}:
                    try:self.check_evidence(unpack(row))
                    except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                        from .visibility import reason
                        excluded.append({'id':row['id'],**reason(exc)});continue
                    items.append(unpack(row))
                    if len(items)>=limit:break
                else:older+=1
        more=any(r['rowid']>cursor for r in rows)
        return {'items':items,'next_cursor':cursor if more else None,'mode':'literal local projection','sort':'stable saved row order','scope':'current selected source snapshots; unavailable owners remain coverage gaps',
            'visibility':{'examined':examined,'excluded':excluded,'excluded_count':len(excluded),'older_snapshot_observations_omitted':older,'audit_route':'/v1/dreamer/visibility','scope':'counts for this inspected page only; filters and uninspected pages are not restrictions'}}

    def evidence_detail(self, evidence_id):
        with self.store.connect() as db:
            ev=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(evidence_id,)).fetchone())
        if not ev:raise Refusal('not_found','Evidence is unavailable.',404)
        self.check_evidence(ev)
        ev['expansion']='saved bounded observation; use native source for full context'
        return ev

    def check_evidence(self,ev):
        if not ev or ev['restricted']:raise Refusal('source_restricted','Source access was withdrawn.',403)
        if ev['kind']=='native_card':
            from .native_cards import config
            c,_=config(self.sources)
            if c['path']!=ev['locator']['path']:raise Refusal('native_source_changed','The registered native owner differs from this pinned source.')
        if ev['kind']=='semantic_node':
            from .semantic import resolve
            cfg=self.sources.config.get(ev['source_id'],{})
            if str(Path(cfg.get('path','')).resolve())!=ev['locator']['path']:raise Refusal('source_route_changed','The registered semantic source differs from this citation.')
            native=resolve(self.sources,ev['source_id'],ev['locator']['pointer'])
            if native['citation_digest']!=ev['locator']['content_digest']:
                raise Refusal('source_restricted' if native['node']['visibility']['masked_fragments'] else 'source_revision_changed','The current safe native summary differs from this pinned projection; inspect its explicit visibility notices.')
            return {'visibility':native['node']['visibility']}
        if ev['kind']=='library_volume':
            from .library import read
            loc=ev['locator'];native=read(self.sources,ev['source_id'],loc['edition_ref'])
            if digest(native['edition'])!=loc['content_digest']:raise Refusal('source_revision_changed','Pinned native Volume content changed.')

    def pin_semantic(self,payload,key):
        from .semantic import resolve
        from .sources import evidence
        source=required_text(payload,'source_id',160);ref=required_text(payload,'pointer',200)
        native=resolve(self.sources,source,ref);body=encoded(native['citation'])
        if len(body)>12000:raise Refusal('source_limit','Selected summary exceeds the citation budget; cite its original messages instead.',413)
        ev=evidence(source,ref,native['node']['name'],'semantic_node',body,{'kind':'native_semantic_summary','pointer':ref,
            'path':str(Path(self.sources.config[source]['path']).resolve()),'content_digest':native['citation_digest'],'policy_sha256_at_pin':native['policy_sha256']},native['edition']['recorded_at'],'unreviewed_native_interpretation')
        def pin(db):
            db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
            self.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':source,'native_id':ref},key)
            return {'ok':True,'id':ev['id'],'scope':'bounded native summary projection, with visible field masking and exact source pointers; not factual acceptance'}
        return self.store.mutation(key,payload,pin)

    def pin_volume(self,payload,key):
        from .library import read
        from .sources import evidence
        source=required_text(payload,'source_id',160);ref=required_text(payload,'edition_ref',200)
        native=read(self.sources,source,ref);v=native['edition'];body=encoded(v)
        if len(body)>12000:raise Refusal('source_limit','This whole Volume exceeds the pin budget; cite its selected original messages instead.',413)
        ev=evidence(source,ref,v['title'],'library_volume',body,{'kind':'native_volume','edition_ref':ref,'batch_id':native['batch_id'],
            'content_digest':digest(v),'result_ref':native['result_ref'],'packet_sha256':native['packet_sha256'],'provenance':native['provenance']},native['recorded_at'],'unreviewed_native_synthesis')
        def pin(db):
            db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
            self.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':source,'native_id':ref},key)
            return {'ok':True,'id':ev['id'],'scope':'bounded native synthesis citation; not factual acceptance or custody transfer'}
        return self.store.mutation(key,payload,pin)

    def expand_evidence(self,evidence_id,offset=0,limit=12000):
        from .reading import expand
        return expand(self.sources,self.evidence_detail(evidence_id),offset,limit)

    def pin_media(self,payload,key):
        from .media import pin
        return pin(self,payload,key)

    def pin_message(self,payload,key):
        if payload.get('source_id')=='apple-notes':
            from .apple_notes import pin
            return pin(self,payload,key)
        source_id=required_text(payload,'source_id',160);native_id=required_text(payload,'native_id',200)
        from .reading import message as read_message
        from .sources import evidence
        from .attribution import citation_scope
        def pin(db):
            offset=payload.get('offset',0);limit=payload.get('limit',12000)
            message=read_message(self.sources,source_id,native_id,offset,limit,payload.get('conversation',''),payload.get('edition',''))
            passage=message['text']
            if not passage:raise Refusal('empty_passage','Select a nonempty message page.',400)
            if payload.get('native_digest') and payload['native_digest']!=message['native_digest']:
                raise Refusal('source_revision_changed','The inspected native passage or attribution changed before saving; inspect it again.')
            loc={'kind':'ledger_message','path':str(Path(self.sources.config[source_id]['path']).resolve(strict=True)),
                 'message_id':native_id,'source_id':source_id,'role':message['role'],'actor':message['actor'],
                 'model':message['model'],'attribution':message['attribution'],'attribution_profile':message['attribution_profile'],
                 'selector':{'start':offset,'end':offset+len(passage),'limit':limit,'unit':'unicode_codepoints'},
                 'truncated':offset>0 or offset+len(passage)<message['characters'],'placement':message['selected_placement'],
                 'native_evidence':message['evidence'],'native_digest':message['native_digest'],
                 'citation_scope':citation_scope(source_id,native_id,offset,limit,message['selected_placement'])}
            ev=evidence(source_id,native_id,message['title'] or 'Native message','turn_message',passage,loc,message['source_time'],'native_message_observation')
            db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
            self.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':source_id,'native_id':native_id},key)
            return {'ok':True,'id':ev['id'],'scope':'selected bounded native message and provenance; no corpus import'}
        return self.store.mutation(key,payload,pin)

    def permitted_record(self,db, record_id, revision, seen=None):
        """Check the complete pinned membership path, including old editions."""
        seen=set() if seen is None else seen
        pair=(record_id,revision)
        if pair in seen:return
        if len(seen)>=1024:raise Refusal('lineage_limit','Split this collection before expanding its lineage.')
        seen.add(pair)
        row=db.execute('SELECT source_refs,body,kind FROM records WHERE id=? AND revision=?',pair).fetchone()
        if not row:raise Refusal('not_found','Pinned record edition is unavailable.',404)
        for ref in json.loads(row['source_refs']):
            self.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone()))
        body=json.loads(row['body'])
        if row['kind'] in {'story_frame','gap','research_brief'} and body.get('schema'):
            from .story import check_targets
            check_targets(self,db,body,json.loads(row['source_refs']))
        if body.get('schema') in {'hapa.dreamer.narrative.v1','hapa.dreamer.card-design.v1','hapa.dreamer.lore-card-set.v1'}:
            for linked in body.get('targets',[]):
                self.permitted_record(db,linked['id'],linked['revision'],seen)
        if body.get('mining_review'):
            linked = body['mining_review']
            self.permitted_record(db, linked['id'], linked['revision'], seen)
        if body.get('schema') == 'hapa.dreamer.mining.v1':
            for candidate in body['candidates']:
                for linked in candidate.get('related_records', []):
                    self.permitted_record(db, linked['id'], linked['revision'], seen)
        if body.get('schema') in {'hapa.dreamer.cycle-context.v1','hapa.dreamer.cycle-context-part.v1'}:
            for linked in body.get('targets',[]):
                if linked.get('kind')=='run':
                    from .cycle_owners import linked_run
                    linked_run(self,db,linked)
                elif linked.get('kind')=='record':self.permitted_record(db,linked['id'],linked['revision'],seen)
            for linked in body.get('outputs',[])+body.get('goals',[]):
                self.permitted_record(db,linked['id'],linked['revision'],seen)
        for member in body.get('members',[])+(body.get('objectives',[]) if row['kind'] in {'history_review','board_proposal'} else []):
            self.permitted_record(db,member['id'],member['revision'],seen)

    def records(self, kind='', query='', limit=50):
        if limit<1 or limit>100:raise Refusal('query_limit','Use 1–100 results.',400)
        with self.store.connect() as db:
            clauses=[];args=[]
            if kind:clauses.append('r.kind=?');args.append(kind)
            if query:clauses.append('r.title LIKE ?');args.append('%'+query[:300]+'%')
            rows=db.execute('SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY r.at DESC LIMIT ?',args+[limit])
            items=[unpack(r) for r in rows]
            for item in items:
                unavailable=[]
                for ref in item['source_refs']:
                    e=db.execute('SELECT restricted FROM evidence WHERE id=?',(ref,)).fetchone()
                    if not e or e[0]:unavailable.append(ref)
                try:self.permitted_record(db,item['id'],item['revision'])
                except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
                    from .visibility import reason
                    item['visibility']={'rule':'inherited_record_guard',**reason(exc),'audit_route':'/v1/dreamer/visibility'}
                    unavailable.append(item['visibility']['code'])
                item['restricted_sources']=unavailable
                if unavailable:
                    item['title']='Restricted authored record' if item.get('visibility',{}).get('category','restriction')=='restriction' else 'Unavailable authored record'
                    item['body']={'withheld':item.get('visibility',{}).get('reason','Source restricted; inspect the owner policy.')}
            from .lineage import attach
            attach(self,db,items,'record')
        return {'items':items,'scope':'latest authored revisions; prior editions retained','visibility':{'excluded_count':sum(bool(i['restricted_sources']) for i in items),'audit_route':'/v1/dreamer/visibility','scope':'displayed page; prior editions remain separately readable'}}

    def record(self, record_id, revision=None):
        with self.store.connect() as db:
            if revision is None:
                head=db.execute('SELECT revision FROM heads WHERE id=?',(record_id,)).fetchone()
                if not head:raise Refusal('not_found','Record is unavailable.',404)
                revision=head[0]
            row=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(record_id,revision)).fetchone())
            if not row:raise Refusal('not_found','Edition is unavailable.',404)
            self.permitted_record(db,record_id,revision)
            if row['kind']=='research_brief':
                linked=db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')='research' AND json_extract(manifest,'$.brief.id')=? AND json_extract(manifest,'$.brief.revision')=?",(record_id,revision)).fetchone()
                row['research_run']=self.run_summary(db,unpack(linked)) if linked else None
            if row['kind']=='research':
                linked=db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')='knowledge_delivery' AND json_extract(manifest,'$.record.id')=? AND json_extract(manifest,'$.record.revision')=?",(record_id,revision)).fetchone()
                row['knowledge_delivery']=self.run_summary(db,unpack(linked)) if linked else None
            row['citations']=[]
            for ref in row['source_refs']:
                ev=db.execute('SELECT id,title,source_id,kind,revision,restricted FROM evidence WHERE id=?',(ref,)).fetchone()
                if not ev or ev['restricted']:raise Refusal('source_restricted','A cited source is unavailable or restricted.',403)
                # permitted_record above checks inherited/native access before any
                # metadata is returned. Preserve exact citation order and editions.
                row['citations'].append({k:ev[k] for k in ['id','title','source_id','kind','revision']})
            if row['kind']=='history_review':
                row['objective_states']=[]
                for objective in row['body'].get('objectives',[]):
                    current=db.execute('SELECT r.revision,r.body FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.id=?',(objective['id'],)).fetchone()
                    pinned=db.execute('SELECT title FROM records WHERE id=? AND revision=?',(objective['id'],objective['revision'])).fetchone()
                    state={'id':objective['id'],'pinned_title':pinned['title'],'pinned_revision':objective['revision'],'current_revision':current['revision'] if current else None,'applicability':'same_edition' if current and current['revision']==objective['revision'] else 'newer_intention_requires_review'}
                    try:
                        if current:self.permitted_record(db,objective['id'],current['revision'])
                        state['current_status']=json.loads(current['body']).get('status') if current else 'unavailable'
                    except Refusal:
                        state['current_status']='restricted';state['current_revision']=None
                    row['objective_states'].append(state)
            if row['kind']=='board_proposal':
                linked=db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')='board_delivery' AND json_extract(manifest,'$.record.id')=? AND json_extract(manifest,'$.record.revision')=?",(record_id,revision)).fetchone()
                row['board_delivery']=self.run_summary(db,unpack(linked)) if linked else None
            if row['kind'] in {'narrative_entry','chapter','book','volume','synopsis'}:
                from .narrative import reviews,disposition
                row['curation']=disposition(reviews(db),row['id'],row['revision'])
            from .lineage import attach
            attach(self,db,[row],'record')
            row['history']=[dict(r) for r in db.execute('SELECT revision,at,digest FROM records WHERE id=? ORDER BY revision',(record_id,))]
        if row['kind']=='card_candidate':
            from .native_cards import candidate_detail
            candidate_detail(self,row)
        return row

    def save_record(self, payload, key, *, _db=None):
        kind=payload.get('kind'); title=required_text(payload,'title',500); body=payload.get('body'); refs=payload.get('source_refs',[])
        if kind not in KINDS or not isinstance(body,dict):raise Refusal('invalid_record','Unknown kind or invalid body.',400)
        # A cycle report aggregates many admitted batches. Keep their complete
        # evidence links; the single authored-batch ceiling is not a cycle cap.
        ref_limit=1024 if kind=='context' and body.get('schema') in {'hapa.dreamer.cycle-context.v1','hapa.dreamer.cycle-context-part.v1'} else 64
        narrative_collection=kind in {'chapter','book','volume'} and body.get('schema')=='hapa.dreamer.narrative.v1'
        if not isinstance(refs,list) or (not narrative_collection and len(refs)>ref_limit) or any(not isinstance(x,str) for x in refs):raise Refusal('invalid_sources','Use at most '+str(ref_limit)+' exact evidence IDs per new input.',400)
        if _db is None and (kind in {'card_candidate','card_comparison_review'} or body.get('schema')=='hapa.dreamer.native-card-design.v1' or body.get('native_projection')):
            raise Refusal('native_review_route','Use the native Card review route to retain exact provenance.',400)
        rid=payload.get('id') or 'record:'+digest([key,kind])[:24]
        if not re.fullmatch(r'[A-Za-z0-9:_-]{1,160}',rid):raise Refusal('invalid_id','Invalid record ID.',400)
        def save(db):
            for ref in refs:
                self.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?',(ref,)).fetchone()))
            if kind in {'narrative_entry','synopsis','card_design','research','finding'} and not refs:
                raise Refusal('evidence_required','This record needs exact supporting evidence.',400)
            head=db.execute('SELECT revision FROM heads WHERE id=?',(rid,)).fetchone();expected=payload.get('expected_revision',0)
            if (head[0] if head else 0)!=expected:raise Refusal('stale_revision','Read the current revision before changing it.')
            if head:
                old=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(rid,head[0])).fetchone()
                if old['kind']!=kind:raise Refusal('record_kind_changed','A record identity cannot change its kind.',400)
                if kind=='truth_review' and any(json.loads(old['body']).get(k)!=body.get(k) for k in ['entity_id','evidence_id','dimension']):
                    raise Refusal('review_target_changed','A review edition retains its exact target; create a separate review for another target.',400)
            if narrative_collection:
                retained=set(json.loads(old['source_refs'])) if head else set()
                if len(set(refs)-retained)>64:raise Refusal('invalid_sources','A narrative amendment may add at most64 new exact citations; retained citations do not consume this batch allowance.',400)
            if head and json.loads(old['body']).get('mining_review'):
                prior_body = json.loads(old['body'])
                for field in ['mining_review', 'mining_concepts']:
                    if body.get(field) != prior_body.get(field):
                        raise Refusal('mining_lineage_required', 'A later Lore edition retains its originating mined review and concept references.', 400)
            if head and json.loads(old['body']).get('schema')=='hapa.dreamer.narrative.v1' and body.get('schema')!='hapa.dreamer.narrative.v1':
                raise Refusal('narrative_schema_required','Keep the typed narrative contract on subsequent editions.',400)
            if head and json.loads(old['body']).get('schema') in {'hapa.dreamer.card-design.v1','hapa.dreamer.lore-card-set.v1','hapa.dreamer.native-card-design.v1'} and body.get('schema')!=json.loads(old['body'])['schema']:
                raise Refusal('card_schema_required','Keep the Card lineage contract on subsequent editions.',400)
            old_schema = json.loads(old['body']).get('schema') if head else None
            if old_schema == 'hapa.dreamer.cycle-context-part.v1' or body.get('schema') == 'hapa.dreamer.cycle-context-part.v1':
                from .cycle_context_parts import validate as validate_part
                validate_part(kind, body, unpack(old) if head else None, _db is not None)
            if old_schema == 'hapa.dreamer.cycle-context.v1' or body.get('schema') == 'hapa.dreamer.cycle-context.v1':
                from .cycle_briefing import validate
                validate(self, db, kind, body, refs, unpack(old) if head else None, _db is not None)
            if old_schema == 'hapa.dreamer.mining.v1' and body.get('schema') != old_schema:
                raise Refusal('mining_schema_required', 'Keep the mining lineage contract on later editions.', 400)
            if body.get('schema') == 'hapa.dreamer.mining.v1':
                if kind != 'finding' or (not head and _db is None):
                    raise Refusal('mining_cycle_route', 'Produce mining findings through their cycle; append reviews through records.', 400)
                from .mining import validate
                validate(self, db, body, refs, json.loads(old['body']) if head else None)
            if kind in {'narrative_entry','chapter','book','volume','synopsis'} and body.get('schema')=='hapa.dreamer.narrative.v1':
                from .narrative import validate
                validate(self,db,kind,body,refs,unpack(old) if head else None)
            if kind=='research' and body.get('schema')=='hapa.dreamer.research-dossier.v1':
                raise Refusal('research_owner_route','Use research finalization to commit a dossier and its run atomically.',400)
            if kind in {'story_frame','gap','research_brief'}:
                from .story import validate
                validate(self,db,kind,body,refs,json.loads(old['body']) if head else None)
            if kind=='discussion_link':
                from .discussions import validate
                validate(self,db,body,refs,json.loads(old['body']) if head else None)
            if kind in {'goal','history_review'}:
                from .intentions import validate
                validate(self,db,kind,body,refs,json.loads(old['body']) if head else None)
            if kind=='board_proposal':
                from .work import validate
                validate(self,db,body,refs,json.loads(old['body']) if head else None)
            if kind=='truth_review':
                from .truth import validate_review
                validate_review(self,db,body,refs)
            if kind=='synopsis':
                text=required_text(body,'text',12000);count=len(text.split())
                if count>500:raise Refusal('synopsis_too_long','Synopsis exceeds 500 rendered whitespace-delimited words.',400)
                body['word_count']=count;body['counter']='unicode-whitespace-v1'
            if kind=='narrative_entry':
                required_text(body,'text')
                if body.get('layer') not in LAYERS:raise Refusal('invalid_layer','Choose factual, interpretive or lore.',400)
            if kind in {'chapter','book','volume','card_set'}:
                if kind=='card_set' and body.get('schema')=='hapa.dreamer.lore-card-set.v1':
                    from .cycle import record_ref
                    if not isinstance(body.get('targets'),list) or len(body['targets'])!=1:raise Refusal('lore_required','A co-produced set needs its exact Lore edition.',400)
                    record_ref(self,db,body['targets'][0],{'narrative_entry'})
                    required_text(body,'actor',200)
                member_kind={'chapter':'narrative_entry','book':'chapter','volume':'book','card_set':'card_design'}[kind]
                members=body.get('members')
                if not isinstance(members,list) or not members or (not narrative_collection and len(members)>128):raise Refusal('invalid_members','Choose pinned members; Card sets support1–128.',400)
                seen=set()
                for member in members:
                    if not isinstance(member,dict):raise Refusal('invalid_members','Members require ID and exact revision.',400)
                    required_text(member,'id',160)
                    if type(member.get('revision')) is not int or member['revision']<1:raise Refusal('invalid_members','Members require a positive exact revision.',400)
                    pair=(member.get('id'),member.get('revision'))
                    if pair in seen:raise Refusal('duplicate_member','A member occurs twice in this ordered set.',400)
                    seen.add(pair)
                    row=db.execute('SELECT kind FROM records WHERE id=? AND revision=?',pair).fetchone()
                    if not row or row[0]!=member_kind:raise Refusal('invalid_member_kind','Member must be a pinned '+member_kind+'.',400)
                    self.permitted_record(db,*pair)
            if kind=='card_design':
                if body.get('schema')=='hapa.dreamer.card-design.v1':
                    from .cultivation import validate_design
                    validate_design(self,db,body,rid,json.loads(old['body']) if head else None)
                for field in ['name','description','flavor_text','image_prompt']:required_text(body,field)
                abilities=body.get('abilities');parameters=body.get('parameters')
                if not isinstance(abilities,list) or len(abilities)>32:raise Refusal('invalid_abilities','Use a structured abilities list.',400)
                for ability in abilities:
                    if not isinstance(ability,dict):raise Refusal('invalid_ability','Abilities must be structured.',400)
                    for field in ['name','purpose','trigger','effect','limits','implementation_status']:required_text(ability,field,2000)
                if not isinstance(parameters,list) or len(parameters)>64:raise Refusal('invalid_parameters','Use a typed parameters list.',400)
                if not parameters:required_text(body,'no_parameters_reason',1000)
                for parameter in parameters:
                    if not isinstance(parameter,dict) or not all(k in parameter for k in ['name','type','value','domain','constraints','purpose']):raise Refusal('invalid_parameter','Each parameter needs name/type/value/domain/constraints/purpose.',400)
                    for field in ['name','domain','constraints','purpose']:required_text(parameter,field,2000)
                    value=parameter['value'];ptype=parameter['type']
                    valid=(ptype=='string' and isinstance(value,str)) or (ptype=='boolean' and isinstance(value,bool)) or (ptype=='integer' and type(value) is int) or (ptype=='number' and type(value) in {int,float} and __import__('math').isfinite(value))
                    if not valid:raise Refusal('invalid_parameter_type','Parameter value must match string, boolean, integer or finite number.',400)
                body['custody']='design_candidate';body['acknowledgement']='not_delivered';body['canon']='not_promoted'
            if kind=='watch':
                body['enabled']=False;body['execution']='proposal_only'
            if kind == 'narrative_entry' and body.get('mining_review'):
                from .cycle import record_ref
                mining_ref = record_ref(self, db, body['mining_review'], {'finding'})
                targets = body.get('targets', [])
                body['targets'] = [t for t in targets if t.get('id') != mining_ref['id']] + [{**mining_ref, 'kind':'record'}]
            if narrative_collection and len(encoded({'body':body,'source_refs':refs}).encode())>128*1024:
                raise Refusal('narrative_edition_size','This edition exceeds128 KiB. Organize its complete content into linked Chapters/Books; prior editions remain intact.',413)
            revision=(head[0] if head else 0)+1;at=now();dh=digest({'kind':kind,'title':title,'body':body,'source_refs':refs})
            db.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)',(rid,revision,kind,title,encoded(body),encoded(refs),at,dh))
            db.execute('INSERT OR REPLACE INTO heads VALUES(?,?)',(rid,revision))
            self.store.event(db,'record.saved',{'id':rid,'revision':revision,'digest':dh,'kind':kind},key)
            return {'ok':True,'id':rid,'revision':revision,'kind':kind,'digest':dh}
        # Validation enriches a private copy, leaving idempotency input unchanged.
        payload=json.loads(encoded(payload));body=payload['body'];original=json.loads(encoded(payload))
        return save(_db) if _db is not None else self.store.mutation(key,original,save)

    def prepare_card_run(self,payload,key, *, _db=None):
        set_id=required_text(payload,'set_id',160);model=required_text(payload,'model',200)
        def prepare(db):
            row=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(set_id,payload.get('set_revision'))).fetchone()
            if not row or row['kind']!='card_set':raise Refusal('invalid_set','Select an exact saved Card set revision.',400)
            self.permitted_record(db,set_id,payload.get('set_revision'))
            parent=payload.get('parent_run')
            if parent:
                prior=db.execute('SELECT manifest FROM runs WHERE id=?',(parent,)).fetchone()
                manifest=json.loads(prior[0]) if prior else {}
                if manifest.get('kind')!='illustration':raise Refusal('invalid_parent','Select a saved illustration parent.',400)
                self.permitted_record(db,manifest['set_id'],manifest['set_revision'])
                parent_manifest=manifest
            if not isinstance(payload.get('settings',{}),dict):raise Refusal('invalid_settings','Model settings must be a structured object.',400)
            members=json.loads(row['body'])['members'];run_id='art:'+digest([key,set_id])[:24]
            selected=payload.get('member_ids')
            if parent and selected is None and (set_id,payload['set_revision'])==(parent_manifest['set_id'],parent_manifest['set_revision']):selected=[m['id'] for m in parent_manifest['members']]
            if selected is not None:
                if not isinstance(selected,list) or not selected or any(not isinstance(x,str) for x in selected) or len(selected)!=len(set(selected)) or not set(selected)<=set(m['id'] for m in members):raise Refusal('invalid_subset','Choose 1–128 unique members from this exact set.',400)
                members=[m for m in members if m['id'] in selected]
            frozen=[]
            for member in members:
                design=db.execute('SELECT * FROM records WHERE id=? AND revision=?',(member['id'],member['revision'])).fetchone()
                b=json.loads(design['body'])
                frozen.append({**member,'design_digest':design['digest'],'prompt_digest':digest(b['image_prompt']),'prompt':b['image_prompt'],'name':b['name']})
            manifest={'kind':'illustration','set_id':set_id,'set_revision':payload['set_revision'],'model':model,'settings':payload.get('settings',{}),'members':frozen,'parent_run':parent,'dispatch':'not_implemented_no_spend','scope':'design-only prepared run'}
            if parent:
                from .comparison import validate_branch
                manifest['comparison']=validate_branch(parent_manifest,manifest,payload.get('branch_reason'))
            if len(encoded(manifest).encode())>256*1024:raise Refusal('run_manifest_limit','This frozen run exceeds 256 KiB. Select a smaller explicit subset.',413)
            at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(run_id,'prepared',payload.get('purpose','Illustrate saved Card designs'),encoded(manifest),at,at,'Native model dispatch requires qualified owner adapter'))
            for member in frozen:
                qid=run_id+':'+member['id'];db.execute('INSERT INTO queue VALUES(?,?,?,?,?,?,?)',(qid,set_id,run_id,'needs_design_review',1,encoded(member),at))
            self.store.event(db,'card_run.prepared',{'run_id':run_id,'set_id':set_id,'members':len(frozen),'parent_run':parent},key)
            return {'ok':True,'run_id':run_id,'members':len(frozen),'state':'prepared','dispatch':'none'}
        return prepare(_db) if _db is not None else self.store.mutation(key,payload,prepare)

    def queue(self, **query):
        from .card_queue import browse
        return browse(self, **query)

    def runs(self, after=0, limit=30, kind=""):
        if kind not in {'','watch'}:raise Refusal('invalid_run_filter','Supported optional filter is watch.',400)
        if not 1<=limit<=100 or after<0:raise Refusal('query_limit','Invalid run-history bounds.',400)
        with self.store.connect() as db:
            rows=list(db.execute("SELECT rowid,* FROM runs WHERE rowid>? AND (?='' OR json_extract(manifest,'$.kind')=?) ORDER BY rowid LIMIT ?",(after,kind,kind,limit+1)))
            items=[self.run_summary(db,unpack(row)) for row in rows[:limit]]
            from .lineage import attach
            attach(self,db,items,'run')
        return {'items':items,'next_cursor':items[-1]['rowid'] if len(rows)>limit else None}

    def run_summary(self,db,item):
        item['kind']=item['manifest'].get('kind')
        if item['kind']=='media_ingest':
            from .media_ingest import describe
            item['units']=[unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=?',(item['id'],))];describe(item);item.pop('units')
        if item['kind']=='media_review':
            from .media_review import describe,units,permission
            item['units']=units(db,item['id']);describe(item);item.pop('units')
            try:permission(self,item['manifest'],db,item['id'])
            except Refusal as exc:item['media_review_progress']['route_error']=str(exc)
        if item['kind']=='media_delivery':
            from .media_delivery import describe
            item['units']=[unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=?',(item['id'],))];describe(item);item.pop('units')
        self.run_state(item)
        if item['manifest'].get('kind')=='research':
            from .research import permission,describe,units
            item['units']=units(db,item['id']);describe(item)
            try:permission(self,db,item['manifest'],item['units'])
            except Refusal as exc:
                from .visibility import reason
                item['purpose']='Research with unavailable source details'
                item['stop_reason']=None
                item['visibility']={**reason(exc),'rule':'research_source_guard','audit_route':'/v1/dreamer/visibility'}
            item.pop('units')
        if item['manifest'].get('kind') in {'knowledge_delivery','knowledge_withdrawal','board_delivery','card_owner_delivery'}:
            if item['manifest']['kind']=='knowledge_withdrawal':
                from .knowledge_withdrawal import permission,describe
            elif item['manifest']['kind']=='card_owner_delivery':
                from .card_owner import permission,describe
            elif item['manifest']['kind']=='board_delivery':
                from .board_delivery import permission,describe
            else:
                from .knowledge import permission,describe
            item['units']=[unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=?',(item['id'],))];describe(item)
            if item['manifest']['kind']=='card_owner_delivery':
                execution=item['units'][0]['result'].get('execution')
                if execution:item['artwork_execution']={'state':execution['state'],'image_limit':execution['image_limit'],'permits_consumed':len(execution['permits']),'deadline':execution['deadline']}
            try:permission(self,db,item['manifest'])
            except Refusal as exc:
                from .visibility import reason
                item['purpose']='Owner delivery with unavailable source details';item['stop_reason']=None
                item['delivery_telemetry']['last_error']=None
                item['visibility']={**reason(exc),'rule':'owner_delivery_source_guard','audit_route':'/v1/dreamer/visibility'}
            item.pop('units')
        if item['manifest'].get('kind')=='dream_cycle':
            from .cycle import units,permission,describe
            item['units']=units(db,item['id']);describe(item)
            try:
                permission(self,db,item['manifest'],item['units'])
                from .cycle_owners import project
                project(self,db,item)
            except Refusal as exc:
                from .visibility import reason
                item['purpose']='Dreaming cycle with unavailable source details';item['stop_reason']=None
                item['visibility']={**reason(exc),'rule':'cycle_source_guard','audit_route':'/v1/dreamer/visibility'}
            item.pop('units')
        if item['kind']=='knowledge_delivery':
            from .knowledge_withdrawal import linked
            item['knowledge_withdrawal']=linked(db,item['id'])
        from .run_telemetry import describe as run_progress
        item['progress']=run_progress(self,db,item)
        item.pop('manifest',None)
        return item

    def run_history(self, run_id, before=None, limit=30):
        if type(limit) is not int or not 1<=limit<=100 or (before is not None and (type(before) is not int or before<1)):
            raise Refusal('invalid_history_page','Use 1–100 events and a positive sequence cursor.')
        # Reuse the exact run/source permission path without loading its history.
        run=self.run(run_id,history_limit=0)
        with self.store.connect() as db:
            page=self._run_history(db,run_id,before,limit)
        if run.get('visibility'):
            for event in page['items']:event['payload']={'withheld':run['visibility']['reason']}
        return page

    @staticmethod
    def _run_history(db, run_id, before, limit):
        rows=list(db.execute("SELECT seq,at,type,payload FROM events WHERE json_extract(payload,'$.run_id')=? AND (? IS NULL OR seq<?) ORDER BY seq DESC LIMIT ?",(run_id,before,before,limit+1)))
        more=len(rows)>limit; rows=rows[:limit]
        return {'run_id':run_id,'items':[{'seq':r['seq'],'at':r['at'],'type':r['type'],'payload':json.loads(r['payload'])} for r in rows],
                'next_before':rows[-1]['seq'] if more and rows else None,
                'scope':'Newest first; sequence cursor preserves earlier history as new events arrive.'}

    def run(self, run_id, history_limit=None):
        if history_limit is not None and (type(history_limit) is not int or not 0<=history_limit<=100):
            raise Refusal('invalid_history_page','Use 0–100 recent events.')
        with self.store.connect() as db:
            run=unpack(db.execute('SELECT * FROM runs WHERE id=?',(run_id,)).fetchone())
            if not run:raise Refusal('not_found','Run is unavailable.',404)
            m=run['manifest']
            if m.get('kind') in {'capture_preview','capture_execution'}:
                from .capture import read_permission
                read_permission(self.sources,m)
            if m.get('kind')=='illustration':
                self.permitted_record(db,m['set_id'],m['set_revision'])
                handoff=db.execute("SELECT id,status FROM runs WHERE json_extract(manifest,'$.kind')='card_owner_delivery' AND json_extract(manifest,'$.illustration_run')=?",(run_id,)).fetchone()
                run['card_owner_delivery']=dict(handoff) if handoff else None
            run['units']=[unpack(r) for r in db.execute('SELECT * FROM units WHERE run_id=? ORDER BY id',(run_id,))]
            if m.get('kind')=='watch':
                from .watches import describe
                describe(run)
            if m.get('kind')=='media_ingest':
                from .media_ingest import describe,permission
                describe(run)
                try:permission(self,m)
                except Refusal as exc:run['media_ingest']['route_error']=str(exc)
            if m.get('kind')=='media_review':
                from .media_review import describe,units,permission
                permission(self,m,db,run_id);run['units']=units(db,run_id);describe(run)
            if m.get('kind')=='media_delivery':
                from .media_delivery import describe,permission
                describe(run)
                try:permission(self,m)
                except Refusal as exc:run['media_progress']['route_error']=str(exc)
            if m.get('kind')=='capture_execution':
                from .capture_execution import native_read
                try:run['native_progress']=native_read(m,self)
                except (Refusal,OSError,ValueError) as exc:run['native_progress']={'unavailable':str(exc) if isinstance(exc,Refusal) else 'Native progress is unavailable.'}
            if m.get('kind') in {'knowledge_delivery','knowledge_withdrawal','board_delivery','card_owner_delivery'}:
                if m['kind']=='knowledge_withdrawal':
                    from .knowledge_withdrawal import permission as delivery_permission
                elif m['kind']=='card_owner_delivery':
                    from .card_owner import permission as delivery_permission
                elif m['kind']=='board_delivery':
                    from .board_delivery import permission as delivery_permission
                else:
                    from .knowledge import permission as delivery_permission
                delivery_permission(self,db,m)
            if m.get('kind')=='research':
                from .research import permission,describe
                permission(self,db,m,run['units'])
            if m.get('kind')=='saved_evidence_review':
                for source in m['sources']:
                    restricted=any(not (ev:=db.execute('SELECT restricted FROM evidence WHERE id=?',(ref,)).fetchone()) or ev[0] for ref in source['body'].get('record_ids',[]))
                    if restricted:
                        source['body']={'withheld':'A frozen source has become restricted.'}
                        for unit in run['units']:
                            if unit['stage']==source['id']:unit['result']={'withheld':'Source restricted; prior output not disclosed.'}
            if m.get('kind')=='dream_cycle':
                from .cycle import permission,describe
                from .cycle_driver import read as driver_state
                run['execution_driver']=driver_state(db,run_id)
                describe(run)
                try:
                    permission(self,db,m,run['units'])
                    from .cycle_owners import project
                    project(self,db,run)
                    from .cultivation import narrative_state
                    state=narrative_state(self,db,run['units'])
                    if state:run['narrative_review_state']=state
                except Refusal as exc:
                    from .visibility import reason
                    run['visibility']={**reason(exc),'rule':'cycle_source_guard','audit_route':'/v1/dreamer/visibility'}
                    run['purpose']='Dreaming cycle with unavailable source details'
                    run['manifest']={'kind':'dream_cycle','deadline':m['deadline'],'stages':[{k:p[k] for k in ['step','name','action','depends_on']} for p in m['stages']]}
                    for unit in run['units']:unit['result']={'withheld':str(exc)}
            limit=30 if history_limit is None and m.get('kind')=='dream_cycle' else history_limit
            if limit is None:
                run['history']=[{'at':r['at'],'type':r['type'],'payload':json.loads(r['payload'])} for r in db.execute('SELECT at,type,payload FROM events WHERE json_extract(payload,\'$.run_id\')=? ORDER BY seq',(run_id,))]
            else:
                page=self._run_history(db,run_id,None,limit)
                run['history']=list(reversed(page['items']))
                run['history_page']={'shown':len(page['items']),'next_before':page['next_before'],
                    'route':'/v1/dreamer/runs/history','scope':'Recent events only; all earlier events remain available through paged history.'}
            if m.get('kind')=='dream_cycle' and run.get('visibility'):
                run['history']=[{'at':h['at'],'type':h['type'],'payload':{'withheld':run['visibility']['reason']}} for h in run['history']]
            self.run_state(run)
            if m.get('kind')=='research':describe(run)
            if m.get('kind') in {'knowledge_delivery','knowledge_withdrawal','board_delivery','card_owner_delivery'}:
                from .knowledge import describe as describe_delivery
                describe_delivery(run)
                try:
                    if m['kind']=='card_owner_delivery':
                        from .card_owner import verify_files
                        verify_files(m);run['prepared_packet']=json.loads((Path(m['folder'])/'packet.json').read_text())
                        from .card_custody import publication_configuration
                        try:
                            pc=publication_configuration(self)
                            run['publication_capability']={'actions':pc['actions'],'reason':pc['reason']}
                        except (Refusal,OSError,ValueError) as exc:
                            run['publication_capability']={'actions':[],'reason':str(exc)}
                    elif m['kind']=='board_delivery':
                        from .board_delivery import verify_files
                        verify_files(m);run['prepared_event']=json.loads((Path(m['folder'])/'event.json').read_text())
                    else:
                        from .knowledge import verify_files
                        verify_files(m);run['prepared_document']=(Path(m['folder'])/'dossier.md').read_text()
                except (Refusal,OSError,ValueError) as exc:
                    run['payload_visibility']={'reason':str(exc),'audit_route':'/v1/dreamer/visibility'}
            if m.get('kind')=='knowledge_delivery':
                from .knowledge_withdrawal import linked
                run['knowledge_withdrawal']=linked(db,run_id)
            from .lineage import attach
            attach(self,db,[run],'run')
            from .run_telemetry import describe as run_progress
            run['progress']=run_progress(self,db,run)
        return run

    @staticmethod
    def run_state(run):
        from .review import parse_deadline
        import time
        m=run['manifest'];run['effective_state']=run['status']
        if m.get('kind') in {'saved_evidence_review','dream_cycle','watch'} and run['status'] not in {'completed','completed_for_scope','cancelled','deadline_expired'} and m.get('deadline') and time.time()>=parse_deadline(m['deadline']):run['effective_state']='deadline_expired'

    def prepare_watch(self,payload,key):
        from .watches import prepare
        return prepare(self,payload,key)

    def check_watch(self,payload,key):
        from .watches import check
        return check(self,payload,key)

    def control_watch(self,payload,key):
        from .watches import control
        return control(self,payload,key)

    def prepare_review(self,payload,key):
        from .review import prepare
        return prepare(self,payload,key)

    def advance_review(self,payload,key):
        from .review import advance
        return advance(self,payload,key)

    def control_review(self,payload,key):
        from .review import control
        return control(self,payload,key)

    def context(self,purpose='Catch up',max_bytes=24000,selection_id=None,next_action=None):
        from .context import compile_packet
        return compile_packet(self,purpose,max_bytes,selection_id,next_action)
