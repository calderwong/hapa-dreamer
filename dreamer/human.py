"""Readable aggregates, preserving existing record and source permissions."""
from collections import defaultdict
from .store import now

def history(app):
    days=defaultdict(lambda:{'created':0,'revisions':0})
    with app.store.connect() as db:
        for r in db.execute('SELECT substr(at,1,10) AS day,revision,count(*) AS n FROM records GROUP BY day,revision'):
            days[r['day']]['created' if r['revision']==1 else 'revisions']+=r['n']
    return {'items':[{'day':day,**values} for day,values in sorted(days.items())],'read_at':now(),'meaning':'Saved Dreamer records and revisions by authorship date; not source event dates or task completion.'}
