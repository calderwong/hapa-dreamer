"""Small, read-only counters for the execution map; reuse existing measurements.

No capture, scan, scheduler or new persistent store. Counts have explicit owners
and scopes; absence of a measurement never turns into zero.
"""
import json
import sqlite3
import zlib
from datetime import datetime, timezone
from .store import Refusal, now
from .metrics import GROUPS, INTERVAL


def counter(key, label, value, *, scope, source, observed_at=None, source_at=None,
            unit='count', state=None, error=None, group=None):
    return dict(key=key, label=label, value=value, unit=unit, scope=scope, source=source,
                observed_at=observed_at, source_at=source_at,
                state=state or ('measured' if value is not None else 'unavailable'),
                error=error, group=group)


def saved_groups(db):
    groups={}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='metric_current'").fetchone():
        for r in db.execute('SELECT name,good_at,checked_at,error,data FROM metric_current'):
            try:
                d=json.loads(zlib.decompress(r['data'])) if r['data'] else {}
                groups[r['name']]={k:d.get(k) for k in ('metrics','scope','source_at','coverage')}
                groups[r['name']].update(observed_at=r['good_at'],error=r['error'])
                if r['name']=='nodes':
                    from .repository_origins import breakdown
                    groups[r['name']]['origin_breakdown']=breakdown(d.get('directory'))
            except (ValueError,zlib.error,TypeError):
                groups[r['name']]={'error':'Saved measurement could not be read.'}
    return groups


def media_counters(app):
    from .media_delivery import configuration, controls
    from .media_coverage import bounded_json, census
    from .sources import readonly
    totals=[];work=[]
    for lane,label,suffix in [('stills','Known photos','photos'),('video','Known videos','videos')]:
        source='Apple Photos · saved '+lane+' census'
        scope='PhotoKit-visible '+suffix+' in the latest saved acquisition census. Not a fresh Photos scan, complete iCloud inventory, or proof of backup/indexing.'
        try:
            _,path=configuration(app,lane)
            with readonly(path) as db:
                db.execute('BEGIN');c=controls(db)
                raw=db.execute('SELECT substr(inventory,1,65537) FROM cycles WHERE id=?',(c['id'],)).fetchone()[0]
                counts=census(bounded_json(raw),lane)
                rows=dict(db.execute('SELECT state,count(*) FROM items GROUP BY state'))
                updated=db.execute('SELECT max(updated) FROM items').fetchone()[0]
            frozen=counts.get('frozen_at')
            source_at=datetime.fromtimestamp(frozen,timezone.utc).isoformat() if isinstance(frozen,(int,float)) else None
            totals.append(counter(lane,label,counts['visible_'+suffix],scope=scope,source=source,observed_at=now(),source_at=source_at))
            work.append(counter(lane+'_journal','Photos in delta journal' if lane=='stills' else 'Videos in journal',sum(rows.values()),
                scope='Distinct identities in this acquisition journal across processing windows. The photo journal tracks incremental work, excluding older legacy imports. Journal membership does not prove backup or indexing.',source='Native '+lane+' acquisition journal',observed_at=now(),source_at=datetime.fromtimestamp(updated,timezone.utc).isoformat() if updated else None))
            work.append(counter(lane+'_indexed','Delta photos indexed' if lane=='stills' else 'Videos partly indexed',rows.get('indexed' if lane=='stills' else 'indexed_partial',0),
                scope='Exact saved journal state; this is not the whole media collection or verified independent backup.',source='Native '+lane+' acquisition journal',observed_at=now()))
        except (Refusal,OSError,ValueError,KeyError,TypeError,sqlite3.Error) as e:
            totals.append(counter(lane,label,None,scope=scope,source=source,error=str(e)))
    # Never add a missing lane as zero or combine unlike journal/census counts.
    combined=sum(m['value'] for m in totals) if all(m['value'] is not None for m in totals) else None
    return [counter('media_total','Known photos + videos',combined,scope='Sum of the two saved PhotoKit census counts below. Each lane retains its own census date; not a same-time scan or completed backup count.',source='Apple Photos · two saved censuses',observed_at=now(),state='measured' if combined is not None else 'unavailable'),*totals,*work]


