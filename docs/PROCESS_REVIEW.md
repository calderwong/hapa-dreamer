# Process boundary and durability review

## November 8 acquisition backlog continuation

Existing managed server → one media control CLI → existing launchd revision owner
→ sequential native Photos/index children. No new launcher, worker, timer, thread,
GUI window, per-item service or retry policy. Coordinator commits one typed action
per driver tick; one active native batch, released before the next. Pause/Cancel
use existing exact-child stop ownership. Failed/ambiguous work stops continuation;
old native cycles and consumed attempts remain unchanged. Native configuration,
external volume identity, lifetime original budget and resource limits still gate
each request. PhotoKit anchor repair 7048c21 is reused, not reimplemented.

The frozen journal membership is capped at 200 KiB (oversize refuses the complete
plan rather than truncating it), one immutable local plan plus compact batch
receipts under the existing 128 MiB aggregate control allocation, including DB,
rollback journal, packet and commit reserves. At the current roughly 3,500-item
backlog the UUID plan is roughly 150 KiB and about 440 batches are needed. Runtime
depends on originals/download/index work and is not yet measured; no invented ETA
or task deadline. Native original/control/index caps are shared and unchanged;
reaching them holds work, with no SSD fallback or quota increase. No original
payload is copied into Dreamer. The existing source commit and immutable state
prefix retain recovery; no corpus snapshot is created by this change.

Targeted synthetic tests cover whole membership, failed-item retention, two
nonoverlapping batches, lost parent acknowledgement, pause, native source changes
and release-before-next. Existing owner tests supply original/catalog/index
verification and worker cleanup; they are not rerun without relevant changes.

November 4 native capture update: [CAPTURE.md](CAPTURE.md) records the repaired
owner boundary, read-only UI/API/CLI, bounded queries, source rollback points and
128-case cleanup evidence. No new dispatch/process path or private native write.

Source scope: `dreamer/server.py`, CLI entry and `tests/test_http.py`. App: one Python process, one request at a time, no spawned process, thread, timer, model load or worker. HTTP accepted sockets time out after five seconds; SQLite native readers have two-second SQL/one-second lock bounds and Dreamer operations a five-second SQL/two-second lock bound. Input/control record ceiling 256 KiB. Explicit refresh admits at most 16 sources and chunks evidence into 12-record transactions, preserving accepted batches before publishing a source watermark. JSON adapter ceiling 16 MiB/source; Markdown 1 MiB; no media or full native DB copy.

Test harness: one parent unittest process → at most one exact Python server child, depth one, no shell. Explicit executable and argument list, environment limited to PATH, bytecode disable and `HAPA_DREAMER_ROLE=test-server`. Server role cannot orchestrate tests. Parent owns Popen in try/cleanup; readiness five seconds, request three seconds, terminate/wait three seconds then kill/wait two. No automatic launch retry. Temporary scope is one `hapa-dreamer-http-*` directory; cleanup confirms child exit and closed port, then removes only that fixture scope.

New store/source operations do not launch owners. Server lifetime is explicit foreground process ownership, not an execution lease for a corpus worker. Startup validates an existing initialized store and token; initialization is a separate command. No static/UI GET mutates the store. Session state is bounded in process memory (32 sessions, 30-minute expiry).

