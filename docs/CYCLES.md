# Current pipeline policy — November 30, 2026

New dreams use saved source snapshots and cannot dispatch backup/capture or wait
on unfinished media/capture owners. See [Independent pipelines](INDEPENDENT_PIPELINES.md).
Descriptions of `execute` and `capture_current` below document legacy saved
cycles; those actions are no longer offered for new cycles.

# Finite dreaming cycles

## November 15 — reuse checked state while assembling agent packets

Agent claim, checkpoint, input admission and submission previously loaded and
checked the entire cycle, then repeated that traversal solely to assemble the
packet in the same operation. They now pass the just-checked state into packet
assembly. Nothing is cached across requests, transactions or mutations; the next
operation still checks current source access, stops and upstream revisions.
Submission's domain commit retains its own validation. This reduces redundant
work as the retained history grows without skipping older source restrictions.
Seven focused agent tests cover replay, rollback, pauses, upstream changes,
downstream refresh, paged history and renewed access checks on the next request.

## November 15 — stable authoring during downstream refresh

Agent claims bind their admitted source batch, original manifest, phase,
completed author batches and accepted **earlier** stages in execution order.
Later dashboard/context results remain visible in the pickup but do not change
its input identity. This fixes a live failure where refreshing partial context
(step 6, last in execution order) invalidated a Narrative claim (step 9).
Actual upstream changes, source permissions, stop controls and revision conflicts
still require reconciliation. No stale claim is automatically replayed.

Six focused agent-work checks cover real context creation during a claim,
upstream invalidation, atomic/replayed submission, stop/release and input paging.
The rejected live submission saved no record; its explicit recovery retained
the already accepted batch and reused the same source material.

Version 1 · local composition and exact owner-outcome linkage implemented.
Native operations keep their separate execution contracts; autonomous model
work remains incomplete. This connects existing domain services in one saved run.
It does not replace them with another authoring or execution store.

## Use

Dreaming → Prepare dreaming cycle freezes 1–16 saved source observations,
optional exact intention editions, a purpose and numbered actions. New cycles have no task deadline by default.
All 0–11 stages remain visible, including those outside the selected scope.
Choose existing outputs now or leave an authoring stage pending. Open the cycle,
advance a ready stage, follow its exact output, and compile the context handoff
last. The handoff preserves each stage disposition, source watermark and linked
edition. Its snapshot precedes its own atomic save, so its summary counts prior
actions and labels its own stage `being_compiled`; the readable view identifies
that as this saved handoff. The originating cycle records the accepted save and
current count. The shared run history and overview expose the cycle between actions.

A pinned source passage or saved evidence detail also offers **Prepare Lore +
Cards**. It carries the exact evidence and source into this editor and selects
co-production, queue preparation, dashboard and handoff. Review/adjust that scope
before saving. Selected evidence survives searches; no native job or model is
started. The parameter editor requires a no-parameter explanation only while no
parameters are present. This entry reuses the API/CLI contract below.

Actions:

- `compose`: retain up to eight exact record editions and eight existing owner
  runs in one stage, using `outputs` and `owner_runs`. At least one result is
  required. Records use that stage's existing type rules; owner runs use the
  existing stage-specific criteria. Multiple photo/video/revision receipts and
  research/delivery receipts can now remain distinct within one frozen stage.
  Stage10 additionally accepts existing illustration runs: their saved queue
  members and prompts must match the frozen manifest, with no new queue created.
  This queue criterion does not accept artwork or publication; selecting a native
  Builder delivery retains its stricter artwork/custody criterion. Saved native
  origin/publication observations remain dated and visible separately.
  All selected owner criteria must pass for the stage to accept. Partial groups
  preserve each result, share existing no-progress handling, and remain explicit
  in context. Source permissions, exact manifest fingerprints and all record/run
  lineage apply before and after acceptance. The UI action is **Compose saved
  records and owner results**; API/CLI use the same existing cycle routes.
- `reuse`: attach 1–8 exact existing output editions. Their earlier authorship
  and review state remain unchanged; this is reuse, not new synthesis.
- `author`: submit 1–8 ordinary domain record payloads in an advance request.
  Existing validators save the records and cycle links in the same transaction.
  Agent/operator authorship is required. Alternatively, the UI can link exact
  outputs authored through the existing views using `outputs` on advance.
- `lore_cards` (stage9): submit `bundle` containing attributed new `narrative`
  (ordinary narrative-entry payload), `actor`, `cards`, and `set_title`.
  Each candidate is either `{design: {concept_id, name, description, flavor_text,
  abilities, parameters, no_parameters_reason, image_prompt}}` or
  `{record: {id, revision, digest}}`. New designs use the Lore's exact evidence,
  selected from frozen cycle evidence. The existing six-field validator applies.
  Lore, new designs, ordered set and stage receipt commit together. New concept
  keys cannot duplicate a saved design: explicitly reuse its exact edition;
  the new set retains the occurrence without editing the prior design. With no
  worthwhile candidate, submit `cards: []` and `no_candidate_reason`; save Lore
  and the decision without manufacturing an empty set. This is agent/operator
  authoring, not an autonomous model or a replacement Hell Week discovery engine.
- `card_queue`: prepare the selected immutable Card set for the named model using
  the existing Card service. Saves its child run and queue items atomically with
  the cycle link. `set_from_stage: 9` instead of `set_id`/`set_revision` freezes
  a dependency on the newly co-produced set; a zero-candidate decision produces
  an explicit no-candidate queue disposition. `completion: "prepared"` (default)
  accepts queue preparation. `completion: "owner_registered"` keeps the stage
  held until its exact Builder artwork and custody receipts are recorded. No
  extra queue is prepared while waiting. Owner execution stays explicit.
- `owner_run` (stage0,4,5,7,10): follow an existing exact run through the saved owner
  journal. See the completion criteria below. This action never dispatches work.
- `context`: save a readable cycle handoff after other requested actions have
  left pending state. Requested native holds remain explicit in that handoff.
