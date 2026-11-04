"""Cited intentions and bounded history comparisons; no inferred execution authority."""
import json
from datetime import datetime
from .store import Refusal

SECTIONS = {
    'intended': 'What was intended', 'attempted': 'What was attempted',
    'reported_results': 'Reported results', 'observed_results': 'Independently observed results',
    'decisions_corrections': 'Decisions and corrections', 'direction_changes': 'Why direction changed',
    'remaining_work': 'Remaining work', 'learning': 'Useful learning',
    'patterns': 'Repeated effort, failures or conflicting interpretations', 'evidence_gaps': 'Evidence gaps',
}


def text(obj, key, maximum=4000):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise Refusal('invalid_intention', key + ' needs nonempty bounded text.', 400)
    return value


def timestamp(value):
    if value is None: return
    try:
        if not isinstance(value, str) or len(value) > 40: raise ValueError()
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if dt.tzinfo is None: raise ValueError()
        return dt
    except ValueError:
        raise Refusal('invalid_intention_time', 'Use a timezone-bearing ISO time or null when unknown.', 400)


def citations(values, refs):
    if not isinstance(values, list) or not values or len(values)>16 or any(not isinstance(x,str) or x not in refs for x in values):
        raise Refusal('uncited_history_claim', 'Each claim needs 1–16 exact evidence IDs included in the record sources.', 400)


def validate(app, db, kind, body, refs, previous=None):
    if not refs: raise Refusal('evidence_required', 'Intentions and history reviews need exact source evidence.', 400)
    text(body, 'author', 200)
    if kind == 'goal':
        text(body, 'text'); text(body, 'subject', 500); text(body, 'time_note', 1000)
        if body.get('objective_type') not in {'goal','intention','research_question','work_item'}:
            raise Refusal('invalid_objective_type', 'Choose a goal, intention, research question or work item.', 400)
        if body.get('basis') not in {'human_stated','source_declared','inferred'}:
            raise Refusal('invalid_intention_basis', 'Distinguish a human statement, source declaration and inference.', 400)
        if body.get('status') not in {'active','superseded','abandoned','unresolved'}:
            raise Refusal('invalid_intention_status', 'Choose active, superseded, abandoned or unresolved.', 400)
        if 'known_at' not in body: raise Refusal('invalid_intention_time', 'Record when known, or null with a time note.',400)
        timestamp(body['known_at'])
        if body['basis']=='human_stated':
            human = False
            for ref in refs:
                row=db.execute('SELECT kind,locator FROM evidence WHERE id=?',(ref,)).fetchone()
                if row and row['kind']=='turn_message' and json.loads(row['locator']).get('role')=='user': human=True
            if not human: raise Refusal('human_source_required', 'A human-stated intention needs a pinned original user message; declarations or summaries are separate bases.', 400)
        for name in ['priority','deadline']:
            control=body.get(name)
            if control is not None:
                if not isinstance(control,dict): raise Refusal('invalid_intention_control','Priority/deadline must be cited or null.',400)
                text(control,'value',200);text(control,'time_note',1000)
                citations(control.get('source_refs'),refs)
                if 'known_at' not in control: raise Refusal('invalid_intention_time','Record when priority/deadline was known, or null.',400)
                timestamp(control['known_at'])
        if previous:
            text(body,'change_reason',2000);citations(body.get('change_evidence'),refs)
        body['schema']='hapa.dreamer.intention.v1'
    else:
        text(body,'selection',4000);text(body,'time_note',1000)
        if type(body.get('retrospective')) is not bool: raise Refusal('invalid_perspective','Explicitly label retrospective comparison.',400)
        if 'as_of' not in body: raise Refusal('invalid_intention_time','Record comparison cutoff, or null with a time note.',400)
        cutoff=timestamp(body['as_of'])
        if not body['retrospective'] and cutoff is None:raise Refusal('unknown_comparison_cutoff','An as-known comparison requires an exact cutoff.',400)
        objectives=body.get('objectives')
        if not isinstance(objectives,list) or not 1<=len(objectives)<=16: raise Refusal('objective_required','Pin 1–16 exact intention editions.',400)
        seen=set()
        for obj in objectives:
            if not isinstance(obj,dict) or not isinstance(obj.get('id'),str) or type(obj.get('revision')) is not int: raise Refusal('invalid_objective','Pin an intention ID and integer revision.',400)
            pair=(obj['id'],obj['revision'])
            if pair in seen:raise Refusal('duplicate_objective','An objective edition occurs twice.',400)
            seen.add(pair)
            row=db.execute('SELECT kind,digest,body FROM records WHERE id=? AND revision=?',pair).fetchone()
            if not row or row['kind']!='goal' or json.loads(row['body']).get('schema')!='hapa.dreamer.intention.v1':raise Refusal('invalid_objective','Use a qualified saved intention edition.',400)
            app.permitted_record(db,*pair)
            if obj.get('digest',row['digest'])!=row['digest']:raise Refusal('objective_revision_changed','The supplied objective digest does not match its edition.',400)
            obj['digest']=row['digest']
            if not body['retrospective']:
                known=timestamp(json.loads(row['body']).get('known_at'))
                if known is None or known>cutoff:raise Refusal('later_or_unknown_evidence','Use a retrospective comparison when an intention was known later or its time is unknown.',400)
        sections=body.get('sections')
        if not isinstance(sections,dict) or set(sections)!=set(SECTIONS):raise Refusal('incomplete_history_review','Every comparison dimension needs an explicit disposition.',400)
        for name,section in sections.items():
            if not isinstance(section,dict):raise Refusal('invalid_history_section','Each dimension must be a structured assessment.',400)
            disposition=section.get('disposition'); claims=section.get('claims')
            if disposition not in {'documented','no_evidence_in_selection'} or not isinstance(claims,list) or len(claims)>8:raise Refusal('invalid_history_section','Use documented claims or an explicit evidence gap; at most 8 claims per dimension.',400)
            if disposition=='no_evidence_in_selection':
                text(section,'reason',2000)
                if claims:raise Refusal('invalid_history_section','An evidence-gap disposition cannot also contain affirmative claims.',400)
                continue
            if not claims:raise Refusal('uncited_history_claim','A documented dimension requires a cited claim.',400)
            for claim in claims:
                if not isinstance(claim,dict):raise Refusal('invalid_history_claim','Use a structured cited claim.',400)
                text(claim,'text');text(claim,'time_note',1000);citations(claim.get('source_refs'),refs)
                if claim.get('basis') not in {'source_report','direct_observation','inference'}:raise Refusal('invalid_claim_basis','Distinguish report, observation and inference.',400)
                if 'observed_at' not in claim:raise Refusal('invalid_intention_time','Claim time must be explicit, or null.',400)
                observed=timestamp(claim['observed_at'])
                if not body['retrospective'] and (observed is None or observed>cutoff):raise Refusal('later_or_unknown_evidence','Use retrospective analysis for later or undated observations.',400)
                if name=='reported_results' and claim['basis']!='source_report':raise Refusal('report_basis_required','Reported results remain source reports.',400)
                if name=='observed_results':
                    if claim['basis']!='direct_observation':raise Refusal('verification_required','An observed result needs a direct observation, not a report or inference.',400)
                    proof=claim.get('verification')
                    if not isinstance(proof,dict):raise Refusal('verification_required','Name verifier, method, scope and limitations.',400)
                    for key in ['verifier','method','scope','limitations']:text(proof,key,2000)
        body['schema']='hapa.dreamer.history-review.v1'
    body['authority']='authored_assessment_not_execution_permission_or_human_acceptance'
