# Evidence dimensions and review overlays

Ecosystem Truth uses the same projection through UI, authenticated API and CLI.
The adoption map preserves Repository Observatory observations, Productivity
Metrics definitions, Honest Discovery's contract and selected native owner
views. Quest Keeper assessment and Graphify graph readers remain explicitly
unavailable. A readable Graphify board does not stand in for its graph.

`truth-sources`, `truth --query NAME`, and `truth-entity EVIDENCE_ID` correspond
to GET `/v1/dreamer/truth/sources`, `/truth` and `/truth/entity?evidence=…`.
Catalog pagination freezes a source-watermark fingerprint and refuses a changed
scope. The current selection contains 560 root observations; these are not 560
deduplicated, operating capabilities. July registry app counts, September map
rows and October roots use different denominators. No ecosystem completion
percentage is computed.

The entity key binds an exact native source and native ID. Same-name roots
remain separate and visibly unresolved. Cells independently describe declared
direction, inspected source, documentation, tests, deployment, runtime, work
and acceptance. Structural scores stay structural; missing probes, qualified
deployments and user acceptance remain unknown. Unknown dimensions have no
invented observation time. Original observation and Dreamer's read time are
separate. No universal freshness threshold or continuous monitoring is claimed.

An explicit review uses `save-record` / POST `/v1/dreamer/records`, kind
`truth_review`. Its body binds `entity_id`, `evidence_id`, `dimension`, one of
`challenge` / `proposed_correction` / `context`, `text`, `reason` and declared
`author`. The selected observation must be among `source_refs`. Reviews remain
Dreamer overlays, not native corrections, authenticated author identity or
human acceptance. Contradictory reviews stay side by side. A changed source
marks earlier reviews as requiring applicability review. Editing retains an
exact target and previous editions; record kinds cannot change under one ID.

The detail view offers original observation editions and current attributed
reviews together, without rewriting earlier evidence. Restrictions propagate
through the existing cited-record rules. Current native Library restrictions
also apply to other records that cite Library evidence. Cross-owner correction
delivery, impact propagation into graphs/context and general withdrawal/restore
qualification remain open.

Working set: at most 4,000 retained capability observations inspected in the
local control store, at most 50 returned roots per request, 50 observation
editions and 50 current reviews per entity. Oversized retained scopes refuse;
there is no automatic deletion. No new table, owner process, network service,
model, raw corpus or media copy is introduced. The existing aggregate private
store ceiling still governs explicit review writes.

## Incremental maintenance and comparison — November 5

An entity now opens **As observed then → current corrected view**. It compares
its selected historical cells with the latest *published* source membership,
then shows exact-dimension correction proposals and challenges alongside them.
Earlier reviews that target another observation require applicability review;
no later timestamp silently wins a dispute. Follow each review to its immutable
edition and supporting citations. Unpublished refresh batches and inaccessible
current observations cannot become the current projection.

**Check this source for changes** uses the existing explicit refresh action for
one registered source. Source metadata distinguishes last check, last good read,
content-change observation and stale-since times. Unknown legacy change times
stay unknown. A failed read retains the last good snapshot, its original dates
and watermark; a source that has never succeeded remains unavailable even after
repeated failures. Recovery clears stale state without pretending unchanged
content changed. Unprobed runtime has no observation timestamp.

Refresh success and failure append existing-store receipts with old/new
watermarks, change status and check time. Exact request replay preserves the
saved outcome; unchanged evidence is reused. The entity exposes the latest 50
source receipts, explicitly labeled as bounded history. Stale age measures time
since the recorded failure, not the unknown instant an owner became unavailable.
These are finite checks, not a polling schedule or a new native audit.

UI, existing `truth-entity` CLI and `/v1/dreamer/truth/entity` share the added
`maintenance`, `comparison`, `current_observation` and `refresh_receipts` fields.
Original cells and reviews remain available. Dreamer corrections remain local
attributed proposals until owner adoption; there is no fabricated overall score.
Existing lineage readers retain affected authored outputs and source changes.

Qualification: 301 full-suite cases passed in 12.078s, followed by nine focused
Truth cases after the final unavailable-source/unprobed-time refinements. Tests
cover changed intentions, competing proposals, old/current dates, failed and
recovered reads, idempotence, unpublished membership and restricted current data.
The real Graphify example preserves the October 21 Observatory revision and
links a correction to the separately cited November 4 source assessment.
UI/API/CLI/domain agree. A real unchanged-source refresh retains the old source
time and unknown legacy change time. Native audit bytes remain unchanged.
Keyboard correction → supporting assessment and 390px layout passed; no sampled
browser warnings/errors. This does not claim fresh fleet runtime qualification.

