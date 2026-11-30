# Updating ecosystem measurements

November 6, 2026. Owner: Hapa Dreamer. UI: Overview at http://127.0.0.1:8824/.

Calder explicitly requested an updating dashboard, current-day snapshots and
historical views for all ten domains. This enables a metadata observer in the
existing app service. It does not start capture, media pipelines, generation,
restoration or other owners' workers. Closing the browser leaves measurements
running while Dreamer's desktop Terminal service runs. Stopping that service
stops collection; reopening it resumes saved cursors and overdue checks. This is
not an OS login service, and no measurements are fabricated for offline days.

## November 6 correction: three different clocks

The earlier daily-total graph placed the existing 7,477 chapter inventory on
November 6 because that was its inspection date. That did not satisfy the
requested history. The main UI now separates **Current inventory — all dates**,
**Today — dated activity**, and **History — native event or saved-edition dates**.
Inspection history remains in a separate measurement-log table. It is never a
fallback activity chart. One native date is displayed as a table, not a trend.
Missing dates stay missing; bars do not connect unobserved intervals.

Turns previously inherited their conversation's creation/earliest-message date
from reading_units. They now use the human corpus_message source timestamp;
response words belong to that Turn's input date. An undated human message stays
undated even if its conversation has a date. Card creation, knowledge import,
and board events now use Pacific days consistently. Dream completion is labeled
as current completion of cycles **started** that day, not completion-day activity.

Chapter history now reuses the last native semantic edition on each Pacific day.
The five available daily editions, September 23–27, contain 7,477 chapters each;
summary words increase from 216,773 to 1,012,544. These are saved catalog sizes,
not daily chapter creations. Numeric aggregates are cached by immutable edition
identity within the existing allocation. No source document or database is copied.

**Remaining coverage:** the connected Turn edition has no dated human messages
after November 4 at this correction; today's actual activity is unknown, not zero.
Native capture is not started by a measurement refresh. Nodes, Wiki and current
document counts have no connected pre-instrumentation series; earlier incompatible
footprints remain separately labeled. Card activity covers only its named stores.
Per-record observation logs remain available, but are not native creation or
revision histories. These gaps keep the complete ten-domain historical requirement
open. The misleading graph is repaired; full historical coverage is not claimed.

## Input attribution and calendar grouping — November 6

The 3,013-record May 28 spike was mostly repeated task launches and heartbeats.
Turn collection now distinguishes native operator-attested human inputs, known
automation envelopes/verified Hermes launcher commands, harness/imported context,
and unresolved user-role inputs. Every record and classification reason remains
in the inspector. Native source data is unchanged; unknown origin is not promoted
to human. Recognizers are explicit in `dreamer/metrics_turns.py`; the two Hermes
command signatures were corroborated against 2,834 distinct native sessions on
May 28, each with one message and no recorded API/tool calls. Repetition by itself
is not an automation rule. Unrecognized formats remain unresolved.

Default chart: **Conversation inputs (human + unresolved)**, weekly totals.
Select attributed humans, unresolved, automation, context or all records to compare.
Daily, Monday–Sunday weekly and calendar-month grouping sum captured events; no
clipping, interpolation or invented capture days. Averages are recomputed from
summed words/counts, never averages of daily averages. Period dates mark their
start; partially captured periods remain partial. The peak breakdown explains
all four categories, even when only one is charted. Today stays a daily view.

Verified May 28 breakdown: 8 attributed human, 12 unresolved, 2,977 automation,
16 context = 3,013 total. Across the connected edition: 5,993 attributed human,
2,672 unresolved, 4,933 automation, 2,654 context = 16,252 retained records.
Conversation word totals exclude machine/context inputs and their replies;
per-record input/response words remain available for every category. Attribution
and averages remain limited by the source capture, not claims about all human work.
Saved metric definitions are versioned so reclassification cannot appear as an
ordinary day-to-day inventory change. Existing raw observation history remains.

## Chapter and Volume subject chronology — November 6

