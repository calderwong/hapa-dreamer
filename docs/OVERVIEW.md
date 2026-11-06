# Integrated ecosystem overview

## November 6 — acceptance scope correction

Calder rejected the overview as an account of Hapa. Historical checks below remain evidence of their specific technical behavior; they do not establish ecosystem coverage, substantive comprehension or fulfillment of UI-01. The parent overview outcome is open. Follow the [requested-outcome rule](../AGENTS.md#preserve-the-requested-outcome--2026-11-06) and [causal review](OBJECTIVE_FIDELITY_REVIEW.md). This correction preserves prior evidence and does not claim the UI defects or integration gaps are repaired.

## Read-only dashboard acceptance — November 5

DRM-27 is Done against its unchanged read-only dashboard criteria. Current live
API, CLI and domain readers agree for Overview (including saved media status,
intentions/history and board/source watermarks), Truth, work and discovery.
The comparison retained662 events and no server children; reads dispatched no
native work. Per-request timing is excluded from content equality. Only the
discovery comparison was repeated after correcting that verification detail.

Existing Overview/history/media keyboard and390px proofs, exact source expansion
and nested Truth/correction navigation, discovery partial-state coverage and
session-expiry/CSRF/no-ambiguous-replay proofs remain valid. No full test suite
or saved user mutation was repeated. Current evidence:
`dashboard-readonly-readback.json` and `dashboard-readonly-board.json` in the
workspace outputs. DRM-44 run telemetry, complete six-journey acceptance and
human release qualification remain open; this is the useful read-only dashboard.

The Overview connects the accepted synopsis, intentions and exact-edition history
reviews, next work, recent authored outputs, runs, Card queue and saved native
Photos progress. Every item opens an existing source, record, run or review page.
Source dates, board watermarks and omitted-item counts remain available below.

One read-only projection in `dreamer/dashboard.py` supplies the authenticated
`GET /v1/dreamer/overview` response and CLI `status`; the browser renders that same
contract. Opening the view neither refreshes source snapshots nor starts a worker.
The existing SQLite store, source registry and access checks are reused.

Intention reviews join on ID, revision and digest. A review of an earlier edition
is identified separately and cannot supply outcomes for the current intention.
Reported and observed results remain separate attributed claims; neither implies
human acceptance. Missing assessments say so. Withdrawn evidence removes affected
content from this projection and contributes to explicit unavailable counts.

Selection: at most 100 current goals, 100 current history reviews and 100 current
records, with 8 intentions, 12 recent outputs and 8 open tasks displayed. Counts
separate content outside the inspected selection, unavailable content and items
omitted from the summary. Each registered saved board uses the existing maximum
of 3,000 projected tasks. Work order uses recorded priority, dependency completion
and exact source/task identity; it applies no reprioritization. Native board state
is re-read only by explicit refresh. Recent runs retain their effective state.

The overview adds no process, store, provider call, native write or media copy.
It reuses the existing 128 MiB private control allocation. On the current saved
selection (17 source views, 31 authored records and 271 board tasks), one measured
projection took 0.504 seconds. This is an observation, not a throughput guarantee.

Targeted tests cover exact edition joins, revisions, same-name non-joins,
withdrawn evidence, selection limits, effective run state, saved board watermarks
and passive reads. Existing domain/history/work and authenticated HTTP checks
remain applicable. The complete application cycle, global cross-page scope and
native execution acceptance remain separate implementation work.

November 4 verification: 29 domain/history/work/overview tests and two existing
authenticated HTTP/session tests passed. Browser review exercised the live
overview → exact history review → original Ledger evidence, plus native video
progress detail. Keyboard Enter opened both review and media detail. At 390px,
document width remained 390px and main content had no horizontal overflow.
Desktop and narrow screenshots are retained under `outputs/hapa-dreamer/` in
the parent workspace. The owned test child exited and fixture roots returned to
zero. The live app was replaced through its verified foreground handle; native
pipelines and deferred restoration work were not started.


## Space for the next operation

November 5: Overview → **Space for the next operation** exposes the same current
allowance returned by authenticated overview and CLI status. It distinguishes
bytes already used from safe database growth after reserving a rollback journal,
prepared delivery files and commit space. Details open by pointer or keyboard.
It starts no work; admission recalculates under the shared SQLite writer lock.

The aggregate remains 128 MiB with an 8 MiB commit reserve. Before a mutation,
`Store` counts allocated-or-logical bytes (whichever is larger) for every file
and directory under its control root, including WAL/SHM, logs, checkpoints,
scratch and retained interrupted delivery packets. Symlink directories and
special files refuse instead of escaping accounting. All application mutations
use the same SQLite `BEGIN IMMEDIATE` lock, including delivery preparation.

Admission reserves every original database page plus its journal entry overhead
and 64 KiB alignment allowance, then 2 MiB for prepared files. The remaining
space determines SQLite's hard `max_page_count`, capped at 112 MiB. Cache spill
is disabled, so buffered growth cannot bypass that ceiling and repeated spill
headers cannot enlarge the rollback reservation. Temporary SQL data stays in
memory; this is a disk quota, not an RSS ceiling. Each delivery control file is
bounded to 512 KiB; the largest adapter writes one packet, while knowledge writes
at most a 128 KiB dossier plus a 64 KiB manifest. Existing packets are reused.
SQLite-full rolls back the unit and returns a visible `storage_held` reason;
previous accepted records and replay receipts remain intact. No quota increase,
eviction, source deletion, media copy or new restoration path occurs.

SQLite references: [page ceiling](https://sqlite.org/pragma.html#pragma_max_page_count)
and [rollback/commit behavior](https://sqlite.org/atomiccommit.html). The admission
formula is Dreamer's conservative implementation, not a claim about owner quotas.
Native Second Brain/Builder/media storage enforcement remains owner-scoped.
DRM-26 subsequently closed against NFR-02's Dreamer-owned allocation; existing
owner databases do not require retroactive quota retrofits for that criterion.
See [the acceptance scope correction](IMPLEMENTATION_STATUS.md#acceptance-scope-correction-and-queue-discovery--november-5).

Verification: five storage cases cover oversized internal writes twice with
accepted receipts preserved, aggregate sidecars/directories, redirected paths,
competing connections and bounded packet reuse. The full 266-case suite passed
in 11.198 seconds. Live Overview shows the actual allowance, opens exact details
by pointer/Enter, fits a 390px viewport and has no sampled console errors. The
native work holds remain unchanged. Evidence is in the workspace's
`outputs/hapa-dreamer/storage-admission-acceptance.json` and storage screenshots.
