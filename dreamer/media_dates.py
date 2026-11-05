"""Bounded read adapter for Raw Library capture assertions; no source/media writes.

Parser/interval semantics adapted from rawlib/chronology.py and search_dates.py.
Photos occurrence identity remains distinct from the shared physical asset.
"""
import datetime as dt
import json
import re
from .store import Refusal, encoded
from .sources import readonly
from .media import config


def assertion(value,basis,offset=None):
    out={'basis':basis,'raw':value,'offset_raw':offset,'state':'unresolved','start_us':None,'end_us':None}
    if not isinstance(value,str) or not value.strip():return {**out,'reason':'missing_or_nontext'}
    text=value.strip()
    if re.match(r'^\d{4}:\d{2}:\d{2} ',text):text=text[:10].replace(':','-')+text[10:]
    fraction=re.search(r'\.(\d+)',text)
    if fraction and len(fraction[1])>6:return {**out,'reason':'precision_beyond_microseconds'}
    try:
        stamp=dt.datetime.fromisoformat(text.replace('Z','+00:00'))
        if stamp.tzinfo is None and isinstance(offset,str) and re.fullmatch(r'[+-]\d{2}:\d{2}',offset):
            hours,minutes=map(int,offset[1:].split(':'))
            if hours>23 or minutes>59:raise ValueError()
            stamp=stamp.replace(tzinfo=dt.timezone((-1 if offset[0]=='-' else 1)*dt.timedelta(hours=hours,minutes=minutes)))
        if stamp.tzinfo is None:return {**out,'reason':'timezone_unknown'}
        if not re.search(r'\d{2}:\d{2}:\d{2}',text):return {**out,'reason':'time_precision_unknown'}
        delta=stamp.astimezone(dt.timezone.utc)-dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
        micros=(delta.days*86400+delta.seconds)*1000000+delta.microseconds
        precision=10**(6-len(fraction[1])) if fraction else 1000000
    except (ValueError,OverflowError):return {**out,'reason':'unparseable'}
    return {**out,'state':'metadata_assertion','start_us':micros,'end_us':micros+precision}


def resolve(assertions):
    usable=[a for a in assertions if a['state']=='metadata_assertion']
    if not usable:return {'state':'unknown','start_us':None,'end_us':None}
    start=max(a['start_us'] for a in usable);end=min(a['end_us'] for a in usable)
    return {'state':'metadata_assertion' if start<end else 'conflicting_capture_assertions',
            'start_us':start if start<end else None,'end_us':end if start<end else None}


def iso(micros):
    if micros is None:return None
    return (dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(microseconds=micros)).isoformat()


