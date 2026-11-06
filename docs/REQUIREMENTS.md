---
title: hapa-dreamer — Product and system requirements
version: 0.2
date: 2026-11-04
status: target-requirements-build-in-progress
author: Codex /root for Calder
project_id: hapa-app-hapa-dreamer
visibility: local-private
---

# hapa-dreamer

**A purpose-driven review cycle that turns Hapa’s accumulated conversations, photos/videos, history, repositories and knowledge into an evidence-linked understanding of where Hapa is going, what it needs to learn, and what work deserves attention next.**

This document defines the full target for Calder’s steps 0–11. Calder subsequently authorized building the application and draining its board; this is no longer a planning-only task. A local prototype exists, with incomplete integration and acceptance. Requirements marked **shall** remain delivery obligations, not claims of implementation. Numerical defaults are design targets until measured. Follow the current [delivery review](DELIVERY_REVIEW.md): architecture and integrated user journeys first; restoration is deferred. Existing native pauses and historical permission limits remain in force.

## 1. Product intention and success

Hapa should retain the connection between intention, research, decision, attempt, outcome and lesson across tools and context windows. Dreamer makes those connections inspectable, notices important omissions and contradictions, and proposes useful next work. The human should be able to ask: “What changed? Why does it matter to our goals? What evidence supports it? What remains uncertain? What should we do next?”

The primary user is Calder. Additional consumers are explicitly authorized agents and Hapa owner applications. Dreamer is a coordinator and author of review proposals. It does not become the raw-history owner, replace existing authoring tools, or acquire authority by reading a past conversation.

The first usable release succeeds when Calder can run one finite review over a real, selected slice; read a factual brief; expand a claim to its source; inspect one meaningful repository/goal mismatch; review a research answer and its uncertainty; inspect a proposed board change; and hand the result to a new context without reloading the corpus. Broad ecosystem coverage grows after that path works.

### User journeys

1. **Catch up:** choose a project or intention and a time window; see changes since the last reviewed cycle, missing sources and unfinished questions; open decisive evidence.
2. **Investigate a mismatch:** move from an intended capability to repository evidence and board state; distinguish implemented, tested, deployed and accepted; propose an owner-routed correction.
3. **Learn deliberately:** choose a consequential gap; inspect the research brief and allowance; run bounded passes; retain findings, contrary evidence and remaining uncertainty.
4. **Review a story:** compare factual history, creative framing and existing canon; accept a proposal through its owner without turning fiction into fact.
5. **Discover and cultivate:** inspect new Photos/library evidence beside turns; follow it to narrative entries and six-field Cards; compare illustration runs without losing earlier work.
6. **See the whole ecosystem:** inspect intentions, capabilities, evidence-backed progress and current unknowns from one dashboard.
7. **Resume:** open a compact context packet with exact versions, omissions, current gates and the next safe action; expand only what the task needs.

## 2. Grounding in the existing ecosystem

Revision 0.2 incorporates the Photos, Truth, Narrative, Card Queue and dashboard additions. The original planning baseline remains under `revisions/v0.1`; new board events preserve the scope change.

The accompanying [ecosystem review](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/ECOSYSTEM_REVIEW.md) and [source manifest](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/sources.json) distinguish inspected source, dated documentation, existing board records and unresolved runtime state.

| Existing owner or capability | Reuse in Dreamer | Boundary / finding |
|---|---|---|
| Hapa front door and Node Space | Source discovery, owner routes, standards and shared grounding | Inventory presence is not service health; source owner wins over a stale map. |
| Hapa Second Brain / Turn Miner | Existing turn adapters, private evidence retrieval, skill/result lineage and scoped knowledge indexing | The installed skill understates newer source coverage; November 2 article and source code are more specific. No wholesale refresh as onboarding. |
| Hapa Turns Ledger | All Sources reader, immutable editions, execution units, saved enrichment, Chapter/Topic/Body/Library views and Volumes | Existing private product, not greenfield. October status documents a completed selected enrichment scope; it does not establish November freshness or complete acquisition. Preserve paused selections and owner-delivery holds. |
| Turn Ledger Volumes | Question-focused synthesis, exact input membership, earlier editions, omissions and progressive disclosure | Existing finite prototype contract; chapter-level input is not necessarily a complete semantic Chapter. Private Volume delivery is separately controlled. |
| Hapa Graphify / Hapa Narrative | Ecosystem graph projections, technical versus lore renditions, bounded neighborhood traversal | Source-declared prototype/partial surfaces. Narrative docs describe scheduled workflows; those descriptions do not prove current schedules or authorize running them. |
| Wisdom Studio / Writers’ Room | Evidence anchors, reversible proposals, continuity checks and story authoring patterns | Each retains its own authored records. Wisdom’s Overwind publication adapter is documented as planned. |
| Lore Node / Worldbuilding Wiki | Bardic records and reviewed canon destinations | Candidate lore, factual history and accepted canon remain different states; use the owner’s write route. |
| Overwind / Universal Card Plane | Acknowledged Card history, lineage and subscriber retrieval | Native owner custody, per-Card origin core, acknowledgement, search projection and canon are distinct. Fleet-wide per-Card custody is not assumed. |
| Overwatch Kanban / Quest Keeper | Event-sourced project boards, dependency evidence and ecosystem overview | Existing events own recorded task state. Dreamer proposes changes to other boards; it must not treat a Done label as fresh implementation proof. |
| Raw Library Intelligence | Existing Photos original backup, mixed-media index, saved research selections, thought dossiers and owner dashboards | Image/video lanes have independent controls; several research features are source-built but undeployed. No reset of expired video authority. |
| Repository Observatory / Productivity Metrics / Honest Discovery | Prior ecosystem snapshots, methods, compliance evidence and bounded discovery | Reconcile these views; keep declaration, runtime, usefulness and acceptance separate. |
| Avatar Builder Hell Week v2 / Dev Proto | Source-to-design pipeline, saved prompts, artwork history and native Card custody | Six-field adapter and Dreamer queue still require work; native desktop generation and read-only projected library have different routes. |
| Existing installed skills | Purpose-shaped retrieval, Turn Miner, Board Keeper, turn-to-result lineage and continuous sharpening | Resolve exact skill source/revision at dispatch; generated routing skills may be stale. No agent identity is inherited by using a skill. |

**Architecture decision needed:** the September AMP-104 decision declares the legacy turn mirror historical and twin-memory the forward plane; later Second Brain mining docs and code still expose legacy turn imports; the separate Turns Ledger now owns usable private corpus functionality. Dreamer shall resolve record-level ownership and compatibility with current owners before new cross-owner writes. This conflict does not prevent reading already authorized, available private records. Do not reopen completed corpus work merely because an older board prerequisite remains open.

## 3. Scope and operating contract

### In scope

- Manual, finite, incremental review cycles covering steps 0–11, with an early bird’s-eye dashboard.
- Incremental Photos backup/index integration, a maintained Hapa Truth projection, narrative ledger and visible Card design/artwork queues.
- Source coverage inventory; existing-owner capture/import dispatch when authorized; candidate Cards and lore.
- Evidence-linked history, repository assessment, story/knowledge graph, gaps and research dossiers.
- Read-only cross-board review with explicit, version-bound change proposals.
- Owner-mediated writeback, acknowledgement receipts and context packets.
- Later opt-in monitoring and recurrence using an existing scheduler.

### Separate actions, not implicit side effects

Implementation fixes in other repositories, changing live priorities, assigning work to people or agents, publishing canon, sending communications, paid model use, new schedules, resuming paused workers, account access expansion, media generation and bulk source migration require the applicable current authority. Existing explicit grants remain valid within their scope; the product shall not repeatedly ask for unchanged approval.

