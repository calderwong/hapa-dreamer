# Cited research → Second Brain

Status: scoped live delivery verified, November 4, 2026. Native owner:
`hapa_second_brain/protocol_catalog.py`; Dreamer owns the authored dossier and
delivery journal. The existing scoped indexer now accepts explicit research
provenance instead of labeling research as a protocol. No canon promotion.

UI: dossier → Prepare knowledge delivery → inspect exact Markdown → Check →
Apply → Check/readback. API `/v1/dreamer/knowledge/{prepare,advance}` and CLI
`knowledge-{prepare,advance} FILE --request-key KEY` share the implementation.
Prepare accepts record_id, revision, author. Advance accepts run_id and action
`check` or `apply`. Dry-run describes effects and does not invoke the owner.
Startup and preparation perform no native writes. Acknowledged means an exact
owner article and FTS check succeeded at the recorded time, not indefinite freshness.

Every edition has one stable delivery identity, immutable document/manifest,
exact record/source revision references and a pinned owner module/DB identity.
No raw source bodies or media are exported. Existing unmanaged slugs refuse.
Private prepared Markdown, manifests, journals and receipts stay in ignored data.

States distinguish prepared, checking, ready, applying, needs_reconciliation and
acknowledged. An apply receipt alone is not readback. Saved intent without a final
receipt never replays automatically. After its lease expires, a new explicit
check reconciles the owner before another apply. Three total apply attempts,
twelve checks and a fixed 24-hour write deadline survive restarts/new keys.
Checks remain available after the write deadline within their original allowance.
No scheduler or automatic retry exists. Source/configuration/file drift refuses.

Visibility: summaries retain counts, errors, leases and receipts; restricted
source payloads receive a reason and visibility-audit link. Exact local Markdown,
destination, cited source dossier and each attempt are inspectable. A later source
withdrawal stops new delivery and flags the existing run. An explicit owner withdrawal now replaces a previously delivered current article
and search projection with an attributed notice while retaining prior history.
It does not automatically withdraw mirrors or erase private source history. See below.

## Process and durable-work review

One explicit action starts at most one child at depth one, globally admitted by
a saved 30-second lease. Child: current Python with `-E -s -B`, exact hash-pinned
owner CLI and explicit source-root/manifest/DB/mode arguments, no shell. Environment
allows only PATH, no-bytecode and a worker-role sentinel. Worker cannot re-enter
Dreamer dispatch. Owner CLI uses standard library only, no children/network/legacy
build. DB busy timeout 3s, query-progress deadline 15s; parent timeout 20s, terminate
2s then kill/wait 2s, six seconds remaining for parent commit. SIGTERM raises into
owned cleanup; SIGKILL cannot run parent cleanup. Owner internal query timeout is
a separate bound, not a guarantee during OS I/O stalls. Do not reclaim a lease
after an unexpected stall without inspecting exact prior children.

Whole admitted workload: one <=128 KiB dossier, one <=64 KiB manifest, up to three
apply attempts and twelve checks. Successful path is three sequential explicit
actions, maximum reserved 90 seconds; no throughput/ETA claim before measurement.
Claimed lease is not liveness. Local outputs reuse exact files across retries;
up to 1 MiB additional local allocation is admitted under the shared 128 MiB cap
and 8 MiB commit reserve (including SQLite/journal/control files). Receipt shape
is fixed to one document and <=64 KiB, no source payload on stdout.

Second Brain retains one article, one search projection and immutable revision
for this exact document. Estimated selected payload amplification <=512 KiB plus
SQLite/FTS pages and transaction journal; existing native DB is not copied or
globally indexed. Native total DB/FTS transient-byte enforcement remains the
owner's responsibility, not a Dreamer fleet-enforcement claim.