- `dashboard`: commit a link to this cycle's live shared stage/output projection.
- `native`: retain a held request. No pipeline, model or owner write is dispatched.
- `not_requested`: retain an explicit exclusion from this cycle.

The cycle contains typed local actions; an accepted action does not establish
completion of the entire numbered product requirement or human quality review.
Existing research dossiers, narrative review, Second Brain/board acknowledgement,
Card custody and artwork execution keep their separate contracts. The initial
composer does not run a research model or dispatch the native photo/turn lanes.

## Shared UI, API and CLI

POST `/v1/dreamer/cycles/prepare`, `/advance`, `/control` use the existing session
or API authentication and stable `Idempotency-Key`. CLI `cycle-prepare FILE`,
`cycle-advance FILE`, `cycle-control FILE` use the same domain functions and
`--request-key`; `--dry-run` declares effects without validation or writes.
Read through existing `run ID`, `/v1/dreamer/runs/detail?id=ID`, run history,
overview and discovery. There is no additional run store.

Preparation shape:

```json
{
  "purpose": "Cultivate selected work and retain its next-context handoff",
  "sources": ["registered-source-id"],
  "source_refs": ["exact-evidence-id"],
  "goals": [],
  "deadline": "absolute ISO date/time with timezone, within 24 hours",
  "stages": [
    {"step": 9, "action": "author"},
    {"step": 10, "action": "card_queue", "set_id": "exact-set-id", "set_revision": 1, "model": "planned-model", "depends_on": [9]},
    {"step": 11, "action": "dashboard"},
    {"step": 6, "action": "context"}
  ]
}
```

Advance includes `run_id`, optional `step`, and either `records` for authoring or
`outputs` (ID/revision/digest references) for later linking. Newly authored
citations must belong to the frozen `source_refs`; existing linked editions
retain their own checked lineage. Dependencies point only to earlier stages in
order 0,7,1,2,8,3,4,5,9,10,11,6. Context waits for every other pending action;
held native stages do not prevent a truthful context handoff.

## Changed results and no progress

An owner observation is evidence, not completed work. After an unsatisfied owner
result is recorded, checking the same receipt/control state once records a
`cycle.no_progress` transition. Further unchanged advances refuse with
`owner_outcome_unchanged` before appending an event, consuming an observation
attempt, changing the run timestamp or generating an output. Replaying an already
accepted request still returns its original receipt. Passive reads never write.

Comparison excludes only passive observation, owner-update and check timestamps;
it preserves exact receipt digests, identities, outcome criteria, counts, execution
allocation and control state. A changed receipt/control is new evidence, not
automatically accepted output. Actual completion still requires the existing
owner-specific criterion. Native pauses, deadlines and budgets are not renewed.

The unit remains held with `no_progress: true`, so its dependencies cannot pass.
Independent pending units can advance; context records the no-progress disposition.
When no pending work remains, the run reports `no_progress`, distinct from
`waiting_for_owner`, `paused`, `cancelled`, `deadline_expired` and completion.
Pause/resume retains this condition and observation consumption. A later changed
owner result can be recorded under the same frozen run and deadline; no new cycle
or reset allocation is necessary. The existing64-observation ceiling still applies.

In the cycle detail, **No new owner result** is disabled after that transition.
**Refresh saved owner view** passively compares the current saved owner journal;
it does not poll/dispatch the native pipeline. Changed evidence enables **Record
changed owner result**. Exact owner work/controls and existing outputs stay open.
Nothing is hidden or deleted to quiet repeated activity.

Three regression scenarios establish unchanged-clock comparison, no repeated
writes across reopen, preserved attempts, real receipt changes, two interruptions
before the no-progress commit, independent dashboard/context completion and expiry.
Existing finite-review tests additionally terminate two actual fixture processes
after commit and verify replay without duplicate accepted units. Live browser
qualification used an already-held photo selection: one no-progress transition,
two independent actions, context, pause/resume, disabled repeated advance and
390px layout. Native photo work remained held. Exact evidence is in
`outputs/hapa-dreamer/no-progress-live.json` and its final readback receipt.
The complete261-case suite passed in8.718s. Final live API checks refused two
unchanged requests without changing the event head or observation count; the
saved context retained the held stage and both independently accepted outputs.
See `outputs/hapa-dreamer/finite-run-acceptance.json`. This qualifies the finite
run contract, not native media execution or the complete0–11 application.

## Commit, interruption and bounds

Private control data stays within the existing aggregate 128 MiB ceiling and
8 MiB reserve, including DB/journal/control files. No source/media copy, schema
migration, child, worker, scheduler or external request is added. The complete
admitted workload is at most 12 units, 8 records per ordinary authoring unit (up to130 records in one bounded
Lore/Card bundle), 64 explicit
evidence refs, 8 goals and 16 source watermarks. Request size is at most256KiB;
manifest at most32KiB; context body at most24,000 UTF-8 bytes. Card sets retain
the existing128-design bound. Shared store admission applies to every transaction.

Saved-result composition adds at most eight existing run references per stage;
it stores references and bounded receipt summaries, not their input/media payloads.
The unchanged32KiB manifest,24KiB handoff and128MiB aggregate limits still apply;
an oversized selection refuses before commit. There are no new processes, owner
dispatches, native allocations or scheduler actions. Each stage reuses the same
five-second transaction/commit reserve. Queue verification reads only its at-most
128 saved members per selected illustration run. Earlier accepted cycles and
their handoffs retain their original criteria and snapshots.
New handoffs deduplicate their routing indexes: the record index stores exact
ID/edition pairs, and run targets retain manifest fingerprints. Every full
commitment, per-owner qualification and ordered occurrence remains in its stage
receipt. This removes repeated metadata without omitting sources, increasing the
24,000-byte limit or changing previously saved handoffs.

## Combined real outcomes — November 5

