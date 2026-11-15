# Native Turn Miner capture integration

Status: explicit finite Codex capture is connected through UI/API/CLI and the
existing native importer; the admitted real Codex scope is qualified. Other source
acquisition retains its explicit coverage dispositions. Source owner is Hapa Turns Ledger. No source corpus is copied into
Dreamer. The current contract below supersedes older dispatch-status notes; prior
repair evidence remains dated history. Restoration work remains deferred.

## Incremental capture acceptance — November 5

DRM-04's unchanged criteria are met: only admitted changed scope passes through
the native owner; replay preserves accepted units; partial tails and two injected
commit interruptions retain cursors/results. Retained native `tests/test_bulk.py`
qualifies frozen byte ceilings, successor ownership of incomplete tails, exact
keyed replay and two interruptions. Those source/test files are unchanged from
the qualified native revision; no import or test suite was repeated for closure.

Current readback of the real admitted run confirms257 files,2,318,936,888 processed
bytes,724 committed batches,11,340 added messages, zero source issues/attempts and
the exact saved cycle handoff. App history was unchanged by inspection. The native
package registration has evolved since capture, while owner/database/source identity
matches and the current registration verifies. Its historical completed receipt
does not renew execution authority. Proof: workspace
`outputs/hapa-dreamer/capture-current-acceptance.json`.

This closes finite capture dispatch, not all-source freshness, further chat growth,
reading publication, mining, independent protection or full application release.
Those claims retain their own source evidence and coverage/acceptance boundaries.

## Start, follow and stop capture — November5

In Dreaming or Discussions, **Preview new Codex scope**, then **Start capture ·
10 minute window**. The saved run links exact native history. **Refresh capture
run** reads receipts; the native capture panel exposes committed bytes and source
gaps. **Stop this capture window** terminates only Dreamer's owned capture,
retaining source/index commits. Read back after worker exit before continuation.
Continuation preserves the frozen inventory, cursor, consumed attempts and byte
allocation. It never resumes native pauses or the old schedule.

| Surface | Start/continue | Stop/readback | Saved execution |
|---|---|---|---|
| API | POST `/v1/dreamer/capture/execute` | POST `/capture/stop`, `/capture/reconcile` under `/v1/dreamer` | GET `/v1/dreamer/capture/execution` |
| CLI | `capture-execute FILE --request-key KEY` | `capture-stop FILE`, `capture-reconcile FILE`, each with request key | `run ID` |

Start payload is `{ "preview_id": "saved-preview-id", "seconds": 600 }`;
continue uses `run_id` instead. Stop/readback require only `run_id`. CLI forwards
to the foreground server, which owns cleanup; it never detaches another worker.
All actions retain existing loopback authentication. Dry-run does not dispatch.

A saved preview is not a reservation. The same paths, devices/inodes, permission
decision and prior cursors may admit up to16MiB additional bytes at start. The
actual admitted sizes and fingerprint are recorded separately, then remain frozen.
New files, changed source identities/cursors or excess growth require a fresh preview. Once admitted, a stable native key
recovers the exact plan after a lost acknowledgment. One owned child, no model,
no schedule; responsive HTTP uses the existing event-loop execution lifecycle.
Native source and global capture controls are checked before and during work.
The child retains a lifetime lock across parent loss. Ambiguous exits require
native readback with both execution and bulk locks free before another window.
At most32 explicit windows per capture; two windows without committed advancement
refuse further continuation. Completed scopes require a new preview for new growth.

Native commits `d1f5fab` and `d41ae0a` add a frozen128GiB whole-state /12GiB growth allocation,
including DB/WAL/SHM/logs and4GiB transaction reserve, with SQLite page ceilings
on capture/projection writers. Source batches are at most512 records, normally
16MiB with the existing64MiB single-record bound. Prefix/projection/verification
share the run deadline. These controls govern this writer, not unrelated native
producers. Reading publication is deferred; captured messages enter native search
without rebuilding the entire reading corpus. Existing candidate is reused; no
restoration or additional full snapshot is performed.

