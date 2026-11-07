"""Human ecosystem account over existing, updating measurements. No owner writes."""
import json
import zlib
from pathlib import Path
from collections import Counter
from .store import now, Refusal, digest
from .repository_origins import breakdown

# Editorial framing, not live proof. Native descriptions/stages/work below update
# from the existing observer. Readers can open the complete framing documents.
AREAS = [
 dict(id='memory',title='Memory, knowledge & dreaming',icon='history',tone='knowledge',
      purpose='Keep conversations, research and creative history useful across people, agents and context windows.',
      provides='Second Brain connects source messages, Turns, skills and lineage. Wiki owns approved canon; Lore and Lance provide chronicle and retrieval. Dreamer reviews these with media, story and work; Graphify compiles their relationships.',
      gap='Captured and indexed history is only part of the source universe. Dreamer’s full release and whole-library processing remain open; its selected successful cycle is not fleet-wide automation.',route='library'),
 dict(id='apps',title='Creative & operator workspaces',icon='dashboard',tone='node',
      purpose='Give humans places to write, learn, play and direct the ecosystem.',
      provides='Dev Proto brings Cards and chat into workspaces. Wisdom Studio supports Card-guided writing; Writers Room connects story and character history. Catalog combines retail operations, Card discovery and analytics. Black Horizon turns node telemetry into a navigable fleet.',
      gap='Maturity varies by app: working MVPs coexist with sketches and experiments. Subscriber App is a static concept; broad network participation and physical-phone fleet interaction are not universally qualified.',route='work'),
 dict(id='media',title='Avatars, media & local inference',icon='media',tone='media',
      purpose='Turn ideas and source material into images, voices, music, video and spatial assets.',
      provides='Avatar Builder combines Cards, Tarot Library and 3D Draw. MLX Station coordinates generation; Trellis and LiTo adapt image-to-3D engines. Drama routes narration, Song Registry holds music metadata, and Code2Video builds reviewable video versions.',
      gap='Hapa adapters and upstream engines have different owners. Video generation includes scaffolds; music visualization has pending native runtime gaps. Quality, engine availability and publication need project-specific evidence.',route='media'),
 dict(id='cards',title='Cards, contracts & world state',icon='cards',tone='protocol',
      purpose='Make creative objects reusable across apps while preserving their origin, changes and responsibilities.',
      provides='Overcard supplies shared Hands, Decks, placements and formations. Overwind’s declared Card Plane v1 stores acknowledged subscriber history and serves search. Anvil evaluates/forges; Janus records world events; Arena supplies experimental headless match authority.',
      gap='A local Card, an acknowledged subscriber event and an approved canon entry are separate states. Adoption is per producer; a released shared contract does not establish every app’s integration.',route='cards'),
 dict(id='ops',title='Discovery, design & operations',icon='repository',tone='node',
      purpose='Help people find the right app, understand its contract and coordinate changes.',
      provides='Node Space is the front door for discovery, service checks and flow authoring. Overwatch carries operational knowledge and work history. Maintenance and design tools keep shared conventions visible.',
      gap='Discovery proves a location or declaration, not a running service. The filesystem inventory contains working copies and build outputs as well as named projects; missing board links require reconciliation.',route='work'),
 dict(id='trust',title='Agents, identity & trust',icon='truth',tone='work',
      purpose='Know which actor owns an action, what it may do and where its outcome is recorded.',
      provides='Agent Registry carries identity and discovery. Telemetry observes services; task nodes coordinate work. Keys and Crypto provide local authority tools. Red Team is an authorized defensive watchtower and repair workbench.',
      gap='Identity registration, permissions, runtime health and accepted outcomes need separate evidence. A repository checklist alone cannot certify security or successful cross-node operation.',route='work'),
 dict(id='support',title='Archives, builds & reference material',icon='context',tone='knowledge',
      purpose='Retain earlier work and supporting material without presenting every copy as a distinct application.',
      provides='Historical snapshots, capsules, generated packages, reference stores and explicitly categorized build/archive locations remain searchable. Their paths and exact source observations are retained.',
      gap='These locations are part of the inventory, not automatically active products. Repeated names do not prove duplicates; relationships stay explicit. Restoration is outside this work.',route='work'),
 dict(id='unplaced',title='Additional workspaces & project relationships',icon='research',tone='work',
      purpose='Expose the part of the inventory that the existing maps cannot yet explain reliably.',
      provides='Filesystem-discovered source and board-declared workspaces remain visible even when there is no useful purpose, explicit family or maturity declaration.',
      gap='Their code exists, but association with Hapa is not authorship or usability. Review the individual purpose, origin and board links before promoting them into the named capability map.',route='work')]