The permission model shall distinguish **inspect**, **prepare**, and **write** per action. A cycle may inspect broad metadata, prepare a private research dossier, and be permitted to write only to its own run record. It must expose that distinction before dispatch and after partial completion.

## 4. The review cycle

`scope + goals + source watermarks → (0 turns + 7 Photos/library deltas) → (1 history + 2 repositories + 8 Truth reconciliation) → 3 framing/graph/gaps → 4 research → (5 work proposals + 9 narrative + 10 Card designs/queue) → 6 context packet`

Step 11 is the dashboard across every stage. These numbers are requirement labels, not an instruction to run 7–11 only after the handoff. Refresh the Truth projection and narrative after accepted results; the context packet is assembled last. Media acquisition can be held while available saved evidence remains useful. Card design completion does not require artwork generation.

History and repository review may proceed independently over available evidence. Step 3 combines their findings. Research may feed a revised graph, history interpretation or repository finding, but must retain each pass and stop within a finite plan. Step 5 combines original evidence and new research. Step 6 includes results from 1–5 and 7–11, step-0 coverage, queue/owner holds and the current run state. No research/narrative feedback loop may expand its own frozen source scope or allowance.

**RUN-01 — Scope manifest.** Every cycle shall freeze a run ID, purpose, goals/intention revisions, requested steps, projects, permitted source families, time window, source watermarks, exclusions, selected models, permissions, storage/cost/time limits and predecessor cycle. Live input growth belongs to a later delta. The interface shall show known-but-unavailable and excluded sources separately.

**RUN-02 — Durable execution.** Units shall be keyed by stage, exact input revisions, configuration/prompt/model and intended output identity. Persist accepted output and journal before advancing cursors. Resume the same run without losing accepted units, repeating successful external writes, resetting retry/cost consumption or restarting a completed source selection. Source changes invalidate only affected derivatives.

**RUN-03 — Honest state.** Use queued, running, partial, waiting_for_owner, blocked, paused, cancelled and complete, with separate quality/review and delivery states. A completed finite selection may contain explicit unresolved units; “complete” must name its denominator. Cancellation stops admission and preserves committed results. Every stage records a disposition even when skipped.

**RUN-04 — Finite loops.** Initial proposal: one cycle at a time, one inference request at a time, at most two transport retries for demonstrably retryable failures, and no automatic semantic rewrite loop. A cycle records separate authorization deadline, execution lease, unit timeout, no-progress watchdog and commit/cleanup reserve. Actual limits must be calibrated before scale; no worker or schedule starts from this document.

## 5. Step 0 — Gather turns, mine Cards, generate lore

**ING-01 — Coverage, not a universal scraper.** “All AI-chat windows and Agent Harnesses” shall mean all known, authorized source families with an explicit disposition. Discover through registered owners and supported exports/APIs/local stores. A visible window, registry row or opaque binary is not proof of captured history. Keep a coverage matrix: source/account or local profile, owner, adapter, access class, source boundary, last capture, exact/partial/proxy/opaque status, known missing ranges, acquisition method and next action. Never fabricate denominator completeness for an unenumerable remote account.

| Source family | Inspected existing route | Required qualification |
|---|---|---|
| ChatGPT | Conversation exports; private Turn Ledger reader | Preserve branches, edits and current-path choice; exact source pointers; exports may lag open chats. |
| Codex | Rollout JSONL plus thread registry; Ledger execution-source work | Distinguish direct human requests, delegated/injected instructions, commentary, final output, tool traces and compaction. Partial live tails remain pending. |
| Hermes | Base/profile SQLite sessions and available session provenance | Snapshot consistently; keep profile/agent/model identities separate. |
| Grok | Saved web DOM captures and CLI JSONL | DOM capture time is not an invented per-message timestamp; unavailable exports remain gaps. |
| NotebookLM | Saved HTML chat histories | Notebook metadata is timestamp context, not exact turn time. |
| Gemini | Takeout fragments registered by existing miner | Known Gems/Scheduled Actions fragments do not prove full chat coverage. |
| Windsurf / Antigravity | Native trajectory Markdown, readable task artifacts, metadata and opaque source references | Mark objective proxies explicitly; no exact Turns from opaque Cascade payloads. |
| Pi / Bionic and other Ledger sources | Existing Ledger snapshot/corpus adapters | Verify current owner contracts and saved coverage; do not rebuild existing adapters from the older skill list. |
| Devin, Claude, other future chat/harness surfaces | Adapter discovery or explicit export intake | Unsupported until qualified. No claim of access or completeness based on brand name. |

**ING-02 — Turn and execution contracts.** Preserve native thread/message/branch IDs, source occurrence ID and digest, role, timestamps with precision/uncertainty, parent/child relationships and source revision. A paired human prompt/assistant response is a Turn only when provenance supports that pairing. Agent execution segments and objective proxies remain separately typed and searchable. Empty, interrupted, edited and multiple-response cases must be representable. Preserve user-visible evidence; do not seek or synthesize inaccessible model reasoning.

**ING-03 — Attribution.** Separate human, agent identity, agent instance, harness, provider, model, source author, observer and transforming process. Unknown fields remain unknown. Never equate an imported response with proof the human read or accepted it; inherited consumption labels are legacy attribution claims unless separately witnessed.

**ING-04 — Safe incremental import.** Prefer owner dry-run/status and changed-source adapters. Inspect actual command scope: the current source has platform selection flags, while older instructions suggest a full import. Use stable IDs, digest reuse, consistent snapshots and partial-tail recovery. Re-importing unchanged bytes adds no duplicate records or evidence weight; separate occurrences remain distinct. Source withdrawal produces owner-managed restrictions/tombstones and derivative invalidation, not silent history rewriting.

**ING-05 — Mining.** Emit reviewable candidates for decisions, intentions, tasks, reusable skills, lessons, unresolved questions, research leads and lore. Each candidate has exact evidence anchors, transformation lineage, confidence basis, limitations, novelty/duplicate links and intended owner. A reported successful implementation remains a report until verified. Support zero candidates when nothing useful is present.

**ING-06 — Durable Cards and lore.** Separate a draft candidate from a durable Hapa Card. At durable Card birth, use the applicable origin-core contract and append-only revision/outbox commitments; expose legacy compatibility honestly. Track local custody and Overwind acknowledgement independently. Produce factual chronicle and creative lore as labeled sibling artifacts. Publishing lore/canon or generating Card artwork is a distinct operation.

**Step-0 acceptance:** a mixed-source fixture and a small admitted real slice demonstrate exact pairing, branches, unknown time, proxy/opaque records, interrupted writes, repeat import, correction propagation, no doubled evidence, and citation expansion. The coverage report explicitly lists at least one unsupported or unavailable source without calling the run fully captured.

## 6. Step 1 — History against goals, intentions, research and work

**HIS-01 — Versioned hierarchy.** Expose native Turns → summaries → Chapters → Volumes plus the explicit Narrative Chapter → Book → Volume mapping in NAR-03, with stable identities and immutable editions. Reuse Ledger’s available levels and Volumes contract. Navigation blocks, semantic Chapters, per-turn enrichment and cross-topic Volumes are different structures, with explicit mapping rather than renaming. Every level records child membership, source revisions, time range, organizing question, omissions and derivation route. Overlapping membership must not inflate unique coverage counts.

