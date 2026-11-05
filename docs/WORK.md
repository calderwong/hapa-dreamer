# Board review and priority proposals

Implemented local UI/API/CLI, November 4, 2026. Native Overwatch event logs remain
the task-state owner. Dreamer diagnoses saved observations and stores proposals;
explicit proposal delivery now uses the separate owner adapter in BOARD_DELIVERY.md; worker assignment/owner repair is not inferred.

## Work view

Choose a registered board, search literal title/ID/description, and filter by a
review signal. The view shows native task count, visible/omitted observations,
recorded In Progress count, dependency-cycle membership, exact native event and
projection watermarks, source date and Dreamer read date. It detects unmet or
out-of-selection dependencies, Ready without completed prerequisites or a recorded
waiver, cycles, absent owner, same-title review candidates, consequential status
needing evidence review, and thirty days without a recorded task event.

These signals have narrow meanings. Quiet is not failed; same title does not join
identities; a missing dependency may be outside the selected/restricted scope;
Done does not establish useful acceptance. Work-in-progress counts have no invented
per-owner overload threshold. Project role labels do not dispatch real agents.
Goal linkage, runtime health and fleet completeness remain separately assessed.

Open a task to inspect acceptance, status receipts, latest comment, blockers,
readiness waiver and exact event-prefix evidence. Follow source evidence before
changing consequential status. The current private review cross-checks Graphify's
many recorded Done tasks against its still-open read-route authority work and
source assessment; Raw Library's recorded work remains distinct from its saved
expired/review-held execution controls.

## Projection recipe and bounds

`hapa.dreamer.board-projection.v3` adapts the selected native owner semantics for
create/update/move/status/assign/block/unblock/comment/review events. Checkpoints
and general messages do not change native task update time. The initial local
v2 qualification exposed that discrepancy; v3 corrected it before release. Both
v2 and the original legacy subset remain available only to expand their exact
historical citations. Current reads use v3. These are scoped projectors, not a
replacement for native readiness/memorial/acceptance enforcement.

The source watermark hashes the native event log; the projection watermark also
includes the recipe version. A recipe correction therefore creates new evidence
without replaying a stale idempotency result or overwriting old citations. Original
prefix hash/length and recipe are retained for expansion. An incomplete event tail
or over-limit source refuses and preserves the prior saved observation.

At most 3,000 task observations are admitted per board, 100 returned per page,
16 MiB native log per read. Latest comment/review/status receipts, eight links and
sixteen blocker records per task are retained, with omissions reported. Full task
history remains owner-held. Pagination rejects a changed saved projection. Source
restrictions omit inaccessible bodies and count omissions explicitly.

## Proposals and priority

Prepare a minimal proposed field change from an exact task. Supported fields:
acceptance, priority, dependencies, description, column, owner and title. UI prepares
one field; the shared API/CLI accepts up to seven. Every proposal contains:

- Exact source/project/task identity, cited baseline evidence and native watermark.
- Literal before/after values; no-op or mismatched before values refuse.
- Rationale, impact, responsible owner and attributed proposer.
- Priority precedence: current human constraint, then incident/dependency, then
  expected goal value; explanations of human constraints, blockers, benefit,
  effort and uncertainty. No uncalibrated numeric ranking is fabricated.
- Pinned intention editions, exact supporting evidence, and acceptance checks.
- Proposed/deferred/dismissed disposition with immutable edition history.

Priority P0/P1/P2/P3 strings preserve the selected convention. A historical user
intention is evidence of direction, never renewed dispatch authority. Proposals
can recommend a different priority but cannot override a human constraint or
change native state. Deferral/dismissal records attributed review, not authenticated
human approval. Revising requires the current edition and a reason; retargeting
to another native task requires a separate proposal.

**Check current native board** verifies the original baseline prefix and reads
current native bytes without writing. Any new event flags review/rebase, including
an unrelated event whose proposed fields are unchanged. Exact changed fields are
reported. A successful check is not atomic apply permission: a later event can
race it. The guarded native adapter adds locked compare-and-append for explicitly configured
boards. Exact delivery receipts remain separate from the immutable proposal;
ambiguous writes reconcile before any retry. See BOARD_DELIVERY.md.

## Parity and proof

Readers: `work-boards`, `work --source SOURCE [--query TEXT] [--issue SIGNAL]`,
`check-proposal ID [--revision N]`. API equivalents under `/v1/dreamer`:
`GET /work/boards`, `/work?source=SOURCE`, `/work/proposal-check?id=ID`.
Save proposals through `save-record FILE --request-key KEY` or POST `/records`,
kind `board_proposal`, schema `hapa.dreamer.board-proposal.v1`.

Six targeted cases cover replay semantics, dependency cycles/quiet meanings,
versioned expansion, exact proposal validation/editions/dispositions, concurrent
native-event detection and source/goal restriction boundaries. A bounded read-only
owner comparison matched six state fields for all 270 tasks across four selected
boards, with native bytes unchanged. Full graph-wide diagnostics, automatic goal
link census, scheduling and native proposal application remain open.

Projection v4 adds the native task_proposal_applied event, including all seven
supported before/after fields and the status receipt. Existing v3/v2 citations
retain their original behavior and exact prefix expansion.