Storage/process scope: existing 128 MiB aggregate control ceiling, same SQLite
transaction/event store and reader limits; no new table, worker, scheduler,
media payload or native write. This qualification adds one small local review
and refresh receipt (under 100 KiB combined), reuses source evidence, and retains
Git/immutable records for existing continuity. No restoration run or new backup
copy was performed. Private proof: parent workspace
`outputs/hapa-dreamer/truth-maintenance-acceptance.json` and comparison screenshots.

## Human ecosystem account — November 6 facelift

The previous primary grid was a directory observation reader. It could establish
where source existed but did not explain Hapa. It is now retained under
**Historical source observations & attributed reviews**, with a compact list
and all original search, pagination, evidence, correction and edition controls.

The front page now provides:

- Hapa's purpose, a three-part relationship diagram and source-qualified maturity.
- Eight explained areas: memory/knowledge/dreaming; creative/operator workspaces;
  avatars/media/inference; Cards/contracts/world state; discovery/design/ops;
  agents/identity/trust; archives/builds/reference; and workspaces needing a role.
- Concrete, explicitly selected November 5 integration results and full accounts.
- All inventoried locations, with map-listed projects first, purpose, expandable
  description, declared maturity, origin, open/Done work, code and document size.
  Search/filter/sort/pagination are presentation controls, never census caps.
- All ecosystem boards, work-state chart, blocked-first ordering, purposes and
  next recorded work. Details retain the owner's top-eight priority projection
  and direct links to the complete native board.
- Complete readable shared intentions, architecture, current Node Map and dated
  Dreamer assessment, through a fixed four-document allowlist. No path dispatcher.

`truth-overview` / GET `/v1/dreamer/truth/overview` use one read-only projection
of existing `metric_current` nodes and boards. `truth-overview --source KEY` /
GET `/v1/dreamer/truth/guide?source=KEY` read the four named framing sources.
The UI checks every 15 seconds while open; unchanged source watermarks return
only a small acknowledgement. Underlying measurements retain their existing
five-minute metadata and six-hour file/assessment cadence. Searches, filters,
pages and focused controls survive refresh. A failed read retains the last good
values and source dates; missing inventory and work stay unknown, not zero.

Area prose is an attributed November 6 editorial synthesis, not automatically
regenerated research or a live health claim. Project declarations, assessments
and board states update from their existing source readers. “Map-listed” is a
routing distinction, never the sole inventory or an accepted-app count. Explicit
Node Map memory/Card roles refine its broad sections; other placements retain
the existing declared/inferred grouping basis. Every inventory row occupies one
area; exact IDs remain separate, even with repeated names. Board totals count
each board once; area boards may overlap. No global completion percentage is
created. Unresolved origin and unclear workspace roles remain visible work.

This introduces no native scan, worker, new store, media copy, publication or
restoration. Source and fixture tests do not substitute for human acceptance.

## Task-bound attention and whole-source coverage — November 6

The capability-area attention sentences now derive from exact native board/task
IDs in `dreamer/attention.py`. The live reader replays those owner logs every
15 seconds while Ecosystem Truth is open. Each sentence opens its owning tasks,
acceptance and status evidence. Missing tasks and unavailable boards remain
unknown; all linked tasks Done produces **recorded completion**, not a new runtime
claim. Music Viz's seven native-feature tasks are recorded Done, superseding the
old blanket pending sentence. Runtime qualification remains separate open work.

Every newly prepared dream includes R8 task reconciliation. R8 runs alongside the next requested stage (or explicitly), and saves
an immutable snapshot, source fingerprints, differences from the prior saved
dream and remaining work. Context includes its receipt and source run. Existing
frozen cycles are unchanged. Reconciliation reads boards; it does not move tasks,
resume workers or claim full ecosystem completion. New attention subjects require
an explicit owning-task mapping; this is not an automatic semantic audit of all
prose. Dreamer still needs substantive agent review for broader claim changes.