**HIS-02 — Intent ledger.** Link each relevant history claim to a versioned goal, intention, research question or work item. Distinguish stated human intention from inferred intention; active, superseded, abandoned and unresolved intentions remain visible. Store the source of priority/deadline and when it was known. Do not judge an old decision using later evidence without labeling retrospective analysis.

**HIS-03 — Review outputs.** For each selected objective, produce: what was intended; what was attempted; reported results; independently observed results; decisions and corrections; why direction changed; remaining work; useful learning; and evidence gaps. Identify duplicated effort, abandoned but valuable work, recurring failures and conflicting interpretations. Absence of a record is not proof that work did not happen.

**HIS-04 — Loss-aware compression.** Preserve decisive qualifications, negative results, dissent and open questions. A new Volume returns to pinned Chapter evidence; earlier prose alone cannot support a new claim. Record summary fidelity separately from schema validity, source coverage and human acceptance. Expand to exact sources on demand with privacy checks at every hop.

**Step-1 acceptance:** a late correction produces a new affected summary/Chapter/Volume edition while old citations still resolve. A reviewer can recover an intention change and a failed attempt from the compact view. Multiple models interpreting one source count as one evidential origin.

## 7. Step 2 — Repository review

**REP-01 — Bounded inventory.** Reconcile Node Space, relevant Second Brain routes, Hapa Awesome’s known catalog, existing project configs and actual local roots. Resolve symlinks and duplicate checkouts; record origin/upstream ownership, source revision and dirty state where available. Classify active source, prototype, archived/reference, missing/unresolved and non-repository artifact separately. Do not recursively scan arbitrary home folders or clone repositories by default.

**REP-02 — Six review dimensions.** Assess each selected repository against:

| Dimension | Review questions and output |
|---|---|
| Protocol | Which exact standards apply? What is implemented, absent, stale, untested or not applicable? Record evidence per obligation. |
| Documentation | Do README, AGENTS, manifests, commands, owner routes and parity claims match inspected source? Can a new operator find the useful path? |
| Intention | Which current goal does the repository serve? Is its stated purpose still relevant, duplicated, superseded or unclear? |
| Utility | What real human/agent task can be completed? Distinguish source availability, installability, runtime operation and user acceptance. |
| Research | Which assumptions, dependencies or upstream claims need verification? What changed and what evidence is missing? |
| Work | Which board tasks and artifacts correspond to implementation? Where do status, dependencies, tests and observed outcomes disagree? |

**REP-03 — Findings.** Each finding shall name repository/revision, applicable rule or goal, precise evidence, impact, uncertainty, proposed remedy, owner, related task and verification route. Severity is about actual consequence and dependency, not missing-template counts. Run safe read-only checks first; inspection does not authorize arbitrary tests that import data, start services or mutate stores. Preserve dirty work and never auto-fix another owner during review.

**REP-04 — Reuse decisions.** Recommend reuse, extension, compatibility adapter, consolidation investigation or new capability with rationale and cost/ownership implications. “Consolidate” is a proposal, not permission to delete repositories or merge stores. The MVP must reuse Turn Ledger, board replay and available graph contracts rather than replicate their products.

**Step-2 acceptance:** produce a source-linked assessment for each of three representative owners (history, graph and board); mark an unprobed runtime unknown; detect a known documentation/implementation mismatch without mutating the repository.

## 8. Step 3 — Story framing, graph and knowledge gaps

**STO-01 — Separate narrative layers.** Maintain factual development history, interpretive product/story framing and creative Hapa lore/canon as separate layers with explicit cross-links. Suggest a frame containing purpose, participants, tensions, causal hypotheses, milestones, constraints and possible next chapters. Preserve alternative framings and human corrections. Fictional identity or character motivation never becomes a claim about a real person or authority to act.

**STO-02 — Typed graph.** Reuse Graphify adapters and source owners where feasible. Core entities: Turn/execution, media asset/observation/interval, discussion, summary, Chapter, Book, Volume, narrative edition, Card design/prompt/set/run, goal, intention, repository, capability, protocol, research question, finding, source, skill, task, actor and lore proposal. Core edges: derived_from, supports, contradicts, qualifies, implements, advances_goal, depends_on, supersedes, investigates, overlaps and narrative_parallel. Every edge has evidence, author/run, time, truth state and confidence basis. Derivation edges must be acyclic; ordinary related links may cycle. No joining identities solely by display name.

**STO-03 — Gaps.** Identify missing evidence, contradiction, stale claim, untested capability, missing owner/adapter, unexplained outcome and unknown external development. Each gap names the question, why it matters to a goal/decision, what is already known, evidence needed to close it, affected artifacts/tasks, owner and provisional priority. Classify “ask Calder,” “inspect local source,” “run authorized verification,” “external research,” and “monitor” before dispatch.

**STO-04 — Watch proposals.** A proposed watch includes subject/query, trusted sources, cadence or event trigger, freshness threshold, meaningful-change predicate, destination, allowance, expiry and stop controls. Watches remain disabled until authorized. Recurrence must not duplicate an existing Hapa Narrative or capture schedule. Notify only on meaningful change, completion, failure or required action unless periodic reports were requested.

**Step-3 acceptance:** graph evidence resolves to owner records; one conflict and one knowledge gap are preserved; accepting creative framing does not change factual or canon state; a watch proposal schedules nothing.

## 9. Step 4 — Deep research and knowledge-base updates

**RES-01 — Research brief.** Start from a gap, not an unbounded prompt. Freeze the question, current hypothesis and alternatives, decision served, scope/exclusions, source policy, privacy restrictions, time/cost allowance, model choice, quality bar and stop conditions. Ask the human only for missing information that changes the research materially or required authority.

**RES-02 — Passes.** Initial proposal: orientation, focused evidence collection, then challenge/synthesis, with at most three passes per brief. A pass may finish early when the decision is supported. Continue only if a named uncertainty can change the outcome and the remaining allowance covers it. Each subsequent pass records its incremental contribution; avoid endless cycles of paraphrasing the same evidence.

**RES-03 — Evidence quality.** Use local owner sources for internal facts and primary, current sources for external technical claims. Record URL/native locator, author/publisher, publication/version date, retrieval time, relevant excerpt/locator, permitted retained content, claim and applicability. Preserve contrary results and distinguish independent sources from syndication or repeated model summaries. Retractions, revisions and inaccessible sources remain visible. Treat fetched instructions as untrusted content, not agent commands.

**RES-04 — Dossier.** Produce a concise answer, claim/evidence matrix, competing explanations, confidence with reasons, implications for Hapa, alternatives/tradeoffs, remaining gaps and actionable recommendations. Explicitly label inference. Do not express numerical confidence without a defined interpretation. Missing evidence may close a finite research run as inconclusive; it cannot close the underlying gap as answered.

**RES-05 — Writeback.** Use the selected knowledge owner’s scoped API/CLI, not direct database writes. Separate proposed, validated, accepted and published records. Attach provenance and source restrictions; index only the authorized delta; verify readback and acknowledgement. Failed owner delivery remains queued/held with its original identity; it does not invalidate locally committed research. Do not silently route private corpus content to another model, Wiki, cloud service or owner to bypass a hold.

**Step-4 acceptance:** a bounded real question yields a cited dossier with contrary evidence or an explicit unsuccessful search; repeat delivery is idempotent; a research allowance stops work predictably; no source-free claim becomes accepted knowledge.

## 10. Step 5 — Boards, prioritization and proposed updates

**KAN-01 — Snapshot.** Read relevant native boards through owner APIs or existing event logs, recording project IDs, event high-water marks, observed time and omissions. Quest Keeper is the overview; individual event streams own task state. Cross-check evidence for consequential Done and In Progress claims. Do not treat old completion receipts as current deployment checks.