def capture_dates(sources,assets):
    """Exact asset/revision pairs, at most80; current metadata only, 2MiB input."""
    if not isinstance(assets,list) or len(assets)>80 or any(not isinstance(p,(tuple,list)) or len(p)!=2 or any(not isinstance(x,str) or len(x)>200 for x in p) for p in assets):
        raise Refusal('capture_date_scope','Choose at most80 exact asset revisions.',400)
    _,path=config(sources);result={};consumed=0
    with readonly(path) as db:
        db.execute('BEGIN')
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        for asset,revision in dict.fromkeys(tuple(p) for p in assets):
            info={'state':'unknown','start_us':None,'end_us':None,'capture_time':None,'assertions':[],
                  'occurrences':[],'metadata_observation':None,'metadata_rejected':False,'asset':asset,'revision':revision,
                  'basis':'Raw Library retained capture metadata; device-clock accuracy and camera-roll adjacency unproven'}
            current=db.execute('SELECT revision FROM assets WHERE id=?',(asset,)).fetchone()
            if not current or current[0]!=revision:
                info['state']='historical_revision';result[(asset,revision)]=info;continue
            # Source selection precedes head ranking, matching native selected-head semantics.
            if {'analysis_intervals','analysis_stages'}<=tables:
                heads="SELECT id FROM (SELECT n.id,row_number() OVER (PARTITION BY n.revision,COALESCE(s.stage,'extract'),COALESCE(s.stream,''),COALESCE(i.start_us,0) ORDER BY n.rowid DESC) position FROM analyses n LEFT JOIN analysis_intervals i ON i.analysis=n.id LEFT JOIN analysis_stages s ON s.analysis=n.id WHERE n.asset=?) WHERE position=1"
            else:
                heads='SELECT id FROM analyses WHERE asset=? ORDER BY rowid DESC LIMIT 1'
            row=db.execute("SELECT id,substr(payload,1,48001) payload FROM observations WHERE asset=? AND revision=? AND kind='image_metadata' AND analysis IN ("+heads+") ORDER BY rowid DESC LIMIT 1",(asset,revision,asset)).fetchone()
            timestamps={}
            if row:
                consumed+=len(row['payload'].encode());info['metadata_observation']=row['id']
                if consumed>2*1024*1024:raise Refusal('capture_date_scope','Capture metadata exceeds2MiB.',413)
                if len(row['payload'])>48000:raise Refusal('capture_date_scope','Capture metadata exceeds48,000 characters.',413)
                decision=db.execute("SELECT state FROM reviews WHERE observation=? AND state IN ('accepted','rejected') ORDER BY rowid DESC LIMIT 1",(row['id'],)).fetchone()
                info['metadata_rejected']=bool(decision and decision[0]=='rejected')
                payload=json.loads(row['payload']);timestamps=payload.get('timestamps',{})
                if not isinstance(timestamps,dict):timestamps={}
            if info['metadata_rejected']:
                info['state']='metadata_rejected';result[(asset,revision)]=info;continue
            mapping=db.execute('SELECT uuid,expected_sha,receipt_path FROM photos_backup_files WHERE asset=?',(asset,)).fetchone() if 'photos_backup_files' in tables else None
            bound=bool(mapping and mapping['expected_sha']==revision and mapping['receipt_path'])
            occurrences=[mapping['uuid']] if bound else []
            if bound and 'video_original_occurrences' in tables:
                extra=[r[0] for r in db.execute('SELECT uuid FROM video_original_occurrences WHERE asset=? ORDER BY uuid LIMIT 129',(asset,))]
                if len(extra)>128:raise Refusal('capture_date_scope','More than128 Photos occurrences; inspect native chronology.',413)
                occurrences=sorted(set(occurrences+extra))
            info['occurrences']=occurrences
            # A shared file cannot give several logical captures one invented timestamp.
            if len(occurrences)>1:
                info['state']='multiple_occurrences';result[(asset,revision)]=info;continue
            photos=timestamps.get('photos_original_metadata',{})
            if not isinstance(photos,dict):photos={}
            if not photos and bound and 'photos_backup_assets' in tables:
                p=db.execute('SELECT substr(metadata,1,48001) FROM photos_backup_assets WHERE uuid=?',(mapping['uuid'],)).fetchone()
                if p:
                    consumed+=len(p[0].encode())
                    if consumed>2*1024*1024:raise Refusal('capture_date_scope','Capture metadata exceeds2MiB.',413)
                    if len(p[0])>48000:raise Refusal('capture_date_scope','Photos date metadata exceeds48,000 characters.',413)
                    photos=json.loads(p[0]);photos=photos if isinstance(photos,dict) else {}
            identity=photos.get('uuid') or (photos['local_identifier'].split('/')[0] if isinstance(photos.get('local_identifier'),str) else None)
            if bound and identity and str(identity).casefold()!=str(mapping['uuid']).casefold():
                info['state']='identity_conflict';result[(asset,revision)]=info;continue
            assertions=[assertion(photos[k],'photos.'+k) for k in ('date','creation_date') if photos.get(k) is not None]
            embedded=timestamps.get('embedded_metadata',{});exif=embedded.get('{Exif}',{}) if isinstance(embedded,dict) else {}
            if isinstance(exif,dict) and exif.get('DateTimeOriginal') is not None:
                assertions.append(assertion(exif['DateTimeOriginal'],'embedded.Exif.DateTimeOriginal',exif.get('OffsetTimeOriginal')))
            info.update(resolve(assertions));info['assertions']=assertions;info['capture_time']=iso(info['start_us'])
            result[(asset,revision)]=info
            if consumed>2*1024*1024 or len(encoded(list(result.values())).encode())>192*1024:
                raise Refusal('capture_date_scope','Capture metadata exceeds the bounded input/response allocation.',413)
    if len(encoded(list(result.values())).encode())>192*1024:
        raise Refusal('capture_date_scope','Capture metadata exceeds192KiB.',413)
    return result
