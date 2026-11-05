# Exact board proposal delivery

Status: scoped live proposal delivery verified, November 4, 2026. Owner remains Overwatch;
Dreamer owns proposal editions, frozen requests and delivery receipts. Current
planned native write scope is Dreamer's own board; other registered boards remain
proposal-only unless explicitly configured within task authority.

One atomic native `task_proposal_applied` event stores up to seven before/after
field changes and exact Dreamer proposal owner/id/revision/digest. All upgraded
owner append paths share the existing append lock. Under that lock the owner
checks the exact native log hash, before values, dependency graph, Ready and
completion gates, then appends and fsyncs one event. Old native events remain
unchanged. Identical event replay returns its earlier receipt; an altered payload
with the same ID refuses. An incomplete tail or an abandoned lock requires owner
reconciliation, never automatic truncation or lock theft. Unupgraded external
writers/direct file edits are outside the cooperative-lock guarantee. No existing
Overwatch listener was observed on port 5181 before this implementation.

A proposal may change acceptance, title, description, priority, dependency list,
owner or column. This route does not introduce a readiness waiver, human acceptance,
agent dispatch or automatic Done transition. Avatar-specific transitions retain
their existing workflow and are outside this generic project route. The owner
and Dreamer projectors both understand the new event; older Dreamer v2/v3 evidence
retains its exact old replay recipe.

Prepare freezes one exact event per proposal edition. Explicit Check → Apply →
Check keeps preflight, native append and independent readback distinct. Later
board events invalidate a preflight. An acknowledged receipt attests the exact
historical event, not that its resulting fields remained current forever. A saved
intent with no response does not automatically replay; reconcile with a new check.
Three write attempts, twelve checks and a fixed 24-hour write deadline persist.
Source withdrawal and owner/code/log identity changes refuse dispatch. Later
observed changes can hold new writes without preventing earlier-write readback.

## Process, storage and durable-work review

App source recovery: 8948cc2 plus retained immutable private records/events.
Native owner source recovery: b1010349f82a6d5ba5fb6c1f0e4d7f2c0611df9e plus its
unchanged native event prefix. Unrelated untracked owner files remain untouched.
One coherent selected-proposal recovery scope shares those immutable sources and
prefixes; no media/database mirror or full repeated snapshot. Independent-device
runtime restoration remains unqualified.

Prepare writes <=64 KiB immutable request and compact local journal under the
shared 128 MiB cap/8 MiB reserve, with 1 MiB admission allowance. Owner read/append
must fit a 16 MiB event log including the new <=64 KiB event. Input file <=128 KiB,
receipt <=64 KiB. Other legacy board producers do not acquire a new aggregate
storage quota by this implementation. No raw corpus/media or model bytes move.

Whole admitted work: one frozen proposal, at most three applies and twelve checks;
normal success is three explicit actions. Each owner action uses one exact Node
executable plus pinned owner CLI/modules/config and exact project/request paths,
no shell or loader arguments. Environment allows only PATH and worker-role marker;
NODE_OPTIONS and inherited preload flags are absent. Global owner-delivery lease
is 30 seconds across knowledge and board delivery. Child timeout 20 seconds,
terminate/wait 2 then kill/wait 2, six-second parent commit reserve. No new threads,
scheduler or automatic retries. SIGTERM owns cleanup; SIGKILL cannot run cleanup.
After unexpected stalls inspect exact children and lock before reclaiming a lease.
Owner uses no child/network path; check never initializes a missing board log.

Initial owner contract fixture cases completed in about 98 ms total; this is not
whole-fleet throughput. Conservative admitted single-action window is 20 seconds
for <=16 MiB log read/validation/fsync/readback; revise scope rather than blindly
increasing a timeout if real measurements do not fit. Accepted native events and
Dreamer responses commit durably; an in-flight ambiguous action reuses its same
identity and consumed allowance. Exact owner event readback reconciles uncertainty.

File-based fixture tests use disposable source/config/event roots only. At most
one owner CLI child at depth one; no nested worker or native-source import. Tests
must prove repeated lost acknowledgements preserve one event, conflict/gate/refusal
paths write nothing, reads remain passive, every child exits and temporary roots
return to baseline. Live delivery and full recovery acceptance remain unclaimed
until separately recorded.

## Dreamer surfaces and qualification

Proposal detail → Prepare exact native board delivery → Check → Apply → Check.
API POST /v1/dreamer/board-delivery/{prepare,advance}; CLI board-{prepare,advance}
FILE --request-key KEY [--dry-run]. Prepare takes record_id/revision/author; advance
takes run_id/action (check or apply). Run detail exposes frozen JSON, before/after,
consumption, failures and exact owner receipts. Configure only the reviewed local
Dreamer board with scripts/configure_board_owner.py; it refuses changed routes.

Full Dreamer source suite: 105 cases passed; six transport cases passed. Native
owner: six new contract, fourteen existing core and seven Avatar cases passed,
plus scoped Dreamer board smoke. Native source 2bd4951. Two lost-ack tests simulate
client exits at the post-owner seam, not OS-kill/torn-write repair. Real owner
fixture children exited and retain no background work.

## Live qualification

The dashboard prepared, checked, applied and independently read back a 2,087-byte
proposal event adding one exact-instance visibility criterion to Dreamer task
DRM-46. One native event, one write attempt and two checks are retained. Independent
owner projection verified five criteria and unchanged owner, priority, column and
dependencies. Original proposal edition one and its earlier review remain intact;
edition two carries the exact current baseline. This is one real authorized board
selection, not general other-board mutation authority or completion of DRM-46.

A live telemetry audit found the shared journal had retained the knowledge action
label for board results. The adapter-specific label was corrected and targeted
board/knowledge suites passed. Original events are preserved; an attributed
correction records their actual board-delivery meaning without rewriting history.

November5 acceptance readback: the existing delivery
`board-delivery:4146a7d0642e314998c16f40` still resolves to its exact acknowledged
native event/digest. A fresh owner check appended no native event and preserved
the single apply attempt. Current full-suite qualification includes intervening
board conflicts, two lost acknowledgements with exact reconciliation, payload/
source drift and replay without duplicate accepted writes. Evidence is in
`outputs/hapa-dreamer/finite-run-acceptance.json`. This qualifies the scoped
Dreamer-board proposal contract; later task changes do not rewrite its historical
receipt, and other boards remain outside the configured write scope.
