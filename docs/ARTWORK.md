# Saved Card artwork in Dreamer

Delivered local read-only gallery; full application remains in progress. Reuse Builder's saved Hell Week artwork and existing
Dreamer design/review/run identities. This is a read-only gallery, not another
image generator or native custody writer. No media copies, restoration, provider
requests or worker resumption are part of this feature.

## Execution review before launch

One selected PNG is the admitted read unit: ≤16 MiB encoded, ≤4 megapixels decoded,
≤4096 per dimension. Source is the registered external owner store; there is no
local fallback/cache. Native controls return pages of six designs for the gallery;
images load lazily. Existing local control storage remains128MiB with8MiB reserve.
Persistent media growth is zero. Browser responses are authenticated and no-store.
Estimated transient encoded read footprint is below64MiB across parent/helper,
plus JSON source parsing and browser decoded images (up to96MiB for six maximum
images). These are bounded payloads and estimated memory, not an RSS guarantee.

Topology: Dreamer's single synchronous request process → one fixed Node helper
→ at most one native `/usr/sbin/diskutil info -plist MOUNT` child. Maximum depth2,
fan-out1 at each level, no shell or generator. Native storage resolver checks
registered volume identity, location and exact content digest. Parent reuses the
existing owner-code/config pins; native source is unchanged. Helper receives
only one validated ≤16KiB reference through stdin, has `UV_THREADPOOL_SIZE=1`,
PATH, HOME and a worker-role marker; no inherited Node loaders/provider secrets.
It calls only `createHellWeekStorage.read`, never access/reserve/put. A bounded
file reader is injected into that owner resolver, preserving its digest checks.

Read timeout30s plus2s termination and2s kill cleanup; native drive probe10s and
external-read15s are inside that window. Parent owns a new process group and
reaps it on success, failure, interruption and overflow. stdout is capped16MiB,
stderr8KiB while reading. PNG header/dimensions, expected bytes and digest are
validated before serving. Unknown native error text is not passed into the UI.
There is no automatic retry. A timeout requires inspecting the same process group
before another attempt; the reader cannot spawn another orchestration instance.

This is display of already-durable owner results. Interruption loses at most one
read (≤16MiB/30s); it does not discard or recompute accepted artwork, consume model
allowance or advance native cursors. Retained source objects and manifests are
unchanged. No full-corpus duration/ETA or backup claim applies. Existing85-Card
Italian run is browsed in pages, never eagerly downloaded as a corpus. Measure
first selected read before broader live browsing; unexpected latency gets a
bounded failure and diagnosis, not an extended timeout or retry loop.

## Use and parity

Overview → Browse saved Card artwork, or Cards → Browse saved artwork → choose
run. Six images/page, previous/next navigation, lazy reads and visible pending/
unavailable states. Open an image’s design to see its prompt, source classifications,
source spans, native model/quality, usage, explicit unknown cost and custody /
replication receipt. Original native artwork is not relabeled as artwork generated
from a later Dreamer edit. A completed exact Dreamer review opens directly from
the native detail; no repeated pin/review journey is required.

The authenticated binary route is GET `/v1/dreamer/native-cards/artwork` with
run_id, ordinal and exact artwork-receipt revision. The existing native design
route returns this metadata; `/designs` accepts a limit of1–12. PNG responses
retain no-store, exact Host/auth and content-type protections. CLI
`native-card-artwork RUN ORDINAL --revision REVISION` verifies the same bytes
and returns a compact JSON receipt without saving a media file. Source design
revisions remain independent of later artwork/registration receipts.

## Qualification and remaining work

188 application tests and6 transport cases passed; the subsequent CLI receipt
case passed with all5 artwork tests. These include the owned-child success,
failure, overflow and timeout/reap proof. Native review regressions remained green.
First real owner read:2,653,294 bytes in0.313s, exact digest and PNG dimensions
verified. Existing native source/worker state was unchanged. Browser Overview →
gallery → original design/receipt displayed saved Italian artwork. At390px,
page width390, dialog356 and image295: no horizontal overflow. Process inspection
found no remaining artwork-reader/diskutil/test children. Screenshots and a
scoped delivery receipt live in sibling outputs/hapa-dreamer.

This original checkpoint delivered artwork discovery and source drill-down.
Subsequent comparison and batch controls are in CARD_COMPARISON.md and
CARD_CONTROLS.md; the searchable gallery extension is below. Paid generation,
independent custody verification and complete DRM-44 acceptance remain separate.
Native receipt claims stay owner-reported; reuse these delivered components.


## Searchable gallery and exact design return — November 5

The artwork run picker now pages through every admitted native run instead of
stopping at its first25. In a run, search all six design fields; filter saved versus
missing artwork receipts, recorded versus unrecorded custody and exact native
state. Traverse native design order forwards or backwards. Native position is
not a date or relevance score. Receipt presence does not prove a file is currently
available, independent custody verification, publication or human acceptance.

Each response inspects up to64 positions until6 results match. The UI shows the
inspected range and remaining positions, including empty intermediate ranges;
Continue gallery search reaches the rest. Unreadable designs remain separately
visible rather than disappearing under a filter. Previous results retains the
same criteria/direction. Open a design to read A–F directly, then Back to gallery
results returns to the same selection. Native missing fields are explicit;
reading does not create a candidate or perform another design review.

Shared reader: `dreamer/gallery.py`. GET `/v1/dreamer/native-cards/gallery` accepts
`run_id`, `q`, `artwork` (empty/saved/pending), `custody` (empty/recorded/not_recorded),
`state`, `order` (forward/reverse), `after`, `limit` (1–6), `watermark`.
CLI `native-card-gallery RUN --query TEXT --artwork saved --order reverse`
uses equivalent arguments (`--query` corresponds to `q`). No action writes.
The continuation binds criteria, direction, page size, native control revision,
source plan/config and registered route. Changed commitments require starting
again. V2 per-Card files are separately observed; this is not a frozen corpus
or model comparison. Use the existing frozen comparison for exact run history.

Limits and amplification are recorded in PROCESS_REVIEW.md. Existing metadata
bounds and external image resolver are reused; no new persistent index, media
cache, generator or native worker is introduced. Five focused gallery cases
cover sparse continuation, reverse ordering, exact receipts, changed selections,
unavailable metadata, response limits, empty runs, no-write history and CLI
parity. Authentication includes the new route. Full application357tests passed
in14.925seconds before live browser qualification.

Live qualification used the existing85-Card Italian run. A reverse search for
Whispers of the Heart crossed an empty64-position range and found the exact
result in the remaining21. The browser opened all six fields, identified the
native missing fields, displayed saved artwork and returned with criteria and
page intact. Width/scroll390px and dialog343px; sampled console empty. API/CLI/
domain results matched and neither native control digest nor Dreamer event head
changed. Twenty warm selected metadata requests measured p95 0.0117s and maximum
0.0127s; images and whole-corpus search are outside that measurement. Proof:
`../outputs/hapa-dreamer/gallery-search-acceptance.json` relative to app root.
Run-picker pagination beyond25 is source-wired; this real owner currently has
six runs, so the live browser does not establish a >25-run catalog qualification.