The earlier12-stage cycle `cycle:591a55f7e0b63080971d7c96` was already completed
for its selected scope and remains unchanged. The later composition
`cycle:07e63b26c3076d1d5ed7a445` adds the missing combined outcomes: capture and
reviewed mining; separate still/video/changed-photo deliveries; research and
knowledge acknowledgement together; updated Truth/Narrative editions; and three
existing illustration queues. It reuses11source collections,22evidence anchors,
10independent owner/queue criteria and31exact output references across12stages.
No capture, media, illustration or native publication work was rerun or created.

The first handoff attempt refused at28,735bytes after11stages had committed.
Compact routing indexes retained every detailed stage receipt and reduced it to
22,975bytes. Only stage6 resumed, through the existing CLI and original request
key; all12stages have one accepted attempt. An attributed briefing is saved as
context `record:7706ec2ce84c169bda174b93` edition2,23,845bytes, preserving edition1.
The selected living synopsis remains380words; exact Chapter/Book/Volume editions
and the prior cycle stay linked. Queue identity/content was unchanged.

Four new composition cases plus27affected cycle/owner/lineage cases pass.
Pre-live checks caught and fixed two local variable-shadowing defects in source
scope and lineage projection. Coverage includes interrupted commits, partial
groups, quiet unchanged checks, wrong/changed references, queue fingerprint
mismatch, recursive source restrictions, legacy semantics and exact compact
handoff links. Source tests are distinct from the actual saved-result execution.
Evidence: `composed-cycle-plan.json`, `composed-cycle-actions.json`,
`composed-cycle-acceptance.json` and `composed-cycle-briefing.json` in the existing
outputs directory. Do not replay completed actions as an acceptance ritual.

The queue criterion accepts saved plans only. Its dated native observation still
shows verified origin but `not_staged` publication and1,435preceding events.
Paid artwork, native publication, optional watches and final release remain
separate. DRM29's remaining DRM08 dependency is not closed by this successful
local composition; no overall application-completion claim follows.

Each explicit advance has at most5 seconds, estimated local work0.5 seconds,
commit reserve1 second and cleanup reserve0.25 seconds. The absolute cycle
permission deadline is separate and never extended by resume. SQL retains its
existing5-second bound. These estimates cover bounded local metadata operations,
not corpus/model execution. Fixture timings are recorded in the delivery receipt;
representative native-scale performance is not inferred from those fixtures.

Records/child queue, unit output refs, stage cursor, event and request response
commit atomically in one existing SQLite transaction. A crash before commit
leaves no accepted output or orphaned queue; after commit a repeated stable key
returns the original receipt. Accepted units never intentionally recompute.
The maximum uncommitted replay is one bounded local unit. Failed validation or
rolled-back computation is not reported as accepted work. Attempts count committed
unit executions, not failed HTTP requests or model spending.

Pause/cancel stop admission and preserve outputs. Expiration is distinct from
pause. `waiting_for_owner` retains requested native holds; it cannot become
`completed_for_scope` while a requested stage is held. An unfinished authoring
stage returns `stage_input_required`; unmet dependencies return
`no_eligible_stage`. Both require new input/state, not automatic retry. No timer,
retry loop or watchdog worker is installed. Full native retry/incident budgets
remain part of the open implementation scope.

Current evidence permission is checked on advance, run detail/history, discovery,
context record expansion and visibility audit. Exact output revisions remain
readable after newer editions; source withdrawal shows a reason and retains
history without exposing withdrawn body content. Existing lineage connects
cycle goals, inputs, outputs, child runs and context records.

## Qualification

Targeted tests exercise two interruptions after domain writes but before cycle
commit, lost-ack replay, pause/resume twice, cancel, deadline expiry, insufficient
lease/commit reserve, held native work alongside productive actions, old-edition
links, source withdrawal and CLI/API parity. They simulate transaction faults in
process; they do not claim power-loss, independent restoration, provider ambiguity
or full0–11 acceptance. Those broader board requirements remain open.

Live selected-cycle verification: November4 at20:31PST, Source Lantern lore and
synopsis editions were reused, one exact illustration queue was prepared, the
dashboard stage committed and a handoff saved. Four actions completed in
0.015–0.027seconds each; one Photos request remained held. Pause/keyboard-resume,
exact Card prompt and390px overflow checks passed. This is a small real saved-
evidence workload, not a forecast for native media, provider work or the full corpus.

## Lore → Card authoring journey

In the cycle editor, select saved sources and exact evidence, choose Narrative
→ Author Lore and consider Cards together, then Cards → Prepare saved Card set
for illustration → New set from this cycle's Lore. Open Author Lore + Cards to
write Lore and add zero, one or many candidates. The form supports structured
abilities and typed parameters, as well as exact-edition concept reuse. Commit,
then advance Cards to see the set's designs and frozen prompts in the shared
queue. Card details link back to their originating Lore; sets record additional
occurrences of reused concepts. The handoff includes the same exact editions.

The bundle ceiling is128 candidates within the existing256KiB request limit;
this is an admission bound, not a Card-per-section quota. Larger selections must
be split explicitly; no candidates are silently truncated. Existing shared
128MiB control allocation,8MiB reserve,5-second transaction lease and atomic
rollback apply. There are no new stores, processes, external requests or media
copies. The existing owner artwork, custody readback and model-comparison interfaces
remain separate qualified slices; this does not claim Step10 complete.

Targeted qualification adds co-production through queue/context, a legitimate
zero-candidate decision, stable-concept reuse with separate occurrences, missing
fields/source mismatch rollback, two transaction interruptions, lost-ack replay,
source withdrawal and identity-preserving edits. Tests use synthetic inputs;
separate real UI evidence is recorded in the delivery receipt.