Bounded control storage: 128 MiB aggregate, 8 MiB commit reserve and an upper
112 MiB database ceiling. The actual per-transaction database ceiling is lower
when existing control files, a complete original-page rollback journal and the
2 MiB prepared-file allowance consume the aggregate. All runtime directories,
files, WAL/SHM, logs, checkpoints and abandoned packets count. Writer admission
is serialized by SQLite; redirected directories/special files refuse. Cache
spill is disabled and temporary SQL data stays in memory. See the current
[storage admission contract](OVERVIEW.md#space-for-the-next-operation).
No media cache, originals, weights, cleanup or independent backup is introduced.
Independent-device recovery remains unqualified; restoration work stays deferred.

Expected first scope: ten registered adapters, up to 800 dated repository observations, selected owner boards, two compact media status files, one metrics projection, one source document and Ledger metadata. The two largest saved source JSON files are approximately 9 MiB each, read sequentially; peak Python parse memory is estimated below 256 MiB, not an RSS enforcement claim. Actual elapsed time and saved bytes will be measured on first refresh. No scale beyond these bounds is admitted by this review.

Launcher review: `scripts/launch.py` uses two bounded loopback requests (two seconds each, 4/16 KiB response limits) to confirm owner plus authentication against this exact store. On connection refusal only, it serves in the same process. An unknown listener, timeout or failed authentication refuses without killing/retrying. No shell, subprocess, thread, daemon or browser-opening child exists. Control-C owns foreground shutdown. The Desktop command uses `exec` to replace its shell with this reviewed launcher. Existing-owner reuse was observed on November 4; cold launch remains covered by the same server and bounded HTTP lifecycle harness, not a separately claimed Desktop double-click test.

The earlier repository baseline check used three serial read-only Git subprocesses from an inline Python evaluator. Each had explicit arguments/environment and a three-second bound, but that invocation did not follow the file-based-harness rule. It completed with no descendant left running. Do not reuse that invocation shape; subsequent process proofs use the reviewed file-based harness.

Browser transport contract harness: `node tests/test_transport.cjs` evaluates the exact static transport in one Node VM with synthetic fetch replies. Zero subprocesses, threads, network requests or files written. It verifies replay/no-replay and coalescing boundaries without touching the browser or native sources. Direct auth-policy unittest constructs a handler with fixture headers/session deadlines; no socket is opened. Existing HTTP/lifecycle tests remain the real bounded server proof.

Exact-source/history readers: no new process or worker path. Per request: one registered document ≤1 MiB, one declared JSON/board source ≤16 MiB (media ≤256 KiB), or a bounded native query. Response text pages ≤12,000 Unicode code points; unit/member/edition pages ≤50/32/50 rows. No whole-corpus scan/copy or media open. Existing sequential test harness was reused; 31 Python scenarios passed, six transport cases passed, children reaped, fixture roots removed and intentional listener preserved/replaced through its exact owned handle.

Library reader: same single process, no new child/thread path. Eleven sources are now registered. The native catalog has 2,587 entries in 430 batches; discovery requests inspect at most 200 entries and return at most 20. No full catalog is copied. Native result records are SQL-size-filtered to 128 KiB before fetch; input packets retain native 100,000/120,000-byte ceilings and exact registered directories. Per-request transient caching is bounded to 200 packets (24 MB input), within the earlier estimated parse envelope. Only explicit bounded citations enter the existing 128 MiB private store. Semantic whole editions above the earlier 16 MiB boundary remain outside this adapter. Configuration migration adds the exact reviewed source to the exact prior configuration, atomically, and refuses unknown variants.

Truth projection and reviews add no process path or schema migration. Reads use bounded existing control-store records; exact limits are in `TRUTH.md`. New writes append only ordinary versioned Dreamer records/events under the same admission limit. Current verification used the reviewed HTTP child and sequential interruption children. A denied local-port bind in ordinary test execution created no child; its temporary directory was removed before the HTTP-only permissioned run. No retry after a stalled child was attempted.

Intentions/history comparisons reuse the same record transaction, request ceiling,
aggregate storage admission and immutable editions. No schema migration, native
write, process, thread, provider call or new corpus is introduced. At most 16 goal
editions and 80 cited claims are admitted per comparison, within the existing
256 KiB envelope; lineage keeps the existing 1,024-record traversal ceiling.
The pre-change recovery point is source commit 812008b plus the existing retained
record/event prefix; new records append without rewriting earlier editions.
Current-context grounding/Agent Start/app standards/storage/durability and process
rules were freshly read for this slice; no awareness-ledger persistence is claimed.

Board diagnostics/proposals add no process, thread, network dispatch or native
write. Each read consumes one saved board with at most 3,000 tasks, returning at
most 100; current selected boards total 270 tasks. Native preflight sequentially
verifies the original prefix and inspects one current event log, each at most
16 MiB. No new event log or full native history is mirrored. Proposal bodies use
the existing 256 KiB limit and 128 MiB aggregate admission. Source recovery is
commit 72b9f66 plus retained immutable record/event prefixes. Board projection v3
has a separate projection watermark, so unchanged native bytes can receive the
corrected projection without rewriting old evidence. Legacy citations retain the
legacy replay recipe. The comparison harness is one Node process, no children,
reads only existing configured boards, compares compact field selections with
the native owner's projector, and writes no native store.

Visibility telemetry adds no process, thread, provider call, schedule or native
write. Recovery point is f821fc0 plus the existing immutable control history.
Current context grounding, standards, storage and durable-work requirements were
freshly read. The semantic-reader experiment remains an undeployed private draft;
its blanket parent suppression is not active app behavior. Visibility reads inspect
at most 4,000 saved evidence rows and 1,000 each record editions/queue items/runs;
coverage gaps are explicit. Metadata response/event ceiling is 240 KiB under the
existing 128 MiB aggregate allocation. No withheld payload is copied into telemetry.
Native Library impact audits inspect at most 200 catalog entries per explicit
advance, with the existing two-second query/deadline and packet caps. They freeze
catalog watermark and policy hash, commit each cursor with its metadata event,
retain completed pages across restart, refuse changed policy, and replay request
keys before new reads. At most 200 pages per census; no automatic worker. Current
catalog forecast: 2,587 entries, at least 13 advances, approximately 3–30 seconds
of native reads depending on packet overlap; measure the actual pass. This is a
read-only metadata census, not capture, inference, migration or backup. The existing
owned-child HTTP and interruption fixtures are reused for final qualification.

Native semantic hierarchy adds no process/thread/worker/native write. Pre-change
recovery is source 94ad54b plus the retained control/event prefix. Hapa app standards
were freshly read at pickup; shared grounding/storage/durability remain retained in
this context. SQLite may parse one existing semantic edition up to 64 MiB internally;
only selected fields cross into Python, never the whole edition or a new disk copy.
The actual latest edition is about 37.8 MB, 7,477 Chapters, 44,704 Topics, 14 Bodies,
4 Libraries. Edition pages return at most five metadata rows; discovery returns 20
nodes from at most 200 query candidates; detail pages return 20 members/parents.
Current owner flags map through the inspected volume_sources contract: Ornith
result IDs belong to this Ledger, Luna numeric IDs belong to a separate owner DB.
Only exact copies of flagged labels/summaries are replaced with explicit notices;
parents are not suppressed by linked membership. Original text remains owner-held.
At most 100 flag records are read transiently for exact comparison, without logging
or retaining their sensitive payload. Safe summary pins use existing 12,000-character
and aggregate control-store limits; changing only a linked flag does not invalidate
an unchanged safe parent citation.

Coverage resolves at most 100,000 structural nodes/reading units, at most 8 MiB of
projected membership metadata per level and a 2 MiB key selection, then counts a
union of exact message revision IDs in native SQLite. Existing two-second query
budget applies; oversized/slow scope refuses without partial counts or writes.
Actual latest edition/list/detail measured 0.594 s and peak RSS 96,288,768 bytes;
Build and operate coverage measured 1.079 s, peak RSS 120,766,464 bytes (this Mac,
Python 3.9). That single selected Library has 91,948 unique message revisions,
7,574 reading units and 134,878 placements. These are saved-edition membership
counts, not latest-corpus coverage or independent factual acceptance. Query timing
is per selected request; no whole-history generation or native worker is admitted.

Story/research batch: no new processes, native dispatch or source writes. Existing
owned HTTP and interruption harnesses are unchanged. Prior server PID 13042 was
verified by command/cwd, stopped with SIGINT, reaped (session 94704) and port 8824
closed before the replacement launcher. New metadata fits the existing 128 MiB
aggregate private-store ceiling; graph requests are bounded to 64 nodes/128 edges
and reuse exact evidence/record/run identities. Recovery is source 73352f9 and
retained event prefix; no corpus/media copies or new snapshots are created.

Final story source server: prior PID 17225/session 14152 was verified, stopped and
reaped; port closed. Final foreground session 13320/PID 18055 serves this batch.
The existing test harness reaped its owned children and no hapa-dreamer-* test
temporary paths remained. App metadata/event revisions remain below the shared
private-store cap. Native source pipelines were not invoked.

Research execution design: app still has no subprocess/thread/provider launch.
One brief freezes at most three pass plans, ≤64 source references, registered
source configuration digests, a ≤24-hour planning budget and absolute deadline.
A named agent/operator claims one 3–300-second lease at a time; full admission
windows are charged without refunds and include a two-second commit reserve.
Maximum three attempts and six bounded checkpoints per pass. Accepted results,
pass status, event and response receipt commit in one local transaction. Estimated
real selected workload: three source-reading/challenge passes at 30–180 seconds
each plus ≤15 seconds admission/finalization overhead (unmeasured agent estimate,
not throughput evidence). The first actual run will use ≤900 total admitted
seconds, with measured elapsed recorded per result. Unknown host-chat cost is
outside the zero additional provider-dispatch measurement. No native worker,
media, atlas copy or scheduled research is admitted. Existing 128 MiB metadata
cap and source 7370474/event-prefix recovery apply; no new full snapshots.

New interruption fixture: file-based unittest orchestrator → exact
`sys.executable -B tests/research_interrupt_worker.py DATA JOB_JSON`, two sequential
children, concurrency one, depth one, no automatic retries. Worker role is required;
orchestrator refuses worker-role entry. Environment allowlist PATH,
PYTHONDONTWRITEBYTECODE and HAPA_DREAMER_ROLE only; no shell/preload inheritance.
Worker commits one pass then exits 73 before acknowledgement; no child creation.
Parent owns each Popen in try/finally, waits five seconds, then terminate/wait two
seconds, kill/wait two seconds if needed. Explicit children are reaped before the
next fixture. Synthetic job files live inside the existing test temporary root,
removed by fixture teardown. This is statically reviewed; execution must prove
both interruptions preserve accepted outputs and charged windows and all child
handles/temp paths return to baseline. Stop and inspect any unexpected timeout.

Research qualification: two post-commit fixture exits preserved accepted results
and charged windows; no matching descendants or hapa-dreamer temporary roots
remained after the bounded suite. Actual Graphify work inspected five registered
files (180,179 bytes) without importing or running their native code. Three
accepted passes measured 20.779/28.541/35.581 seconds, below the initial conservative
30–180-second estimate except faster orientation; 720 seconds were reserved.
The new process path has measured cleanup proof; future larger research inputs
require new workload admission. App docs/metadata remain inside declared caps.
Fresh context epoch: November 4 research execution continuation; shared grounding,
Agent Start, HAPA_PROTOCOL_STANDARDS and canonical storage/durable protocols were
read again before this batch. Root instance, no alternate identity.

Knowledge delivery adds one explicit owner CLI child. The complete bounded process,
storage, timeout, recovery and visibility review is in [KNOWLEDGE_DELIVERY.md](KNOWLEDGE_DELIVERY.md).
Source recovery baseline: Dreamer 726fbb1 and Second Brain d5ffaf5; native originals
remain unchanged. This route is independent of paused capture/media dispatch.

Observed lineage adds no process path or native write. Its metadata/response/event
ceilings, current scope, replay and retained recovery boundaries are declared in
[LINEAGE.md](LINEAGE.md). Fresh shared grounding, Agent Start, app standards,
storage placement and durable/process protocols were read in this context.

Board proposal delivery uses the reviewed single-child route and shared owner
lease/journal in BOARD_DELIVERY.md. Native append paths share a cooperative lock;
no older Overwatch listener was observed at installation. All fixture children
exited and temporary roots returned to baseline. Actual explicit UI apply and
fresh readback preserved one event and existing unrelated task fields.

Unified discovery adds no process, native write or schema migration. Recovery
point b8c362e and retained immutable history remain shared. DISCOVERY.md declares
row/byte/time limits, saved-view transactions and private storage bounds. Existing
HTTP and sequential interruption harnesses returned children and temporary roots
to baseline; full suite114 cases passed. Source preview follow-up passed all eight
discovery cases. Prior foreground PID41648/session52020 and PID45138/session46071
were identity-verified, terminated, reaped143 and their port closed before the
current PID45563/session52818. No unrelated workers were changed.

Narrative curation adds no process path, native write, schema migration or model
call. It reuses immutable records and transactional review events within the
128 MiB private allocation. Source recovery c4b21a2 plus retained event prefixes;
full bounds and selected workload are in NARRATIVE.md. The reviewed existing
server/recovery harness returned to its process baseline after 123 passing cases
(4.627 s). Nine narrative cases passed after exact member input validation; six
transport cases passed. A newly added test initially misplaced withdrawal checks
into another test; moving them back restored the intended coverage. No runtime
or native data failure resulted. The prior suite result was unavailable after
output truncation; this recorded run followed confirmed process cleanup.

## Native capture preview — November 4

Static-reviewed process path: explicit UI/API/CLI preview → one Python native
Ledger CLI → read-only bulk.plan. No native capture, worker, model, schedule,
thread or descendant. Maximum fan-out one/depth one per synchronous request;
no retries. Exact executable is the running Python; arguments are fixed to
`-E -s -B -m turn_ledger bulk-plan --dry-run --preserve-pause` with the registered
state/source and a fixed Dreamer preview actor. Cwd is the registered native
owner; environment contains only PATH, no-bytecode and a worker-role marker.
A worker cannot enter the dispatcher. All native package Python files (maximum
512 /16 MiB) are hash-pinned, as are database path/device/inode. Recheck after
the observation; changed owner rejects the result.

Parent owns Popen in try/finally, closes both pipes, and waits on every child.
Selector reads enforce 64 KiB combined stdout/stderr, 20 seconds including exit,
then at most two seconds TERM and two seconds KILL cleanup. SIGTERM/KeyboardInterrupt
unwind through cleanup. This path does not spawn a shell. Native bulk-plan's
reviewed read path does not spawn children; unrelated owner commands are absent
from the argument builder. Unknown CLI error text never enters preview history.

File-based proof: tests/test_capture_plan.py and capture_preview_fixture.py.
Fake owner has zero descendants; five sequential cases exercise success, pause,
private error, timeout and output overflow. Direct process handles must be reaped,
pipes closed and PIDs absent; temporary fixture roots clean up after each case.
One existing HTTP fixture child is used for API verification separately.

Workload is metadata for the native planner's registered Codex file inventory,
maximum 100,000 files, not a corpus import or content hash scan. A timeout saves
an explicit failed observation; no automatic rescan or reset. One read-only
inventory is the replay unit. Lost acknowledgment of the atomic Dreamer save
returns the same dated receipt with its request key and performs no second scan.
Interruption before local commit may lose that cheap read-only observation; it
cannot lose native capture progress. New preview keys intentionally observe growth.
Private preview records share Dreamer's existing 128 MiB allocation and reserve;
no new cache, source snapshot or media copy. Runtime config and history remain
ignored. Source rollback baseline: 27c29ab; prior immutable event prefixes remain.
This does not qualify live ingestion/recovery/publication, which remain open.

Verification: 137 application tests passed in 5.479 seconds, including actual
owned-child success, native pause/error, timeout and overflow cleanup, durable
replay, owner drift and authenticated HTTP failure readback. Six transport
contract cases passed. Matching fixture processes and temporary roots returned
to baseline. Initial restricted HTTP bind failed before child launch; the
separate allowed loopback check and final suite passed. No native capture test
or worker was started. Live owner preview returned in 0.429 seconds: 243 files,
2,266,788,225 captured bytes, zero prior cursor bytes. This is a dated metadata
observation, not a throughput estimate for ingest or a complete recovery proof.

Publication boundary follow-up: native25c5acc changes no spawn graph, schema or
private state. Synthetic stage holds 3,040,838 bytes of source/test/static Unicode data and install receipts;
47 targeted native tests execute in-process with temporary SQLite fixtures.
Initial three errors were missing static Unicode fixture data, not failed native
execution; the complete corrected targeted set passed2.368s. The native installer
verified all seven before/after hashes and wrote source/docs/tests only. App's
new publication telemetry has no process boundary; 11 capture/preview tests
passed0.823s including the prior owned-child cleanup proof. App rollbackc5be2f6;
native rollback0857217. No production data backup, cleanup, worker resumption or
hard-deadline/full-corpus acceptance is claimed.


Rollback visibility extension: no new process, thread or worker in the app.
Recovery metadata is read in a consistent bounded read-only SQLite transaction,
with exact source/device checks, no symlink redirection, a 16 KiB scope limit,
32 KiB response ceiling and ten recent attempts plus an explicit omitted count.
The native backup executor was separately scoped and completed; it is not launched
by any dashboard route. Twelve targeted capture/preview tests pass in0.819s;
JavaScript syntax check passes. Existing fixture child handles are reaped and
fixture temporary roots removed. Native a4e960f completed full candidate byte
verification, while full-owner restore qualification remains open. App source
rollback baseline dde4058; native baseline25c5acc. Preview registration was
explicitly repinned after checking all four installed source/doc/test hashes;
the old/new code digests are retained in the Dreamer append-only event history.

## Native capture execution — November5

`capture_execution.Execution` reuses the existing event-loop owner's pipe polling,
signal escalation, process-group cleanup and reaping. Server dispatch excludes
simultaneous artwork/capture children. The fixed child is Python `-E -s -B` plus
`scripts/capture_execute.py`, in the pinned Ledger root; explicit environment is
PATH, PYTHONDONTWRITEBYTECODE and HAPA_DREAMER_ROLE=capture-execution. No shell,
worker children, threads, model calls, schedules or automatic retry. UI/API/CLI
share server-owned execution. The helper inherits only its lifetime-lock file
handle, so a parent crash cannot permit another capture while that helper lives.
It also checks parent identity, deadline and native enabled control per batch.

Explicit windows30–1800seconds, at most32 windows per frozen capture. Native time
budget leaves5seconds for output/cleanup; parent deadline escalates TERM2s/KILL2s.
Output is capped64KiB and only typed owner receipts/errors enter history. Stop
retains native commits; ambiguous exit requires exact native readback after both
lifetime and bulk locks are free. Two windows with no committed advancement stop
continuation. Repeated readback does not consume another attempt or reset growth.
The native plan uses the preview source-set identity, at most16MiB extra growth
and a stable native key; its actual sizes/fingerprint freeze at admission. Replay reuses
that exact scope; changes require a new preview, never moving the current target.

Storage: Dreamer retains existing128MiB control budget, no raw conversations.
Native state uses its existing location,128GiB aggregate and12GiB per-run growth,
including DB/WAL/SHM/logs;4GiB transaction reserve. The importer enforces page
ceilings for its writer and bounds records/bytes; unrelated producers are not
retrofitted. Existing single rollback candidate remains; no new clone, restoration
or media copy is part of this path. Reading publication is deferred; new indexed
messages are searchable independently. Historical paused schedules remain paused.

Whole-scope forecast: last observed Codex delta≈2.27GB across243 files, versus
≈70.9GB existing owner state. Capture+projection allowance is12GiB including4GiB
reserve. Full throughput is unmeasured after these fixes; windows commit chunks
and revise the forecast from actual advancement. A complete one-window run is
not assumed. Prefix verification is cooperative and may reread a file prefix on
resume; source records are never copied to per-window stores. Native tests cover
two interruption seams; application and real-owner integration evidence follows
in CAPTURE.md. Restoration work remains explicitly deferred.

Knowledge withdrawal reuses the reviewed knowledge child/journal path: one exact
Python owner module, no shell/network/children,20s command +2s terminate/+2s kill
inside30s saved lease. Three applies/twelve checks/fixed24h admission survive
interruptions. A withdrawal bypasses only source-content readability/currentness;
exact parent commitments, owner identity, fresh check, prepared hashes and quotas
still apply. The owner changes one existing article/FTS projection and appends one
notice; old immutable history remains, and old ordinary sync refuses its changed
manager. Prepared request+notice under16KiB share Dreamer's existing128MiB local
cap,2MiB prepared reservation and8MiB commit reserve. No native corpus copy or
media access. Full native DB quota enforcement remains a separate open gap.
Synthetic fixtures use the existing one-child test route and retain cleanup;
owner code rollback is Git, prior article is already native immutable history.
No live withdrawal, restoration, worker resumption or deletion is qualification.


## Gallery discovery — native metadata only

The gallery search starts no process and writes no store. One request reads one
native control file (<=16 MiB), one v1 source plan (<=16 MiB) or v2 storage config
(<=16 KiB), and inspects at most64 designs until at most6 match. V2 per-Card JSON
is <=256 KiB and processed sequentially, at most16 MiB encoded per request.
Selected design/provenance remains <=128 KiB; response <=240 KiB. No persistent
index, image copy, cache or corpus scan is added. JSON object expansion is runtime
memory, not an RSS guarantee; existing file-read limits apply. Gallery images
reuse the existing six-lazy-image external resolver and its owned-child bounds.

Continuation advances by inspected native ordinal, including unavailable cards,
without replaying the prior range. Query, filters, direction, page size, source
route, control and plan/config revision bind the watermark; a change refuses.
V2 Card files are independently read observations, not an immutable corpus
snapshot. The frozen model comparison remains the exact historical mechanism.
Repeated metadata reads are passive and consume no model/native allocation.
# Synthetic comparison browser harness — November 5

`tests/comparison_browser_fixture.py` runs one foreground single-thread HTTP
server, no descendants; existing native invocation is replaced only inside the
isolated fixture process with a refusal, and artwork bytes come from four tiny
deterministic test PNGs. No credential/profile/media copying or provider request.
Startup seeds two designs and one parent; the browser creates one child, an
explicit fixture command attaches two outputs once, then the browser saves one
review. Expected interactive duration5–20minutes; hard expiry1800seconds, HTTP
socket timeout5seconds. The separate readback uses5second requests, no retries
or subprocess. Each synthetic receipt attachment uses the existing atomic store
mutation and owner report projection; prior receipts/manifests are checked.
Whole test scope≤16MiB including DB/journals, four≤64KiB PNGs and controls;
measured footprint is recorded in comparison-browser-acceptance.json. Signal,
expiry or ordinary exit closes the server and owned temporary directory. This
is disposable synthetic acceptance, not restoration or real owner execution.

## Durable task authorization — 2026-11-08

Reuse the existing authorization for the same task. When permission is
actually needed, request a durable session/project grant or narrow reusable
command prefix, bundle related access, and keep executable/helper paths stable.
Do not ask again for each poll, batch, restart or context continuation. Preserve
the grant's confirmed scope/duration and original authorization in the existing
handoff without secrets. New scope, revocation, actual expiry and mandatory
action-time controls remain distinct reasons to ask; explain the exact reason.
Do not claim persistence that the platform has not confirmed or weaken controls
to suppress prompts. See Hapa Protocol Standards, **Durable task authorization —
2026-11-08**. This adds no new approval gate or recurring audit.
# November 8 — one-service automatic continuation

The cycle driver uses the existing HTTP server event loop, with no additional
threads/processes/windows. Explicit Start enables one existing cycle; one tick
invokes one existing coordinator continuation. Maximum native fan-out and child
cleanup remain those of capture/media owners (one owned request, release before
next media window). No GUI invocation or new scheduler. Five-second minimum
admission spacing, fifteen-second native observation spacing; no catch-up ticks.
No retry on an exception, native hold, stop, or repeated non-running response.
Agent waits do no mutations until inputs/results change. Parent pauses disable
the driver before child stop, and survive service replacement.

Scope is the saved twelve-stage manifest and source watermarks. The driver adds
no original-media processing capacity or permissions. Existing measured still
metadata windows take about 100–140 seconds per 49–65k identities; automatic
coordination removes manual transitions but does not imply acquisition/index
throughput. Those stages retain their separate open implementation work.

Storage: one compact current driver row per cycle plus existing bounded action
journal under Dreamer's shared 128 MiB control allocation, 112 MiB DB ceiling,
8 MiB commit and 2 MiB delivery reserves. No media or full input copies. Native
output/cursor commits precede coordinator acceptance; driver intent precedes
the call. Ambiguous calls retain the original native intent. Two interruptions
at driver-result commit reuse coordinator results without duplicate output.

Six targeted tests passed: passive startup, quiet agent wait and wake-to-output,
parent pause/restart, error without retry, two lost result commits, one existing
real fixture capture handle with exit on pause, and frozen media window release/
continuation to its honest metadata boundary. Synthetic native media fixture;
not a claim of full-dream completion. No broad locked-suite rerun.

## Media reading handoff and checker cleanup — November 8

The edition reader and complete-batch attachment add no processes. They read the
registered native catalog only, at most48 observations/96,000 bytes per page,
one native detail at a time. A batch retains at most64 compact citations and
192KiB of excerpt bytes before admission. Native page payloads are discarded as
pages advance; no image, video, whole-catalog or per-stage input copies. Citations,
input locators, DB journal and events remain under the existing aggregate128MiB
control allocation and transaction reserves. The native catalog/originals retain
ownership. A local development reading export is limited to1MiB.

Live use exposed the five-second Dreamer DB transaction budget during source
reading. The repair reads source pages before opening the short write transaction,
then atomically saves citations and the existing input batch. No timeout was
raised. Interrupted attachment rolls back; repeated batch/stage admission reuses
saved inputs. Three focused fixture tests cover pagination/review drift, atomic
rollback/reuse/author pickup, and oversized-batch refusal. Live attachment of all
236 observations succeeded after this repair.

The existing node-status topology remains one supervised probe with sequential,
joined Git/GitHub children, exact executables/environment and no GUI launch.
A normally exited/reaped probe no longer receives unnecessary group signals.
Abnormal exit still triggers bounded group cleanup; denied cleanup retains its
handle and stops that poller rather than repeatedly signaling or launching more
workers. Two focused lifecycle tests cover these paths; the existing node-status
suite passed. Both necessary web-service replacements exited their exact managed
handles cleanly before launch. Native Photos work remained under its own existing
owner. No Terminal/browser windows were created.

November 8 cultivation continuation: coverage is a read-only join over existing
bounded acquisition plans, compact checkpoints and exact stage output editions.
All checkpoint rows contribute to totals; only 40 (maximum100) rows return per
page. No new durable corpus, schema, worker, process or model path. Selecting a
previous input adds one small active ID/event under existing control admission;
immutable input and output histories remain. The UI adds one sequential15-second
read chain that stops when its detail closes/replaces, never launches work or
opens a window. Whole batch attachment retains the existing64-page/192KiB limits.
The three focused coverage tests use synthetic temporary catalogs with no
children/sockets and clean their fixtures. Source rollback is4472a94 plus retained
record/event history. No originals or source analysis are copied.
