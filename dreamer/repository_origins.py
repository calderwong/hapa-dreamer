"""Partition the current node/location inventory using its saved origin evidence."""
from collections import Counter

BUCKETS=(
    ('brewed','Hapa Brewed'),
    ('forked','Hapa Forked'),
    ('integrated','Wrapper / Integrated'),
    ('unresolved','Origin unresolved'),
    ('upstream','Upstream'),
    ('conflicting','Conflicting provenance'),
    ('unassessed','Awaiting assessment'),
    ('reference','Reference / artifact stores'),
)


def breakdown(nodes):
    if nodes is None:
        return {'total':None,'brewed':None,'forked_wrappers':None,'rows':[],
                'scope':'No node/location inventory has been measured.'}
    counts=Counter();explicit=declared=reviewed=0
    for n in nodes:
        origin=(n.get('assessment') or {}).get('origin',{}).get('category')
        if n.get('measure_source') is False:bucket='reference'
        elif origin=='Hapa Brewed':
            bucket='brewed'
            if n['assessment']['origin'].get('method')=='Source and lineage review':reviewed+=1
            else:explicit+=1
        elif origin=='Hapa Brewed · declared':bucket='brewed';declared+=1
        else:bucket={'Hapa Forked':'forked','Hapa Integrated':'integrated','Origin unresolved':'unresolved','Upstream':'upstream','Conflicting provenance':'conflicting',None:'unassessed'}.get(origin,'unresolved')
        counts[bucket]+=1
    return {'total':len(nodes),'brewed':counts['brewed'],'brewed_explicit':explicit,
            'brewed_declared':declared,'brewed_reviewed':reviewed,'forked_wrappers':counts['forked']+counts['integrated'],
            'rows':[{'key':key,'label':label,'count':counts[key]} for key,label in BUCKETS],
            'scope':'Same current node/source-location inventory as the total. Each location occupies exactly one row; physical copies remain separate. Brewed includes explicit original/Owned declarations, ownership declarations and attributed source reviews. These are locations, including worktrees, components and authored artifacts—not a count of independent apps. Forks and wrappers retain upstream ownership.'}