222 Dreamer tests passed in10.506s, including five new lifecycle cases. The real
owner fixture also passed: all20 messages searchable from2793 source bytes, exact
completed native receipt, publication deferred, child reaped. Native45-case
focused suite covers repeated commit interruptions, pause, deadlines and storage
holds. Fixture success is not live corpus coverage or all-harness acquisition.
The process, storage and timing bounds are in PROCESS_REVIEW.md.

## Native execution boundary

Owner commit `0857217` fixes a demonstrated bug: a bulk plan saved file sizes but
the segment reader could consume later appends. Every planned file now enforces
its byte ceiling. A partial final line cannot use bytes arriving after that
ceiling; a successor plan owns completion. Truncation, prefix changes and changed
file identity remain explicit gaps. Repaired larger files also need a new plan.

`bulk-plan` accepts an exact preview `inventory_digest`, stable `request_key`,
and `preserve_pause`. The digest binds registered paths, devices/inodes, byte
ceilings, permission decision and prior cursors. It is a metadata inventory,
not a precomputed content snapshot. Existing stage-time checks verify content.
Keyed replay returns the original scope after growth or a lost acknowledgment;
conflicting request content refuses. Writer transactions serialize admission.

Dreamer must use `--preserve-pause` for both plan and run. A held source refuses
new preparation. A held run returns `dispatch: none` under the writer lock,
without clearing its control or recording a start. Legacy explicit resume is
still supported by the owner without this option; it is not Dreamer's default.
Dreamer must not reset attempts using automatic `--retry-gaps`.

These repairs do not yet qualify large native execution. The owner's soft run
budget, full navigation publication and recovery protection need whole-workload
admission. The observed delta was about 2.26 GB across 241 Codex files; the native
database is about 64.7 GB. A Git rollback protects source changes only, not that
database. No new native capture, model or scheduled worker was started. The later
rollback qualification below records the separately scoped backup work.

## Visible controls, progress and history

**Dreaming** and **Discussions** show native capture control, latest recorded
cycle, per-source dispositions, fixed captured/processed bytes, file states,
consumed attempts, issue count and last committed batch. The native event reader
pages immutable events with a fixed sequence watermark and explicit omitted
payload-field counts. Source paths and raw text are outside this telemetry view;
the existing exact-source reader remains their route.

| Surface | Status | Event history |
|---|---|---|
| UI | Dreaming / Discussions → Turn Miner | Inspect native capture history |
| API | GET `/v1/dreamer/capture` | GET `/v1/dreamer/capture/events?run=ID` |
| CLI | `capture-status` | `capture-events ID --after N --watermark N` |

All routes accept a registered Ledger source (`source` or CLI `--source`).
Authentication is the existing shared loopback contract. Reads perform no
dispatch or native mutation. Recorded PID, enabled control, source receipt,
schedule state and actual process liveness are different facts: the latter two
are explicitly unprobed. No ETA is fabricated from historical throughput.
Missing tables and incomplete receipts are visible unknown/partial states.

## Bounds, recovery and evidence

No new process path, schema, worker, thread or recurring task. Native queries use
the existing 2-second SQL /1-second lock limits in a consistent read transaction.
Refresh sources inspect at most 500 recent events; bulk issues return 25 with
the total alongside them. History returns 30 events by default, maximum 50, with
64 KiB per native receipt and 128 KiB per returned packet. There is no new
persistent telemetry copy: history stays in the native append-only owner log.
Source/docs/fixtures remain inside the existing 128 MiB source allocation;
private runtime retains its separate 128 MiB cap. No media writes.

Source recovery points: native Ledger `8779da9`, Dreamer `791c5c0`, sharing Git's
unchanged objects and existing immutable event prefixes. Native data was never
mutated by this source change. Six native source/doc/test files were installed
with exact before/after hashes and readback. No backup consolidation or cleanup.

36 native fixture cases passed, including two successive interruptions at
source-commit/projection boundaries, growth, tails, replay, stale selection,
truncation and pause preservation. These are injected exception boundaries,
not a new OS-kill or full-corpus restore proof. Dreamer's complete 128-case suite
passed in 4.556 seconds; owned fixture children and temporary roots returned to
baseline. Four new cases verify passive status, separate control/liveness,
frozen history paging, omissions, missing telemetry and receipt size refusal.

