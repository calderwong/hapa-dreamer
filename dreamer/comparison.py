"""Frozen model comparisons and attributed reviews over existing illustration runs."""
import json
from .store import Refusal,digest,encoded
from .service import required_text,unpack

SCHEMA='hapa.dreamer.card-comparison.v1'
REVIEW='hapa.dreamer.card-comparison-review.v1'

def changes(left,right):
    a={m['id']:m for m in left['members']};b={m['id']:m for m in right['members']}
    return {'model':{'before':left['model'],'after':right['model'],'changed':left['model']!=right['model']},
        'settings':[{'name':k,'before':left['settings'].get(k),'after':right['settings'].get(k),'before_present':k in left['settings'],'after_present':k in right['settings']} for k in sorted(set(left['settings'])|set(right['settings'])) if (k in left['settings'],left['settings'].get(k))!=(k in right['settings'],right['settings'].get(k))],
        'added':[x for x in b if x not in a],'omitted':[x for x in a if x not in b],
        'designs':[{'id':k,'before_revision':a[k]['revision'],'after_revision':b[k]['revision'],'design_changed':a[k]['design_digest']!=b[k]['design_digest'],'prompt_changed':a[k]['prompt_digest']!=b[k]['prompt_digest']} for k in a if k in b]}

def validate_branch(parent,manifest,reason):
    change=changes(parent,manifest)
    if (parent['set_id'],parent['set_revision'])!=(manifest['set_id'],manifest['set_revision']):
        if not isinstance(reason,str) or not reason.strip() or len(reason)>4000:raise Refusal('explicit_design_branch','Changing the frozen set requires an explicit design-branch reason.',400)
        return {'mode':'design_branch','reason':reason,'changes':change,'parent_manifest_digest':digest(parent)}
    before={m['id']:m for m in parent['members']}
    if any(m['id'] not in before or m!=before[m['id']] for m in manifest['members']):raise Refusal('frozen_comparison_changed','A model/settings rerun must retain exact parent designs and prompts.',400)
    return {'mode':'model_settings_subset','reason':None,'changes':change,'parent_manifest_digest':digest(parent)}

def compare(app,left_id,right_id,after=0):
    if type(after) is not int or after<0:raise Refusal('invalid_offset','Use a nonnegative comparison offset.',400)
    left=app.run(left_id);right=app.run(right_id)
    if left_id==right_id or any(r['manifest'].get('kind')!='illustration' for r in (left,right)):raise Refusal('comparison_runs','Choose two different illustration runs.',400)
    lm,rm=left['manifest'],right['manifest'];change=changes(lm,rm)
    ids=list(dict.fromkeys([m['id'] for m in lm['members']]+[m['id'] for m in rm['members']]))
    sides=[];source_refs=[]
    with app.store.connect() as db:
        for run in (left,right):
            m=run['manifest'];app.permitted_record(db,m['set_id'],m['set_revision']);record=db.execute('SELECT source_refs FROM records WHERE id=? AND revision=?',(m['set_id'],m['set_revision'])).fetchone();source_refs.extend(json.loads(record['source_refs']))
            queue={q['body']['id']:q for q in [unpack(r) for r in db.execute('SELECT * FROM queue WHERE run_id=?',(run['id'],))]}
            members={}
            for ordinal,member in enumerate(m['members']):
                app.permitted_record(db,member['id'],member['revision']);q=queue.get(member['id']);receipt=q['body'].get('owner_receipt') if q else None
                members[member['id']]={**member,'queue_state':q['state'] if q else 'queue_item_unavailable','owner_receipt':receipt,'owner_ordinal':ordinal,'cost':{'state':'unknown','reason':'No monetary cost is recorded by this queue receipt.'},'review_state':'No comparison review implied by execution state.'}
            sides.append({'id':run['id'],'purpose':run['purpose'],'created_at':run['created_at'],'state':run['status'],'model':m['model'],'settings':m['settings'],'set_id':m['set_id'],'set_revision':m['set_revision'],'manifest_digest':digest(m),'parent_run':m.get('parent_run'),'branch':m.get('comparison'),'members':members})
        full={'schema':SCHEMA,'left':sides[0],'right':sides[1],'changes':change}
        revision=digest(full)
        reviews=[]
        for r in db.execute("SELECT r.* FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.kind='card_comparison_review' AND json_extract(r.body,'$.left_run')=? AND json_extract(r.body,'$.right_run')=? ORDER BY r.at DESC LIMIT 20",(left_id,right_id)):
            app.permitted_record(db,r['id'],r['revision']);r=unpack(r);reviews.append({'id':r['id'],'revision':r['revision'],'at':r['at'],'body':r['body'],'matches_current_outputs':r['body']['comparison_digest']==revision})
    rows=[{'id':i,'left':sides[0]['members'].get(i),'right':sides[1]['members'].get(i)} for i in ids[after:after+2]]
    output_commitments={side['id']:[{k:m[k] for k in ('id','revision','design_digest','prompt_digest','queue_state','owner_receipt')} for m in side['members'].values()] for side in sides}
    for side in sides:side.pop('members')
    return {**full,'comparison_digest':revision,'rows':rows,'total':len(ids),'next_offset':after+2 if after+2<len(ids) else None,'after':after,'reviews':reviews,'source_refs':list(dict.fromkeys(source_refs)),'output_commitments':output_commitments,
        'scope':'Exact frozen designs and dated queue receipts. Artwork is associated only with that run’s owner receipt; no original image fallback or model execution.'}

def review(app,p,key):
    author=required_text(p,'author',200);reason=required_text(p,'reason',4000)
    with app.store.connect() as db:
        prior=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
        if prior:
            if prior['input_digest']!=digest(p):raise Refusal('request_key_conflict','That request key belongs to another review.')
            return json.loads(prior['response'])
    view=compare(app,p.get('left_run'),p.get('right_run'))
    if view['comparison_digest']!=p.get('comparison_digest'):raise Refusal('comparison_changed','Output receipts changed. Inspect the current comparison before reviewing it.')
    preferred=p.get('preferred_run')
    if preferred not in {None,view['left']['id'],view['right']['id']}:raise Refusal('invalid_preference','Choose one displayed run or leave the comparison undecided.',400)
    body={'schema':REVIEW,'author':author,'reason':reason,'preferred_run':preferred,'left_run':view['left']['id'],'right_run':view['right']['id'],'comparison_digest':view['comparison_digest'],'left_manifest_digest':view['left']['manifest_digest'],'right_manifest_digest':view['right']['manifest_digest'],'output_commitments':view['output_commitments'],'members':[{'id':view[s]['set_id'],'revision':view[s]['set_revision']} for s in ('left','right')],'state':'attributed_review','scope':'Design/output preference, not custody, canon or model execution authorization.'}
    if len(encoded(body).encode())>240*1024:raise Refusal('comparison_review_limit','These output receipts exceed the review record bound. Compare a smaller explicit run subset.',413)
    def save(db):return app.save_record({'kind':'card_comparison_review','title':'Card comparison · '+author,'body':body,'source_refs':view['source_refs']},key+':record',_db=db)
    return app.store.mutation(key,p,save)