The primary history for Chapters and Volumes is now **Turn dates covered**.
Semantic Chapters resolve their `first_turn`/`last_turn` against their own pinned
`reading_edition`, never against whichever Turn edition is currently newest.
Campaign Volumes resolve their frozen `chapter_refs` through the native packet's
exact `HTLN1` pointers. These campaign chapter inputs are distinct from the
semantic Chapter collection. The resolver uses input-message dates and the same
attribution recognizers as Turn metrics, preserving automation/context coverage.

For each day, Monday–Sunday week or calendar month, count a Chapter/Volume once
if it contains a dated Turn in that period. Overlapping records share distinct
Turn-reference counts within the period. References to different pinned editions
remain different references, not a claim of deduplicated human events. Weekly
and monthly record counts are computed from membership, not sums of daily counts.
A record spanning periods appears in each relevant period; empty intervening
periods are not filled. Word totals describe the matching summaries, not when
those words were authored. Date-range filtering selects period start dates.

Each record now exposes `turn_start`, `turn_end`, dated/undated Turn counts,
missing-link counts, execution-unit counts and `source_days`. The individual
reader leads with that chronology; its inspection log is secondary. Save dates
remain explicit as `saved_at`, plus the **Volumes saved** and **Edition save
history** tabs. Chapter save time is its edition timestamp; an unrecorded original
chapter-creation time is not inferred. Today's panel now describes coverage of
Turns taken today, separately from records saved today.

Live coverage: 6,077/7,477 Chapters and 2,137/2,587 Volumes have dated Turns.
There are 1,400 Chapters and 450 Volumes without resolved Turn dates; 197 Volumes
are partially dated. All referenced Turn links resolved at verification. Undated
Turn memberships and execution-only inputs stay visible without assigning a
creation/save date as a substitute. Volume 1 illustrates the distinction: its
19 dated Turns occur July 15–16, while the volume was saved October 4.

The first Volume pass reads 430 frozen packets (about 42 MB, bounded to 64 MiB) and
pinned Turn metadata. Numeric results reuse the existing 12 MiB-per-source and
24 MiB shared metric allocation; no packet/corpus copy. Initial measured pass:
chapters 0.84 s, volumes 2.23 s; raw result payloads 2.44 MB / 1.32 MB. Immutable publication
and edition signatures reuse accepted chronology on subsequent five-minute
checks. New saved publications or semantic editions invalidate only that group's
cache. Native workers and capture remain untouched. Tests cover pinned versus
newest editions, overlapping membership, undated/missing links, separate save
dates, and immutable packet reuse. Both rendered history modes and the Volume 1
reader were verified; this does not complete broader capture/history coverage.

## Refresh and history

The browser checks measurements every 15 seconds. The server admits one bounded
source unit at a time, yielding to queued HTTP requests. Database/board checks
are due every five minutes; filesystem scans revisit known roots every six hours.
Initial scans and explicit Measure selected source continue in smaller saved chunks. Pause
and Enable are persistent controls. Measure selected source queues work for the selected domain; it does not pretend
that all sources changed immediately. Source-level checked time, successful
measurement time, native edition date, coverage and errors remain separate.

History retains the latest successful reading per Pacific calendar day, including
individual numeric records. Identical detail catalogs share a digest. Current
inventory, dated source activity, and earlier incompatible productivity snapshots
are separate series. Original event/import/save date meanings appear in the UI.
A source failure preserves the last good reading and its age. A source's unchanged
counts can still be current: successful observation is not new creative work.

## Measurement contract

