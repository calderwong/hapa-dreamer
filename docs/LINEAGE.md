# Changes, consequences and preserved history

Status: bounded correction/withdrawal and retained-reference behavior qualified;
see [invariant acceptance](INVARIANT_ACCEPTANCE.md). Whole-ecosystem and independent
recovery qualification remain separate. Contract: `hapa.dreamer.lineage-impact.v1`.
Owner: Dreamer for this audit and its reviews; originals retain native custody.

The dashboard's **Changes & Lineage** view compares saved source observations and
exact authored editions. It follows evidence into narrative members, intentions,
story targets, research briefs/checkpoints/results, knowledge deliveries, Card
sets, illustration preparations and queue entries. It never substitutes a newer
edition into frozen history. Multiple paths to one changed source count as one
cause, not independent supporting evidence.

States distinguish no observed change, needs review, reviewed for frozen scope,
unknown, unavailable and restricted. A newer observation or authored edition is
an applicability question, not proof that an earlier statement was false. An
identity absent from a bounded snapshot is unknown, not deleted. Unchanged task
content with only a newer board receipt is equivalent for this audit. Native
message/Library/semantic revision checks remain in their exact-source readers;
this saved-observation comparison is not a live-source census. Explicitly saved
Ledger/Second Brain citation corrections now also participate: changes to native
provenance propagate across that native identity, and full new passage commitments
compare only matching page/branch scopes. Shared fields support legacy citations
without inventing missing historical attribution. See [attribution qualification](SOURCE_READING.md#attribution-and-observed-corrections--november-5).

Each impact exposes its original identity, replacement references, exact frozen
dependencies, affected descendants and coverage limits. Existing content/detail
views and context packets carry impact status. The Overview counts current
authored heads, runs and queue items separately from historical evidence. Current
source-access checks can further refuse prose while retaining operational
identities/reasons and a link to Hidden & Restricted. Graph counts do not claim to
be a native privacy census.

An attributed review binds to the target edition and exact impact digest. Choose
needs revision, defer, or still valid for frozen historical scope. A later source
change requires a new review. A review cannot clear unknown/unavailable/restricted
coverage, override source policy, replace evidence or clear descendants. Reviews
are authored assessments, not authenticated identity or canon acceptance.

**Record impact observation** explicitly saves compact affected identities,
states, counts, coverage and prior watermark. Repeated unchanged observations
do not append duplicate events. Observation/review history is paged and each
saved event is inspectable, including earlier review explanations after a newer
impact. Current access applies to historical review prose; operational metadata
remains visible. Reading a page does not write an event or start a worker.

New research preparation/claims and knowledge preparation/writes require an
observed-current or explicitly reviewed frozen input. Already accepted research
results remain readable and can finish; exact owner readback can reconcile an
earlier write despite later observed changes. Source withdrawal still applies.
Explicit native article withdrawal is qualified in [knowledge delivery](KNOWLEDGE_DELIVERY.md#explicit-withdrawal--november-5). Automatic corrected-output regeneration remains outside this saved-observation audit.

## UI, API and CLI

Authenticated GET routes under `/v1/dreamer/lineage`: root (after, limit,
watermark, affected), `/detail` (kind, id, revision), `/history` (before), `/event`
(seq). POST `/review` takes target, impact_digest, author, decision, reason;
POST `/observe` has an empty object. Writes require an idempotency key. Pagination
refuses a changed audit watermark rather than combining inconsistent pages.

CLI: `lineage [--after N --limit N --watermark HASH --all]`, `lineage-detail KIND ID
[--revision N]`, `lineage-history [--before N]`, `lineage-event SEQ`,
`lineage-review FILE --request-key KEY`, `observe-lineage --request-key KEY`.
Write commands support `--dry-run`. All surfaces use the same domain functions.

## Bounds, process and recovery

No new child, thread, provider, network request or native writer. Saved metadata
selection: 4,000 evidence rows; 1,000 each record editions/runs/queue items; 128
sources; 64,000 research references. Each selected collection and their combined
serialized representation are capped at 4 MiB; expanded graph is capped at 4 MiB
and 100,000 edges. These are serialized metadata bounds, not an RSS limit. Python
objects, combined checks and intermediate reference lists add transient memory.
Depth 64 and 256 causes per target have explicit unknown/omission notices.
Up to 1,000 most recent reviews resolve current assessments; older events remain
paged history. More extensive graph/audit scope requires a separate bounded design.

Page limit 100, default 40; result ceiling 240 KiB. A large impact may require a
smaller page. Descendant details return at most 100 with total/omitted counts.
Observations admit at most 1,000 affected outputs and 200 KiB per event. Events
use existing transaction/idempotency and aggregate 128 MiB private storage cap
with 8 MiB reserve; no media/corpus copies or new snapshots. Source rollback is
bb6c47c and the retained immutable event/record prefix. This does not qualify
independent-device recovery or complete runtime rollback.

Initial real scope: 2,110 evidence observations, 29 authored editions, four runs,
one queue item, 17 sources. Audit measured 0.064 seconds on this Mac; this is one
bounded measurement. Nine current outputs needed review; one broad prior review
hit the 256-cause limit and correctly remained unknown. No inference of lost work.

Verification covers changed sources through the full hierarchy, immutable prior
editions, shared-cause deduplication, review replay and later invalidation,
restriction-safe historical review, audit pagination/observation replay, context
qualifiers, unchanged-task receipt equivalence, held research claims and continued
owner readback. The 99-case source suite had one new HTTP assertion fail solely
on JSON key order; after correcting it, all nine HTTP cases passed. The other 98
cases and six transport cases passed. This is scoped evidence, not full-board
completion or a claim of ecosystem-wide monitoring.

## Populated board growth repair — November 4

The saved store grew to 2,422 evidence observations, including 1,841 task
observations with 3,019,807 bytes of excerpts. The old metadata projection kept
those task bodies merely to compare equality; combined selected metadata then
exceeded 4 MiB and made the audit unavailable. This was an implementation limit,
not missing source evidence or permission to discard history.

The projection now computes a SHA-256 digest of each eligible task excerpt in
SQLite and carries only that digest through the comparison. Eligibility remains
strictly fewer than 12,000 Unicode characters; a possibly truncated excerpt
cannot establish unchanged whole-task meaning. Exact text differences, including
different Unicode encodings, still trigger review. No source text, record,
review or existing impact-digest contract is rewritten. This is a query-local
function, not a new stored index or migration.

The current 2,470-node graph occupies 1,760,366 serialized bytes. The original
4 MiB stage caps, row/edge limits and visibility checks remain enforced. Coverage
now reports selected metadata bytes, expanded graph bytes and the stage ceiling;
these remain serialized-size measurements rather than process RSS guarantees.
The live audit inspects all saved selections and exposes 10 current outputs
needing review, 28 without observed changes, and one genuinely unknown broad
review. Repairing the reader does not clear that unresolved cause limit.

Regression coverage includes more than 5 MiB of task text within the existing
metadata allowance, read-only native/store preservation, exact unchanged-task
comparison, changed Unicode text, truncated excerpts and unchanged downstream
review semantics. The synthetic fixture is under 12 MiB, temporary and removed
after testing; no native corpus or media copy. Source rollback is `4a85044` plus
the retained immutable event/record prefix. No new process or storage class.


## Exact input admission beyond the overview — November 5

The store reached 4,983 evidence observations. The global overview still has its
4,000-evidence bound, but no longer prevents dispatch solely because unrelated
records fall outside that view. New-work admission, exact detail and attributed
review traverse the selected target's record/run/queue dependencies and all saved
observations of each referenced native identity. Current source pointers and
record heads still determine applicability changes. A later correction outside
the overview therefore still blocks new work until its exact review is recorded.

This read-only traversal admits at most 1,024 metadata rows and 4 MiB, with the
existing depth/cause/graph-byte limits. Missing or oversized dependencies refuse;
there is no silent cap increase or corpus mirror. Detail reports the completeness
of this target separately from its bounded global descendant search. Overview
summaries may still be unknown outside that global selection; use exact detail
for the selected input. No native poll, worker, schema change or source rewrite.

Regression evidence includes over 4,000 unrelated observations, a new selected
input beyond the global bound, later correction, attributed review, withdrawal,
missing input, size refusal and equal impact digests for equivalent complete
selections. A real synopsis's exact closure used six evidence observations,
twelve record editions and three source rows and passed admission. This is a
repair enabling the external-research journey, not full ecosystem correction
qualification. See RESEARCH_EXECUTION.md for the connected real owner delivery.
