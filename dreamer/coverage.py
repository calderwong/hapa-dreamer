"""Declared acquisition routes joined to saved owner coverage, never live scraping."""
import json

# Routes were reviewed in requirements v0.2 and the installed Turn Miner skill.
# These describe discovery, not an instruction or grant to run an importer.
ROUTES=[
 ('OpenAI','ChatGPT / OpenAI','hapa-turns-ledger','Conversation export → native corpus/reading edition','Branches, edits and current-path selection must survive; open chats may postdate the captured export.'),
 ('Codex','Codex','hapa-turns-ledger','Rollout JSONL / thread registry → native corpus','Human, delegated, injected, tool and compaction records differ; active partial tails may remain outside capture.'),
 ('Hermes','Hermes','hapa-turns-ledger','Base/profile SQLite session snapshots → native corpus','Profile and actor boundaries matter; a snapshot is not live harness freshness.'),
 ('Grok','Grok','hapa-turns-ledger','Saved web DOM captures / CLI JSONL → existing owner adapters','Capture time is not an exact message time; remote/export completeness is unknown.'),
 ('NotebookLM','NotebookLM','hapa-second-brain','Saved HTML chat histories → Turn Miner','Notebook metadata supplies context, not exact message time; Dreamer reader not integrated.'),
 ('Gemini','Gemini','hapa-second-brain','Registered Takeout fragments → Turn Miner','Known Gems/Scheduled Actions fragments do not establish complete chat history; Dreamer reader not integrated.'),
 ('Windsurf','Windsurf','hapa-turns-ledger','Native trajectory exports / existing Ledger corpus; legacy metadata via Turn Miner','Readable trajectories, metadata proxies and opaque Cascade payloads have different evidence classes; no inferred exact turns from binary payloads.'),
 ('Antigravity','Antigravity','hapa-second-brain','Readable local brain/task artifacts → Turn Miner','Objective proxies and response trails are not exact missing user prompts; Dreamer reader not integrated.'),
 ('Pi','Pi','hapa-turns-ledger','Existing owner session snapshots → native corpus','Captured branches and uncertain origin remain attributed; no new capture is implied.'),
 ('Bionic','Bionic','hapa-turns-ledger','Existing owner snapshot/corpus adapter','Unknown time and origin remain explicit; local indexing does not establish every source interaction.'),
 ('Devin','Devin','unresolved','Adapter discovery / supported export intake required','No qualified reader in this Dreamer source selection; no account access or absence claim.'),
 ('Claude','Claude','unresolved','Adapter discovery / supported export intake required','No qualified reader in this Dreamer source selection; no account access or absence claim.')
]


def inventory(app):
    with app.store.connect() as db:
        snaps=[dict(r) for r in db.execute("SELECT id,status,observed_at,watermark,body FROM sources WHERE kind='ledger' ORDER BY id")]
    observations={}
    for snap in snaps:
        body=json.loads(snap['body'])
        for row in body.get('sources',[]):
            observations.setdefault(row['source'],[]).append({'registered_source':snap['id'],'snapshot_status':snap['status'],
                'dreamer_read_at':snap['observed_at'],'watermark':snap['watermark'],
                'indexed_messages':row.get('messages'),'unknown_time':row.get('unknown_time'),'unresolved_origin':row.get('unresolved_origin'),
                'reading_edition':(body.get('edition') or {}).get('edition'),'reading_edition_created_at':(body.get('edition') or {}).get('created_at')})
    with app.store.connect() as db:
        native=db.execute("SELECT * FROM sources WHERE id='second-brain-chats'").fetchone()
    if native:
        for row in json.loads(native['body']).get('families',[]):
            name={'notebooklm':'NotebookLM','antigravity':'Antigravity','gemini':'Gemini'}.get(row['platform'])
            if name and row['declared_messages']:
                observations.setdefault(name,[]).append({'registered_source':native['id'],'snapshot_status':native['status'],'dreamer_read_at':native['observed_at'],'watermark':native['watermark'],'indexed_messages':row['declared_messages'],'count_basis':'Native thread declarations, not independent message recount','imported_update':row['imported_update'],'reading_edition':None})
    routes=list(ROUTES)
    for source in observations:
        if source not in {r[0] for r in routes}:routes.append((source,source,'native registered Ledger','Existing selected Ledger source','Newly observed source family; route qualification still required.'))
    items=[]
    for source,label,owner,route,limits in routes:
        observed=observations.get(source,[])
        if source in {'NotebookLM','Antigravity','Gemini'} and observed:
            route='Discussions → Second Brain captured conversations → native message → exact citation → mining/Lore'
            limits='Exported messages and task-artifact proxies stay distinct; unknown source times, missing transcripts and remote coverage remain explicit.'
        items.append({'source':source,'label':label,'owner':owner,'adapter_route':route,
            'disposition':'partial' if observed else 'unavailable_in_dreamer',
            'access_class':'saved private owner index, read-only' if observed else 'documented discovery route only; no Dreamer data access',
            'profile_scope':'selected owner index; per-account/profile completeness unverified',
            'source_boundary':'captured indexed revisions only' if observed else 'no captured records registered in this Dreamer selection',
            'observations':observed,'last_capture':None,'last_capture_meaning':'not supplied by the saved source-statistics adapter; edition creation and Dreamer read times are separate',
            'missing_ranges':'not enumerated; remote/live/account denominator unknown','limitations':limits,
            'next_action':'Review owner capture receipts and frozen incremental delta before authorized acquisition.' if observed else 'Resolve the supported owner/export route, qualify its read adapter and record capture boundaries.',
            'dispatch':'none; native pauses, deadlines and delivery controls unchanged'})
    return {'items':items,'inventory_basis':'known families reviewed in requirements v0.2 plus families reported by saved registered Ledger observations',
        'scope':'discovery inventory; not a universal account/window census or acquisition-completeness claim',
        'denominators':{'known_families':len(items),'families_with_saved_index':sum(bool(i['observations']) for i in items),'remote_total':None},
        'count_rule':'message revisions are not reading placements or accepted Hapa Turns; multiple registered observations are not summed',
        'routes_reviewed_on':'2026-11-04','evidence':['docs/REQUIREMENTS.md#5-step-0--gather-turns-mine-cards-generate-lore','/Users/calderwong/.agents/skills/hapa-turn-miner/SKILL.md'],
        'freshness':'saved owner observation; does not probe current source files or start capture'}