**Coverage: whole sources & exact batches** opens the existing chat-family
inventory, native media censuses, journal state totals, current holds and every
saved capture/media request, with pagination. Exact selection opens the native
Codex file paths and byte boundaries, or saved Photos UUIDs, filenames and results.
Metadata pages expose start/end cursors and the frozen population. Failures and
retries remain distinct; the view does not sum overlapping requests into coverage.
Counts are read when opened/refreshed, not hard-coded. The top-level attention
view continues its 15-second refresh; the coverage detail is a dated read.

DRM-57 owns the whole-source outcome. Completion requires the source population
and watermark, per-stage committed coverage, enumerated remainder and explicitly
accepted exclusions. A complete batch does not close that task. Unknown account,
remote or legacy populations cannot become zero remaining. Acquisition, search,
Turn pairing, mining, Lore/Cards and independent protection are separate stages.
The new view does not itself implement an unattended whole-source drain worker.

At this change's read, the November 5 census reports 406,599 still identities and
27,623 video identities. The current still journal has 228 indexed, 3,522 pending
and 1 failed identities; the video journal has 25,863 imported, 866 partially
indexed, 754 failed, 53 backup-review and 2 index-exception identities. These
journals do not cover all legacy stores; a whole-library remainder is unknown.
Native capture is enabled; the last refresh receipt is dated September 25 with
gaps. The November 5 selected Codex bulk run is complete. Media processing windows
are expired, with work retained. This is a concrete continuation gap, not finished
processing or an invented new task deadline. Existing pauses and controls persist.

UI: Ecosystem Truth → Attention / Coverage; saved dream → Truth → reconciliation.
API: `GET /v1/dreamer/truth/coverage?after=0` and
`GET /v1/dreamer/truth/selection?run=<id>&after=0`.
CLI: `whole-coverage [--after N] [--run ID]`; `truth-overview` includes attention.
Native stores remain query-only. No originals or full transcripts are copied.
Reconciliation is capped at 96 KiB per saved R8 unit within the existing 128 MiB
aggregate Dreamer control-store budget (including database/journals/reserves).
Reads do not accumulate snapshots; this change needs under 1 MiB of new source,
proof and saved metadata, excluding existing native stores.

## Explain the subject before its tracking records — November 6 correction

Calder rejected the task-table detail as another name-and-location view. Its
reconciliation mechanics remain useful, but its human-reading acceptance was
invalidated. Attention details now lead with the actual project/capability:
what it is, what the source review established, why the work matters, what
finishing it changes, a concrete example and a three-step information flow.
All eleven current attention subjects have substantive explanations. Subscriber
App is described from its actual README, interface contract, HTML and JavaScript:
a viewer prototype for video, Tarot and phone state, with no declared durable
subscription service. API/CLI means programmatic and command-line interfaces;
those tasks first investigate existing capabilities before creating anything.

`attention_notes.py` owns dated, authored project explanations and plain-language
translations of broad tasks. These are not freshly probed runtime claims. Task
descriptions, acceptance, current blockers and latest owner updates are read
from the live boards, included in the fingerprint and saved in R8 snapshots.
Updating task content therefore refreshes the view even without a status change.
Descriptions and completion outcomes are the primary content; IDs, event records
and source links remain available in expandable supporting sections. Historical
snapshots retain their original prose; those without explanations say so rather
than receiving current prose as if it had existed then.

Future substantive reviews must update these explanations when project intent or
capabilities change. Automatic task reconciliation maintains task facts; it does
not author a new semantic interpretation of source code. Do not claim these are
automatically generated project descriptions. No new tracker or native pipeline
was introduced. Current full reconciliation is about64KiB, inside the existing
96KiB per-receipt and128MiB aggregate control-store limits.


## Current origin reviews across Truth — November 7

Truth uses the same saved origin breakdown as Nodes, Boards and Execution flow.
For locations outside the old Node Map, source-reviewed purpose and role now
appear in the project rows instead of an unexplained path. Attention and new
dream/context receipts calculate unresolved, conflicting, unassessed and missing
board-link counts from current inventory. Completed origin investigation is not
presented as outstanding simply because DRM-58 still owns project-family and
board-link work. Historical cycle snapshots remain unchanged and dated.

The November 7 investigation resolved 350 Hapa-view gaps and 58 additional census
gaps. See [the dated receipt](audits/2026-11-07-origin-investigation.md); live
counts remain in the shared readers. Source reviews do not certify app operation.
