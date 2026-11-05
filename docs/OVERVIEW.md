# Integrated ecosystem overview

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
