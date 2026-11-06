# Hapa Dreamer dashboard design

Version 0.2 · November 4, 2026 · Target design; local implementation is partial.

Review priority every build cycle under [the repository rule](../AGENTS.md#every-cycle-delivery-efficiency--2026-11-05). Build missing integrations before
perfecting final dashboard acceptance. Reuse completed checks unless relevant
evidence invalidates them; the current handoff owns the next deliverable. Reuse
existing pages and domain services; close the gaps between them. The
[delivery review](DELIVERY_REVIEW.md) preserves earlier reasoning. This design is an acceptance target, not a claim that every described
surface exists or that the application remains planning-only.

Dreamer is Calder's daily entry into Hapa: a readable view of what it is trying to become, what changed, what is working, what needs attention and what it has created. The first screen should make the ecosystem understandable before asking the user to navigate a graph or interpret operational counters. The [wireframe](/Users/calderwong/Documents/Codex/2026-06-29/can/outputs/hapa-dreamer/DASHBOARD_CONCEPT.html) illustrates this hierarchy using labeled examples. Full behavior and acceptance live in [REQUIREMENTS.md](REQUIREMENTS.md), especially MED, TRU, NAR, CRD and UI.

## Opening view

Persistent left navigation: **Overview · Ecosystem Truth · Dreaming · Media · Narrative · Cards · Work & Research · Discussions · Search**. At narrow widths this becomes a labeled menu, with search and current scope always accessible. Global controls: project/goal, source families, time range, search, last refreshed, and a coverage/freshness disclosure. The default scope is explicit; changing it updates counts and names exclusions.

| Placement | Content | Primary action |
|---|---|---|
| Top, full width | “Hapa, as we understand it” — compact synopsis excerpt, last edition and coverage date; expand to the complete ≤500-word synopsis | Read narrative / compare changes |
| First row, left two-thirds | Intentions and progress: goal → useful capability/outcome; each row separates intended, evidenced, accepted and unknown | Inspect evidence |
| First row, right | Needs attention: consequential contradiction, expired deadline, protection gap or requested decision | Open exact owner/item |
| Second row | Latest/current Dreaming cycle: saved progress, stage strips, held lanes, latest durable output and source selection | Inspect run |
| Third row, left | New since last review: Cards/art, chapter/book/volume editions, research and useful media discoveries | Open output detail |
| Third row, right | Next useful work: explainable priority proposals and blockers against current intentions | Review before/after proposal |
| Footer disclosure | Source coverage, stale/unavailable owners, snapshot times, omitted private scopes | Inspect coverage |

No single “Hapa is 87% complete” meter. A scoped bar may show 8/12 accepted deliverables only if its denominator and acceptance meaning are shown. Pending new scope stays visible. Decorative activity or a heartbeat cannot stand in for durable progress.

## Page contracts

**Ecosystem Truth.** A searchable capability/repository table, grouped by goal or owner, with columns for intention, source evidence, qualification, deployed/runtime observation, accepted utility, open work and freshness. Click a row for an evidence panel and historical comparison. Optional relationship graph shares the same IDs, filters and evidence; it never replaces the table. A disagreement badge opens competing claims and their dates rather than picking a winner by recency. Prior Repository Observatory and Metrics methods remain inspectable in the source drawer.

**Dreaming.** A run list and selected-run workspace. Stage lanes follow the actual dependency flow, not the numerical order 0–11. Scope/authority controls, unit coverage, durable checkpoints, errors, costs, delivery receipts and outputs are available without reading logs. Selecting a held step explains the blocker and unaffected work. Prepare and execution actions are separate; only eligible native owner actions appear. Opening this page is passive.

**Media.** Still-image and video lanes, with separate visible census, verified originals, indexing and independent recovery panels. Show scope dates and exceptions beside denominators. New media can be inspected through bounded previews and exact video intervals; cultivation links show related turns, themes, thought dossiers, narrative and Cards. An unavailable original does not hide retained text/index results. Excluded Live Photo motion, edited renditions or unknown cloud inventory remain visible. Link to existing owner dashboards for operational detail.

**Narrative.** Current synopsis, changes since last accepted edition, factual/interpretive/Lore layer selector, timeline and table of contents. Browse Volume → Book → Chapter → entry → evidence with breadcrumbs and explicit native Ledger mappings. Read current corrected versus historical editions, review late amendments and compare draft synopsis text with the accepted edition. Show word count on author/review view, not as a distracting primary reading control.

**Cards.** Toggle Gallery / Queue / Sets / Runs. The gallery shows bounded artwork previews or a “Design saved; artwork pending” placeholder. Queue list shows Card name, design/artwork/review/delivery states, set, source, age and blocker; sort by selected state, oldest waiting or last changed. Detail tabs: Card (A–E), Image direction (F and settings), Evidence & Lore, Run history, Variants. “Rerun set” opens a frozen membership preview with model/settings changes, source policy, allowance and retained prior variants. A draft and an acknowledged durable Card have different labels. Batch selection shows exact selected count/IDs; pagination does not select unseen rows.

**Work & Research.** Existing-board tasks and Dreamer proposals are separate tables linked by goal and source event watermark. Priority explanation names human constraints and evidence, not just a score. Research briefs show question, passes, supported answer, contrary evidence, allowance and stop reason. A finished inconclusive research run does not mark its gap solved.

**Discussions.** Thread-aware timeline preserving original branches, speakers and source roles. Library discussion candidates have inference labels and source selectors. Show related Cards, narrative, goals and work beside an excerpt; users can inspect why two discussions were linked and reject the suggestion. No messaging or original-chat mutations from browsing.

**Search.** Unified results with type-aware preview and coverage statement. Exact text and semantic modes are explicit; results retain native owner ranking or explain score normalization. Facets include source, project/goal, output type, date kind/range, actor, truth/review status, model/run, media type and queue state. Applicable sort options include relevance, capture/event/discovery/update time, priority and freshness. Unknown dates and tied intervals remain explicit. Stable cursor pagination binds query, sort and source watermark; a changed source offers refresh rather than silently changing membership mid-selection. A saved search re-executes; a saved cohort preserves exact selected revisions. These are different actions.

## Shared detail and status rules

Every item detail starts with the content the user came to read. Secondary sections answer **Where did this come from? What changed? What is uncertain? What work or output is related?** Technical receipt IDs and model configuration belong under expandable history unless they change the decision. Source links recheck access and show a reason when unavailable.

Use text plus color: **Recorded intention**, **Source observed**, **Fixture qualified**, **Deployed**, **Observed working**, **Accepted**, **Unknown**, **Stale**, **Conflict**, **Held**. These can coexist across dimensions. A generated Card may be completed-for-artwork, awaiting owner registration and unreviewed simultaneously. Never compress those into one green badge.

Loading shows the requested scope. Refresh errors keep last good values with their actual observation time. Empty means no recorded items in an enumerated scope; unsupported/no-access means unknown coverage. Offline source evidence retains catalog/detail references, not fabricated previews. Permission-denied and deadline-expired show owner and next action. No interface control extends a deadline, clears a pause or repeats uncertain paid work implicitly.

## Metric definitions

| Metric | Definition / required qualifier |
|---|---|
| Capture coverage | Captured native units / enumerated eligible units at a frozen watermark; unknown remote total is “unknown,” not 100%. |
| Goal progress | Accepted outcome units / declared outcome units for a named goal revision; source code and Done labels are supporting dimensions. |
| Media backup | Digest-verified original occurrences and bytes, split newly copied/reused; bundle exclusions and census date shown. |
| Media index | Accepted assets and covered source duration under named recipe; sampled interval coverage is not full semantic coverage. |
| Recovery protection | Verified recovery-point scope, protected units/bytes, lag and oldest unprotected result; same-device and independent-device protection distinct. |
| Queue progress | Eligible/admitted/committed/partial/held counts for one set or cycle; design, art and delivery separate. |
| Throughput / ETA | Committed useful units per elapsed wall time including waits, dated measurement window and sample size; conditional estimates, no unsupported whole-library extrapolation. |
| Truth freshness | Age since source observation/content change with per-source threshold; polling time never refreshes old evidence. |
| Narrative coverage | Unique cited origins and omitted scope; word count validates synopsis length but does not measure truth/quality. |
| Card quality | Review disposition with rubric and sample size; generation success and image count are separate. |
| Cost | Known charged/estimated/unknown per run/model/stage; reservations and ambiguous requests retained. |

## Reuse and integration map

| Existing surface | Adopt | Adaptation required |
|---|---|---|
| Repository Observatory | Local repo/doc inventory, origin identity, runtime/source separation and source evidence drawer | Bounded delta adapter, historical truth-cell records and current intention/outcome joins |
| Productivity Metrics Dashboard | API-first catalog/sources/freshness and compliance matrix | Preserve metric definitions; do not promote manifest parity/LOC/mtime to outcome truth |
| Node Space honest discovery | Exists/unknown and unprobed runtime distinctions | Exact identity resolution and scope-limited refresh |
| Quest Keeper / Overwatch | Task dependencies, event replay, review history | Proposals with before/after and version-bound apply; other boards stay owner-written |
| Turns Ledger / Graphify | Readable source/history expansion, chapter/volume and relationship navigation | Book hierarchy mapping; narrative layers and source-bound discussion links |
| Raw Library dashboards | Backup/index/recovery separation, native owner controls and scoped forecast semantics | Embed/reference status contracts; link new-media selections and cultivation without another exporter |
| Builder Hell Week | Saved designs, art variants, source quotes, native custody and durable run receipts | Explicit A–F compatibility, multi-source lore queue, set/model comparison and projection acknowledgement |

Documented routes are integration candidates, not a claim that every local service is reachable today. Use existing authenticated owner interfaces; no tokens in the UI. Keep a bounded status cache with source timestamps and failure state. A cache is not another authoritative store.

## Six acceptance journeys

1. **Catch up:** from Overview, explain the latest meaningful direction change, open its narrative edition, and recover the supporting Turn without reloading all history.
2. **Reality check:** inspect a capability that is documented but not freshly observed; compare the old audit and current evidence, identify the unknown, and propose an owner check.
3. **New media to knowledge:** find a newly indexed media occurrence, inspect exact source/time evidence, follow a proposed thought connection, and reach its narrative/Card candidate. Show independent recovery gap if present.
4. **Card design to variants:** read all A–F fields, inspect evidence, select a frozen two-Card set, preview another-model rerun, then compare preserved fixture/authorized outputs and receipts.
5. **Held work:** discover the expired video deadline or another held unit, see saved progress and unaffected lanes, and identify the exact next authorized owner action. Refresh must not resume it.
6. **Search and handoff:** search a topic across discussions, media, lore and work, change a well-defined date sort, inspect coverage, save a selected cohort and produce an accurate compact context packet.

Measure whether the user succeeds and what they misunderstand. M1 requires real read-only evidence/navigation for journeys 1, 2, 5 and 6; M2 completes the source-to-output and Card workflow. Keyboard/pointer, narrow viewport, reduced motion, missing source and stale-data cases are mandatory. Initial metadata response target is 2 seconds p95 for a declared bounded scope; measure before promising it.

## Delivery decisions

The first release should resemble an editorial workspace with clear cards/tables and an optional graph, following the owning Hapa design system. Large counts, a beautiful gallery or an animated graph are useful only when they lead to evidence and meaningful action. Dashboard structure and Truth/media adapters are P0 in M1; full queue controls and rerun comparison arrive with durable M2 execution. The wireframe is a planning artifact and introduces no app service, background process, model call or new corpus.
