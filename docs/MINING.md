# Mining selected evidence into useful candidates

Implemented November 5, 2026. Agent-assisted execution through the existing
Dreamer cycle, record revisions and Card queue. The active agent/operator does
the interpretation; Dreamer validates, stores and connects the results. No
unattended model, capture worker, schedule or paid provider is started.

## User journey

Open saved evidence → **Mine candidates from this evidence**, or prepare a cycle
with stage 0 **Mine useful candidates from selected evidence**. Freeze the exact
evidence and deadline. **Submit mined candidates** records the attributed method,
summary, coverage limits and zero to 32 useful findings. The nine categories are
Card, decision, intention, task, reusable skill, lesson, question, research lead
and Lore. Categories are available choices, never quotas.

Each candidate has a stable concept key, exact source quotation and offsets,
claim type, confidence basis, limitations, novelty/duplicate relationship and
intended owner. Reports, observations, inference and creative Lore remain
separate. A report of successful implementation is not verified implementation.
Related/reused concepts point to exact prior record editions. Repeated findings
share evidence identities; they do not manufacture independent corroboration.

Open the saved finding to filter/search candidates, follow quotes to originals,
inspect related editions, and **Review mined candidates**. Accept, reject or defer
every candidate with an attributed reason. A review is a new immutable edition;
it cannot rewrite the mined findings, method, scope or original citations.
Agent self-review is labeled as such and does not stand for human acceptance.

When the cycle also requests Lore/Card co-production, stage 9 depends on mining.
It requires an exact reviewed output from that same cycle. Accepted Card concepts
prefill the existing design editor; matching saved concepts select reuse. All
new designs still require the six Hell Week fields. Unreviewed/rejected concepts
cannot enter this cycle's Card set. Lore retains its exact review and accepted
concept references, including on later amendments. Queue preparation and context
use the existing stage 10/6 paths; artwork and custody remain separate operations.

Zero candidates is a valid saved result with a reason. A reviewed empty result
can continue to contextual Lore, an explicit no-Card outcome and handoff, without
creating an empty set or illustration run. Original findings and reviewed editions
remain readable; a generic lineage notice may flag the original finding after a
review creates a later edition. The Lore link pins the exact review actually used.

## Shared contract and storage

The existing UI/API/CLI cycle contract gains stage action `mine` at step 0.
`cycle-advance FILE --request-key KEY` / `POST /v1/dreamer/cycles/advance` accepts
`{run_id, step: 0, mining: {actor, method, text, limitations, candidates,
no_candidate_reason}}`. Each candidate supplies `concept_id`, `category`, `title`,
`text`, `basis`, `confidence`, `confidence_basis`, `limitations`, `novelty`,
`novelty_reason`, `intended_owner`, `related_records` and `anchors`.
An anchor is `{evidence_id, start, end, quote}` in Unicode code points relative
to the saved evidence excerpt. Native selectors remain on that evidence. Up to
eight anchors per candidate, each at most 2,000 characters; exact mismatch refuses.

The output is a `finding` with schema `hapa.dreamer.mining.v1`, cycle identity and
manifest digest. Review uses `save-record` / `POST /v1/dreamer/records` with exact
`expected_revision` and `body.review = {actor, reason, decisions}`. Each decision
contains `{concept_id, disposition, reason}`. Co-production includes
`bundle.mining_review = {id, revision, digest}`. Exact source access is rechecked.

No new database, worker, thread or schema migration. Mining bodies are at most
96 KiB within the existing 256 KiB request and 128 MiB aggregate control-store
budget, including journals and control files, with the existing 8 MiB commit
reserve and admission accounting. Immutable candidates reuse source references;
no full raw corpus or media is copied. Unit writes and cycle output links commit
atomically. Replayed request keys return the saved outcome after interruption.

## Delivered evidence and limits

Live cycle `cycle:49cad6553ffbbf63f39b7544` mined a complete captured user passage
into three candidates: reused Tide Gardener Card, expressed media intention and
inferred Truth work. Agent review accepted two and deferred the generic Truth task
to avoid repeating existing work. Its original and reviewed finding editions,
linked Lore, reused design, queue and context all have exact saved readback in
`../outputs/hapa-dreamer/mining-delivery-receipt.json` from the repository's parent.
The browser completed all five selected actions; 390px view had no overflow or
sampled console errors. This proves selected agent-assisted mining, not a full
corpus pass, unattended inference, Photos execution or durable Card publication.