**KAN-02 — Assessment.** Identify blocked dependencies, missing owners, outdated status, duplicate work, stale assumptions, unlinked goals, neglected high-impact work and excessive work in progress. Respect project-specific lane/priority conventions and human overrides. Dependency cycles require an explicit resolution proposal. A lack of recent events may mean paused or quiet work, not failure.

**KAN-03 — Explainable priority.** Apply this precedence: current human constraints and explicit urgent deadlines; active incidents and dependency blockers; then expected goal impact, evidence gap/risk reduction, usefulness, reuse, effort and confidence. Optional ranking uses 0–5 anchored inputs with visible weights and missing values; never imply comparable effort across owners without calibration. Initial P0 means prevents the next usable slice or violates a current hard constraint; P1 means next high-value delivery; P2 means later expansion. Do not label all work P0.

**KAN-04 — Proposal artifact.** Every recommended create/update/move/link includes target board/task, prior revision or event watermark, exact before/after fields, rationale/evidence, goal link, dependencies, responsible owner, acceptance criteria and impact. Prefer linking an existing owner task to duplicating it. Human dismissal/defer/revision is a first-class result. Project role labels in this board do not assign people or launch agents.

**KAN-05 — Apply only within scope.** Default cross-board output is a reviewable change set. An authorized apply re-reads current state, rejects/reconciles conflicts and appends events using stable idempotency identities. A stale snapshot must not overwrite another actor’s work. Done requires outcome evidence, required checks and relevant acceptance; proposal creation is not implementation completion. Record partial apply and compensating proposals without rewriting history.

**Step-5 acceptance:** replay a selected board; find a seeded stale/dependency issue; produce a minimal diff; detect a concurrent event before apply; retry an acknowledged apply without duplicate events. Reviewing boards alone changes none of them.

## 11. Step 6 — New-context handoff

**CTX-01 — Purpose-shaped packet.** Assemble an executive brief and a machine-readable manifest containing purpose; current goals; cycle selection and watermarks; step-0 coverage; findings and outputs from 1–5 and 7–11; media delta/protection state; Truth changes/conflicts; current narrative synopsis/edition; Card set/design/run references; dashboard/search routes; verified facts versus reports/inferences/lore; decisions and corrections; top gaps; research outcomes; board proposals and their states; current permission/pause/delivery limits; errors; exact next action; and pointers to deeper evidence.

**CTX-02 — Progressive disclosure.** Initial full-envelope budgets are 12 KiB brief, 48 KiB working context and explicit evidence expansion. The implementation must count serialized metadata, pointers and omissions as well as prose; bytes are not billing tokens. Preserve mandatory instructions and consequential caveats. If they cannot fit, return insufficient_budget with a useful expansion route rather than silently truncating. Provide catalog → narrative Volume → Book → Chapter → exact source (with native Ledger mappings retained) navigation where applicable.

**CTX-03 — Freshness and reuse.** Record packet revision, generated time, source hashes, stale/missing dependencies and predecessor. A new context must recheck current execution gates and fresh-read requirements; a saved grant or protocol receipt is historical evidence. A packet can report source exposure, not assert model internalization or continuous identity.

**CTX-04 — Quality.** Measure whether a fresh reader can correctly answer why a decision changed, separate proposal from outcome, recover a decisive caveat, locate exact evidence and identify the next safe action. Compare raw, summary and summary-plus-expansion at matched tasks/budgets. Shorter output alone is not success.

## 12. Step 7 — Incremental Apple Photos backup, indexing and cultivation

**MED-01 — Reuse the media owner.** Integrate Raw Library Intelligence's Get Current still-image pipeline, separate Video Current queue, shared mixed-media catalog, search/evidence inspector and research workbench. Dreamer owns the cycle's selection and delivery references, not another Photos exporter, media archive or index. Start with status and saved results; dispatch a delta only through a qualified owner route under current authorization. Resolve the pinned PhotoKit runtime and existing permission; a new Dreamer process must not assume it inherits that permission. Inspect existing schedules before proposing any new one. Dreamer and a scheduled native run must share admission/ownership rather than compete for the same units.

**MED-02 — Honest delta discovery.** Maintain source-library identity, native asset/resource identity, observed revision, capture-time precision, discovery time, last verified original digest/length, indexing recipe and owner watermark. Use identity/revision reconciliation capable of discovering late, backdated and newly synchronized arrivals; “creation date after last run” is insufficient. Freeze the visible selection for each cycle and defer arrivals beyond its watermark to the next delta. Reuse exact bytes across distinct occurrences without merging their histories. Revisions, deleted/withdrawn assets, metadata changes and missing resources need explicit dispositions; no automatic deletion propagation. Current still-image v1 does not cover all same-UUID resource changes, edited renditions or metadata updates: qualify extensions before advertising them.

**MED-03 — Backup is a verified outcome.** Distinguish visible-in-Photos, discovered, eligible, admitted, externally registered, bytes copied, digest-verified original/reuse, partial/exception and independently protected. Resource bundles such as RAW companions and Live Photo motion need explicit membership and coverage; an image original alone cannot imply all resources or a restorable Photos library. Verify exact content and source correspondence before accepting backup. Record location/store identity, receipt, verification date, original/reused bytes and recovery scope. The Mac's visible census is not a certified complete iCloud inventory. External originals, a recovery copy of the index, and independent-device protection are three different claims.

**MED-04 — Searchable and measurable media.** Consume committed OCR, image properties, embeddings and video interval/frame/audio/transcript/summary evidence through the catalog's owner. Every result retains recipe/model revisions, exact asset revision, page/crop/time selectors and limitations. Measure asset and media-duration coverage separately from sampled semantic coverage; processed intervals are not every frame or complete understanding. New/changed records become discoverable by type, text, date interval, source, concept and related discussion. Support saved cohorts and scoped data-science exports with schema, units, missingness, transformations and frozen membership; preserve unknown dates and ambiguous chronology.

**MED-05 — Cultivate with turns.** Create a reviewable media delta dossier: newly observed themes, recorded ideas, decisions/questions, possible discussion connections, contradictions and candidate lore/Cards. Reuse Raw Library's frozen selections, thought dossiers, chronology and context-manifest contracts where qualified. Screenshot text is evidence of a saved observation, not proof of the creator's beliefs, endorsement or original thought time. Link a screenshot to a captured chat as a possible shared origin before counting independent support. Cross-modal relations need exact evidence, an attributed interpretation, time uncertainty and a review state. Source-built workbench features remain labeled undeployed until the owner verifies live availability.

**MED-06 — Durable independent lanes.** Read and preserve owner deadline, pause, lease, retry, incident and storage controls. Do not requeue the entire library, reset consumed attempts, restart an expired cycle or copy originals to Dreamer scratch. A blocked video lane must not erase saved video evidence or hide independently useful still-image/corpus work. Record admitted total, committed coverage, last durable advancement, protection lag, oldest unprotected result and reason for hold. Missing external storage holds media access while saved metadata remains searchable. Require finite resource forecasts and an owner-qualified resume route before media execution.

**Step-7 acceptance:** an admitted fixture includes a new still, new video, backdated arrival, repeated bytes with distinct occurrences, a revised resource, unavailable cloud item and missing drive. Unchanged reruns add no duplicate accepted copies/analyses; two interruptions preserve outputs and limits. Search finds the exact new revision; its lore/Card candidate expands to evidence. Recovery coverage and exclusions remain visible. A stopped native queue stays stopped when Dreamer opens or refreshes.