Live readback shows the latest recorded cycle completed with gaps on September
25: 84 messages added, seven source dispositions and 39 Codex file quarantines.
The old 117 consumed attempts are retained. This dated receipt does not claim
that newer chats are captured or that a paused schedule is running.

## Explicit preview of new local capture scope

Dreaming and Discussions now offer **Preview new Codex scope**. The exact native
owner `bulk-plan --dry-run --preserve-pause` reports registered file count,
captured bytes, prior cursor bytes and an inventory fingerprint. Dreamer derives
pending bytes and records the dated observation in its run/event history. It
also lists the outstanding recovery, storage and publication/dispatch work.
This is a metadata preview, not reserved input, new capture or source hashing.
Other harnesses remain in the source coverage inventory and require their own
native acquisition paths. A Codex preview never implies all-window coverage.

| Surface | Explicit observation | Last saved observation |
|---|---|---|
| UI | Dreaming/Discussions → Preview new Codex scope | New capture scope panel / saved run history |
| API | POST `/v1/dreamer/capture/preview` with `{ "source": "turns-ledger" }` and idempotency key | GET same route |
| CLI | `capture-preview --request-key KEY` | `capture-preview-latest` |

CLI `--dry-run` describes these effects without scanning or saving. Actual preview
failures exit nonzero and persist a `preview_failed` record when the local store
is available. Native pause, configuration drift, timeout and invalid receipts
are visible failures. Errors do not manufacture an empty or complete inventory.
A lost acknowledgment can be reconciled by replaying the same key; it returns the
original dated result without rescanning. A new key intentionally inspects again.
The existing authenticated run reader exposes the exact manifest and event.

Register the inspected route once with `python3 -B scripts/configure_capture.py`.
It pins the registered native database identity and source package; it refuses to
replace a changed registration. No arbitrary executable, source path or command
can be supplied through UI/API. There is no native apply argument in this route.
No source permissions, pauses or consumed attempts are changed. Preview failures
retain safe typed error codes; raw CLI text and source file paths are not copied.

The process/byte/time/recovery contract is in PROCESS_REVIEW.md. Twenty-second
preview window, 64 KiB combined output, one owned child, no automatic retry;
code verification reads at most 16 MiB across 512 source files. These bounds
apply to preview, not future native ingestion. Execution remains unqualified
until native recovery, storage admission and publication are completed.

Live preview at 2026-11-05T02:16:08Z: 243 files, 2,266,788,225 bytes beyond prior
cursors, 0.429 seconds. Saved Dreamer run:
`capture-preview:ff61ab172f22c8d531c85bab`. Inventory fingerprint:
`0825afc6546cb7e5a46ba4ddf47da75eaefd8a235d231a832943b087fd8b3524`.
These are observed file bytes, not newly unique messages. 137 application cases
and six transport cases pass; process cleanup and parity evidence are described
in PROCESS_REVIEW.md. Native capture and recovery acceptance remain open.

## Capture completion versus reading publication

Native Ledger commit `25c5acc` records publication pending, started, result and
interrupted receipts separately from committed capture. Bulk runs preserve their
completed capture status when publication is interrupted. `--defer-publication`
leaves indexed messages searchable and retains an explicit pending reading view.
Paused/incomplete/exhausted runs never admit a new whole-corpus publication;
operator pause is checked under the writer lock immediately before admission.
An admitted automatic publication uses the remaining lease minus one second,
with cooperative SQL/loop/pre-commit checks. Expiry rolls back the new edition;
old citations and the last usable edition remain readable.

Dreamer shows the native publication receipt separately from capture status and
includes its reason/watermark/edition or error in event history. A legacy capture
without these events displays **not recorded**, never a fabricated success or
failure. Selected payload omissions are counted. Tests cover expired admission,
explicit deferral, two successive publication interruptions, two mid-build
deadlines and rollback after unit insertion; 47 native cases and 11 Dreamer
capture/preview cases passed. Native source installation used seven exact file
hash preconditions; no private native state or worker was changed. Source rollback
baseline is `0857217`; Dreamer's source baseline for this extension is `c5be2f6`.

