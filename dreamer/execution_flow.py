"""Passive capability map backed by the cycle engine's execution order and saved runs."""
from .cycle import ORDER, dependencies_ready
from .service import unpack
from .store import Refusal, now
from .flow_notes import INTRO, GLOSSARY, NOTES

# Human-facing explanations supplement, but never change, the execution contract.
CAPABILITIES = {
 0: ('Turns & mining','discussions','Capture selected conversations → read the original messages → review useful ideas.', 'AI conversations, the tools agents work in, and previously captured Turns', 'Conversations linked to their authors and sources; proposed ideas, lessons and Cards', 'Explicit capture; agent-assisted mining', 'Codex conversation capture is connected. Capture from other agent tools and mining without a person or agent directing the work remain incomplete.'),
 7: ('Photos & videos','media','Find new or edited media → preserve originals → make it searchable → choose useful material.', 'Selected Apple Photos items, existing files and saved processing results', 'Searchable descriptions linked to original photos or videos, plus material selected for further work', 'Explicit native media work', 'Processing uses the existing media apps and respects their pauses. Selected batches are connected; the whole library is not yet fully covered.'),
 1: ('History & intentions','intentions','Read covered Turn dates and existing Chapters/Volumes; compare thinking and work against intentions.', 'Turns, Library history, goals and intentions', 'Cited history reviews and intention/outcome comparisons', 'Read and author a review', 'Existing history is reused; a review is not an automatic rewrite of the full Library.'),
 2: ('Repositories & nodes','overview','Find project code → measure code and documentation → inspect interfaces, origin and documentation coverage.', 'Project folders, application descriptions and repository documentation', 'A current project inventory, source assessments, missing requirements and code/documentation measurements', 'Automatic metadata observation; explicit deeper review', 'Source indicators are available across the discovered inventory. Runtime compliance and utility judgments still require review.'),
 8: ('Ecosystem Truth','truth','Compare what was intended with prior assessments and current evidence; explain disagreements and missing information.', 'History reviews, source assessments and prior Truth editions', 'An updated account of what exists, what is demonstrated, and what remains unfinished or uncertain', 'Automatic task reconciliation at Truth stage; attributed synthesis for broader claims', 'Every new cycle includes task reconciliation. Its saved changes and remaining work feed context; live attention reads owning boards every 15 seconds while open. Broader claim review still needs substantive evidence.'),
 3: ('Story & knowledge gaps','story','Frame the story, connect entities and claims, and identify questions or areas to monitor.', 'Truth, intentions, history and source evidence', 'Story graph, research gaps and monitoring briefs', 'Author framing; explicitly prepare watches', 'A watch checks selected saved sources; it does not autonomously research or install a schedule.'),
 4: ('Research & knowledge','story','Define a question → investigate and challenge the answer → write findings → save and verify reusable knowledge.', 'Knowledge gaps, briefs, citations and contrary evidence', 'Research findings, dossiers and acknowledged knowledge records', 'Agent-assisted research; explicit delivery', 'Dreamer does not yet independently launch research models. A local findings document and a verified knowledge record in Second Brain are separate results.'),
 5: ('Boards & priorities','work','Review task boards and what must happen first; propose priority changes and verify any authorized updates.', 'Board history, research findings, intentions and open work', 'Priority recommendations, versioned proposals and delivery receipts', 'Review/propose; explicit owner write', 'Known boards can be read. Directly applying a change is currently configured for Dreamer’s own board; other boards remain review-and-proposal work.'),
 9: ('Narrative & Lore','narrative','Cultivate thinking and events into Lore, Chapters, Books, Volumes and a ≤500-word synopsis; consider Cards alongside Lore.', 'Turns, Library, media, research and reviewed outcomes', 'Narrative editions with named authors and sources; Card designs, or a recorded explanation that no useful Card was found', 'Agent/operator authorship and review', 'Lore and factual history remain separately labeled. A person or agent still authors and reviews the content.'),
 10: ('Cards & artwork','cards','Save reviewed designs and prompts → queue a model run → generate when authorized → inspect artwork and its history.', 'Reviewed Card designs, selected sets and saved model settings', 'Visible Card queue, images, model comparisons and retained run history', 'Queue preparation; separate explicit generation', 'Queue preparation is not finished artwork. Paid generation and publication retain separate controls.'),
 11: ('Dashboard & discovery','overview','Show what changed, when sources were checked, what was produced and what is waiting; help readers find the details.', 'Stage results, metadata measurements and source indexes', 'Updating dashboard, searchable outputs and drill-downs', 'Passive reads and enabled metadata updates', 'A linked dashboard is not proof that every product requirement is complete.'),
 6: ('Context handoff','dreaming','Summarize selected work, its exact outputs, unresolved holds and the next useful action.', 'The status of each selected step and links to the exact results it used or produced', 'A saved briefing with an identified author, result links and next actions', 'Explicit compilation after pending actions', 'Held work can remain in an honest handoff. Compilation does not mark that work complete.'),
}


def view(app, run_id='', after=0, limit=30):
    from .pipeline_lanes import read as read_lanes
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
    from .flow_metrics import collect
    counters=collect(app)
    steps=[];edges=[]
    for ordinal,step in enumerate(ORDER,1):
        title,route,work,inputs,outputs,mode,limits=CAPABILITIES[step]
        item=dict(step=step,order=ordinal,title=title,route=route,work=work,inputs=inputs,outputs=outputs,mode=mode,limits=limits,notes=NOTES[step],metrics=counters[step])
        if run:
            p=plans[step];u=units[step];result=u.get('result',{})
            deps=[s for s in ORDER if s!=6 and plans[s]['action']!='not_requested'] if p['action']=='context' else p['depends_on']
            edges.extend({'from':s,'to':step,'kind':'handoff' if p['action']=='context' else 'dependency'} for s in deps)
            item['execution']={'state':u['status'],'action':p['action'],'depends_on':deps,'dependencies_ready':dependencies_ready(p,run['units']), 'reason':result.get('withheld') or result.get('reason') or result.get('hold_reason') or '', 'no_progress':result.get('no_progress',False),'updated_at':u['updated_at'],'outputs':result.get('outputs',[]),'attempts':result.get('attempts')}
        steps.append(item)
    return {'version':'hapa.dreamer.execution-flow.v1','checked_at':now(),'pipelines':read_lanes(app),'order':ORDER,'steps':steps,'edges':edges,'introduction':INTRO,'glossary':GLOSSARY,
        'run':({k:run.get(k) for k in ('id','purpose','status','effective_state','stop_reason','updated_at','visibility','cycle_telemetry')} if run else None),
        'cycles':choices,'total_cycles':total,'next_after':choices[-1]['rowid'] if len(rows)>limit else None,
        'meaning':'Numbers 1–12 show execution position; R0–R11 identify the original requirements. Order is the engine’s default traversal, not a mandatory dependency chain. Selected cycles retain their own dependencies. Context waits for pending actions and records holds.'}