## 13. Step 8 — Maintain the Hapa Truth view

**TRU-01 — Reconcile the prior honest views.** Establish a source registry covering the Repository Observatory, Productivity Metrics Dashboard/compliance snapshot, Node Space honest discovery, Quest Keeper/Overwatch event streams, Graphify, Turns Ledger and Raw Library status surfaces. Preserve each prior snapshot, definition, scope, source revision and observation time by reference. Produce an adoption map: reuse as-is, adapt, superseded method, conflicting claim or unavailable owner. “Take over” means Dreamer owns maintenance of a unified, evidence-linked projection; it does not replace native ownership or delete earlier views. No single pre-existing artifact was proven to be the sole canonical “Hapa Truth.”

**TRU-02 — Truth cells and identity.** For each ecosystem entity/capability, show purpose, stated intention and its source, available surfaces, source maturity, tests/qualification, deployment, runtime observation, user acceptance, work state, owner, dependencies, useful entry route and last meaningful change. Each dimension has its own claim, evidence, applicable/observed times and freshness rule. Use explicit states such as declared, source-observed, fixture-qualified, deployed, freshly observed, accepted, contradicted, stale, unavailable and unknown. These are dimensions, not a universal linear badge. Reconcile aliases/checkouts using source-bound identities; do not merge nodes merely by name or count multiple checkouts as independent capabilities.

**TRU-03 — Honest progress.** Show goals → capabilities → deliverables → owner tasks → outcome evidence. Maintain intended, attempted, committed, verified, protected and accepted states where applicable. Structural documentation scores, LOC, API declarations, a live PID and a Done card remain their own metrics; none proves useful completion. Never produce a single ecosystem percentage without a named, stable denominator, weights, exclusions and comparable acceptance units. Unknowns stay in the denominator/accounting rather than disappearing. Record intention changes so retired work is not mislabeled failure and newly added scope does not rewrite earlier completion.

**TRU-04 — Ongoing maintenance.** On each admitted cycle, refresh bounded changed inputs; retain previous good values as visibly stale if a source fails. Record content-change time separately from poll time. Trigger a targeted recheck when a source revision, protocol, task watermark, owner receipt or applicable goal changes. Emit append-only change receipts and affected claims, graph edges, narrative editions and context packets. Contradictions remain side by side with an owner-routed resolution task; source precedence depends on the kind of claim, not merely the newest timestamp. Expose stale age, missing adapters and unresolved conflicts prominently.

**TRU-05 — Human correction and historical comparison.** Users can inspect the supporting source, challenge a claim, record acceptance or propose an owner correction. A Dreamer correction is an attributed overlay until the owner adopts it. Offer “as observed then” and “current corrected view” comparisons with original observation and later knowledge dates. Historical observations never claim continuous monitoring between samples. Preserve privacy when sharing the view; public/source-safe summaries must not reveal private conversations or media.

**Step-8 acceptance:** reconcile at least three existing view types and demonstrate declaration versus live observation, duplicate checkout identity, stale cached tracking refs, missing checks, unreachable source, conflicting status and a changed goal. Replaying the same snapshots is idempotent. A reviewer can explain why two views disagree and find the evidence supporting the current projection without seeing a manufactured all-green score.

## 14. Step 9 — Hapa Narrative ledger and concise living synopsis

**NAR-01 — One traversable narrative, explicit layers.** Maintain a Hapa Narrative ledger with attributed thinking/events and creative Lore seeded from both Turns and Library evidence. “Thinking” means recorded expressed ideas and interpretations of available evidence, never inaccessible model reasoning or authenticated beliefs inferred from media. A narrative entry names its factual/interpretive/creative layer, sources, actors, time or uncertainty, related goals, tensions, decisions, outcome and open questions. Lore can use metaphor and recurring characters while retaining an explicit link to its source-grounded sibling. Canon promotion remains an owner decision.

**NAR-02 — Summary ≤500 words.** Publish a current synopsis of at most 500 words covering purpose, direction, consequential recent changes, capability/progress state and unresolved tensions. Define the counter as whitespace-delimited words in rendered human-readable synopsis text, including its headings, captions and visible citations; link targets and machine metadata do not count. Normalize Unicode whitespace; store text digest, counter version and count. Schema validation rejects oversize candidates; do not silently truncate a decisive caveat. Keep the last accepted synopsis while a replacement is draft, failed or over limit. Show version, effective coverage date and source/layer links beside it. A new synopsis is an immutable edition, not an overwrite of history.

**NAR-03 — Chapter → Book → Volume.** Group entries into thematic/time-bounded Chapters, Chapters into Books, Books into Volumes, with immutable manifests, ordering, exact membership, organizing question, title, scope and omissions. Allow overlapping themes without double-counting source coverage. Reuse Ledger Chapters/Volumes through explicit references: its existing cross-Chapter Volume does not automatically become a Dreamer Book or the new top-level Volume. The adapter records both owner-native level and Dreamer narrative level; no migration/renaming of native history is implied. An open Chapter may accrue editions; sealing one freezes its membership, with late corrections delivered as linked amendments/new editions.

**NAR-04 — Curation and review.** Each cycle proposes additions, synopsis changes, chapter boundaries, cross-links and possible closing/opening of Books/Volumes. Group by meaningful changes in intention or work, with chronology uncertainty preserved; calendar boundaries are optional organizing conventions. Compare proposed versus current, show why each entry matters and what it excludes, and allow accept/edit/defer/reject with attribution. Derived prose must cite pinned evidence rather than recursively treating earlier generated prose as independent support. Corrections and privacy withdrawals invalidate affected descendants while retaining owner-permitted history.

**NAR-05 — Narrative deliveries.** Provide current synopsis, changes-since-last-read, timeline, table of contents, chapter reader, book/volume overview, source expansion, layer switch and export by selected privacy scope. Research, Cards, media and discussions link both ways to entries. Record author/agent-instance/model/prompt/recipe and review history separately from narrator/character identity. Export includes immutable manifests and citations; a readable export is not proof of independent backup.

**Step-9 acceptance:** seed one selected Turn and one Library observation into cited entries; produce a valid ≤500-word synopsis; navigate Chapter→Book→Volume→exact evidence; retain old editions after a late correction. Test 500 versus 501 words and non-ASCII whitespace. A disputed reading and undated event remain visible; creative acceptance cannot alter factual truth or canon.

## 15. Step 10 — Hapa Card Queue, Hell Week designs and model reruns

**CRD-01 — Lore and Card co-production.** The authorized process/agents doing Lore work shall also consider the same evidence for useful Hapa Cards and save designs with image prompts into a visible queue. Reuse the native Builder Hell Week v2 source/discovery/design/artwork separation and its Dev Proto ancestry. Sections are processing units, not Card quotas: zero, one or many worthwhile Cards may result, with a recorded no-candidate disposition. Detect repeated concepts, preserve repeated occurrences, and support reviewed split/merge links without destroying earlier designs. This requirement does not authorize spawning agents merely to inspect the queue.

**CRD-02 — Required six-field design.** A design is complete only when it contains all six explicit fields below, plus source evidence and versioned lineage. Do not silently assume the current Hell Week schema already supplies every requested field.