This repair does not make publication incrementally resumable or establish a hard
OS deadline. Source prefix verification, whole-projection memory and native
recovery/storage admission remain open before full capture. A known publication
timeout needs a feasible changed plan, not an automatic repeated rebuild. The
read-only preview registration was explicitly updated to the reviewed native
source digest, preserving its exact database identity and fixed arguments; the
prior digest and correction are retained in Dreamer event history.


## Native rollback coverage and visible gaps

Native owner source `a4e960f` implements one resumable, same-volume candidate at
`runtime/dreamer-capture-rollback` for the entire related `runtime/restart-proof`
state. The frozen inventory contains **31,424 files / 70,855,935,168 logical
bytes**. All files were cloned and every byte block verified in one 119.963-second
work session. Inventory digest:
`288bf0bc4b23c7bfa9dcb19494178ecb9be0e7a98cf67899aa1bcbaed17ab9c4`.
This is recorded candidate verification, **not a full owner restore proof or an
independent disk-failure backup**. No old backups were retired or consolidated.

Dreaming and Discussions show cloned/verified files and bytes, remaining bytes,
retained sessions, bounded attempt history, source revision, inventory fingerprint,
limits, observation time and explicit unavailable/mismatched states. Refresh
rollback progress reads this metadata only, with visible loading/error feedback.
The authenticated `GET /v1/dreamer/capture/recovery` route reads the same domain
function as `capture-status` and the main capture API. It never starts backup,
verification, restoration or capture. A completed recorded phase with incomplete
counts refuses instead of showing a misleading success. Payloads are not rescanned;
worker liveness remains unprobed and full restore remains not recorded.

The candidate uses native APFS clones without a physical-copy fallback; identical
verified content shares candidate payload while distinct paths/history survive.
Durable block receipts permit bounded rehash of an interrupted 64 MiB block.
One process, zero children; 96 GiB payload and 128 MiB control ceilings, 32 maximum
work sessions, 50,000 files. The declared whole task ceiling is 321.125 GiB including
128 GiB live state, 96 GiB candidate, optional 96 GiB restore scope, control and
filesystem metadata. This is a logical ceiling, not claimed physical allocation.
Capacity observed before the run: 102,549,028,864 strictly free bytes and
948,888,318,625 macOS-managed available bytes; reclaimable space is not already free.

Six native APFS fixture cases cover repeated interruption/reuse, exact member
restore, source/candidate drift, nonempty journals, caps, clone failure and a
deduplication acknowledgment gap. Twelve Dreamer capture/preview cases pass,
including partial coverage, wrong-owner refusal and preservation of unknown
restore/liveness states. Native whole-owner restore, retained-generation promotion,
reference-safe retirement and future capture growth admission remain open. Existing
capture controls and the historical 39 quarantines /117 attempts remain unchanged.

Live admission correction: the first real attempt refused `capture_inventory_changed`
before creating a native plan because active chat grew between preview and start.
Readback verified no native run; its failed attempt remains in history. Source-set
admission now allows bounded growth before freezing.24 targeted native cases and
the real-owner fixture passed after this repair. This is not an automatic retry
or a change to an already frozen target.

Dreaming cycles can follow an existing capture run at stage0 through `owner_run`.
The saved exact native receipt must be `complete`, match the admitted scope and
show all its bytes processed. `complete_with_gaps` remains held. This criterion
covers the selected Codex index only; Turn derivation, mining and other harness
acquisition remain separate. Advancing a cycle never starts or resumes capture.

## Live delivery — 2026-11-05

