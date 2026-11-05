"""Read exact native Photos editions and their existing catalog/search outcomes."""
import json
from . import media_delivery
from .media import config as catalog_config
from .sources import readonly
from .store import Refusal


def resources(app,m,receipt):
    _,journal=media_delivery.configuration(app,m['lane']);_,catalog=catalog_config(app.sources)
    with readonly(journal) as db:
        rows=db.execute('SELECT uuid,state,substr(result,1,262145) result,substr(error,1,2000) error FROM dreamer_revision_items WHERE cycle=? ORDER BY uuid LIMIT 9',(receipt['cycle']['id'],)).fetchall()
    if not rows and receipt['cycle']['state'] not in {'complete','complete_with_exceptions'}:return []
    if {r['uuid'] for r in rows}!=set(m['uuids']):raise Refusal('media_revision_membership','Native revision membership differs from the selected Photos items.')
    results=[]
    with readonly(catalog) as db:
        db.execute('BEGIN')
        for row in rows:
            out={'uuid':row['uuid'],'state':row['state'],'error':row['error'],'satisfied':False,'resources':[],
                 'reason':'Native revision is '+row['state']+'. Earlier media remains preserved.'}
            results.append(out)
            if not row['result']:continue
            if len(row['result'].encode())>256*1024:raise Refusal('media_revision_bound','Native revision result exceeds its bound.')
            result=json.loads(row['result']);edition=result.get('edition')
            r=db.execute('SELECT uuid,metadata_pin,substr(metadata,1,16385) metadata,substr(resources,1,65537) resources,created FROM photos_resource_editions WHERE id=?',(edition,)).fetchone()
            if not r or r['uuid']!=row['uuid']:raise Refusal('media_revision_missing','The native occurrence edition is unavailable or mismatched.')
            if len(r['metadata'].encode())>16384 or len(r['resources'].encode())>65536:raise Refusal('media_revision_bound','Native occurrence edition exceeds its bound.')
            saved=json.loads(r['resources'])
            if saved!=result.get('resources'):raise Refusal('media_revision_changed','Native catalog resources differ from the request result.')
            out.update(edition=edition,metadata=json.loads(r['metadata']),metadata_pin=r['metadata_pin'],edition_created=r['created'])
            good=row['state'] in media_delivery.INDEXED
            for resource in saved:
                a=db.execute('SELECT revision,kind,size FROM assets WHERE id=?',(resource['asset'],)).fetchone()
                if not a or (a['revision'],a['size'])!=(resource['sha256'],resource['bytes']):good=False;continue
                o=db.execute('SELECT o.id,o.kind,o.start_us,o.end_us,o.analysis FROM observations o JOIN projections p ON p.observation=o.id AND p.revision=o.revision WHERE o.asset=? AND o.revision=? ORDER BY o.rowid DESC LIMIT 1',(resource['asset'],resource['sha256'])).fetchone()
                if not o:good=False;continue
                out['resources'].append({'asset':resource['asset'],'revision':resource['sha256'],'bytes':resource['bytes'],
                    'resource_type':resource['type'],'name':resource['name'],'observation':dict(o),'search_projection':True})
            out['satisfied']=good and bool(saved) and len(out['resources'])==len(saved)
            out['reason']='Exact native occurrence edition and original/catalog/search correspondence recorded; older editions are retained.' if out['satisfied'] else 'Occurrence edition saved; exact indexed correspondence is still incomplete.'
    return results
