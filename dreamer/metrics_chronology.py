"""Chapter/Volume subject chronology from exact pinned Turn membership.

Native sources are read-only. First Volume pass reads at most 64 MiB of frozen
packets; subsequent passes reuse immutable publication/edition aggregates inside
metric_current's existing 12 MiB/source, 24 MiB shared allocation. No corpus copy.
"""
import hashlib
import json
import zlib
from collections import Counter,defaultdict
from datetime import date,timedelta
from .metrics import dbread,path,day,words,result,metric,text_fields
from .metrics_turns import attribution
from .store import Refusal,encoded
from .library import POINTER,config,packet

VERSION='subject-turn-dates-v1'

def cached(app,name,stamp):
    with app.store.connect() as db:row=db.execute('SELECT data FROM metric_current WHERE name=?',(name,)).fetchone()
    if row and row[0]:
        prior=json.loads(zlib.decompress(row[0]))
        if prior.get('chronology_stamp')==stamp and prior.get('definition_version')==VERSION:return prior

def bucket(value,period):
    d=date.fromisoformat(value)
    if period=='week':d-=timedelta(days=d.weekday())
    elif period=='month':d=d.replace(day=1)
    return d.isoformat()

class TurnDates:
    def __init__(self,app):self.app=app;self.editions={}
    def edition(self,edition):
        if edition in self.editions:return self.editions[edition]
        if len(self.editions)>=64:raise Refusal('chronology_limit','Subject chronology exceeds 64 pinned reading editions.')
        found={}
        with dbread(path(self.app,'turns-ledger')) as db:
            rows=db.execute('''SELECT u.kind_ordinal,m.source_time,u.source,m.attribution,substr(m.body,1,512) prefix
              FROM reading_units u LEFT JOIN reading_members r ON r.edition=u.edition AND r.unit_ordinal=u.ordinal
              LEFT JOIN corpus_messages m ON m.message_id=r.message_id AND m.role='user'
              WHERE u.edition=? AND u.kind='T' ORDER BY u.kind_ordinal,r.position''',(edition,))
            for row in rows:
                n=row['kind_ordinal'];entry=found.setdefault(n,{'day':None,'origin':'unresolved','seen':False})
                if row['attribution'] is None:continue
                origin,_=attribution(row['source'],row['attribution'],row['prefix'] or '')
                if entry['seen'] and entry['origin']!=origin:origin='unresolved'
                entry.update(origin=origin,seen=True)
                if entry['day'] is None:entry['day']=day(row['source_time'])
        self.editions[edition]=found;return found
    def resolve(self,pointers):
        dates={};missing=0;execution=0
        for pointer in set(pointers):
            match=POINTER.fullmatch(pointer)
            if not match:missing+=1;continue
            edition,kind,n=match[1],match[2],int(match[3])
            if kind=='E':execution+=1;continue
            turn=self.edition(edition).get(n)
            if turn is None:missing+=1;continue
            dates[pointer]=turn
        return dates,missing,execution

def decorate(item,turns,missing=0,execution=0):
    days=defaultdict(Counter)
    for t in turns.values():
        if t['day']:
            c=days[t['day']];c['turns']+=1
            c['conversation_turns' if t['origin'] in ('human','unresolved') else t['origin']+'_turns']+=1
    item.update(turn_start=min(days) if days else None,turn_end=max(days) if days else None,
                dated_turns=sum(c['turns'] for c in days.values()),undated_turns=sum(not t['day'] for t in turns.values()),
                missing_turn_links=missing,execution_units=execution,
                source_days=[{'day':d,**c} for d,c in sorted(days.items())])
    return item

class Coverage:
    def __init__(self):self.periods={p:{} for p in ('day','week','month')}
    def add(self,item,turns):
        for period,rows in self.periods.items():
            touched=set()
            for pointer,t in turns.items():
                if not t['day']:continue
                d=bucket(t['day'],period);touched.add(d)
                row=rows.setdefault(d,{'count':0,'words':0,'turns':{}});row['turns'][pointer]=t['origin']
            for d in touched:rows[d]['count']+=1;rows[d]['words']+=item['words']
    def finish(self,items,noun):
        history={}
        for period,rows in self.periods.items():
            history[period]=[]
            for d,r in sorted(rows.items()):
                origins=Counter(r['turns'].values())
                history[period].append({'day':d,'count':r['count'],'words':r['words'],'turns':len(r['turns']),
                  'conversation_turns':origins['human']+origins['unresolved'],'automation_turns':origins['automation'],'context_turns':origins['context']})
        return dict(content_history=history,content_history_title='Dates of the Turns covered',
          content_history_metrics=[['count',noun+' covering Turns in period','count'],['turns','Distinct referenced Turns','count'],['conversation_turns','Conversation inputs covered','count'],['automation_turns','Automation inputs covered','count'],['context_turns','Harness / context inputs covered','count'],['words','Summary words in matching '+noun.lower(),'words']],
          content_history_basis='Dates of input messages in each record’s exact pinned Turn edition. Each '+noun.lower().rstrip('s')+' counts once per covered period; distinct Turn references count once across matching records. Records spanning periods appear in each relevant period, never on empty intervening dates. Summary words describe matching records, not words written during that period.',
          chronology_coverage={'records_with_dates':sum(bool(i['turn_start']) for i in items),'records_without_dates':sum(not i['turn_start'] for i in items),'records_partially_dated':sum(bool(i['turn_start']) and bool(i['undated_turns'] or i['missing_turn_links']) for i in items),'undated_turn_memberships':sum(i['undated_turns'] for i in items),'missing_turn_links':sum(i['missing_turn_links'] for i in items),'execution_memberships':sum(i['execution_units'] for i in items)})

