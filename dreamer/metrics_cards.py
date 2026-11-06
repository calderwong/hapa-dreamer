"""Bounded, restartable numeric index of native Builder stores; never copies media."""
import json
import re
import time
from pathlib import Path
from collections import Counter
from .metrics_files import read_state, write_state
from .metrics import config, day
from .store import Refusal, now

# One native JSON record is the admitted unit; only its numeric result survives.
def array_records(path,field,offset=0):
    with path.open('rb') as f:
        if not offset:
            prefix=f.read(256*1024)
            match=re.search(rb'"'+field.encode()+rb'"\s*:\s*\[',prefix)
            if not match:raise Refusal('card_schema','Native '+field+' array was not found in its header.')
            offset=match.end()
        f.seek(offset);buf=b'';used=0;deadline=time.monotonic()+0.8
        while used<4*1024*1024 and time.monotonic()<deadline:
            buf+=f.read(1024*1024)
            clean=len(buf)-len(buf.lstrip(b' \r\n\t,'));offset+=clean;buf=buf[clean:]
            if buf.startswith(b']'):
                yield None,offset+1,True;return
            if not buf:raise Refusal('card_schema','Native Card array ended unexpectedly.')
            # Raw decode is bounded to one record; source text is discarded immediately.
            while True:
                try:
                    text=buf.decode('utf-8');record,end=json.JSONDecoder().raw_decode(text);length=len(text[:end].encode());break
                except (ValueError,UnicodeDecodeError):
                    extra=f.read(4*1024*1024)
                    if not extra or len(buf)>96*1024*1024:raise Refusal('card_record_limit','Native Card record exceeds the 96 MiB single-record parse allowance or is invalid.')
                    buf+=extra
            offset+=length;used+=length;buf=buf[length:]
            yield record,offset,False

def asset_flags(record):
    # Stored media references, not proof that files are present or playable.
    images=videos=False
    def walk(value,key='',depth=0):
        nonlocal images,videos
        if depth>12:return
        if isinstance(value,dict):
            for k,v in value.items():
                if k in ('history','audit','mind','prompt','imagePrompt','image_prompt'):continue
                walk(v,k.lower(),depth+1)
        elif isinstance(value,list):
            for v in value:walk(v,key,depth+1)
        elif isinstance(value,str) and value:
            suffix=value.lower().split('?')[0]
            media_key=any(k in key for k in ('url','path','image','video','thumbnail','src'))
            if media_key and (suffix.endswith(('.png','.jpg','.jpeg','.webp','.gif','.avif')) or value.startswith('data:image/')):images=True
            if media_key and suffix.endswith(('.mp4','.webm','.mov','.m4v')):videos=True
    walk(record)
    return images,videos

def collect(app):
    root=Path(config(app)['builder_root'])/'data'
    state=read_state(app,'builder-cards') or {'stores':{}}
    specs=[('avatars','avatar-store.json','avatars'),('items','item-manager-store.json','cards'),('tarot','tarot-store.json','cards')]
    errors=[];pending=False;advanced=False
    for key,filename,field in specs:
        p=root/filename;s=state['stores'].setdefault(key,{})
        try:
            stat=p.stat();fingerprint=[stat.st_size,stat.st_mtime_ns]
            if s.get('fingerprint')==fingerprint and not s.get('job'):continue
            if s.get('retry_at',0)>time.time():
                errors.append({'source':key,'reason':s.get('error','Waiting to retry')});continue
            pending=True
            if advanced:continue
            advanced=True
            if s.get('job',{}).get('fingerprint')!=fingerprint:
                s['job']={'fingerprint':fingerprint,'offset':0,'count':0,'images':0,'videos':0,'types':{},'days':{}}
            job=s['job']
            for record,offset,done in array_records(p,field,job['offset']):
                if done:
                    s.update({k:v for k,v in job.items() if k!='offset'},observed_at=now());s.pop('job');break
                im,vi=asset_flags(record);job['count']+=1;job['images']+=im;job['videos']+=vi
                typ=str(record.get('cardType') or record.get('card_type') or ('avatar' if key=='avatars' else 'tarot' if key=='tarot' else record.get('type','item')))
                job['types'][typ]=job['types'].get(typ,0)+1
                d=day(record.get('createdAt') or record.get('created_at'))
                if d:job['days'][d]=job['days'].get(d,0)+1
                job['offset']=offset
            if [p.stat().st_size,p.stat().st_mtime_ns]!=fingerprint:
                s.pop('job',None);s['fingerprint']=None
        except (OSError,Refusal) as e:
            s['error']=str(e);s['retry_at']=time.time()+300;errors.append({'source':key,'reason':str(e)})
    write_state(app,'builder-cards',state)
    return state,errors,any((s.get('job') or 'count' not in s) and s.get('retry_at',0)<=time.time() for s in state['stores'].values())
