"""Recover native saved editions, separately from Dreamer's measurement clock.

Only numeric aggregates are retained in the existing capped metric payload.
Unchanged immutable editions reuse their prior aggregates; no corpus copy.
"""
import json
import zlib
from .metrics import dbread, path, day, words
from .store import Refusal


def chapter_history(app):
    with app.store.connect() as local:
        row=local.execute("SELECT data FROM metric_current WHERE name='chapters'").fetchone()
    previous=json.loads(zlib.decompress(row[0])).get('source_history',[]) if row and row[0] else []
    cached={r['edition']:r for r in previous}
    latest={}
    with dbread(path(app,'turns-ledger')) as db:
        # Metadata only across all editions. Read chapter aggregates from the
        # last saved edition each native calendar day, never 754 full documents.
        for index,r in enumerate(db.execute('SELECT edition,recorded_at FROM semantic_editions ORDER BY seq')):
            if index>=10000:raise Refusal('edition_history_limit','Native edition metadata exceeds the 10,000-edition read allowance.')
            d=day(r['recorded_at'])
            if d:latest[d]=dict(r)
    result=[]
    for d,edition in sorted(latest.items()):
        if edition['edition'] in cached:
            result.append(cached[edition['edition']]);continue
        with dbread(path(app,'turns-ledger')) as db:
            db.create_function('word_count',1,words,deterministic=True)
            row=db.execute("""SELECT count(*) count,
              coalesce(sum(word_count(json_extract(n.value,'$.summary'))),0) words,
              avg(json_extract(n.value,'$.last_turn')-json_extract(n.value,'$.first_turn')+1) turn_average
              FROM semantic_editions s,json_each(s.document_json,'$.chapters') n WHERE s.edition=?""",(edition['edition'],)).fetchone()
            result.append({'day':d,**edition,**dict(row)})
    return {'source_history':result,
            'source_history_title':'Chapter catalog editions',
            'source_history_basis':'Last native edition saved on each Pacific day: chapters and summary words in that edition. These are catalog sizes, not chapters written that day. Reorganizing an edition can change its size.',
            'source_history_metrics':[['count','Chapters in edition','count'],['words','Summary words in edition','words'],['turn_average','Turns per chapter','Turns/chapter']]}