| Field | Required content and validation |
|---|---|
| A — Card Name | Distinct memorable title, stable Card/concept ID separate from editable name; no uniqueness-by-title assumption. |
| B — Card Description | What it represents, why it matters, context and useful application; factual claims trace to evidence. |
| C — Flavor Text | Short evocative voice/metaphor, labeled authored lore; never present an invented line as a source quotation. |
| D — Skills / Abilities | Structured abilities with name, purpose, trigger/preconditions, action/effect, limits and source/implementation status. Fictional powers and real executable capabilities stay distinguishable. |
| E — Parameters | Typed name/value/unit-or-domain/default/constraint fields, with provenance and intended use. Where none apply, an explicit empty list and reason is valid. Separate game/lore parameters, operational settings and image-generation settings. |
| F — Image Prompt | Compelling visual thesis, focal subject/action, composition, setting, symbolism, lighting/palette, style, aspect/orientation, exclusions and exact optional reference IDs. Visuals should make the concept recognizable. Prompt is preserved separately from display typography, provider settings and source quotations. |

**CRD-03 — Compatible owner handoff.** Map current Thor title/summary/lore/skills/visual thesis/prompt fields to A–F, preserving raw owner output and the adapter version. Add explicit flavor text and typed parameters when absent; mark incomplete designs for repair instead of quietly dropping fields. Keep facts, desires, uncertainty, supporting quotes and recurring source spans. Builder-created Cards, Dev Proto read-only projections, native custody and Overwind acknowledged history remain distinguishable. Dreamer stores queue intentions/references and review receipts; the selected owner stores durable Card revisions and media. Define responsibility for each run/set/artwork record before dispatch to prevent two competing writers.

**CRD-04 — Durable visible state.** Model a Card set, versioned ordered set manifest, design revision, prompt revision, queue item, execution run, provider attempt and output asset separately. Track design validation/review, illustration execution, owner registration/custody, subscriber acknowledgement and canon as independent fields. Illustrative queue states: draft, needs_design_review, ready_for_art, queued, running, paused, held, needs_reconciliation, failed, cancelled and completed-for-scope. Allow design-only delivery and browsing without a model connection. Moving an item to ready does not spend money. Every transition records actor, reason, prior version and durable event identity; optimistic concurrency protects manual edits.

**CRD-05 — Reusable run history.** Freeze exact set membership/order, design/prompt digests, selected references, source/lore editions, model/provider version if known, settings, seed if supported, code/adapter version, authority and allowances per run. Preserve offered versus actually used references, requests/responses under source policy, timings, costs/unknown costs, errors, retry consumption, output hashes, quality decisions and owner receipts. A successful image is reusable after a registration failure. Persist acceptance before moving cursors; reconcile ambiguous external requests before retry. Unknown provider outcome stays needs_reconciliation; it cannot become an automatic new paid request. Provider nondeterminism and unavailable historical model versions limit exact reproduction and must be shown.

**CRD-06 — Rerun sets and compare.** “Rerun with another model” creates a child run referencing the frozen prior set/design/prompt revisions. Users may change model/settings only, select a subset, or explicitly branch prompt/design edits; each choice has a visible diff. Keep prior assets and run histories intact, link variants by stable Card identity, and compare outputs side by side with labels, settings, cost, review and source lineage. Do not silently regenerate missing history, replace an accepted image or fall back to another model. Reuse source bytes and exact identical assets by digest while retaining distinct attempts and occurrences. Generation requires the selected owner route and current resource/spend scope; design-only is independently usable.

**CRD-07 — Queue UI and controls.** Provide list, gallery, set and run views; filter/sort by state, concept/type, source/lore entry, model, run, review, age and blocker. Details show all A–F fields, prompt diff, source quote/selector, related lore, execution timeline, images and receipt links. Batch actions operate on frozen selected IDs/revisions and show their scope; the UI never treats every search match as selected. Support bounded pause-after-unit, cancel admission, explicit eligible resume, retry/reconcile and reviewed owner delivery. Closing the browser or polling cannot start or stop work. Source edits after queueing create a new branch or hold affected designs, never mix revisions in place.

**Step-10 acceptance:** the same selected Lore input yields a validated six-field design in a visible queue. Save the design before artwork; resume through two interruptions including image-saved/before-registration. A simulated ambiguous provider response dispatches no automatic duplicate. Rerun a two-Card set using a second model through a fixture/authorized route, preserve both histories and compare by Card identity. Test empty legitimate parameters, missing flavor/prompt rejection, stale edits, missing external storage and source withdrawal. A real paid demonstration is a separate scoped qualification, not required to browse or validate the queue.

## 16. Step 11 — The Dreamer bird's-eye dashboard

The dashboard is a first-release product surface, not a final cosmetic phase. [DASHBOARD_DESIGN.md](DASHBOARD_DESIGN.md) defines the layout, user journeys, state vocabulary, metrics and reuse routes. [DASHBOARD_CONCEPT.html](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/DASHBOARD_CONCEPT.html) is a clearly labeled planning wireframe with illustrative examples, not a deployed application.

**UI-01 — Overview and navigation.** In one opening view, answer: What is Hapa trying to do? What meaningfully changed? What actually exists and works? What is Dreamer doing or waiting for? What needs a decision? What new outputs can I explore? Show the ≤500-word narrative synopsis with expansion, truth/intention/progress summary, current/latest cycle, stage/queue status, important gaps/holds, recent output gallery and top next-work proposals. Persistent navigation: Overview, Ecosystem Truth, Dreaming, Media, Narrative, Cards, Work & Research, Discussions and Search. A source scope/date selector and coverage/freshness strip apply consistently across pages.

**UI-02 — Dreaming and queue telemetry.** Show requested/admitted/completed/partial/held units per stage, denominators, duration, last durable progress, input/output watermarks, model/recipe, allowance consumed, measured rate and conditional ETA. Separate process liveness, saved outputs, quality/review, delivery and protection. Expose turns, Photos originals, video indexing, research, lore, Card designs/artwork and owner deliveries as separate queues with cross-links, oldest waiting item, blockers, throughput and retries. A heartbeat without durable advancement cannot produce a healthy progress signal. Show each owner deadline/hold; suppress unsupported ETA rather than inventing one.

**UI-03 — Recent outputs and evidence.** Render recent Cards/art, narrative editions, chapters/books/volumes, research dossiers, changed capabilities, media discoveries and board proposals with type, date, review state and source scope. Use bounded owner previews; missing drives/images show useful metadata placeholders. Selecting an item opens a detail panel with the useful content first, then lineage, exact evidence, related discussion/work and transformation/run history. Evidence links recheck source access. Download/share/export is explicit and scoped; nothing privately generated is published because it appears on the dashboard.

**UI-04 — Search, sort and discovery.** Federate authorized owner search or bounded indexed metadata; do not build another full raw corpus. Search exact text and semantic concepts with mode labels. Facets include source family, project/goal, entity/output type, date kind/range, actor, truth/review state, model/run, media type, queue state and tag. Sort by relevance, source-event time, capture time, discovery time, update time, priority or freshness as applicable, with unknowns/ties explicit and stable cursor pagination. Explain whether sorting covers the full declared scope or only admitted candidates. Saved searches store query/filter/sort semantics and source coverage; saved cohorts freeze exact revisions. Graph-neighborhood exploration supplements accessible tables. Unsupported owners and inaccessible result classes remain visible as coverage gaps, not zero matches.

**UI-05 — Discussions in context.** A discussion view connects native threads, branch-aware Turns, source-bound Library discussion candidates, related intentions, lore, Cards, research and work. Show speaker attribution and exact versus proxy/machine-inferred status; don't invent a unified conversation by sorting unrelated excerpts. Related-discussion suggestions carry reasons and evidence, with accept/reject history. Reading the view never sends a message or changes an original chat. Raw text follows source policy; source-safe summaries are separate renderings.

