"""Selected Overwatch state semantics, adapted from its owner core; no writes."""
from .store import Refusal
VERSION='hapa.dreamer.board-projection.v4'
COMPAT_VERSION='hapa.dreamer.board-projection.v3'
PRIOR_VERSION='hapa.dreamer.board-projection.v2'
COLUMNS={'backlog','ready','in_progress','blocked','review','done'}
SUPPORTED={'task_proposal_applied','task_created','task_updated','task_moved','task_status_changed','task_assigned','task_blocked','task_unblocked','task_comment','review_decision'}


def strings(value):
    values=value if isinstance(value,list) else value.split(',') if isinstance(value,str) else []
    return list(dict.fromkeys(str(x).strip() for x in values if str(x).strip()))


def waiver(value):
    if not isinstance(value,dict) or not value.get('reason') or not (value.get('approvedBy') or value.get('actor')):return None
    return {'reason':str(value['reason'])[:1000],'approvedBy':value.get('approvedBy') or value.get('actor'),'evidenceHref':value.get('evidenceHref')}


def replay(events,version=VERSION):
    tasks={}
    for event in events:
        if not isinstance(event,dict) or not isinstance(event.get('payload',{}),dict):raise Refusal('board_schema','Invalid native board event.',503)
        p=event.get('payload',{});tid=event.get('task_id') or p.get('taskId');kind=event.get('type')
        receipt={'id':event.get('id'),'type':kind,'at':event.get('ts'),'actor':event.get('actor')}
        if kind=='task_created' and tid:
            tasks[tid]={'id':tid,'title':p.get('title') or tid,'description':p.get('description') or '',
              'column':p.get('column') or 'backlog','owner':p.get('owner') or event.get('actor'),'priority':p.get('priority') or 'P2',
              **{k:p.get(k) for k in ['milestone','epic','node','lane','estimate','estimateScale']},
              'dependsOn':strings(p.get('dependsOn')),'acceptance':p.get('acceptance') if isinstance(p.get('acceptance'),list) else [],
              'readinessWaiver':waiver(p.get('readinessWaiver')),'blockers':[],'latest_comment':None,'last_review':None,
              'links':[],'created_at':event.get('ts'),'updated_at':event.get('ts'),'latest_status_event':receipt}
        if version in {VERSION,COMPAT_VERSION} and kind in {'message','checkpoint'}:continue
        if tid not in tasks:continue
        t=tasks[tid];t['updated_at']=event.get('ts');t['latest_event']=receipt
        for link in event.get('links',[])[:8]:
            if isinstance(link,dict) and isinstance(link.get('href'),str):
                compact={'label':str(link.get('label') or 'Native evidence link')[:200],'href':link['href'][:2000]}
                if compact not in t['links']:t['links'].append(compact)
        t['links']=t['links'][-8:]
        if kind=='task_proposal_applied' and version==VERSION:
            for field,pair in p.get('changes',{}).items():
                if field in {'title','description','priority','column','owner','dependsOn','acceptance'}:t[field]=pair['after']
            if 'column' in p.get('changes',{}):t['readinessWaiver']=None;t['latest_status_event']={**receipt,'reason':p.get('reason','')}
        elif kind=='task_updated':
            for key in ['title','description','priority','milestone','epic','node','lane','estimate','estimateScale']:
                if key in p:t[key]=p[key]
            if 'dependsOn' in p:t['dependsOn']=strings(p['dependsOn'])
            if isinstance(p.get('acceptance'),list):t['acceptance']=p['acceptance']
            if 'readinessWaiver' in p:t['readinessWaiver']=waiver(p['readinessWaiver'])
        elif kind=='task_assigned':t['owner']=p.get('owner') or p.get('to') or t['owner']
        elif kind=='task_moved':
            t['column']=p.get('to') or p.get('column') or t['column'];t['readinessWaiver']=waiver(p.get('readinessWaiver')) if t['column']=='ready' else None
        elif kind=='task_status_changed':
            candidate=str(p.get('status') or '').strip().lower().replace('-','_').replace(' ','_')
            candidate={'complete':'done','completed':'done','active':'in_progress','started':'in_progress'}.get(candidate,candidate)
            if candidate in COLUMNS:t['column']=candidate
        elif kind=='task_blocked':
            t['column']='blocked';t['blockers'].append({**receipt,'reason':str(p.get('reason') or 'Blocked without reason.')[:1000],'cleared':False})
            t['blockers']=t['blockers'][-16:]
        elif kind=='task_unblocked':
            for b in t['blockers']:b['cleared']=True
            t['column']=p.get('nextColumn') or 'ready';t['readinessWaiver']=waiver(p.get('readinessWaiver')) if t['column']=='ready' else None
        elif kind=='task_comment':t['latest_comment']={**receipt,'text':str(p.get('body') or p.get('comment') or '')[:1000]}
        elif kind=='review_decision':t['last_review']={**receipt,'decision':p.get('decision'),'note':str(p.get('note') or '')[:1000],'evidenceHref':p.get('evidenceHref'),'targetColumn':p.get('targetColumn')}
        if kind in {'task_moved','task_status_changed','task_blocked','task_unblocked'}:t['latest_status_event']={**receipt,'reason':str(p.get('reason') or '')[:1000]}
    return list(tasks.values())
