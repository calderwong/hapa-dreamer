# Run progress, queues and remaining work

## Paged dream event history — November 30

Full dreams now return the latest30 events in run detail, with an explicit
`history_page` cursor. Earlier events remain unchanged in the existing event
store. **Load earlier events** reads older pages in the same run dialog.
This prevents each status read from retransmitting a growing full history.
At the repair checkpoint, this dream had1,122events/12.5MB of event payloads.

API: `GET /v1/dreamer/runs/history?id=RUN&before=SEQUENCE&limit=30` returns
newest-first events and `next_before`; omit `before` for the latest page.
The limit is1–100. `runs/detail` also accepts `history_limit=0..100`.
CLI: `run-history RUN --before SEQUENCE --limit 30`, or
`run RUN --history-limit 0` for current state without event payloads.
Sequence cursors avoid skips/duplicates when new events arrive. Every page
reuses current run/source access checks. This changes retrieval, not retention
or completion criteria. Other run kinds retain their default history behavior.

Targeted checks cover complete traversal with concurrent append, bounded detail,
current source restrictions and invalid cursors. Existing cycle checks remain
passing; no backup, model or capture behavior changed.

Overview and Dreaming history show a common progress sentence. Open a run for
**Durable progress & remaining work**, stage outcomes, attempt counts, native
counters, deadlines, source watermarks and the current output commitment. Existing
Card galleries, six-field designs, comparison variants and exact controls remain
linked from the same detail. No new queue/store, worker, native probe or write is
introduced by this projection.

The same `run_telemetry.describe` projection feeds API `runs`, run detail and
Overview, CLI `runs`, `run` and `status`, and the browser. It reads existing units,
queue occurrences and committed events. Opening it does not refresh an owner or
start work. Native receipts retain their own observation dates.

## What the counts mean

- Requested: frozen local actions, review passes or selected Card occurrences.
  A requested Photos maximum is shown separately; it is not a library census.
- Eligible: pending local source reviews with available evidence, or cycle stages
  meeting the **same dependency function used by execution**. Actual actions still
  validate current source/owner authority, submissions, budget and deadline.
  Native admission not freshly evaluated by this read remains unknown.
- Admitted: actions with saved attempts or committed outcomes. Card occurrences
  separately count native design receipts; imported design is not rendered art.
- Committed: saved local actions/review decisions or Card artwork receipts. The
  detail explains the denominator. This does not prove full requirement acceptance,
  semantic quality, canon, publication or backup.
- Partial: unfinished actions retaining outputs/checkpoints. Held: explicit unit
  holds, plus unfinished units under a paused/cancelled/expired/reconciliation
  run. The original saved unit state remains visible alongside a run-level hold.
- Native counters preserve their own units: capture files/bytes/attempts, Photos
  request maximum/index counts/cursor, research reserved seconds/checkpoints,
  delivery checks/attempts/acknowledgement, image allowance/consumed permits.

Attributed Card approval, saved image, native origin, acknowledged delivery and
independent protection remain separate dimensions. Source restrictions keep
operational counts visible while withholding private labels, outputs, model and
watermarks; stopping and owner readback retain their existing controls.

## Time, protection and uncertainty

Last durable advancement comes from qualifying output/decision events. A heartbeat,
repeated inspection, no-progress event, pause or allocation does not advance it.
Owner paths without a qualified advancement timestamp say so; last observation is
shown separately. The oldest unfinished **observation** is not silently relabeled
as an authoritative native waiting-since time.

Only local saved-source reviews currently have a comparable rate: committed
reviews divided by elapsed wall time since preparation, including waits. Two or
more samples and all remaining sources locally eligible permit a conditional ETA.
Pause, expiry, missing source or insufficient samples suppress the estimate. Mixed
cycle stages, agent research, media acquisition and paid generation do not inherit
that rate. No whole-library estimate is produced from a small sample.

Per-run independent recovery counts/lag remain unknown where no verified recovery
receipt is attached. Native media backup detail remains a separate owner view.
Neither durable SQLite records, a Card origin nor a subscriber acknowledgement
is relabeled as independently protected work. This adds no restoration operation.
Monetary charge is unknown without a billing ledger; consumed permits and reserved
seconds remain visible, including ambiguous attempts. A saved running state is
not proof of a live process.

## Verification and remaining scope

37 distinct affected tests passed across the main run and targeted corrections;
the main run passed36, then a withheld-source eligibility issue was fixed and
only its failed case repeated. The final run-level hold correction rechecked two
affected cases. Existing cycle, dashboard, research-interruption and media-ingest
checks retained their accepted work and returned to their process baseline.
No full-suite rerun. Tests cover shared cycle readiness, no-progress timestamps,
private-source handling, approval versus actual artwork, waits in conditional ETA,
paused holds and separate native denominators.

Live browser opened a completed12-stage cycle, expanded stage counts by keyboard,
and displayed independent-protection uncertainty.390px page/scroll and356px dialog
fit. Live API/CLI/domain compared another completed4-stage cycle;30 summaries
covered nine run kinds. Reads left18 queue entries and664 events unchanged and
started no worker. Proofs: `run-telemetry-live.json`, `run-telemetry-checks.json`,
`run-telemetry-review-check.json`, `run-telemetry-holds-check.json` in workspace
outputs. Final deployment readback is `run-telemetry-final-readback.json`: a real expired
cycle retains2 committed/3 requested/1 held, zero eligible and no ETA.
DRM-44 is Done with unchanged criteria/dependencies, combining this telemetry
with retained six-field gallery, comparison and exact batch-control proofs.
See `run-telemetry-board.json`; full release qualification remains separate.

Remaining native qualifications are explicit: independently protected recovery
scope/lag needs a real owner receipt; native ETA needs a representative measured
window; native current eligibility needs its existing admission check. These are
not permission to invent values, resume an expired worker or begin restoration.
Full-app six-journey and human acceptance remain separate board work.
