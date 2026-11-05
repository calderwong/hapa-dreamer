"""Explicit owner acknowledgement of withdrawal; original delivery stays immutable."""
import json,sys,time
from . import knowledge
from .store import Refusal,digest,encoded,now

EVENT_PREFIX='knowledge_withdrawal'
SOURCE_CONTENT_REQUIRED=False

def configuration(app):return knowledge.configuration(app,'knowledge-withdrawal-owner.json')
verify_files=knowledge.verify_files
invoke=knowledge.invoke
describe=knowledge.describe

def linked(db,parent_id):
    r=db.execute("SELECT id,status,updated_at FROM runs WHERE json_extract(manifest,'$.kind')='knowledge_withdrawal' AND json_extract(manifest,'$.delivery_run')=?",(parent_id,)).fetchone()
    return dict(r) if r else None

def load(db,rid):
    from .service import unpack
    r=unpack(db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone())
    if not r or r['manifest'].get('kind')!='knowledge_withdrawal':raise Refusal('withdrawal_missing','Choose an existing knowledge withdrawal.',404)
    return r

def permission(app,db,m):
    parent=knowledge.load(db,m['delivery_run'])
    if digest(parent['manifest'])!=m['delivery_manifest_digest']:raise Refusal('withdrawal_parent_changed','Original delivery commitments changed.')
    cfg=configuration(app);original=parent['manifest']['owner_config']
    if any(cfg[k]!=original[k] for k in ['database','database_identity']):raise Refusal('withdrawal_owner_changed','Withdrawal must use the original knowledge database.')

def notice(request):
    # Exact native research_withdrawal.py notice contract; tested against owner CLI.
    a=request['article'];title='Withdrawn research · '+a['slug']
    body='\n'.join(['# Withdrawn research','','This current research projection was explicitly withdrawn. It is not an active knowledge finding.',
        '', 'Reason: '+request['reason'],'Requested by: '+request['author'],'Requested at: '+request['requested_at'],
        'Delivery: '+request['delivery_run'],'Original revision: '+a['revision'],
        '', 'The native owner retains prior revision history. This notice is not deletion, canon, or permission to reuse restricted source content.'])+'\n'
    meta={'manager':request['contract'],'owner':request['owner'],'source_root':request['source_root'],'source_path':request['source_path'],
          'body_sha256':knowledge.sha(body.encode()),'article_type':'research','withdrawal':request}
    revision=knowledge.sha(json.dumps([a['slug'],title,body,meta],sort_keys=True,ensure_ascii=False).encode())
    return body,{**a,'revision':revision,'body_sha256':meta['body_sha256']}

def prepare(app,p,key):
    from .service import required_text
    author=required_text(p,'author',200);reason=required_text(p,'reason',1000);parent_id=required_text(p,'delivery_run',200)
    def save(db):
        parent=knowledge.load(db,parent_id);original=parent['manifest']
        if parent['status']!='acknowledged':raise Refusal('acknowledged_delivery_required','Reconcile the original owner delivery before preparing withdrawal.')
        rid='withdrawal:'+digest(parent_id)[:24]
        if db.execute('SELECT 1 FROM runs WHERE id=?',(rid,)).fetchone():raise Refusal('withdrawal_exists','Reuse the retained withdrawal '+rid+' and its attempts.')
        config=configuration(app);at=now()
        request={'contract':'hapa.research-withdrawal/v1','owner':'hapa-dreamer','article':original['article'],
                 'source_root':original['folder'],'source_path':'dossier.md','delivery_run':parent_id,'author':author,'reason':reason,'requested_at':at}
        body,article=notice(request);folder=app.store.root/'withdrawals'/rid.split(':')[1]
        m={'kind':'knowledge_withdrawal','owner':'hapa-second-brain','owner_config':config,'delivery_run':parent_id,
           'delivery_manifest_digest':digest(original),'record':original['record'],'source_refs':[],
           'author':author,'reason':reason,'article':article,'original_article':original['article'],
           'max_apply_attempts':3,'max_checks':12,'deadline':time.time()+86400,
           'folder':str(folder),'bytes':len(body.encode()),'body_sha256':knowledge.sha(body.encode()),
           'manifest_sha256':knowledge.sha(encoded(request).encode()),'visibility':'local-private','canon':'not_promoted'}
        permission(app,db,m)
        if folder.is_symlink() or folder.parent.is_symlink():raise Refusal('storage_symlink','Withdrawal directory is redirected.')
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        knowledge.immutable(folder/'dossier.md',body.encode());knowledge.immutable(folder/'manifest.json',encoded(request).encode())
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared','Withdraw delivered research',encoded(m),at,at,None))
        db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'delivery','owner_delivery','prepared',encoded({'attempts':[],'checks':0,'lease_until':0,'receipt':None}),at))
        app.store.event(db,'knowledge_withdrawal.prepared',{'run_id':rid,'delivery_run':parent_id,'original_article':m['original_article'],'article':article},key)
        return {'ok':True,'run_id':rid,'state':'prepared','native_write':False}
    return app.store.mutation(key,p,save)

def advance(app,p,key):
    from .delivery import advance as execute
    return execute(app,p,key,sys.modules[__name__])