GROUPS={'Primary app and work surfaces':'apps','AI, generation, music, and media':'media',
        'Cards, indexes, protocol, and world state':'cards','Front door and operations':'ops',
        'Reliability, coordination, identity, and trust':'trust'}
MEMORY={'hapa_second_brain','Hapa Worldbuilding Wiki','hapa-wiki-viewer','hapa-wiki-growth-agent','hapa-lore-node','hapa-lance-node','hapa-graphify','hapa-dreamer','Hapa Raw Library Intelligence (hapa-raw-library-intelligence)'}
GUIDES={
 'intent':('Hapa shared intentions',Path('/Users/calderwong/Desktop/hapa/docs/HAPA_SHARED_GROUNDING.md')),
 'architecture':('How Hapa fits together',Path('/Users/calderwong/Desktop/hapa/docs/ECOSYSTEM_ARCHITECTURE.md')),
 'map':('Current Node Map · owner declarations',Path('/Users/calderwong/Desktop/hapa/docs/NODE_MAP.md')),
 'dreamer':('November 5 Dreamer outcomes and limits',Path(__file__).resolve().parents[1]/'docs/CURRENT_ECOSYSTEM.md')}

def guide(key):
    if key not in GUIDES:raise Refusal('unknown_guide','Unknown ecosystem guide.',404)
    title,path=GUIDES[key]
    try:
        with path.open('r') as f:text=f.read(262145)
        if len(text)>262144:raise Refusal('guide_limit','Guide exceeds this reader’s limit.')
        return dict(id=key,title=title,text=text,path=str(path),read_at=now())
    except OSError as e:raise Refusal('guide_unavailable','This source document is unavailable.',503) from e

def area_for(n):
    mapped=any(d.get('source')=='Current Node Map' for d in n.get('declarations',[]))
    if mapped and n.get('name') in MEMORY:return 'memory'
    if mapped and n.get('name')=='hapa-overcard':return 'cards'
    group=n.get('group','')
    if group in GROUPS:return GROUPS[group]
    if group in {'Archives and capsules','Build / generated path','Backup / archive path','Artifacts, exports & reference stores','System / installed software'}:return 'support'
    return 'unplaced'

def total(rows,key):
    known=[r[key] for r in rows if isinstance(r.get(key),(int,float))]
    return sum(known) if known else None