Live co-production on November4 at20:52PST used the saved DRM-39 requirements
observation: one new Lore entry, The Sixfold Lens design, and an unchanged Source
Lantern edition formed Workshop companions · lantern and lens. The next stage
prepared both exact designs in one illustration queue, followed by dashboard and
context. Cycle `65265131bcf5f5a63371686f` completed its four selected local actions
in0.006–0.017seconds each; it makes no full-corpus or artwork completion claim.
46 focused domain/CLI tests and2 HTTP checks passed. Browser qualification covered
the full connected path, typed integer parameter, exact prompts, originating Lore,
incoming set reference and390px overflow. The128-candidate fixture completed within
the existing lease; it is synthetic throughput, not a native model estimate.

## Follow owner outcomes — November 4 integration

Choose **Follow an existing owner outcome** in Turns, Research, Boards or Cards. The
picker names the first100 runs in creation order; the API/CLI accepts any exact
existing supported run ID. Preparation freezes its manifest fingerprint:

```json
{"step": 10, "action": "owner_run", "owner_run": {"id": "card-owner:exact-id"}}
```

| Stage / run | Saved completion criterion |
| --- | --- |
|0 / capture_execution|Exact observed native `complete` receipt and all admitted bytes indexed; Turn derivation, mining and other harnesses remain separate.|
|4 / research|Completed run plus exact cited dossier; answered/inconclusive retained. This does not deliver knowledge or close its gap.|
|4 / knowledge_delivery|Exact article/revision/body fingerprint in an acknowledged check receipt. An apply response alone is insufficient.|
|5 / board_delivery|Acknowledged check of the exact project/event/digest/proposal. No further board update occurs.|
|10 / card_owner_delivery|Exact design packet readback, image digests and matching registration with custody for every selected Card. Design import alone is insufficient.|

Advance records one dated observation and either accepts the selected criterion
or leaves it held. **Record latest owner outcome** reuses the same stage and
links; it does not refresh a native owner, create an allocation, resume a worker
or renew a deadline. Open **Inspect owner work & controls** for the existing
research/delivery/artwork actions. After those actions save their own readback,
record the cycle observation. A later execution allocation invalidates an older
artwork receipt for completion until that execution is observed and a subsequent
full Card readback is saved. Native control/pause remains visible separately.

The current cycle view, overview and history show saved owner outcomes separately
from local stage acceptance. These passive projections do not change cycle
status. Completed legacy queue-preparation cycles remain completed only for their
original scope; new owner receipts do not rewrite their acceptance or restart
anything. Saved context includes a dated owner snapshot, exact run commitments,
receipt digests and dossier links. It remains unchanged as owner work advances;
open its originating cycle for the current view.

Existing UI/API/CLI advance and control routes are reused. No schema/store,
process, scheduler, native request or media copy was added. At most64 explicit
observations per followed stage; each uses the existing five-second lease,
32KiB manifest,24,000-byte context and128MiB aggregate control allocation with
8MiB reserve. Completed observations and original request receipts survive replay;
two transaction interruptions retain no partial stage acceptance. Paused,
cancelled and expired cycles cannot advance. A context can truthfully capture a
held outcome without authorizing its execution.

Qualification:217 application tests passed in10.325seconds, including eight
owner-cycle cases: import versus completed artwork, queue reuse while waiting,
frozen context versus current projection, two interrupted observations, replay,
pause/expiry, stale execution receipts, exact research/knowledge/board outcomes
and source withdrawal. Receipts in those tests are synthetic; no live provider
spend or whole-application acceptance is inferred.


Stage0 can now follow `capture_execution` using the same typed owner reference.
`frozen_capture_indexed` requires an observed terminal native receipt for the
exact run, status `complete`, and processed bytes equal to the separately recorded
admitted scope. An import attempt, running state or `complete_with_gaps` cannot
satisfy it. Source identity is rechecked for reads; controls are never changed.
This is capture-index completion, not Turn derivation, Lore mining or all-harness
coverage. Existing cycle/context receipts retain their dated observations.

## Candidate mining — November 5

Step 0 now supports `mine` through the same preparation/advance contracts.
[Mining](MINING.md) defines exact quoted anchors, all nine candidate categories,
attributed reviews and empty results. A co-production stage in the same cycle
requires the accepted mining stage and an exact reviewed finding edition; only
accepted concepts enter its Card set. The original mining output remains pinned
in stage 0, while Lore retains the exact review used. Existing cycle histories
are not rewritten to point at later reviews.


## Withdrawn knowledge and historical cycle receipts

A linked knowledge delivery can subsequently receive an explicit withdrawal.
The current owner projection then names `withdrawal_pending` or `withdrawn`,
links the exact withdrawal run and stops counting the original delivery as a
current satisfied outcome. Preparation alone is a pending request, not proof
that the native article changed. Historical accepted stages and saved context
retain their original dated receipt. Reading adds no event; a new cycle cannot
satisfy its knowledge stage from the old delivery acknowledgement. This reuses
the existing current-versus-recorded owner comparison and performs no native
operation. The integration fixture verifies pending/acknowledged withdrawal,
unchanged prior context, passive reads and held admission in a later cycle.

Verification: 330 non-HTTP cases passed in the initial complete-suite attempt;
local-port restrictions prevented the 21-case HTTP class and one responsiveness
case. Both were rerun with local-port permission: 21/21 and 1/1 passed (352 distinct
application cases total). The new targeted withdrawal/cycle case also passed.
Synthetic browser verification showed the changed current outcome and followed
its exact withdrawal receipt; the original saved context retained its earlier
acknowledgement. Passive readback appended nothing, sampled console was empty,
and the temporary server exited with its fixture removed. No actual research was
withdrawn. See the parent outputs/hapa-dreamer/knowledge-withdrawal-cycle-acceptance.json.


## Narrative maintenance in the same cycle — November 5

New UI Lore/Card cycles prepare stage9 with `maintain_narrative: true`.
The first advance atomically saves typed Lore/Card consideration and keeps the
stage pending for Chapter, Book, Volume and synopsis proposals. A second advance
links exact proposals or explicit no-change decisions; downstream queue/context
stages then become eligible. Existing output editions are reused unchanged.
Local synopsis acceptance remains a separate attributed review.

