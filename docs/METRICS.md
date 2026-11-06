# Updating ecosystem measurements

November 6, 2026. Owner: Hapa Dreamer. UI: Overview at http://127.0.0.1:8824/.

Calder explicitly requested an updating dashboard, current-day snapshots and
historical views for all ten domains. This enables a metadata observer in the
existing app service. It does not start capture, media pipelines, generation,
restoration or other owners' workers. Closing the browser leaves measurements
running while Dreamer's desktop Terminal service runs. Stopping that service
stops collection; reopening it resumes saved cursors and overdue checks. This is
not an OS login service, and no measurements are fabricated for offline days.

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
| Turns | Latest native Ledger T units; human/assistant words, per Turn, averages; tools/developer text excluded | Native source dates plus observed daily totals; undated and unanswered coverage retained |
| Chapters | Latest native semantic edition, chapter summary words and Turn spans | Observed daily totals and each chapter's measurements; provisional summaries are not full books |
| Volumes | Saved campaign volume prose words and chapter memberships | Native save dates and daily inventory; memberships can overlap |
| Nodes | Second Brain node registry; mapped canonical repository roots and physical source LOC per root | Actual observation dates; older broad filesystem inventory stays separate |
| Boards | All registered Overwatch projects and live logs, Done and open counts per board | Creation/completion events plus daily inventory; repeated completion transitions are labeled |
| Cards | Turn/Wisdom/library/Dreamer sources; native Builder Avatar, Item and Tarot stores, plus saved Hell Week designs (planned totals excluded); types and media references | Native creation dates where present; daily source/type and inventory observations |
| Second Brain | Rows in 16 named content tables; DB/WAL/SHM bytes; human actors, Avatars, entities, transcripts/external knowledge, explicit Calder/agent creator attribution | Import dates and daily observations; rows are not unique knowledge, coauthors may overlap |
| Wiki | Live Wiki source documents and whitespace words; raw/archive/dependency exclusions declared | Daily observations; no fictitious pre-instrumentation word history |
| Protocols/docs | Indexed protocol articles; documents and words from canonical root scan | Daily observations and separately labeled older footprint |
| Dreaming | Last cycle, scope status, stages and actual result links | Native run start dates, persisted run results and daily observations |

All registered source definitions live in ignored `data/sources.json`; explicit
Wiki/Builder/additional-root routes live in `data/metrics-config.json`. No owner
DB migrations or writes. Source filenames/titles aren't duplicated into metric
Turn/chapter/volume rows; full content remains in existing native readers.

The 64 currently selected filesystem roots come from existing Node Space/launcher
mappings in the repository observatory plus Dreamer and Design Guild. The 170-node
registry also contains proposed/knowledge records. These numbers have different
populations. Source-root inventory updates when its owner inventory changes;
this does not claim every registry record has an available repository.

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
