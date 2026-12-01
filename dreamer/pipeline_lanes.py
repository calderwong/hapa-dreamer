"""Read-only cross-lane telemetry. No imports of native dispatch modules."""
import sqlite3
from pathlib import Path
from .store import now


def read(app):
    from .backup_coverage import read as read_coverage, REFRESH_SECONDS
    from .dream_hold import read as read_hold
    hold = read_hold(app)
    root = app.store.root.parent.parent/'hapa-raw-library-intelligence/data/independent-work'
    lanes = []
    for name, purpose in [('backup','Preserve missing originals; never runs models'),
                          ('analysis','Describe protected items through local Hapa Harness models')]:
        path = root/name/'queue.sqlite'
        result = {'id':name,'purpose':purpose,'total':None,'counts':{},'state':'not_initialized', 'last_updated':None}
        if path.exists():
            try:
                with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=1) as db:
                    counts = dict(db.execute('SELECT state,count(*) FROM items GROUP BY state'))
                    paused = bool(db.execute('SELECT paused FROM control').fetchone()[0])
                    result.update(total=sum(counts.values()),counts=counts,state='paused' if paused else 'queue_available',
                                  last_updated=db.execute('SELECT max(updated) FROM items').fetchone()[0])
            except sqlite3.Error as exc:result.update(state='unavailable',error=str(exc))
        lanes.append(result)
    return {'policy':'independent-snapshot-v1','checked_at':now(),'lanes':lanes,'dispatch':False,
            'backup_coverage':read_coverage(root.parent),'backup_coverage_refresh_seconds':REFRESH_SECONDS,
            'dream_hold':hold,
            'dream':hold.get('reason') if hold['held'] else 'Start from saved source editions. Independent backup and analysis continue without waiting for a dream.',
            'scope':'These are the new independent queues, not a census or proof of complete backup. Existing native receipts remain authoritative.'}