Recovery scope is the selected Dreamer knowledge projection (document, manifest,
article, FTS, immutable history and dispatch receipts) with native source custody
unchanged. Source rollback uses the prior Git commits. Prepared bytes and native
accepted history are retained; complete independent-device runtime restoration
is unqualified. The initial new article has an absent preimage; owner transaction
rollback protects a failed apply. This is not a whole-Second-Brain rollback point.

Tests use the reviewed local owner CLI copied into a disposable synthetic fixture,
not a second live knowledge database. Eight focused integration/lifecycle cases cover exact
readback, replay, two lost acknowledgements, restriction, drift, budget retention
and native conflict. A missing owner CLI explicitly skips qualification. Inspect
process/temp baseline after tests; stop and inspect before retrying stalls.


## Observed qualification

One actual Graphify research dossier (10,232 UTF-8 bytes, ten cited claims) was
prepared, inspected, checked, applied and read back using the real dashboard.
Second Brain returned an exact matching research article and FTS projection.
Check/apply/readback measured 0.207/0.140/0.122 seconds on this Mac; this is a
single-document observation, not a throughput promise for a growing corpus.
One write attempt and two checks are retained. Canon and the original gap remain
unchanged. Source owner extension: Second Brain commit 0765985.

The complete initial Dreamer suite ran 88 cases with one obsolete context wording
assertion failing; its updated assertion and all eight HTTP cases then passed.
Six transport cases and ten owner catalog cases passed. Two further focused tests
cover exact child configuration/timeout cleanup and concurrent lease refusal.
Lost-acknowledgement tests raise at the post-owner/pre-local-receipt seam twice;
they prove journal reconciliation, not an actual OS kill of the delivery parent.
All real owner CLI fixture children exited and temporary fixture roots were removed.
Independent restore and general full-cycle acceptance remain open. The later
withdrawal qualification below supersedes the original retraction gap.


## Explicit withdrawal — November 5

Dreaming run history → **Prepare withdrawal of delivered research** remains
available when the original cited source is restricted. Supply attribution and a
reason without restricted text; inspect the notice, check the owner, explicitly
apply, then check again. Only separate exact readback establishes acknowledgement.
The original delivery stays a historical receipt and links to its withdrawal.

API `/v1/dreamer/knowledge/withdrawal/{prepare,advance}` and CLI
`knowledge-withdrawal-{prepare,advance} FILE --request-key KEY` use the same
journal. Prepare accepts `delivery_run`, `author`, `reason`; advance accepts
`run_id` and `action` (`check` or `apply`). CLI dry-run has no owner effects.
Separate `knowledge-withdrawal-owner.json` pins the native
`research_withdrawal.py` module and the original database identity; ordinary
knowledge delivery configuration and frozen packets are unchanged.

Second Brain compares the exact original article, source binding and retained
revision. One transaction replaces its current article/FTS with the notice and
appends one immutable notice revision. Old research remains owner-held history;
this is not erasure. The changed manager prevents the ordinary indexer from
silently republishing the original packet. Changed revisions/destinations and
conflicting withdrawal decisions refuse. No automatic reinstatement exists.

The existing bounded child, three total writes, twelve checks and fixed 24-hour
write deadline apply. The request and notice are each at most 8 KiB, admitted
inside Dreamer's shared storage reservation. No media, corpus copy, schema
migration, worker resumption or restoration is introduced. Whole-owner aggregate
quota qualification remains open.

Qualification: 351 complete Dreamer tests passed in 13.971 seconds, including four
withdrawal integration cases; four focused native tests passed. Cases cover
restricted sources, exact revision/database conflicts, transaction rollback,
identical replay and two lost acknowledgements after owner execution. These are
injected interruption seams, not a claim of every operating-system failure.
The actual browser completed prepare → check → apply → independent readback on
an isolated synthetic owner: one write, two checks, two retained history revisions,
and original prose absent from current full-text search. Narrow layout stayed
within 390px; sampled console warnings/errors were empty. The fixture was stopped
and removed. No real research dossier was withdrawn to manufacture acceptance.
