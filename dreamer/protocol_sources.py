"""Full source reading for exact inventory members; no arbitrary path dispatcher."""
import hashlib
import json
from pathlib import Path
import sqlite3
from urllib.parse import quote
from .store import Refusal, now
from . import protocol_inventory as inventory

SB = Path('/Users/calderwong/Documents/Codex/2026-05-25/can-you-grab-my-1-amazon/hapa_second_brain')
ROOTS = [Path('/Users/calderwong/Desktop/hapa-avatar-builder'), Path('/Users/calderwong/Desktop/hapa-dev-proto'), Path('/Users/calderwong/Desktop/Hapa_Worldbuilding_Wiki'), SB]
ATLAS = Path('/Users/calderwong/Library/Application Support/hapa-ag/atlas.db')
PERSIST = ATLAS.with_name('persistence.db')
TEXT_LIMIT = 4 * 1024 * 1024
PAGE = 24000
FIELDS = ['title','name','summary','description','teaching_summary','principle','why_it_matters','lore','content_text','content','cardText','meaning','utility','applications','whenToUse','skills','abilities','rules','mechanics','broadGameMechanics','parameters','flavorText','flavor_text','imagePrompt','image_prompt','prompt_text']


def _card_text(doc):
    sections=[];seen=set()
    def visit(value,depth=0):
        if not isinstance(value,dict) or depth>4:return
        for key in FIELDS:
            field=value.get(key)
            if field is None or field=='' or field==[]:continue
            body=field if isinstance(field,str) else json.dumps(field,ensure_ascii=False,indent=2)
            if body in seen:continue
            seen.add(body);sections.append('## '+key+'\n\n'+body)
        for key in ['cardRecord','cardData','data','record','card','payload','metadata']:
            child=value.get(key)
            if isinstance(child,str):
                try:child=json.loads(child)
                except ValueError:continue
            visit(child,depth+1)
    visit(doc)
    return '\n\n'.join(sections)


def _read_json_card(path,id):
    # Stream one record at a time. No full Builder store or media is retained.
    import re
    if path.stat().st_size>128*1024*1024:raise Refusal('protocol_source_limit','Builder store exceeds the 128 MiB scan allowance.',413)
    field='avatars' if path.name=='avatar-store.json' else 'cards'
    with path.open('r',encoding='utf-8') as stream:
        buf=stream.read(256*1024);match=re.search(r'"'+field+r'"\s*:\s*\[',buf)
        if not match:raise Refusal('protocol_source_schema','Native Card array was not found.',409)
        buf=buf[match.end():];decoder=json.JSONDecoder()
        while True:
            buf=buf.lstrip(' \r\n\t,')
            if buf.startswith(']'):break
            try:record,end=decoder.raw_decode(buf)
            except ValueError:
                if len(buf)>TEXT_LIMIT:raise Refusal('protocol_source_limit','A native Card exceeds the 4 MiB reader allowance.',413)
                more=stream.read(256*1024)
                if not more:raise Refusal('protocol_source_schema','Native Card array ended unexpectedly.',409)
                buf+=more;continue
            if end>TEXT_LIMIT:raise Refusal('protocol_source_limit','A native Card exceeds the 4 MiB reader allowance.',413)
            if isinstance(record,dict) and str(record.get('id'))==id:return _card_text(record)
            buf=buf[end:]
    raise Refusal('protocol_source_missing','The native Card is no longer present in this store.',404)