def project(nodes,boards):
    """Pure projection; keep exact IDs and every row, including unresolved roots."""
    projects=[]
    for n in nodes or []:
        p={k:n.get(k) for k in ('id','name','path','purpose','description','group','group_basis','declared_stage','board_ids','open','done','lines','words','documents','observed_at','assessment','state','runtime','declarations','capabilities','exists','readme','agent_guide','repository_kind','unavailable_board_ids','counts','measurement_note')}
        p['area']=area_for(n)
        p['map_listed']=any(d.get('source')=='Current Node Map' for d in n.get('declarations',[]))
        # Association-reason strings are not a product description.
        p['description']=n.get('description','') if p['map_listed'] else ''
        p['purpose']=n.get('purpose') or 'Purpose not yet documented in this inventory.'
        origin=(n.get('assessment') or {}).get('origin',{})
        if origin.get('method')=='Source and lineage review':
            p['reviewed_role']=origin.get('role')
            if not p['map_listed']:
                p['purpose']=origin.get('basis') or p['purpose']
                p['description']='Source-reviewed role: '+(origin.get('role') or 'Not recorded')
        projects.append(p)
    areas=[]
    for spec in AREAS:
        members=[n for n in projects if n['area']==spec['id']]
        ids={i for n in members for i in n.get('board_ids') or []}
        linked=[b for b in boards or [] if b['id'] in ids]
        areas.append(dict(spec,locations=len(members) if nodes is not None else None,
                          mapped=sum(n['map_listed'] for n in members) if nodes is not None else None,
                          board_ids=[b['id'] for b in linked],boards=len(linked) if boards is not None else None,open=total(linked,'open'),done=total(linked,'done')))
    counts=Counter()
    for b in boards or []:counts.update(b.get('counts') or {})
    return dict(projects=projects,boards=boards or [],areas=areas,
                counts=dict(locations=len(nodes) if nodes is not None else None,
                            map_listed=sum(p['map_listed'] for p in projects) if nodes is not None else None,
                            boards=len(boards) if boards is not None else None,open=total(boards or [],'open'),done=total(boards or [],'done'),
                            blocked=counts.get('blocked',0) if boards is not None else None,
                            board_states=dict(counts),unlinked_locations=sum(not p['board_ids'] for p in projects) if nodes is not None else None),
                origins=breakdown(nodes))

def view(app, watermark=None):
    from .attention import current, latest
    attention=current(app)
    groups={};rows=[];saved=None
    with app.store.connect() as db:
        saved=latest(db)
        version=digest([attention['fingerprint'],saved['run_id'] if saved else None])
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='metric_current'").fetchone():
            rows=db.execute("SELECT name,good_at,checked_at,error,data FROM metric_current WHERE name IN ('nodes','boards') ORDER BY name").fetchall()
            version=digest([[[r['name'],r['good_at'],r['checked_at'],r['error']] for r in rows],attention['fingerprint'],[saved['run_id'],saved['fingerprint']] if saved else None])
            if watermark==version:return dict(unchanged=True,watermark=version,read_at=now())
            for r in rows:
                try:d=json.loads(zlib.decompress(r['data'])) if r['data'] else {}
                except (ValueError,zlib.error,TypeError):d={}
                groups[r['name']]=dict(items=d.get('directory'),observed_at=r['good_at'],checked_at=r['checked_at'],error=r['error'],source_at=d.get('source_at'))
    result=project(groups.get('nodes',{}).get('items'),groups.get('boards',{}).get('items'))
    for area in result['areas']:
        area['attention']=[i for i in attention['items'] if i['area']==area['id']]
        area['gap']=' '.join(i['summary'] for i in area['attention'])
    attention['last_cycle']={k:v for k,v in saved.items() if k!='items'} if saved else None
    result.update(attention=attention,read_at=now(),watermark=version,sources={k:{field:v for field,v in g.items() if field!='items'} for k,g in groups.items()},
                  guides=[dict(id=k,title=v[0]) for k,v in GUIDES.items()],
                  framing='Editorial synthesis of Hapa shared intentions, ecosystem architecture, Node Map and the November 5 Dreamer review. Project declarations, assessments and board counts refresh from the saved observer; this is not a fresh fleet runtime test.',
                  framing_date='2026-11-06', refresh_seconds=15,
                  outcomes=[
                    dict(title='Conversations became searchable',text='11,340 Codex messages from 257 frozen files were captured and made searchable. This establishes that selected capture path, not coverage of all chats or harnesses.',source='dreamer',date='2026-11-05'),
                    dict(title='New media reached search',text='One still, one short video and a changed photo resource passed selected native acquisition/indexing paths. Whole-library freshness, processing and independent backup remain separate gaps.',source='dreamer',date='2026-11-05'),
                    dict(title='Work crossed owner boundaries',text='Second Brain acknowledged a cited research dossier; Overwatch acknowledged one exact board proposal. A saved twelve-stage composition reused those outcomes; it did not rerun or qualify every pipeline.',source='dreamer',date='2026-11-05')])
    return result