def chapters(app):
    with dbread(path(app,'turns-ledger')) as db:
        ed=db.execute("SELECT edition,recorded_at,json_extract(document_json,'$.reading_edition') reading_edition FROM semantic_editions ORDER BY seq DESC LIMIT 1").fetchone()
        stamp=ed['edition'];prior=cached(app,'chapters',stamp)
        if prior:return prior
        rows=db.execute("SELECT n.key,json_extract(n.value,'$.summary') summary,json_extract(n.value,'$.first_turn') first_turn,json_extract(n.value,'$.last_turn') last_turn FROM semantic_editions s,json_each(s.document_json,'$.chapters') n WHERE s.edition=?",(ed['edition'],)).fetchall()
    resolver=TurnDates(app);items=[];coverage=Coverage()
    for row in rows:
        first,last=row['first_turn'],row['last_turn'];size=last-first+1 if first is not None and last is not None else None
        if size is not None and not 0<=size<=100000:raise Refusal('chronology_limit','Invalid chapter Turn span.')
        pointers=[f"HTLN1/{ed['reading_edition']}/T{n:07d}" for n in range(first,last+1)] if size and ed['reading_edition'] else []
        turns,missing,execution=resolver.resolve(pointers)
        if not ed['reading_edition']:missing=size or 0
        item=decorate({'id':str(row['key']),'name':'Chapter '+str(int(row['key'])+1),'turns':size,'words':words(row['summary']),'saved_at':ed['recorded_at']},turns,missing,execution)
        items.append(item);coverage.add(item,turns)
    from .metrics_history import chapter_history
    return result([metric('count','Chapters',len(items)),metric('words','Chapter words',sum(i['words'] for i in items),'words'),metric('turn_average','Turns / chapter',round(sum(i['turns'] or 0 for i in items)/max(1,len(items)),1),'Turns/chapter')],items,
      scope='Latest native semantic chapter edition. The primary timeline follows referenced Turn input dates; edition save dates remain separate. Words measure chapter summary prose.',source_at=ed['recorded_at'],coverage={'edition':ed['edition'],'reading_edition':ed['reading_edition']},
      columns=['name','turn_start','turn_end','turns','undated_turns','words','saved_at'],definition_version=VERSION,chronology_stamp=stamp,**coverage.finish(items,'Chapters'),**chapter_history(app))

def volumes(app):
    with dbread(path(app,'turns-library')) as db:
        rows=db.execute("SELECT batch_id,saved_at,entry,claim_entry,result FROM batches WHERE status='saved' ORDER BY ordinal").fetchall()
    stamp=hashlib.sha256(encoded([[r['batch_id'],r['saved_at'],r['entry'],r['claim_entry'],hashlib.sha256(r['result'].encode()).hexdigest()] for r in rows]).encode()).hexdigest()
    prior=cached(app,'volumes',stamp)
    if prior:return prior
    cfg=config(app.sources,'turns-library');resolver=TurnDates(app);items=[];daily=defaultdict(Counter);coverage=Coverage();read_bytes=0
    for row in rows:
        entry=json.loads(row['claim_entry'] or row['entry']);read_bytes+=entry.get('packet_budget',100000)
        if read_bytes>64*1024*1024:raise Refusal('chronology_limit','Frozen Volume packet reads exceed the 64 MiB measurement allowance.')
        body=packet(cfg,entry);chapters={c['chapter_ref']:c.get('pointers',[]) for c in body['chapters']}
        publication=json.loads(row['result'])
        if publication.get('packet_sha256')!=entry['sha256']:raise Refusal('source_integrity','Volume publication and source packet differ.')
        for v in publication['volumes']:
            refs=set(v.get('chapter_refs',[]));pointers=set(p for ref in refs for p in chapters.get(ref,[]))
            turns,missing,execution=resolver.resolve(pointers);missing+=sum(ref not in chapters for ref in refs)
            prose=' '.join(text_fields(v.get(k)) for k in ['title','scope','summary','why_read','claims','questions','uncertainties'])
            item=decorate({'id':v['edition_ref'],'name':'Volume '+str(len(items)+1),'chapters':len(refs),'words':words(prose),'date':day(row['saved_at']),'saved_at':row['saved_at'],'turns':len(turns)},turns,missing,execution)
            items.append(item);coverage.add(item,turns)
            if item['date']:daily[item['date']].update(volumes=1,words=item['words'],chapter_memberships=item['chapters'])
    return result([metric('count','Volume records',len(items)),metric('words','Volume words',sum(i['words'] for i in items),'words'),metric('chapter_average','Chapters / volume',round(sum(i['chapters'] for i in items)/max(1,len(items)),1),'chapters/volume')],items,[{'day':d,**v} for d,v in sorted(daily.items())],
      scope='Saved campaign volumes linked through their frozen chapter packets to exact captured Turns. These chapter inputs are distinct from semantic Chapters. Primary history follows input dates; volume save activity remains separately available. Words count authored prose.',source_at=max((r['saved_at'] for r in rows),default=None),
      columns=['name','turn_start','turn_end','chapters','turns','undated_turns','words','saved_at'],activity_basis='Native volume save date, Pacific calendar day',definition_version=VERSION,chronology_stamp=stamp,**coverage.finish(items,'Volumes'))
