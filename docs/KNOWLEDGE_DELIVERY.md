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
withdrawal stops new delivery and flags the existing run. Retraction of a previously
delivered native article is not implemented; its original private projection and
receipt remain at the native owner. Do not claim fleet-wide withdrawal enforcement.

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
Native retraction, independent restore and general full-cycle acceptance remain open.