Dreamer run `capture:4d8f35d5a83f8c4f27ae7707` completed native run
`bulk:72c8de366c0bcf9e51e62bbc3ae40e85`: all257 frozen files and
2,318,936,888 bytes processed,724 committed batches,11,340 newly indexed messages,
zero consumed source attempts and zero issues. Native active time560.148seconds;
terminal receipt at08:20:49Z. The600-second window completed without continuation.
The helper PID57834 exited and was reaped; no capture descendants remained.
HTTP readbacks took0.119–0.149seconds during/after capture. Desktop and390px UI
showed current committed bytes, exact scope and controls, with no sampled console
warnings/errors. The complete223-case app suite passed in10.997seconds after the
capture-to-cycle addition. No restoration tests or runs were performed.

The native reading-publication receipt is explicitly deferred at source watermark
209482. This success establishes this registered Codex scope in the search index;
it does not establish all-window coverage, accepted Hapa Turns, mining, Lore or
new reading editions. Later chat growth belongs to a new preview. The prior failed
preview remains separately recorded and was read back before this corrected run.

Live cycle `cycle:cced5fe505182cd0e5dbabfd` then accepted the exact capture-index
receipt, linked its dashboard and saved a context handoff: `completed_for_scope`,
three requested stages accepted. Dreamer's exact message reader also resolved a
newly indexed native message. This proves capture → searchable evidence → cycle
outcome → context, without treating the full0–11 application as complete.

## Coordinated native reading publication — November 8

New `capture_current` cycles default to `publish_reading: true`. An `execute`
stage may request the same option for an already completed capture, reusing its
messages. Continue completes capture, then publishes the native reading edition
on the same execution handle. The stage waits for both verified outcomes. Old
cycles keep their original criteria. Explicit `publish_reading: false` retains
capture-only operation; semantic mining and authored History remain separate.

Capture detail exposes Publish / Stop / Read back publication and the published
Turn, conversation, placement and execution-segment totals with an exact reader
link. API: POST `/v1/dreamer/capture/publish` accepts `{run_id, seconds:180}`;
`/capture/publication-reconcile` accepts `{run_id}`. CLI: `capture-publish FILE`
and `capture-publication-reconcile FILE`, both with `--request-key`. All dispatch
through the existing server. `capture/stop` stops its currently owned phase.

The native owner publishes through `navigation.build` with current pause checks,
a cooperative deadline and a SQLite page ceiling. Same bulk-worker lock, zero
children of the helper, existing128GiB owner /12GiB capture-growth allocation,
256MiB maximum new DB pages and1GiB commit workspace. No corpus snapshot or media
copy. A180s attempt includes5s cleanup reserve; it does not expire the task.
The prior real publication took48.716s and ~92MB growth; this bounds one atomic
edition. Two unsuccessful attempts require cause correction, not blind repeats.

Native publication journals bind the capture watermark and stable publication
key to an immutable edition. Dreamer reads the journal and verifies its actual
edition before accepting. Lost acknowledgement reads back the exact result
without another publication; capture receipts remain intact after interruption.
This makes captured messages navigable as provisional Turns; it is not semantic
Chapter/Volume generation, all-harness acquisition or full-dream acceptance.


## Active-chat repair and publication continuation — November 8

The native verifier now tolerates tail appends while retaining byte-level proof
of the staged prefix. Owner `bulk-reconcile-file` repairs only a finished,
fully-staged/projected final-verification gap, retaining attempts/history.
Dreamer readback retains the native publication watermark and per-file states.
A completed capture can continue to reading publication after a reviewed native
code update when root, database identity and source still match. Its original
manifest and frozen target remain unchanged; publication pins current registered
code separately. Changed database/source or incomplete capture remains held.

Coordinator action identities include the operation and its arguments as well
as the stage/action number. A rejected capture action cannot collide with a
later publication action; interrupted pending requests retain their original
keys. Focused capture/coordinator checks cover process cleanup, exact replay,
watermark readback, code-update reuse and changed-database rejection.

### Inbox-only reading updates — November 14 continuation

An explicit reading publication now freezes the current native corpus watermark
as well as the capture/source-refresh receipts. Saved connector imports arriving
after the source sweep therefore produce a new reading edition without recapturing
old conversations. Later arrivals remain the next delta. Five focused publication
checks passed, including an inbox-only change and unchanged-target refusal.
