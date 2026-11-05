# Native Turn Miner capture integration

Status: native boundary repair and read-only dashboard delivered; Dreamer capture
dispatch and full all-source acquisition remain in progress. Source owner is
Hapa Turns Ledger. No source corpus is copied into Dreamer.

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
database. No new native capture, backup, model or scheduled worker was started.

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