def collect(app):
    checked=now()
    with app.store.connect() as db:
        db.execute('BEGIN')
        groups=saved_groups(db)
        records={r['kind']:dict(r) for r in db.execute('SELECT kind,count(*) n,max(at) changed FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision GROUP BY kind')}
        queue=db.execute('SELECT count(*) FROM queue').fetchone()[0]
        cycles=db.execute("SELECT count(*) FROM runs WHERE json_extract(manifest,'$.kind')='dream_cycle'").fetchone()[0]
        # Count all current source-bound observations, not the Truth reader's page.
        truth=db.execute("SELECT count(DISTINCT e.id) FROM sources s,json_each(s.body,'$.record_ids') j JOIN evidence e ON e.id=j.value WHERE e.kind='capability'").fetchone()[0]
        truth_sources=db.execute("SELECT count(*) FROM sources WHERE kind='repository_audit'").fetchone()[0]
        watches=db.execute("SELECT count(*) FROM runs WHERE json_extract(manifest,'$.kind')='watch'").fetchone()[0]
    def native(group,key,label):
        g=groups.get(group,{})
        m=next((m for m in (g.get('metrics') or []) if m['key']==key),{})
        coverage=g.get('coverage') or {}
        partial=bool(coverage.get('scan_in_progress') or coverage.get('issues') or any(s.get('state')!='measured' for s in coverage.get('native_builder',[])))
        stale=bool(g.get('observed_at') and (datetime.now(timezone.utc)-datetime.fromisoformat(g['observed_at'])).total_seconds()>INTERVAL*2)
        state='unavailable' if m.get('value') is None else 'last_good' if g.get('error') else 'partial' if partial else 'older' if stale else 'measured'
        return counter(group+':'+key,label,m.get('value'),unit=m.get('unit','count'),scope=g.get('scope') or 'No source measurement has been saved.',source=GROUPS[group]+' measurement',observed_at=g.get('observed_at'),source_at=g.get('source_at'),state=state,error=g.get('error'),group=group)
    def origin(key,label):
        g=groups.get('nodes',{});parts=g.get('origin_breakdown') or {}
        rows={r['key']:r['count'] for r in parts.get('rows',[])}
        value=parts.get(key) if key in ('brewed','forked_wrappers') else rows.get(key)
        scope=parts.get('scope','Node origin breakdown is not measured.')
        if key=='brewed' and value is not None:scope+=' Brewed total: '+str(parts['brewed_explicit'])+' explicitly identified + '+str(parts['brewed_declared'])+' ownership-declared + '+str(parts.get('brewed_reviewed',0))+' source-reviewed. Reviews describe project relationships and retain component attribution.'
        if key=='forked_wrappers' and value is not None:scope+=' Combined total: '+str(rows['forked'])+' forks + '+str(rows['integrated'])+' wrappers/integrations.'
        basis=native('nodes','count','Known source locations')
        return counter('nodes:origin:'+key,label,value,source='Current node inventory · saved provenance',scope=scope,observed_at=g.get('observed_at'),state=basis['state'] if value is not None else 'unavailable',error=g.get('error'),group='nodes')
    def local(kind,label):
        r=records.get(kind,{})
        return counter('dreamer:'+kind,label,r.get('n',0),source='Dreamer · current record editions',scope='All current Dreamer '+kind.replace('_',' ')+' records, including drafts and records with source visibility holds. Counts are not ecosystem-wide or accepted/completed output totals. Historical revisions are not counted again.',observed_at=checked,source_at=r.get('changed'))
    def direct(key,label,value,scope):
        return counter(key,label,value,source='Dreamer saved store',scope=scope,observed_at=checked,source_at=None)
    return {
      0:[native('turns','count','Captured Turn records'),native('turns','human_turns','Human inputs'),native('turns','unresolved_turns','Unresolved inputs'),native('turns','automation_turns','Automation inputs'),native('turns','context_turns','Harness / imported context'),native('turns','conversation_input_words','Conversation input words'),native('turns','conversation_ai_words','Conversation response words')],
      7:media_counters(app),
      1:[native('chapters','count','Library Chapters'),native('volumes','count','Library Volumes'),local('history_review','Dreamer reviews'),local('goal','Dreamer intentions'),native('chapters','words','Chapter summary words'),native('volumes','words','Volume prose words')],
      2:[native('nodes','count','Total known locations'),origin('brewed','Hapa Brewed'),origin('forked_wrappers','Forked / Wrapper'),origin('forked','Hapa Forked'),origin('integrated','Wrapper / Integrated'),origin('unresolved','Origin unresolved'),origin('upstream','Upstream'),origin('conflicting','Conflicting provenance'),origin('unassessed','Awaiting assessment'),origin('reference','Reference / artifact stores'),native('nodes','lines','Code lines'),native('nodes','words','Documentation words'),native('nodes','mapped','Roots linked to boards')],
      8:[direct('truth_observations','Saved root observations',truth,'Current source-bound capability observations adopted into Truth. Copies and observations from different sources remain distinct; not unique apps or verified working capabilities.'),local('truth_review','Dreamer reviews'),direct('truth_sources','Source assessments',truth_sources,'Saved repository-assessment source snapshots feeding the Truth projection; not all Hapa historical Truth documents.')],
      3:[native('brain','entities','Known entities'),local('story_frame','Dreamer story frames'),local('gap','Dreamer gaps'),direct('watches','Saved source watches',watches,'All saved Dreamer source-watch runs, including stopped or held runs. Not autonomous research.')],
      4:[native('brain','records','Second Brain records'),local('research','Dreamer findings dossiers'),local('research_brief','Research briefs'),native('brain','external','External knowledge items'),native('wiki','count','Wiki articles')],
      5:[native('boards','count','Known work boards'),native('boards','open','Open tasks'),native('boards','done','Tasks marked Done'),local('board_proposal','Dreamer proposals')],
      9:[local('narrative_entry','Dreamer narrative entries'),native('chapters','count','Library Chapters'),native('volumes','count','Library Volumes'),local('chapter','Dreamer Chapters'),local('book','Dreamer Books'),local('volume','Dreamer Volumes'),local('synopsis','Dreamer synopsis records')],
      10:[native('cards','records','Card records across sources'),direct('queue','Dreamer queue entries',queue,'All saved queue entries, across states and runs; reruns of a design remain separate queue entries.'),native('cards','native_images','Builder image references'),native('cards','native_videos','Builder video references'),local('card_design','Dreamer designs'),native('cards','images','Library image references')],
      11:[direct('measured_groups','Measured source groups',sum(bool(g.get('observed_at')) for g in groups.values()),'Existing dashboard measurement groups with at least one saved reading; not a count of individual sources or full search coverage.'),direct('source_errors','Source refresh errors',sum(bool(g.get('error')) for g in groups.values()),'Current refresh errors among the saved dashboard measurement groups. Prior good values remain available.'),native('wiki','count','Wiki articles'),native('brain','records','Second Brain records')],
      6:[local('context','Saved Dreamer handoffs'),direct('cycles','Saved dream cycles',cycles,'Every saved Dreamer cycle, including incomplete cycles. A saved handoff does not imply full ecosystem completion.'),native('dreaming','completed','Cycles complete for scope')]
    }
