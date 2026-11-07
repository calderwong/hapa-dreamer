"""Passive capability map backed by the cycle engine's execution order and saved runs."""
from .cycle import ORDER, dependencies_ready
from .service import unpack
from .store import Refusal, now

# Human-facing explanations supplement, but never change, the execution contract.
CAPABILITIES = {
 0: ('Turns & mining','discussions','Capture selected chats → read exact messages → review mined candidates.', 'AI chats, agent harnesses and saved Turns', 'Attributed Turns; candidate ideas, lessons and Cards', 'Explicit capture; agent-assisted mining', 'Codex capture is connected. Other harness capture and unattended mining remain incomplete.'),
 7: ('Photos & videos','media','Discover changes → preserve originals → index → review media for cultivation.', 'Apple Photos identities, existing media and processing receipts', 'Searchable media evidence and selected cultivation material', 'Explicit native media work', 'Native pauses remain binding. Selected deliveries are connected; whole-library coverage remains incomplete.'),
 1: ('History & intentions','intentions','Read covered Turn dates and existing Chapters/Volumes; compare thinking and work against intentions.', 'Turns, Library history, goals and intentions', 'Cited history reviews and intention/outcome comparisons', 'Read and author a review', 'Existing history is reused; a review is not an automatic rewrite of the full Library.'),
 2: ('Repositories & nodes','overview','Discover source roots → measure code/docs → assess UI, CLI, API, origin and documentation.', 'Current filesystem sources, manifests and repository documentation', 'Repository inventory, assessments, gaps and footprint telemetry', 'Automatic metadata observation; explicit deeper review', 'Source indicators are available across the discovered inventory. Runtime compliance and utility judgments still require review.'),
 8: ('Ecosystem Truth','truth','Compare intentions, prior honest views and current evidence; preserve conflicts and open gaps.', 'History reviews, source assessments and prior Truth editions', 'Maintained, qualified view of what exists and what remains', 'Attributed synthesis and review', 'Existing Truth readers and editions are connected; ecosystem-wide propagation is incomplete.'),
 3: ('Story & knowledge gaps','story','Frame the story, connect entities and claims, and identify questions or areas to monitor.', 'Truth, intentions, history and source evidence', 'Story graph, research gaps and monitoring briefs', 'Author framing; explicitly prepare watches', 'A watch checks selected saved sources; it does not autonomously research or install a schedule.'),
 4: ('Research & knowledge','story','Freeze a question → research and challenge findings → save a dossier → deliver and verify in Second Brain.', 'Knowledge gaps, briefs, citations and contrary evidence', 'Research findings, dossiers and acknowledged knowledge records', 'Agent-assisted research; explicit delivery', 'Autonomous provider dispatch is incomplete. Saving a dossier and acknowledged delivery are distinct.'),
 5: ('Boards & priorities','work','Review ecosystem boards, dependencies and priorities; propose changes and reconcile authorized delivery.', 'Board history, research findings, intentions and open work', 'Priority recommendations, versioned proposals and delivery receipts', 'Review/propose; explicit owner write', 'All known boards are readable; configured direct delivery is scoped to Dreamer’s board.'),
 9: ('Narrative & Lore','narrative','Cultivate thinking and events into Lore, Chapters, Books, Volumes and a ≤500-word synopsis; consider Cards alongside Lore.', 'Turns, Library, media, research and reviewed outcomes', 'Attributed Narrative editions; Card designs or an explicit no-candidate decision', 'Agent/operator authorship and review', 'Lore and factual claims retain distinct labels. Autonomous model cultivation remains incomplete.'),
 10: ('Cards & artwork','cards','Freeze six-field designs and prompts → queue a model run → import → generate when authorized → read artwork/custody receipts.', 'Reviewed designs, Card sets and frozen model settings', 'Visible Card queue, images, model comparisons and retained run history', 'Queue preparation; separate explicit generation', 'Queue preparation is not finished artwork. Paid generation and publication retain separate controls.'),
 11: ('Dashboard & discovery','overview','Expose the cycle, source freshness, outputs, queues and gaps; search across existing owners.', 'Stage results, metadata measurements and source indexes', 'Updating dashboard, searchable outputs and drill-downs', 'Passive reads and enabled metadata updates', 'A linked dashboard is not proof that every product requirement is complete.'),
 6: ('Context handoff','dreaming','Summarize selected work, its exact outputs, unresolved holds and the next useful action.', 'All selected stage dispositions and linked output editions', 'Saved context packet and attributed briefing for the next reader', 'Explicit compilation after pending actions', 'Held work can remain in an honest handoff. Compilation does not mark that work complete.'),
}


def view(app, run_id='', after=0, limit=30):
    if after < 0 or not 1 <= limit <= 100:
        raise Refusal('flow_query','Invalid cycle page.',400)
    with app.store.connect() as db:
        rows=list(db.execute("SELECT rowid,* FROM runs WHERE rowid>? AND json_extract(manifest,'$.kind')='dream_cycle' ORDER BY rowid LIMIT ?",(after,limit+1)))
        total=db.execute("SELECT count(*) FROM runs WHERE json_extract(manifest,'$.kind')='dream_cycle'").fetchone()[0]
        choices=[]
        for row in rows[:limit]:
            r=app.run_summary(db,unpack(row))
            choices.append({k:r.get(k) for k in ('id','purpose','effective_state','status','updated_at','rowid')})
    run=app.run(run_id) if run_id else None
    if run and run['manifest'].get('kind')!='dream_cycle':
        raise Refusal('cycle_not_found','Choose a saved dreaming cycle.',404)
    plans={p['step']:p for p in run['manifest']['stages']} if run else {}
    units={int(u['stage']):u for u in run['units']} if run else {}
    steps=[];edges=[]
    for ordinal,step in enumerate(ORDER,1):
        title,route,work,inputs,outputs,mode,limits=CAPABILITIES[step]
        item=dict(step=step,order=ordinal,title=title,route=route,work=work,inputs=inputs,outputs=outputs,mode=mode,limits=limits)
        if run:
            p=plans[step];u=units[step];result=u.get('result',{})
            deps=[s for s in ORDER if s!=6 and plans[s]['action']!='not_requested'] if p['action']=='context' else p['depends_on']
            edges.extend({'from':s,'to':step,'kind':'handoff' if p['action']=='context' else 'dependency'} for s in deps)
            item['execution']={'state':u['status'],'action':p['action'],'depends_on':deps,'dependencies_ready':dependencies_ready(p,run['units']), 'reason':result.get('withheld') or result.get('reason') or result.get('hold_reason') or '', 'no_progress':result.get('no_progress',False),'updated_at':u['updated_at'],'outputs':result.get('outputs',[]),'attempts':result.get('attempts')}
        steps.append(item)
    return {'version':'hapa.dreamer.execution-flow.v1','checked_at':now(),'order':ORDER,'steps':steps,'edges':edges,
        'run':({k:run.get(k) for k in ('id','purpose','status','effective_state','stop_reason','updated_at','visibility','cycle_telemetry')} if run else None),
        'cycles':choices,'total_cycles':total,'next_after':choices[-1]['rowid'] if len(rows)>limit else None,
        'meaning':'Numbers 1–12 show execution position; R0–R11 identify the original requirements. Order is the engine’s default traversal, not a mandatory dependency chain. Selected cycles retain their own dependencies. Context waits for pending actions and records holds.'}
