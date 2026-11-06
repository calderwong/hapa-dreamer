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
| Nodes | Second Brain node registry; mapped canonical repository roots and physical source LOC per root | Separate measurement log; older broad filesystem inventory stays separate |
| Boards | All registered Overwatch projects and live logs, Done and open counts per board | Creation/completion events plus daily inventory; repeated completion transitions are labeled |
| Cards | Turn/Wisdom/library/Dreamer sources; native Builder Avatar, Item and Tarot stores, plus saved Hell Week designs (planned totals excluded); types and media references | Native creation dates where present; daily source/type and inventory observations |
| Second Brain | Rows in 16 named content tables; DB/WAL/SHM bytes; human actors, Avatars, entities, transcripts/external knowledge, explicit Calder/agent creator attribution | Import dates and daily observations; rows are not unique knowledge, coauthors may overlap |
| Wiki | Live Wiki source documents and whitespace words; raw/archive/dependency exclusions declared | Separate measurement log; historical source series remains unavailable |
| Protocols/docs | Indexed protocol articles; documents and words from canonical root scan | Separate measurement log and separately labeled older footprint |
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