The shared `run` reader exposes current `narrative_review_state`; a saved context
freezes `narrative_review_snapshot` and each level's proposal/reason. Later reviews
do not rewrite it. See [Narrative](NARRATIVE.md#maintained-narrative-in-lorecard-cycles--november-5)
for payloads, bounds, real-source/browser acceptance and remaining scope. Legacy
cycles retain their original plan. No new native execution or store is introduced.


## Attributed handoff briefings — November 5

A saved cycle context now offers **Add handoff briefing** (or **Amend handoff
briefing**). Summarize what the cycle established in at most500 words, state
remaining work/limits, name the next useful action and author, and select the
supporting saved stages. The briefing is attributed synthesis: valid stage
references do not independently verify the prose or authorize execution.

The existing `save-record` CLI and POST `/v1/dreamer/records` accept an amended
`context` edition with `id`, `expected_revision`, unchanged title/source refs and
body, plus `body.briefing` containing `summary`, `remaining`, `next_action`,
`author`, and integer `basis_steps`. Summary≤6000 characters/500 words;
remaining/next_action≤2000 characters each; author≤200. At least one distinct
included stage other than6 is required. The complete UTF-8 packet still fits
24,000bytes; no frozen fields or qualifications are truncated to make room.

Only the briefing may change in a later cycle-context edition. Original source
refs, stage dispositions, owner receipts, exact output commitments, dates and
cycle identity remain intact. Current source permission is checked before
amendment. Optimistic revision checks reject competing edits, while an exact
request-key replay returns the already saved edition. Initial cycle-context
creation stays on the atomic cycle route. Historical context links retain their
original edition; its detail offers the latest briefing explicitly. These changes
use the existing record/event store and add no worker, model call or owner write.

A real integration cycle `cycle:591a55f7e0b63080971d7c96` now joins all twelve
stage dispositions over18 saved evidence refs and10 source snapshots. Four exact
owner outcomes (Codex capture, one indexed video, Second Brain delivery and a
board update) meet their saved criteria. Repository/history/Truth/Narrative
editions are explicitly reused and dated. The illustration queue is prepared,
without artwork or custody completion. Context
`record:3dcac215778613be3b7e899a`1 is16,970bytes and remains immutable. This is
integrated real-result composition, not a fresh whole-ecosystem audit or completion
of DRM29's broader acceptance. Reuse the saved cycle rather than replaying its
native inputs. Proof: `../outputs/hapa-dreamer/integrated-cycle-acceptance.json`.

## Open work lifetime — November 6 amendment

Omitting `deadline` (or passing null) keeps a Dreamer cycle open until completion
or explicit cancellation. Per-action leases, budget and commit reserves remain.
`cycle-control` / `/cycles/control` accepts `action: keep_open` on unfinished
legacy cycles: preserve `original_deadline`, accepted units and explicit pause;
remove the obsolete task expiry and append `cycle.kept_open`. This is an explicit
local lifecycle update, not native worker execution or a renewed native grant.
Older examples with a deadline remain valid for explicitly chosen bounded scope.

### Required attention reconciliation — November 6

New cycles include R8 reconciliation even when the caller omitted Truth or chose
not_requested. It runs automatically alongside the next requested stage, before context, or can be advanced explicitly; it saves exact owning-task states,
source fingerprints, changed sentences and remaining work in the existing unit
result. Author/reuse/compose R8 also save this receipt. Old frozen cycles retain
their original plan. A reconciliation-only cycle is supported with action
`reconcile`. No background scheduler or native pipeline is started by preparing
or reading this plan.

## Connected execution — November 8 (DRM-64 in progress)

Cycles can now choose `action: execute` at step 0 (exact saved capture preview or
capture run) and step 7 (exact saved media-ingest run). `request` is respectively
`{preview_id, seconds}`, `{run_id, seconds}`, or `{run_id}`. Preparation freezes
the input manifest fingerprint and launches nothing. Legacy `native` actions
remain held; they are not silently upgraded into permission to dispatch.

**Start / continue connected work**, `POST /v1/dreamer/cycles/continue` with
`{run_id}`, and `cycle-continue FILE --request-key KEY` use the same existing
server coordinator. It advances eligible local stages and at most one native
action per explicit Continue. Agent-authored stages remain waiting for content.
Capture children are polled by the existing server event loop; this adds no timer,
worker, GUI window, shell or automatic retry. Media uses its existing typed native
request transport. The CLI sends execution/control to that server, not a detached
second owner. Parent pause/cancel records its state before stopping its exact
launched child, including an ambiguous parent-result commit.

One nonterminal supervised cycle owns coordination. Each native call saves its
operation, arguments and stable owner request key first. An interrupted Continue
reads retained state; an interrupted native result retains the same action key.
Completed stages and exact child IDs survive. Completion is read from the existing
owner criterion, not inferred from a launched process. Changing frozen inputs is
rejected. Native scope, stop controls and attempt consumption remain enforced.

Storage uses the existing shared control-store admission/reserve, compact intent
and result references, and existing native media storage; no raw corpus/media copy.
Each action can add one small intent/result and request response. There is no
arbitrary overall dream deadline or new background scheduling. Existing native
execution windows and held states still apply.

This is connected execution of admitted requests, **not yet whole-source dream
completion**. DRM-61/62 must drive full-population continuation, DRM-65 must connect
agent work, and DRM-66 must assess final destination freshness. Native capture
completion still does not establish Turn derivation/mining. Final MVP acceptance
remains [MVP_DREAM.md](MVP_DREAM.md).

Verification: the coordinator tests use the existing file-based capture fixture
(one child, no descendants, explicit environment/args, bounded polling and cleanup)
and media owner fixture. They cover single-owner exclusion, exact child reuse,
parent-result loss/recovery, pause after ambiguous dispatch, native media stop,
partial catalog refusal and pending authored work. Existing cycle tests remain
applicable. Fixture execution does not claim production source processing.

### Plan the current capture inventory

Step 0 now accepts `capture_current` with `request: {"source": "turns-ledger",
"seconds": 600}`. The editor calls this **Plan and capture current registered
conversations**. The first Continue saves the current native Codex inventory;
subsequent Continue calls use that exact preview and existing execution handle.
The cycle exposes its file count, pending bytes and original preview. Input
growth after admission belongs to the next delta. It does not create a preview
or reset cursors on every retry. The same cycle prepare/continue API and CLI
contracts apply; no additional scheduler or process owner was added.

The registered source is currently Codex, not every chat platform. Native source
controls, code/database identity, existing capture limits and exact result
readback still apply. Capture makes messages searchable. New current-capture plans also request native
reading publication; Continue waits for its verified edition before accepting the
stage. Set `publish_reading: false` for capture-only operation. Existing cycles
retain their original criteria. Semantic mining and the full MVP remain separate.


## Named agent work pickup — November 8

An existing cycle's `author`, `mine` or `lore_cards` stage now exposes **Agent work**.
It shows the actual purpose, stage instructions, exact evidence with full-reading
links, accepted upstream output references and the typed result contract. A named
agent in an existing harness can claim it, checkpoint progress, submit results,
or release it for reassignment. This does not launch another agent/model or infer
worker liveness. There is no new time-based claim expiry. Cycle pause/cancel and
source access remain binding; a paused cycle can release a claim for handoff.

- `GET /v1/dreamer/agent-work?run_id=…&step=9`, CLI `agent-work RUN_ID 9`.
- POST `/v1/dreamer/agent-work/claim`: `{run_id, step, worker}`.
- POST `…/checkpoint`: `{run_id, step, worker, claim_id, input_digest, summary}`.
- POST `…/submit`: the same envelope plus `result`. For author stages use
  `{records:[ordinary domain payloads]}`; mining uses `{mining:…}`; Lore/Card
  co-production uses `{bundle:…}`. Its maintained-Narrative follow-up uses
  `{narrative_proposals:…}`. The existing contracts above remain authoritative.
- POST `…/release`: `{run_id, step, worker, claim_id, reason}`.
- CLI mutations: `agent-work-claim`, `agent-work-checkpoint`, `agent-work-submit`,
  `agent-work-release`, each with JSON file and stable `--request-key`.

Claim ownership persists across process/context loss. The named worker may reread
or reclaim the same packet without creating another claim. Another worker must
explicitly release/reassign it; the next claim retains the last checkpoint. The
append-only event history preserves all checkpoints and prior assignments. A
claim is attribution within authenticated Dreamer, not a new identity credential.
Input fingerprints cover the frozen manifest, phase and accepted prior outputs.
If upstream work changes, release/reclaim after inspecting the new packet.

Submission calls the existing cycle/domain action in one SQLite transaction,
including resulting records, stage acceptance, named agent receipt and idempotent
response. An interrupted commit leaves no orphan output; replay returns the same
result. Direct stage authoring cannot bypass an active claim. Completed outputs
remain in their existing readers and downstream cycle steps; no second content
store or queue is introduced. A successful submission confirms local saved work,
not semantic quality, canon, remote delivery or whole-source coverage.

Storage stays inside existing Dreamer control-store admission: requests/responses
at most256KiB, checkpoint summaries at most4000 characters, frozen scope at most
64 evidence references. Packets carry bounded excerpts and expansion routes,
not corpus copies. Original source media remains with its native owner. No new
poller, timer, worker, process fan-out, automatic retry or GUI launch is added.


## Continue a whole saved media population — November 8

For step7 `execute`, add `continue_round: true` to the existing `{run_id}` request.
Choose a saved metadata window in the cycle editor and select **Continue its
entire saved population across windows**. Preparation freezes its exact native
round, target, lane, window size and owner revision. The ordinary cycle API and
`cycle-prepare` / `cycle-continue` CLI share this behavior.

Each explicit Continue performs at most one owner action: prepare, dispatch,
inspect, reconcile, release a finished job, or prepare the next window. All
windows remain linked in the same cycle. Parent/result interruption reuses the
saved action key and child; it cannot allocate another window. A failed/stopped
window, changed target/owner or a completed window with no cursor advancement
holds instead of retrying. Native pauses and per-request limits remain binding.
The final metadata window leaves step7 open for original preservation, indexing
and cultivation, while other eligible thinking stages can proceed.

The cycle reader shows the native round cursor/target and the current child,
with earlier windows retained for page/candidate inspection. No new timer,
background scheduler, Terminal, browser or process owner is introduced. Existing
native launch/cleanup limits apply; only one native action occurs per Continue.
Metadata references stay in the native journal; Dreamer retains compact run links
under its existing control-store admission, not copies of media or page payloads.
At512entries/page and128pages/window, the311048-entry saved still population needs
at least5 windows (more if a window yields early); existing completed pages are
reused. Existing native4GiB control ceiling and2GiB admission reserve remain.
New originals/indexing and other source populations remain separate unfinished
MVP work; metadata completion never satisfies full media acceptance.


## Current inputs and incremental authoring — November 8

### Updating an already accepted author step — November 30

When later acquisition or analysis adds useful material to an active dream, use
**Update this step** on its completed author panel. Supply a reason explaining
the new material or correction. API `POST /v1/dreamer/cycles/control` and CLI
`cycle-control FILE --request-key KEY` share this payload:

```json
{"run_id":"cycle:…","action":"update_author_stage","step":9,"reason":"Include the newly completed Notes and video-frame interpretations."}
```

Only that accepted author step becomes pending. Its saved outputs, editions,
completed batches and consumed attempts remain intact; the request is appended
to run history. Dashboard/destination and final-context checks become pending
because their earlier readbacks are no longer final. Other author steps are not
automatically rewritten: explicitly update any whose conclusions also changed.
This action does not restart capture, backups, native jobs or model inference.
Normal upstream readiness still applies before new input or output submission.

Paused/terminal dreams, native steps and a step with an active author claim
cannot be reopened this way. Use the existing input and author-submission routes
to add the new work, then finish the step explicitly. Earlier editions stay
readable. Replaying the same request key returns its original result; a second
reopen request while the step is pending is rejected.

A dream may capture material after its original evidence list was frozen. Existing
ready author stages can now accept `POST /v1/dreamer/agent-work/inputs` (CLI
`agent-work-inputs`): `run_id`, `step`, `source_refs`, optional exact `goals`,
`reason`, and `scope`. The agent-work view offers **Add fresh source material**.
Each batch retains exact citations, its source observation metadata and stated
coverage. The original cycle manifest stays unchanged. Registered source and
visibility checks apply; attaching sources neither starts workers nor grants new
access. Release a current agent claim before changing its inputs.

Agent packets include the current reading batch and previous saved batches. A
changed input invalidates an older claim. Source snapshot watermarks retain their
own observation date; they are not relabeled as the date of a newly pinned message.
Each message citation retains its own revision, event date and original expansion.

An author submission may include `finish_stage:false` and nonempty `remaining_work`.
It commits real records and keeps the stage pending. Outputs accumulate with stable
per-batch identities rather than replacing earlier work. With added reading batches,
this is the default: completing a stage requires explicit `finish_stage:true` and
actual completion of its stated scope. The whole-source requirement is not reduced
to the size of a reading batch. Context exports retain the added input history.

Live use: the active full dream saved a cited History review of the November4–8
Dreamer brief, including its original intention, added media/Truth/Narrative/Card
requirements and the corrections that redirected work toward an executable MVP.
The review appears in Intentions & History and the owning cycle. It is an accepted
saved batch, not completion of the full History stage or all-corpus cultivation.
# Automatic continuation — November 8

**Start / continue this dream** (`POST /v1/dreamer/cycles/start`, CLI
`cycle-start FILE --request-key KEY`, payload `{"run_id":"cycle:…"}`) enables
the saved dream on the existing service. Preparation and opening a view remain
passive. **Advance one step** retains the earlier single-action operation.

The service advances one coordinator action per tick, at least five seconds
apart, or fifteen seconds while waiting for a native owner. No new service,
thread, Terminal or browser window is created. Completed media windows release
before the next saved-population window is prepared. Each action retains its
original native intent/idempotency key across interruption. Startup resumes only
this explicitly enabled saved cycle; it never creates a dream or new population.

Agent stages wait without native calls or repeated events until saved stage
results change. Errors/unknown non-advancement stop automatic continuation for
review. Parent Pause/Cancel disable it durably and use the existing child stop
path; Resume alone does not restart automatic work. A metadata-complete hold
remains unfinished acquisition/index/cultivation work. Existing spending,
publication, source restrictions and native stops are unchanged.

Run detail exposes `execution_driver`: enabled/state, last result, reason,
pending action and serial. A service-level persistence failure stops the driver
in memory and appears in authenticated run detail. No automatic error retry is
scheduled. The existing control-store quota covers this small state and action
history; accepted results are referenced, never copied into another corpus.

Author submissions may set `finish_input:true` when the selected reading batch is
fully worked, while keeping `finish_stage:false` and describing remaining wider
work. The default follows `finish_stage`, so drafts in an open stage do not
silently close their input. Submitted records and the input-completion flag commit
together. Media cultivation selection reuses this history; see MEDIA.md.

## Failure isolation and partial reports — November 8 correction

A typed stage failure now holds that stage and its declared dependents, without
turning off independent continuation. The failing action's native intent, output,
error and attempt history remain saved. Unchanged failed stages are not retried
by timers, a service restart or repeated Start. A global pause, permission failure,
unknown coordinator exception or inability to persist state still stops the run.

The context action can save a **partial** report while other stages remain pending
or held. It names every unfinished stage and does not close them. A later committed
stage result makes a new report due; prior snapshots stay immutable and searchable.
Unchanged waiting state creates no extra reports or native calls. Explicit declared
dependencies are still honored. Context indexes exact input batches through their
existing readers instead of copying repeated scope/source metadata into its body;
all aggregate evidence links remain attached (up to the existing 1,024-node lineage
boundary rather than the single authoring batch's 64-reference limit).

UI: **Save progress report** and, on an isolated failure, **Retry this stage after
repair** with a reason. API/CLI: existing cycles/control / cycle-control accepts
`{"run_id":"…","action":"retry_stage","step":7,"reason":"What changed"}`.
This reopens only that stage's admission; it does not start a worker, alter frozen
native configuration, renew native limits, clear pauses or reset native attempts.
The existing Continue/Start controls then use the same owner and saved intent.

Verification covers stage failure with independent work and a blocked dependent,
restart without retry, partial reporting before/after agent progress, preserved
old reports and global pause behavior. This correction does not repair the native
image-size failure or Avatar Builder's external-drive probe.

### Growing dream handoffs — November 8

When the frozen history would crowd out a readable briefing, the compiler stores
it in immutable `cycle-context-part.v1` records and leaves a compact summary in
the existing context view. **Read complete frozen dream history** reconstructs
all saved stages, output editions, source batches and owner receipts. Pages carry
exact evidence links and target permissions; a withdrawn source still prevents
access. Ordinary authored batches keep their existing limits. No history is
truncated and no task is split merely to fit a24KB summary. The500-word authored
briefing remains independently bounded. Earlier inline contexts stay readable.

A successful repaired stage clears its current error display while historical
failure events and previous handoffs remain unchanged.

## Full-dream destination readback and growing history — November 8

The dashboard stage now compares each latest cycle output with its saved current
edition and checks exact Second Brain, Kanban and Avatar Builder deliveries.
Card design delivery and verified local origin custody are distinct from artwork
and fleet publication. Missing handoffs, changed editions and failed readbacks
keep this stage open. Source watermarks show unchanged observations versus new
arrivals; a comparison does not claim a new native census.

The existing `cycle-advance` / `POST /cycles/advance` with `step:11` checks at most
one native destination per invocation, using existing owner adapters. It never
publishes, generates artwork or retries a failed write. Stable checks are reused
for unchanged bindings. Failed checks remain visible without automatic replay;
a subsequent successful owner check supplies a new receipt. New authored outputs
invalidate the prior dashboard receipt and final context. Unchanged held
reconciliation does not starve independent context work.

The run view displays output, destination, status and explanation. Context keeps
the same readback snapshot. Large agent briefs retain their current input and link
to complete history through `GET /agent-work?history=1&run_id=…&step=…&after=…&limit=8`.
Pass the returned `watermark` for later pages. Changed history refuses mixed pages.
The current brief's input digest continues to cover its complete original basis.

See [Control storage](CONTROL_STORAGE.md) for the measured full-dream allocation
and reduced checkpoint amplification. No historical content is deleted.

### Reviewed acquisition-owner revisions

POST `/v1/dreamer/cycles/media-backlog` with `action: reconcile_owner`, the
run ID, previous/current configuration digests and repair reason adopts reviewed
code only between completed, released, checkpointed batches. Root, interpreter,
entrypoint and module set must remain the same. The immutable population and old
child manifests remain unchanged; the backlog records the exact code transition
for future children. An active child can still be inspected/released across an
explicitly registered update; dispatch cannot silently rebind it.

### Reuse completed held media

The same endpoint accepts `action: resolve_held`, run ID, exact Photos UUID,
accepted `child_id` and reason. It requires an indexed native edition, complete
owner correspondence and no running owner process. The original held population
and failed/earlier attempts stay frozen; an appended resolution links the accepted
work. Recovered identities enter the existing media-reading/cultivation queue,
with full edition pages, and count once as indexed. Readings remain unfinished
until authored; native reuse does not mark a dream or its synthesis complete.

A selected still revision request can explicitly set `reuse_retained_originals:
true` to repair indexing from registered external originals. The native owner
requires exact current Photos metadata/descriptors, catalog binding and freshly
verified retained-byte hashes. Missing/changed data refuses without a download
fallback. This is not a new PhotoKit byte export; normal revision requests still
recheck exported bytes. The reviewed repair has its own request/attempt receipt
and never resets the failed historical worker.

## Research citations in subsequent authoring — November 14

An author stage can attach retained `external_research` evidence from Dreamer's
research collector through the existing `agent-work/inputs` operation. The input
is bound to its saved research owner, frozen brief and source policy; it is not
registered as a new native reader or live URL. Source restrictions still apply,
and the packet carries the exact saved observation and expansion route. This
repairs the demonstrated research → Chapter handoff failure (`source_unavailable`)
without refetching, repeating research, or creating a replacement citation.

Focused validation covers citation → author claim → saved Narrative, withdrawal
of source access, mismatched owner refusal, and existing incremental input/history
behavior. This integration repair does not complete whole-source Dream acceptance.


## Registered local chat refresh — November14

A new current-capture cycle with reading publication now refreshes all registered
local chat sources on the **same capture execution handle** before publishing.
The capture detail exposes each source's outcome and continuation/stop/readback.
API: POST `/v1/dreamer/capture/sources` with `run_id` and optional `seconds`;
POST `/capture/sources-reconcile` reads a lost terminal acknowledgement without
repeating work. CLI: `capture-sources` / `capture-sources-reconcile` use the
existing foreground server. Explicit capture requests can set `refresh_sources`.
Existing frozen manifests and Codex capture receipts are preserved.

The Ledger owns import, deduplication and checkpoints. One native refresh request
retains exact source registration/decision identities; continuation skips sources
already captured. Each source gets a bounded share of the execution window so a
large Codex tail cannot starve later sources. Errors remain source-specific. Two
windows with no committed progress stop continuation until the cause changes.
Execution windows do not expire the user's task. A new delta uses a new capture.

The worker has no children, network, GUI or scheduler. The existing parent owns
its pipes, inherited lifetime lock, deadline, stop and reaping. SQL connections
receive a page ceiling and a parent/deadline progress guard. Shared native storage
includes main state and Bionic snapshot state:128GiB whole owner,12GiB growth for
this saved refresh,4GiB main-DB growth and3GiB reserved for bounded snapshot/journal
work. The first budget persists across continuation; no per-attempt reset or media
copy is introduced. The periodic size check is within the finite worker, not a
new background watcher.

This covers registered **local** exports/stores. It does not acquire remote-only
ChatGPT messages or opaque/unavailable harness data, complete semantic cultivation,
or declare a full dream finished. Those required gaps remain open.


### November15 — reuse unchanged state within an advance

A live single-synopsis reconciliation exceeded its execution window because the
advance traversed the growing cycle twice without an intervening change. Advance
now checks that state once; it checks again when automatic attention reconciliation
actually changes the state. Every new request still checks current permissions.
Execution limits, commit reserve and atomic rollback are unchanged. Eight cycle
checks cover changed-state rechecking, access changes on the next request, replay,
interruption, pause and commit-reserve rollback. Existing agent checks remain valid.

## November 15 — finish the update dream; skip video analysis

Calder explicitly directed: skip video analysis for now and complete a successful
dream. The native video control is now durably paused (`pause:true`, `stop_now:true`);
accepted video results and cursors are retained. No restart is authorized by this
completion. This supersedes earlier instructions in this document to keep that
worker running.

This run finishes its committed update across all twelve stages. Historical
backfill remains separate: 960 saved-media readings, 85 clipped chat bodies and
158 attachment contents are not claimed complete. Native photo acquisition has
finished all 3,523 saved targets; the wider Photos census is a different population.

A completion defect kept exhausted acquisition backlogs held forever, even with
zero unresolved identities. Completion now requires contiguous accepted batch
receipts, every held identity resolved, no active child, and the exact frozen
identity count. Unresolved or missing receipts still hold; this change launches
no worker and does not mark cultivation, video, or whole-library coverage done.
The same saved run retains its prior output editions and failure history.