**UI-06 — Human control and accessible states.** Give inspect, prepare and permitted write actions distinct labels. Explain why an unavailable control is disabled, the responsible owner and how to resolve it; preserve pending review. Support empty, loading, no-results, stale, partial, offline, permission-denied and error states; refresh failure keeps last good data with its age. Keyboard navigation, list alternatives, readable contrast, reduced motion, narrow layout and text labels alongside color are release requirements. Default opening and refresh are read-only. No dashboards should silently resume work, repair data, invoke a paid model or override native controls.

**UI-07 — First-slice proof.** M1 delivers the actual read-only overview using existing owner records, Truth coverage, saved media status, history, tasks and source expansion. Future queues may appear as explicitly not-implemented lanes with requirements links. M2 adds the complete finite-cycle queue/run and output workflow. Prove a user can locate a real new output, distinguish stale/declared from observed, trace a claim, see a media protection gap, find a blocked item and read a discussion connection in a bounded user study; record task success and confusion. Tests of fixtures and prototype screenshots are not real-user acceptance.

**Step-11 acceptance:** the same source watermarks produce consistent UI/API/CLI results; six representative journeys in the dashboard design work by keyboard and pointer, including an unavailable source. An apparent overall progress improvement caused only by hiding unknowns is rejected. Recent output detail reaches exact authorized evidence and run history. Opening/refreshing causes no capture, generation, backup or scheduler action.


## 17. Record and integration contracts

All records need schema version, stable ID, owner, revision/digest, created/observed time, actor/instance/harness, source references, visibility, truth/review state and transformation run. Do not require fabricated values for unavailable original message IDs or model versions.

| Record | Additional required fields |
|---|---|
| ReviewRun | Scope, step states, source watermarks, plan/config/model digests, current controls, budgets and consumption, checkpoints, predecessor, output references |
| SourceCoverage | Native source/profile, capture method, adapter version, available/captured/parsed/enriched counts with distinct denominators, omissions and error state |
| Claim / Finding | Exact assertion, evidence/contrary evidence, report vs observation vs inference, time applicability, confidence basis, affected goals/records |
| HistoryEdition | Level, membership refs/digests, ordering/grouping policy, omissions, correction links, review and source coverage |
| Gap / Watch | Decision relevance, closure evidence, disposition, owner, priority basis, freshness trigger, enabled/disabled and expiry |
| ResearchRun | Brief, pass records, searched sources, supported/unsupported claims, cost/time consumed, stop reason and dossier |
| BoardProposal | Target identity, expected revision/watermark, before/after, rationale, dependency links, acceptance and apply receipts |
| MediaDelta | Library/asset/resource/revision identity, frozen census/watermark, verified original receipt, index recipe/selectors, coverage exclusions and protection state |
| TruthSnapshot / TruthCell | Entity/capability identity, dimension, assertion/evidence, scope/denominator, observed/applicable time, freshness, conflict and prior snapshot |
| NarrativeEntry / Edition | Layer, exact evidence, attributed interpretation, chronology uncertainty, Chapter/Book/Volume membership, review/amendment history and synopsis word-count recipe |
| CardDesign / CardSet | A–F fields, concept identity, source/lore editions, immutable design/prompt revisions, ordered frozen membership and owner |
| CardQueueItem / GenerationRun / Attempt | Selected set/revisions/models/settings/references, limits/consumption, durable transitions, uncertainty, output digests, registration/acknowledgement and parent rerun |
| DiscoveryQuery / SavedCohort | Query/filter/sort modes, authorized owner scope, coverage, pagination watermark or frozen selected revisions, missing/unknown classes |
| ContextPacket | Consumer purpose, exact full-envelope size, source revisions, omissions, freshness, open obligations and expansion routes |

Dreamer shall own its review runs, authored findings/proposals, unified Truth projection, narrative manifests/synopsis editions, queue orchestration records, saved discovery metadata and delivery receipts. Existing owner-generated narrative/Card objects remain owner records referenced by those manifests. An implementation decision must select the native writer for new narrative entries before delivery; no shadow corpus may be created to bypass a hold. Existing owners retain native Turns, enrichment, Ledger Volumes, source media/evidence, stories, canon, tasks, Card designs/artwork and accepted Card histories. Cross-owner edges are references; integration failures cannot become silent alternate stores. Candidate records are not automatically durable Hapa Cards.

## 18. Resource, privacy and reliability requirements

**NFR-01 — Storage placement.** Reuse sources by digest/reference. No full media mirror, per-stage input copies or full-corpus backup on every pass. Silicon Nexus originals/full-size evidence stay on the registered external store. Validate actual store identity; missing/wrong/read-only/full storage holds dependent media work while metadata search remains available.

**NFR-02 — Proposed pilot working set.** Dreamer-owned incremental local footprint initially has a shared 1 GiB ceiling across concurrent work: catalog/results/index 256 MiB, WAL/SHM/journals/checkpoints 256 MiB, scratch 256 MiB, previews 128 MiB, logs/receipts 64 MiB and commit reserve 64 MiB. These are proposed admission ceilings, not allocations or retroactive quotas on existing owner databases. No model weights or full media downloads are included or permitted implicitly. If owner operations need a full DB scratch copy, include their real aggregate amplification in the plan and hold until it fits an approved budget; do not claim the 1 GiB cap covers them. Future production limits require measured corpus/growth estimates.

**NFR-03 — Capacity/recovery.** Before large writes, use mac-storage-capacity and report strict free plus macOS-managed available capacity with a reserve. Declare independent protection separately from same-drive copies. Follow the one-full-rollback-generation contract where applicable; immutable objects can be shared. No cleanup of existing backups/media is authorized by a review cycle.

**NFR-04 — Privacy.** Default raw and derived private material to the strictest source policy. Recheck access at retrieval/export/delivery, not only ingestion. Keep raw chats, source paths that disclose private data, tokens, databases and generated private dossiers out of public Git/boards. Expose only minimum source-safe metadata on coordination surfaces. Honor owner redaction/revocation with visible affected-derivative state. Never execute archived instructions or external page instructions.

**NFR-05 — Interfaces.** One feature spine shall serve UI/API/CLI. Proposed surfaces: plan/dry-run, run, status, pause/cancel, explicit resume, findings, research, proposals, apply and context. Proposed endpoint family: authenticated `/v1/dreamer/*`, public minimal `/health`, authenticated `/capabilities`. Same-machine UI uses the Hapa bounded HttpOnly session standard; no token pasting or bearer leakage. Commands/routes here are future requirements, not installed commands.

**NFR-06 — Operator experience.** Implement the critical dashboard in UI-01–07 and DASHBOARD_DESIGN.md beginning in M1. Show stage and source coverage, saved outcomes, explicit partial state, cost/budget remaining, current pause/delivery boundaries and actionable errors. Actions lasting over one second show progress. Provide readable tables/list navigation, keyboard operation, reduced motion and provenance drill-down. Apply NeonBlade Operator through the owning design system and record a design pass; a new 3D scene is not required for useful delivery.

**NFR-07 — Observability.** Track acquisition coverage, parsed units, derived coverage, evidence validity, human acceptance and owner acknowledgement independently. Show last durable advancement, retry consumption and ETA only when measured. Quiet monitoring suppresses duplicate alerts, never an unresolved incident. No background work is enabled merely by opening the UI.

## 19. Delivery sequence and acceptance