| Area | Current measurement and detail | Historical basis |
|---|---|---|
| Turns | Latest native Ledger T units by input origin; conversation/input/response words and per-record classification; automation/context retained separately | Human message source dates plus a separate measurement log; undated and unanswered coverage retained |
| Chapters | Latest native semantic edition, chapter summary words and Turn spans | Pinned source Turn dates and per-record coverage; native edition-save history and observation logs stay separate |
| Volumes | Saved campaign volume prose words and chapter memberships | Pinned source Turn dates with distinct period membership; native save dates retained separately |
| Nodes | Current Node Map, launcher and board-declared roots; logical groups, purpose, capabilities, code lines, documentation words/files and linked work. Second Brain articles remain a separate catalog | Daily measured footprint history; older incompatible inventory stays separate |
| Boards | All registered Overwatch projects and live logs; task states, priorities, next work and explicitly linked repository code/documentation footprint | Creation/completion events plus daily inventory; repeated completion transitions are labeled |
| Cards | Turn/Wisdom/library/Dreamer sources; native Builder Avatar, Item and Tarot stores, plus saved Hell Week designs (planned totals excluded); types and media references | Native creation dates where present; daily source/type and inventory observations |
| Second Brain | Rows in 16 named content tables; DB/WAL/SHM bytes; human actors, Avatars, entities, transcripts/external knowledge, explicit Calder/agent creator attribution | Import dates and daily observations; rows are not unique knowledge, coauthors may overlap |
| Wiki | Live Wiki source documents and whitespace words; raw/archive/dependency exclusions declared | Separate measurement log; historical source series remains unavailable |
| Protocols/docs | Indexed protocol articles; documents and words from canonical root scan | Separate measurement log and separately labeled older footprint |
| Dreaming | Last cycle, scope status, stages and actual result links | Native run start dates, persisted run results and daily observations |

All registered source definitions live in ignored `data/sources.json`; explicit
Wiki/Builder/additional-root routes live in `data/metrics-config.json`. No owner
DB migrations or writes. Source filenames/titles aren't duplicated into metric
Turn/chapter/volume rows; full content remains in existing native readers.

## Nodes, Boards and repository footprint — November 6

**Superseded discovery scope:** Calder rejected the launcher/registered-root
selection later on November 6. Current filesystem discovery now drives candidate
inclusion; see [Repository Census](REPOSITORY_CENSUS.md). The 107/100 figures below
are historical measurements of the selected inventory, not ecosystem totals.


The expanded view reads the current canonical `hapa/docs/NODE_MAP.md`, preserves
its role/status/meaning and section groups, and joins explicit board repository
paths and Node Map board IDs. Desktop aliases resolve to canonical filesystem
paths; a shared directory appears once. Names alone never establish a relationship.
The earlier audit contributes declared launcher roots, not current runtime health.
Additional sources use clearly labeled inferred groups from declared names/purpose;
unclassified sources remain visible. Related integration-source declarations remain
inspectable without replacing the owning application's purpose or maturity.

At implementation review: **107 declared locations, 199 boards**, comprising 124
configured projects and 75 Avatar boards, whose names/purpose come from the native
`data/avatar-boards` registry. 125 boards contain tasks; 74 are currently empty. **109 boards map to 97 locations**;
**10 locations lack an available board link**, **90 boards lack a repository link**
(75 Avatar boards and 15 other project/protocol boards). **Eight locations serve
multiple boards.** These are different populations, not a subtraction indicating
missing apps. The 170 Second Brain node records remain a separate searchable
catalog of knowledge/reference/proposed nodes and duplicate article routes.

Seven explicitly inspected locations are artifact/reference stores, leaving 100
source/documentation roots for bounded measurement. Their metadata and boards
remain visible, with the exact reason no repository footprint is assigned. Imported
chat/Takeout HTML and generated media are not app source code. Per-board footprint
belongs to the linked repository, not code attributed to task delivery. Shared roots
repeat for context on boards; aggregate footprint counts each canonical root once.
No link or unmeasured source produces unknown, never zero. Source lines include
Unity Assets code; binary media and generated/runtime/archive folders are excluded.
Nested declared roots are excluded from their parent to prevent double-counting.
The rendered ranking exposed Magenta C++ build output: the scanner now excludes
build-/cmake-build directories and CMake/virtual-environment markers, alongside
the existing generated/dependency exclusions. Only the affected Magenta root was
remeasured, yielding 131,392 source lines instead of 7,175,676 build-inflated lines.

Local deployment routes are in `metrics-config.json`: `node_map_path` optionally
selects the native map, `node_path_roots` binds known macros to independently
verified owner routes, and `non_source_node_roots` records inspected store paths
and reasons. This installation resolved eight map macros from native manifests,
registered owner paths and existing node skill root declarations. Unknown macros
stay unresolved. Source configuration is local; a new deployment must verify its
own paths. No native node/board source configuration is rewritten by this view.