def read_ref(ref):
    raw_path,sep,selector=ref.partition('#')
    path=Path(raw_path).resolve()
    if not sep:
        if path.suffix.lower() not in ('.md','.mdx','.txt','.rst') or not any(path.is_relative_to(r.resolve()) for r in ROOTS):
            raise Refusal('protocol_source_scope','This source is outside the registered text owners.',403)
        with path.open('rb') as stream:raw=stream.read(TEXT_LIMIT+1)
        if len(raw)>TEXT_LIMIT:raise Refusal('protocol_source_limit','Source exceeds the 4 MiB text allowance; it remains with its owner.',413)
        return raw.decode('utf-8',errors='replace')
    builder=(ROOTS[0]/'data').resolve()
    if path.parent==builder and path.name in ('item-manager-store.json','tarot-store.json','avatar-store.json'):
        return _read_json_card(path,selector)
    table,slash,id=selector.partition('/')
    specs={
        (str((SB/'hapa_second_brain.db').resolve()),'wiki_articles'):('slug',['body_md']),
        (str((SB/'hapa_second_brain.db').resolve()),'turn_wisdom_cards'):('wisdom_card_id',['title','teaching_summary','principle','why_it_matters','prompt_text']),
        (str((SB/'hapa_second_brain.db').resolve()),'hapa_turn_cards'):('card_id',['title','image_prompt','metadata_json']),
        (str(PERSIST.resolve()),'cards'):('id',['name','lore','content_text','metadata_json']),
        (str(ATLAS.resolve()),'atlas_entities'):('id',['name','content_text','document_json'])}
    spec=specs.get((str(path),table))
    if not slash or not spec:raise Refusal('protocol_source_scope','This record has no registered source reader.',403)
    key,columns=spec
    with sqlite3.connect('file:'+quote(str(path))+'?mode=ro',uri=True,timeout=2) as db:
        db.execute('PRAGMA query_only=ON')
        lengths=db.execute('SELECT '+','.join('length('+c+')' for c in columns)+' FROM '+table+' WHERE '+key+'=?',(id,)).fetchone()
        if lengths is None:raise Refusal('protocol_source_missing','The exact source record is no longer present.',404)
        if sum(n or 0 for n in lengths)>TEXT_LIMIT:raise Refusal('protocol_source_limit','Source text exceeds the 4 MiB reader allowance.',413)
        found=db.execute('SELECT '+','.join(columns)+' FROM '+table+' WHERE '+key+'=?',(id,)).fetchone()
    data=dict(zip(columns,found))
    if table=='wiki_articles':return data['body_md'] or ''
    for field in ['document_json','metadata_json']:
        value=data.pop(field,None)
        if value:
            try:data['record' if field=='document_json' else 'metadata']=json.loads(value)
            except ValueError:pass
    return _card_text(data)


def source(id,ordinal=0,resolved=False,offset=0,digest='',watermark=''):
    doc=inventory._load();row=next((r for r in doc['rows'] if r['catalog_id']==id),None)
    if watermark and watermark!=doc['watermark']:raise Refusal('protocol_edition_changed','The inventory changed. Reopen this family before selecting a source.',409)
    if row is None:raise Refusal('protocol_family_missing','Family is absent from this inventory.',404)
    ordinal=int(ordinal);offset=int(offset)
    if not 0<=ordinal<len(row['record_details']) or offset<0:raise Refusal('protocol_source_selector','Invalid source position.',400)
    record=row['record_details'][ordinal]
    ref=record.get('native_ref') if resolved else record['ref']
    if not ref:raise Refusal('protocol_source_missing','No resolved native source is recorded for this occurrence.',404)
    try:text=read_ref(ref)
    except (OSError,sqlite3.Error,ValueError) as exc:raise Refusal('protocol_source_unavailable','The source could not be read: '+str(exc),503)
    if not text.strip():raise Refusal('protocol_source_empty','This source has no readable document or descriptive Card text. Its inventory record remains available.',404)
    if len(text.encode())>TEXT_LIMIT:raise Refusal('protocol_source_limit','Source exceeds the 4 MiB text allowance.',413)
    current=hashlib.sha256(text.encode()).hexdigest()
    if digest and digest!=current:raise Refusal('protocol_source_changed','The source changed during reading. Reopen it to read the current revision.',409)
    if offset>len(text):raise Refusal('protocol_source_selector','Offset exceeds the source length.',400)
    guide_source=doc.get('guides',{}).get(id,{}).get('source',{})
    return {'id':id,'ordinal':ordinal,'resolved':resolved,'title':(record.get('source_title') if resolved else record['title']) or row['title'],
            'source':record['source'],'ref':ref,'text':text[offset:offset+PAGE], 'characters':len(text),'words':len(text.split()),
            'next':offset+PAGE if offset+PAGE<len(text) else None, 'digest':current,'read_at':now(),
            'guide_source_changed':current!=guide_source.get('sha256') if ref==guide_source.get('ref') else None,
            'watermark':doc['watermark'],
            'content_scope':'Complete document text' if '#' not in ref or '#wiki_articles/' in ref else 'Complete descriptive Card fields; media bytes, credentials and internal execution metadata are not part of this reader.'}