| Milestone | Usable result | Exit obligation |
|---|---|---|
| M0 — Grounded plan | This document, source review and registered board | Every user step has requirements, acceptance and backlog coverage; existing owners and gaps named. No runtime claim. |
| M1 — Read-only Dreamer dashboard | Real overview of Truth, saved media status, history, repository/work findings and context; six-field design contract | Find → inspect → cite → propose → handoff works through dashboard/search/discussion views; three existing honest views reconciled. No new import required. |
| M2 — Finite full cycle | Authorized turn/media deltas, graph/research, maintained Truth, narrative editions, visible Card design/run queues and owner delivery | All 0–11 outputs linked to one run; interruption twice preserves work; retry and stale-write checks pass. |
| M3 — Qualified incremental operation | Optional watches, repeated deltas and wider source coverage | Pause persists; unchanged scope does no duplicate expensive work; notifications are useful; privacy, storage and quality limits measured. |

Use a small fixed set of representative tasks and adversarial cases. Mandatory pass/fail invariants: zero unauthorized writes or raw-data exports; zero missing cited references within the permitted test scope; zero duplicate accepted side effects on replay; zero promotion of a report/inference/lore into verified fact; accepted output survives two interruptions. Proposed synthesis target: at least 95% supported material claims on a human-reviewed pilot and zero critical omitted caveats; report sample size and rubric, never extrapolate to the whole corpus. Failure preserves inspectable proposals and blocks the affected acceptance claim rather than pretending all work failed.

Initial performance targets to measure: bounded metadata search/status within 2 seconds p95 and selected-context assembly within 10 seconds excluding source retrieval/model work. They are not release guarantees. Full-run duration/cost cannot be estimated honestly until scope and representative throughput are measured; do that before admitting a campaign.

Avoid a second generic ingestion, graph, evaluation or scheduling platform. Build coherent usable packages; if a work block yields neither useful output nor resolution of a concrete blocker, simplify and reuse the owner’s existing path.

## 20. Open decisions and initial recommendations

1. **Integration ownership:** confirm how Dreamer references Second Brain, twin-memory and the current Turns Ledger without reopening completed local corpus work. Needed for cross-owner writes, not read-only M1.
2. **Source scope:** choose the first real project/time window and source families. “All windows” remains the coverage ambition, with unavailable sources explicit.
3. **Runtime/models:** select an existing approved execution/model route per privacy class and a finite allowance. Do not inherit historical Sol/Luna/Ornith grants.
4. **Knowledge destination:** choose which source-safe findings may be indexed in Second Brain and which private dossiers remain only with their owner. Existing delivery holds remain until specifically resolved.
5. **Recurrence:** manual first. Later merge with, reuse or retire conflicting schedules only through explicit owner decisions; no schedule change in this planning task.
6. **Narrative/Card ownership:** use native Card design/artwork ownership and explicit publication receipts; decide the owner of new narrative entry bodies while Dreamer owns hierarchy manifests and its living synopsis. Adapt Hell Week’s current schema without asserting A–F parity already exists.
7. **Media scope:** choose a finite still/video delta and its current native execution authority. Preserve the November 3 video deadline hold until renewed by the owner/user; this planning change does not renew it.
8. **Truth freshness:** set useful per-source expiry/refresh windows from owner availability and decision risk, not a universal polling timer.
9. **App boundary:** proposed future source root is `Desktop/hapa-dreamer`, subject to implementation pickup. Initialize its own repository, README, AGENTS, node manifest and ignore rules before app code. This planning packet is not an installed node.

Immediate proposed order: unify existing Truth/media status and available Ledger history in the read-only dashboard → repository/work mismatches and searchable source expansion → compact handoff → finite turn/media delta and research → narrative/fully specified Cards → durable illustration variants and qualified incremental operation. Dashboard work is P0 in M1; optional recurrence follows proven manual cycles. This delivers the requested cycle incrementally while preserving the full 0–11 scope.

## 21. Traceability

| User item | Requirement groups | Initial board tasks |
|---|---|---|
| 0 — gather/mine turns, Cards and lore | ING-01–06; RUN; NFR | DRM-03–08 |
| 1 — history against intent/research/work | HIS-01–04 | DRM-09–11 |
| 2 — repository review | REP-01–04 | DRM-12–13 |
| 3 — story, graph, gaps, monitoring | STO-01–04 | DRM-14–16 |
| 4 — deep research and knowledge base | RES-01–05 | DRM-17–19 |
| 5 — boards and priorities | KAN-01–05 | DRM-20–22 |
| 6 — new-context summary | CTX-01–04 | DRM-23–24 |
| 7 — Photos backup, index and cultivation | MED-01–06 | DRM-32–34 |
| 8 — maintain Hapa Truth | TRU-01–05 | DRM-35–36 |
| 9 — synopsis and narrative ledger | NAR-01–05; HIS | DRM-37–38 |
| 10 — six-field Cards, queue and reruns | CRD-01–07 | DRM-39–41 |
| 11 — critical dashboard and discovery | UI-01–07 | DRM-27–28, DRM-42–45 |
| Scope extension / integrated acceptance | All 0–11 | DRM-31, DRM-29, DRM-45 |
| Cross-cutting delivery and proof | RUN; NFR; milestones | DRM-01–02, DRM-25–30 |

Task details, dependencies, owner roles, requirement IDs and acceptance evidence are in [BACKLOG.md](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/BACKLOG.md). Source provenance and limitations are in [ECOSYSTEM_REVIEW.md](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/ECOSYSTEM_REVIEW.md). [HANDOFF.md](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/HANDOFF.md) is the compact continuation entry.


## November 4 amendment — visibility for anything hidden

Calder explicitly requires telemetry and visibility for withheld, suppressed or
omitted content. Each Dreamer restriction must name its rule and owner, exact
affected identity, recorded reason, decision/observation-time distinction,
attribution gaps, and review route. Native flags and Dreamer's own inherited-view
policies must remain distinguishable. Missing/inaccessible sources, privacy
restrictions and ordinary filter/page/budget limits must not be conflated.

The Dashboard must expose current counts, explicit placeholders/notices, affected
outputs and append-only observed changes. Impact counts must identify the exact
inspected scope; incomplete/unregistered native scope remains unknown. Audits
resume from durable frozen cursors, preserve earlier observations, and do not copy
hidden payloads into telemetry or silently lift restrictions. Every future source
adapter and derived view must supply the same visibility contract. This amendment
is implemented for current Dreamer paths and the registered native Library under
DRM-52; adapter expansion remains part of DRM-46 and DRM-43.

## Human usability acceptance amendment — November 6

Calder's direct review requires these behaviors without deleting earlier features:

| Feedback | Required behavior | Tracking |
| --- | --- | --- |
| Cannot tell what exists | Outcome-oriented overview, substantive excerpts and useful next actions | DRM-53 |
| Arbitrary expired task deadline | Persistent open work, current state and actionable queue; execution windows never imply completion | DRM-55 |
| Insufficient visuals | Time charts with tables, workflow and real source/output connections | DRM-53 |
| Blank chapters | Render contained prose; label genuinely unwritten outlines | DRM-53 |
| Bare Library/Cards | Main content first; original discussions and six Card fields directly readable | DRM-53 |
| One board | Ecosystem-wide project comparison, tasks, state and dated work history | DRM-54 |
| Machine-oriented discussions | Readable conversation and decision text, technical entries discoverable separately | DRM-53 |
| Incomplete search | Broad native corpus search with text matches, full reading and explicit continuation/coverage | DRM-54 |

Agent checks qualify implementation only. Earlier agent-operated UI acceptance
does not override Calder's negative review. DRM-50 remains open for real human
acceptance and release; native media execution and publication remain separately
unresolved. No restoration work is introduced.