UI: grouped inventory bars, task-state distribution, top repository code/docs
rankings, explicit mapping-gap lists, full-inventory search/type/relationship/sort
controls, and paged detail tables. Select a node for its declared purpose, role,
capabilities, README/agent-guide presence, filesystem/scan state, exact source
path and all linked boards. Select a board for its priority queue and recorded
states, repository measurements and native-board link. Source existence and
metadata do not assert a running or qualified service. Board task state is not
human acceptance or a productivity score.

The same enabled observer refreshes maps/task metadata every five minutes and
source counts in resumable six-hour rounds; new roots are measured first and
accepted existing counts remain readable during refresh. Current files, task events
and daily measured inventory keep distinct timestamps. The inventory-history tab
plots saved daily measurements only; it cannot reconstruct earlier code growth.
Existing per-record history and source-event charts remain available. Overview
requests carry the compact directory in addition to the existing paged API.
At final verification all 100 source/documentation roots had completed measurements;
seven artifact stores retain explicit non-repository reasons. All payloads/cursors stay in the existing 24 MiB shared metric allocation; no
repository, media or native database copy is created.

Targeted verification covers path-alias/shared-board joins, unknown macros,
Node Map semantics, shared-repository aggregate deduplication, unknown footprint
values, Unity Assets inclusion and exclusion of binary/build-cache material.
The existing observer/storage/source-day tests and ecosystem portfolio tests pass.
Browser review checks search → node purpose/measurements → linked board → actual
open priority queue; human acceptance remains separate.

Card counts are source records, not a deduplicated universal total. A media
reference is not proof of an accessible file. Builder-native Avatars and Second
Brain Avatar profiles remain separate. Counts and sums are measurements, not
proof of app completeness, delivered utility, or human acceptance.

## UI, API and CLI

- `GET /v1/dreamer/metrics?group=turns&q=&after=0&limit=50`
- `GET /v1/dreamer/metrics/entity?group=chapters&id=0`
- `POST /v1/dreamer/metrics/control` with `action: enable|pause|refresh` and optional `group`.
- `python -B -m dreamer metrics [--group turns]`
- `python -B -m dreamer metrics-control enable|pause|refresh [--group turns]`
- `python -B -m dreamer metrics-collect turns` performs one explicit admitted source unit.

Use the qualified Python described in README. HTTP retains existing loopback,
first-party session and idempotency-key gates. Enable initializes only local
metric tables; normal GETs never initiate source collection.

## Bounded work and process review

The existing server remains one process, no added child or thread. Its normal
foreground desktop launcher owns its lifetime. Metadata observation is independent
of model/native cycle deadlines. SQL queries have a 12-second execution cap;
filesystem units yield after about 0.8 seconds, 1,500 entries or 16 MiB reads.
Directory cursors page 1,000 names at a time; Node measurements reuse the Wiki scan.
Large documents use a persistent four-MiB cursor and incremental word counter.
Builder JSON admits one record at a time, up to 96 MiB encoded, with numeric-only
results and offsets; no source JSON or media is copied. Peak transient parse
memory can reach several times the single-record allowance; only one unit runs.
The first native Card pass spans about 435 MiB of existing JSON, incrementally.
The Wiki contains tens of thousands of documents; full scans take multiple
minutes. Actual root/record/byte progress, not an arbitrary task expiry, controls
completion. Save before advancing the cursor; worst replay is one unfinished
unit. A changed native file restarts only that file's unaccepted measurement.

Current/cache/catalog/daily history plus cursors share a 24 MiB logical allowance
inside Dreamer's existing 128 MiB local allocation, including its DB/journal,
prepared-file and eight-MiB commit reserves. Source databases and full media remain
with their owners. Daily catalogs reuse identical payloads; replacing today's
observation releases only unreachable measurement catalogs, never source data or
older daily observations. Exhaustion stops new metric writes and exposes an
error; no history pruning, silent quota growth or media mirror. Filesystem cursor
writes also obey the shared allocation. Native failure retries back off; last
good values remain readable. Persistent measurement history has no automatic
expiry. Independent backup/restoration is still outside this change.

## Design and verification

The canonical [NeonBlade Observatory](/Users/calderwong/Desktop/hapa-design-system/docs/OBSERVATORY.md)
adapts useful principles from [unslop by Damir Sokolovsky](https://github.com/heydamir/unslop),
CC BY 4.0, with Hapa-specific data, update and identity requirements. The shared
CSS is mirrored in `web/metrics.css`; no new dependencies or base token changes.

Targeted checks cover refreshed values, last-good failures, pause with readable
history, reused catalogs, individual history, reopening, twice-resumed file scans
and native JSON record cursors. Human acceptance remains separate from these
checks and browser inspection. Known older reader/cycle fixture failures must
be reported separately rather than used to hide incomplete metric behavior.

The initial file inventory contains 53,217 Wiki Markdown paths. Non-text files
are counted in inventory and disclosed separately; they do not contribute to
readable word/line totals. Completed roots are reused across dependent views.
The HTTP listener permits clean same-address restart (without SO_REUSEPORT),
and unexpected observer errors cannot terminate the app service. Launch failures
retain one bounded 32 KiB diagnostic in `data/last-server-error.log`.

### Explicit telemetry totals and units

Nodes/Boards charts display total inventory, total recorded tasks, and full
measured code/documentation totals with units on every bar. Footprint rankings
show all measured repositories by default. Optional largest-12/25/50 controls
separate the displayed subtotal from the remaining measured roots; the full total
is never inferred from just the displayed bars. Coverage states measured versus
unmeasured locations. Directory tables include a clearly labeled filtered-total
row over all matching records across every page. Related board IDs and repository
IDs are deduplicated before summing; unknown measurements remain unknown. These
are current observed totals, not today's additions. Existing automatic updates
also update these totals; no additional scan or collection process is required.


### Repository categorization

The current census now feeds [source-backed protocol/origin/documentation
assessments](REPOSITORY_ASSESSMENT.md). Nodes and Boards expose origin categories,
UI/CLI/API evidence counts, documentation coverage and per-location requirements.
Assessment is a separate dimension from LOC, task progress and runtime health.
Six-hour updates and Nodes manual refresh preserve the same reader through
UI/API/CLI. Pending, missing indicators, truncated reads and verification gaps
are explicit; source declarations never become a compliance certification.


## Origin propagation — November 7

Nodes and Boards calculate `origin_breakdown` from their saved source inventories;
Ecosystem Truth, Execution flow and per-node assessment details reuse the same
classifications. Source-reviewed Brewed is separately counted from explicit Owned
and ownership-declared evidence. Daily histories keep their original observations.
The source-reviewed role/reason is a current interpretation, not a new app count.

See [origin definitions](REPOSITORY_ASSESSMENT.md) and the
[dated zero-unresolved receipt](audits/2026-11-07-origin-investigation.md).
The metadata observer remains responsible for refresh; document counts are dated
observations, not a substitute for the updating app.

## Protocol headline definition and metric navigation — November 7

The Protocols & documentation headline is the number of current Second Brain
`wiki_articles` rows with `article_type='protocol'`, one per catalog article.
The registry includes operating guides, agent instructions and documentation
contracts. It does not count unique standards, individual rules, historical
revisions, or all protocol-bearing files in the ecosystem. Unindexed material is
absent; differently registered articles may discuss the same underlying protocol.
Use the article inspector for the exact titles/slugs.

Documentation files/words are independent measurements from the resumable source
root scan (.md/.mdx/.rst/.txt), including the Wiki. Copies across distinct roots
remain counted; nested registered roots are not scanned again through a parent.
Configured dependency, generated, runtime and archive directories are skipped.
These are measured file counts, not unique authored documents.

Every overview tile now displays its actual primary measurement label. Metric
navigation, numeric snapshots and the summary table opt out of automatic node
annotations: category labels such as Second Brain and Open tasks are not exact
repository mentions. This fixes an injected chooser taking an eleventh grid cell;
repository status remains available in actual node readers. No measurement
definition, stored count, update cadence or historical observation was changed.

## Separate Protocols and Documentation domains — November 7

Protocols and Documentation are now independent Overview tiles and metric API/CLI
groups (`protocols`, `documentation`). Protocols contains only current indexed
protocol articles and their article inspector. Documentation contains file and
word totals, source coverage, and an inspector listing each measured root’s path,
file count, word count and check time. Neither claims unique standards/documents.

Both continue through the existing five-minute observer. Documentation reuses the
six-hour resumable source scan, without copying documents or querying Second Brain;
Measure selected source queues the existing source scan too. New domain registration
respects paused measurements. There is no new worker or schedule.

Each view charts measured inventory over time. Old combined protocol observations
are projected into count-only Protocols history and file/word Documentation history
using their original dates. Original records remain unchanged; these are observed
inventories, not daily creation activity. Older productivity-footprint snapshots
now belong only to Documentation. Per-root detail history starts when that domain
first records those rows; earlier aggregate history does not invent root detail.

## Human protocol guide — November 7

Protocols now leads with a source-informed reading path, applicability-based
priorities, a catalog-composition chart, purpose categories, full-catalog filters
and readable source articles. Registry membership remains the headline; story
references and reports are explicitly separated from operating guidance. The
existing observer updates the interpretation, counts and available sources.
See [Protocol guide](PROTOCOL_GUIDE.md) for classification, limits and interfaces.

## Coverage before totals — November 15

Overview now begins with **what exists → what is indexed/represented → the gap**.
The `coverage` measurement reads registered owner catalogs and native indexes,
plus fresh metadata enumeration of registered local chat/export roots. It runs
through the existing five-minute observer; the visible page refreshes every
15 seconds. **Check coverage now** queues that same collector. It never captures
chats, copies media, starts analysis, or resumes a paused owner.

The comparison table includes source scope, units, source dates, processing-stage
meaning, remaining work, drilldowns and daily observation history. Filters expose
Chats, Media, Knowledge, History, and gaps/unknowns. Earlier inventory widgets and
all existing tools remain below. Source dates and dashboard read times differ.

Exact measured comparisons:

- Raw Library file IDs against analyses for the same file revision, using EXISTS
  so multiple recipes/intervals/retries count once. An analysis does not establish
  exhaustive video coverage, unique Photos UUIDs or all search-index coverage.
- Turn Ledger message row IDs against native FTS membership.
- Captured message IDs against the latest reading edition's membership. Missing
  membership can include intentional tool/system exclusions; it is not a count
  of missing human Turns. The edition's own Turn count remains separately labeled.
- Current Codex rollout sizes against projected chunk cursors. This is metadata
  coverage, not fresh prefix hashing or detection of same-size rewrites.
- Second Brain article, knowledge-item and chat-Turn IDs against their respective
  FTS identities. Duplicate/orphan index rows cannot conceal missing source IDs.
  Membership alone does not prove that indexed text matches the latest revision.

Discovery still has explicit limits. The latest saved PhotoKit census is not a
live Photos count, and selected queue completion cannot be subtracted from that
census. Other local export roots are freshly enumerated, with new/changed-size
files identified against the saved native coverage manifest; complete index
correspondence remains unknown pending owner digest/snapshot reconciliation.
Remote accounts/custom harnesses are not silently treated as empty. Agent notes,
Wiki files and repository documents have known inventories but incomplete
source-to-search mappings. Distinct files, messages, Turns, and overlapping stores
are never summed into a misleading grand total.

A failed owner read retains that owner's last-good rows with the failure and
original read time; other owners can advance. Incomplete directory enumeration
raises an explicit unknown instead of publishing a truncated total. No new worker,
GUI launcher, retry loop or storage allocation was added. Aggregate rows/history
use the existing 24 MiB metrics allowance; no source text/media is copied.

Validation: seven focused coverage tests and thirteen existing metric tests passed.
Headless rendered checks covered source filtering, explanations, successful manual
refresh, browser errors, and desktop/narrow layout. Fresh whole-source discovery
and complete identity reconciliation remain open; this view exposes that work and
must not be cited as proof it has been performed.

### Indexed is not dreamed — November 15 correction

The initial coverage-first view omitted the second backlog. Overview now explains
three stages and separates **Gap 1: source inputs not yet indexed** from **Gap 2:
indexed inputs without finished dream work**. Full-source rows explicitly mark
Dreamed and Gap 2 as unmeasured until their input identities/revisions are
reconciled with finished output-producing work. Search membership or a reference
in a Chapter cannot establish that completion.

The first panel connects the most recently updated dream with a saved media
acquisition population to the existing `cultivation_coverage.read` reconciliation
for Narrative & Lore. Counts use that same input population throughout, not the
number of artifacts produced. It links directly to the existing batch/input/output
reader and named example outputs; that reader can also inspect History, Story,
Research and Cards separately. Finishing Narrative does not establish finishing
those other stages, full interpretation, human acceptance or whole-library coverage.

The collector reuses unchanged source/author receipt revisions, remeasuring when
those revisions change; aggregate observations remain in daily history. This adds
no native execution, new polling process, copy or generation. The latest measured
population at delivery was 3,523 inputs, 3,523 indexed/reused, 2,563 with linked
finished narrative work: indexing gap 0; narrative gap 960. These are dated results,
not hard-coded UI values or whole-ecosystem totals.

To stay responsive, source measurement and dream reconciliation run as two
persisted units of the existing observer, rather than both inside its five-second
work allowance. The detailed reader now passes its already permission-checked
state into packet assembly on the same connection; it no longer repeats the same
full lineage check twice. Authorization checks remain in place. Eleven targeted
coverage tests and four existing cultivation-coverage tests passed.


### Four states and repeated uses — November 15, supersedes three-stage model

The primary Overview now has four rows (Turns, Images, Videos, Notes) and four
separate states: **Known / exists → Indexed → Analyzed / enriched → Dreamed**.
Analysis is no longer merged into indexing or treated as equivalent to dreaming.
The selected acquisition/Narrative comparison remains a secondary drilldown.

Each state counts distinct source items within an explicitly named population.
Indexed means registered with the native Hapa owner or Second Brain; text search,
vector readiness and original-file availability remain separate source comparisons.
Raw Library uses catalog file IDs, not Photos UUIDs. Turns use the latest Ledger
reading edition, matched to older enrichment by complete ordered message membership.
Notes currently covers Second Brain agent_notes; other note collections are an
explicit discovery gap. A note's body is not evidence of later analysis of that note.
Current media revisions need a saved analysis; partial video analyses do not establish
whole-video coverage. Successful Turn enrichment includes provisional proposals.

Dreamed counts distinct items linked to actual saved outputs in completed input
submissions or accepted legacy stages across **all saved dream cycles**. Explicitly
unfinished input submissions are excluded. Output editions/digests must exist.
An original message establishes use of its parent Turn; it does not prove exhaustive
interpretation of every response. Media edition references map through native resource
membership to catalog IDs. Older unlinked work stays unresolved, never inferred absent.

Reuse is separate: total item uses, items used more than once, uses beyond the first,
and number of dream cycles. Duplicate references/output artifacts within one submission
do not multiply uses. Repeated identical completion receipts are deduplicated. Individual
source-item pages show each matched item's counts and its latest linked output; aggregate
examples and existing cycle readers retain the wider work history. Unique counts and
use counts have durable daily history. Source-item history for Turns uses a membership
hash so a different Turn occupying the same ordinal cannot inherit its history.

`metrics_lifecycle` uses three persisted phases of the existing observer: inventory,
Turn analysis, and dream-use reconciliation. It adds no worker, GUI launch, pipeline
execution or media copies. Native reads are read-only; persisted measurements contain
aggregates and compact identity/link rows, under the existing 24 MiB metrics cache and
12 MiB per-group limits. Refresh cadence remains five minutes, with the UI reading every
15 seconds; manual coverage refresh includes lifecycle. Failures retain last-good data.

Delivered live counts (dated observation, not hard-coded): Turns 16,939 known/indexed,
6,791 with matching saved enrichment, 16 linked to 132 dream uses across 9 cycles;
images 408,009 known/indexed, 402,228 analyzed, 2,469 linked to 3,614 uses across 4 cycles;
videos 47,820 known/indexed, 8,106 analyzed, 2 linked to 24 uses across 6 cycles;
98 registered notes, zero explicit subsequent-analysis or dream links found. That last
zero is a link-query result, not proof of no work elsewhere. 4,744 older Turn analysis
records do not match current complete message membership and remain separately visible.

Validation: five focused identity/repetition/legacy/draft cases plus existing coverage
and metrics tests (29 total) passed. Headless live UI verified the four rows, reuse totals,
individual image-item reader, an actual linked output (11,356 characters), no browser
errors, and 390px layout without page overflow. The current service uses the managed
launcher; no Terminal windows or paused media workers were started.


### Refresh process timings and Turn gap causes — November 15

Overview now shows the processes that refresh the lifecycle counters: inventory /
media analysis counts, Turn enrichment reconciliation, dream-use reconciliation,
source/index comparisons, selected-dream batch comparisons, and the browser display.
Rows expose cadence, last start, finish, measured duration, result and next eligible
check. The service retains each phase's last success and the most recent 20 timing
receipts per measurement group in bounded metadata. Timing begins with this change;
older durations are not invented from observation timestamps. The same receipts are
available from the existing metrics API and CLI. Failure receipts preserve the last
successful measurement; a prior process's unclosed running receipt is shown interrupted.
No new poller, scheduler or worker is introduced. Instrumentation wraps the existing
observer and manual measurement route, and includes measurement-save duration.

Source producers are distinct from observers. Turn diagnostics show the Ledger
reading-edition date, last successful Turn enrichment, last owner attempt/duration,
and last recorded worker event. These owner receipts do not prove present liveness.
The browser separately measures its request start, finish and elapsed duration.
Next eligible checks can wait behind other units; paused measurements have no promised
next start. The display still reads saved data while measurement is paused.

Corrected an analysis undercount: a one-value dictionary discarded matches when
separate conversation branches shared the same ordered messages. The matcher now
covers every corresponding current Turn record while counting each saved analysis
result once. The current 16,939 Turn records represent 14,577 distinct ordered message
sets (2,362 repeated branch projections). The analyzed counter is now 8,544 records,
backed by 8,050 matched analysis results; the earlier 6,791 was an undercount.

The 8,395-record gap is an exclusive partition, recomputed with measurements:
6,035 no exactly matching enrichment job; 2,153 matching pending jobs without a
successful result; 8 quarantined; 199 with older successful analysis sharing messages
but changed complete membership. Gap by source and branch semantics are visible.
The latest recorded enrichment worker event is worker_interrupted on September29,
following a RemoteDisconnected attempt; the reading edition advanced to November15.
Dashboard refresh does not run that enrichment worker or close its backlog.

Validation:31 affected tests passed, including a repeated-branch fixture, exclusive
gap categories, failed refresh timing and retained last success. Existing output-link
and media pause evidence remains valid; this change starts no indexing or analysis.

## Apple Notes source coverage — November 30

The private metrics configuration can explicitly register `apple_notes` with its
native database path and device/inode identity. The existing five-minute lifecycle
observer reads only aggregate source, current-search and capture-run metadata.
No note text, title, account identity, attachment URL or full run body enters the
dashboard. Identity/schema/read failures retain the last good measurement.

Notes now separates Second Brain agent notes from Apple Notes native source
identities. Native indexing requires current title/text in the owner's full-text
index, not merely a saved capture or historical revision. Rich-text and attachment
preservation are shown separately from analysis. Analysis and dream-use matching
for Apple Notes are unfinished: confirmed totals are lower bounds, unknown values
remain unknown, and an unknown analysis gap is not presented as a zero or as an
exact subtraction. Native capture records show start/end, remaining work and local
versus external HTML exports; overlapping runs are never summed as unique Notes.
These are recorded worker states, not independent process-liveness observations.

Definition `four-state-source-items-v2-apple-notes` preserves earlier history and
adds this collection to the measured inventory; the increase is not today's
creation count. The same API/CLI metric payload feeds the dashboard. Measurement
does not dispatch capture, resume workers or grant private-content access.

The subsequent Notes reader integration now recognizes current-text citations in
authored narrative/finding/research/history/chapter records, and Notes used in
completed dream submissions. Counts are distinct native identities; repeated
citations do not multiply them. They establish at least partial text analysis/use,
not whole-Note attachment interpretation. Unlinked historical work stays unknown.
