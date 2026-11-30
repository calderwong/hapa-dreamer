# Exact source reading and native history

Dreamer expands only registered sources and exact saved evidence identities. File readers verify the saved source digest before returning more context. Board expansion may verify the exact saved append-only byte prefix after later events arrive; it never substitutes current task state for an old citation. Changed/replaced files refuse exact expansion while the saved bounded observation remains available. Registered paths cannot be supplied by the browser.

Text pages use Unicode code-point offsets, at most 12,000 characters per request. Document ceiling remains 1 MiB; JSON/board ceiling 16 MiB. Native SQL is query-only with the existing two-second bound. Full media is neither opened nor copied. Only the declared projection fields of media and audit JSON are exposed, avoiding unrelated control/configuration fields. All returned source text is inert display data.

Native Ledger messages retain source roles, actor/model uncertainty, source time, placement and branch context. A pinned passage is checked against the owner before expansion. Native reading editions and T/E units remain distinct from Dreamer authored Chapter/Book/Volume collections. Counts of indexed revisions, reading placements, Turn candidates and execution segments remain separate. Paging resolves `latest` once and carries the exact edition thereafter. Loading a view performs no capture, import, enrichment, model call or source write.

These readers use the existing private index; opening them does not renew completed/paused capture or enrichment. Explicit capture uses the qualified native route in [CAPTURE.md](CAPTURE.md), not the Turn Miner skill’s legacy blanket-import command. Source families outside the selected Ledger are explicit acquisition/adapter gaps, not zero-count proof of absence.

The coverage inventory joins the reviewed known-family route catalog to saved native statistics. It reports capture time/account completeness as unknown when the adapter has no corresponding receipt, preserves stale observations, and makes missing Dreamer readers visible. It never interprets a documented importer as a running or authorized capture process.

## Selected adapter qualification — November 5

DRM-46 qualifies the existing selected owner routes, not every potential source
in the ecosystem. The three adopted Truth inputs are Repository Observatory,
Productivity Metrics and Honest Discovery. They retain their original scope,
timestamps and counting definitions. Four selected Overwatch boards retain
event watermarks and exact historical prefixes; Ledger reads retain native
message IDs, roles, attribution and placement. Native media qualification is in
[MEDIA.md](MEDIA.md), including frozen membership and unchanged expired controls.

Snapshot schema changes now return `source_schema_changed`, retain the last good
watermark and evidence IDs, and mark that source stale (unavailable if no prior
snapshot). Other selected sources can continue. A later valid correction may
publish a new snapshot without replacing historical evidence. This repairs a
case where malformed native JSON raised an uncaught exception or became an
apparently empty valid view. JSON root/consumed-field types and unique native
repository IDs are checked; equal display names remain distinct exact roots.

Structured evidence exceeding the existing 12,000-character projection boundary
returns `source_limit` before any snapshot is published. It is never sliced into
invalid JSON. Plain-text excerpts retain their existing paging/truncation rules.
Exact expansion verifies the pinned digest before interpreting changed JSON;
malformed replacements therefore cannot become the saved observation. Missing
media observation time remains null rather than the string “None”. No native
data is repaired, rewritten or migrated by these checks.

The existing [visibility contract](VISIBILITY.md) supplies restriction versus
source-failure reasons, rule ownership, affected identities and bounded inspected
scope. Selection limits, unknown attribution/time and native holds remain explicit.
This repair adds no new suppression rule or visibility collector. Same-name
checkout evidence expands the selected native ID with its exact owner root;
name-only joins remain prohibited.

Acceptance evidence: `outputs/hapa-dreamer/source-contract-acceptance.json` beside
the repository records selected real reads of ten sources: 560 repository roots,
the two other Truth inputs, two media status lanes, Ledger coverage and four
boards (52/126/40/53 tasks at inspection). Two same-name roots expanded separately;
Ledger message role/attribution matched search. Source file identity/size/mtime
and Dreamer history were unchanged during these reads. This is a sampled current
readback plus bounded contract tests, not a whole-corpus quality or current
process-liveness claim. Existing media census/result receipts cover native media
membership and exact analysis correspondence without opening originals.

279 tests passed in 11.559s. Six new contract cases cover malformed schema and
correction, duplicate native IDs versus duplicate names, oversized structured
payloads, changed malformed expansion, unknown timestamp and malformed board
identity. Existing tests cover query-only SQL, missing/stale sources, prefix
integrity, Unicode pages/roles/branches, restriction propagation and native
fixture immutability. The existing sequential test harness left no test children;
the intentional app process remained. No new process path or corpus copy.

## Branches, revisions and execution — November 5

Open a Ledger message → **Inspect branches, revisions & execution**. The reader
now follows exact native parents, direct children and alternate siblings, opens
saved revisions of the same source identity, and distinguishes declared human
input, delegated input, injected context, harness instructions, assistant messages,
tool results and unresolved origins. Classification uses native declarations and
explicit wrapper markers, not a claim of authenticated authorship. Original roles,
IDs, captured edition, parent links and current-path flags remain inspectable.
Native T candidates and E execution segments keep their existing separate history
filters; this view creates no new pairings or rewritten reading edition.

Empty messages remain readable as empty source records. Retained non-text counts,
OpenAI status/end-turn/finish declarations and missing values remain explicit.
An unfinished reply or opaque payload is never filled with invented response text.
The existing Second Brain reader continues to identify Antigravity task artifacts
as proxies and NotebookLM synthetic times separately from discussion event time.

For a message backed by a captured Codex occurrence, the same view opens its
session's tool calls/results, interruption/completion and other captured event
types, then exact stored JSON pages. These events were already held by the native
owner but absent from the message-only projection. Mirrors and controls remain
events; they do not increase Turn/message counts. A completion event does not prove
every preceding message finished or that the human accepted its output. Stored
content is displayed inertly and never executed.

API: `GET /v1/dreamer/ledger/structure` accepts `id`, optional exact
`conversation`/`edition`, `after`, `watermark`, and `limit` (1–40, default20).
`GET /v1/dreamer/ledger/execution-event` accepts the anchor message `id`, exact
`occurrence`, `offset` and `limit` (1–12,000 Unicode code points).
CLI: `message-structure ID [--conversation KEY --edition EDITION]` and
`execution-event MESSAGE_ID OCCURRENCE_ID [--offset N]`. All share the same
query-only implementation; source registration/credentials stay unchanged.

Each relationship/revision list shows at most20 entries with truncation explicit.
Revision scope is the selected conversation across its captured editions; other
placements are available from the existing message reader. Event pages freeze
the append-only native row watermark and use line/occurrence cursors, preserving
distinct records on the same line. An event must belong to the anchor's exact
source/session. Source structure is capped at128KiB and uses the existing2s SQL
deadline. Revision lookup uses the native conversation index, avoiding a slow
source-wide body scan found during real-data qualification. No native schema,
corpus import, persistent cache, worker or media copy is added. The raw-event page
reports the owner's capture digest; it does not rehash an entire large event.

Verification:293 full-suite tests passed11.424s. Six focused cases cover branches,
edits, empty/opaque/incomplete records, declared versus injected/delegated origin,
tool event types, tied native line numbers, frozen pages after append, Unicode
expansion, immutable old message reads and cross-session refusal. A subsequent
skill-wrapper classification case passed in the same six-case targeted suite.
Real browser navigation verified source → structure → tool call → exact event,
keyboard return, event pagination and390px layout without horizontal overflow.
Evidence: `outputs/hapa-dreamer/source-structure.png` and
`source-structure-narrow.png` beside this repository. Whole-source acquisition
and native origin adjudication remain separate from this reader qualification.

## Attribution and observed corrections — November 5

Native Ledger and captured Second Brain message detail now expose **Who said it ·
source attribution**, shared by the reader response and new saved citations.
Human identity, agent identity, agent instance, source/harness label, provider,
model, declared source author, observer and transforming record owner remain
separate fields. The selected native contracts do not establish authenticated
human/agent/instance identities or exact importer process identity; those fields
stay null. Native actor/author and model labels remain declarations, not proof
of identity. A user role can contain injected material; it does not establish a
human author. Imported/legacy consumption labels never prove reading or acceptance.
Original native metadata and attribution basis remain available for inspection.

Ledger message/placement reads share one query-only transaction. New citations
retain the exact owner path, attribution profile, native attribution basis,
selected occurrence, requested Unicode range and a digest of that passage plus
its provenance. The UI sends the inspected digest when pinning; stale previews
refuse. API/CLI callers may also supply `native_digest`; callers omitting it save
the current owner observation at execution, not a claimed earlier preview.
Committed request replay returns the saved receipt without requiring the native
source again. Pinning stores bounded evidence in the existing store; it does not
import a corpus, create a worker or claim durable Card custody.

Expansion checks attribution/role/model, source evidence, original time and
placement as well as text. A later explicit pin of changed native provenance
marks affected narrative hierarchy, Card sets, illustration runs and queue items
for review through the existing lineage graph. Historical prose, editions and
citations are preserved. Different pages or branches are distinct scopes, not
corrections merely because their text differs. This is observed correction
propagation, not continuous polling or automatic rewriting of Lore.

Legacy citations retain their original fields. Expansion checks the fields they
actually saved; it cannot retrospectively verify an attribution basis they never
recorded. Later saved changes to shared provenance fields propagate to legacy
descendants too. New full commitments compare exact same-scope passages; old
formats are not silently upgraded or treated as equally complete. Second Brain
keeps its prior message-body digest compatible; the attribution profile is an
additive response and saved-locator field. Synthetic NotebookLM times remain
distinct from event time, and Antigravity artifacts remain proxies.

Qualification: 287 tests passed in 11.947s. New cases prove attribution-only
corrections reaching eight frozen descendants with one evidential origin, legacy
correction propagation, distinct pages/branches, stale preview refusal, replay
after native unavailability, exact owner-route binding, and unknown identities.
The real UI saved `ev:8ec6f91c3e0fa69191843d475c1d7e04`; API/CLI/domain readback and
exact expansion matched. A real captured-chat profile retained unknown event time.
Native sources were not edited to simulate corrections; correction cases used
synthetic owner fixtures. Browser verified pointer/Enter disclosure, saved detail,
390px layout without horizontal overflow and sampled clean console. Evidence is
`outputs/hapa-dreamer/attribution-acceptance.json` beside this repository, with
`source-attribution.png` and `source-attribution-narrow.png`.

## Captured Second Brain conversations

Discussions → **Second Brain captured conversations** reads existing NotebookLM
exports and Antigravity artifacts from the registered native database. Choose a
family, optionally search conversation titles, open a thread and read an exact
message. **Save this source passage** enters the same evidence, mining, Lore/Card
and context workflow as Ledger and media citations. It does not import new data
or manufacture a new Turn from adjacent messages.

The qualified owner selection contains 13 NotebookLM threads (2,100 declared
messages) and 21 Antigravity threads (429 declared messages), including empty
metadata-only trajectories. These are native thread declarations, not remote
account totals or independently recounted messages. Gemini has no captured rows
in this selection; its empty reader is not a new capture adapter. Coverage now
recognizes nine of the twelve known families across the selected owners.

Keep source meanings intact:

- NotebookLM's importer assigns notebook creation time plus sequence seconds.
  These are **not observed message timestamps**. The reader shows the warning
  alongside the native value; citations leave event time unknown and retain the
  recorded value and its basis in provenance.
- Antigravity artifacts are conservatively labeled task-artifact proxies. Native
  role/author fields remain visible, but task text does not establish an absent
  exact human prompt. No opaque trajectory is decoded into invented text.
- Native ingestion order, export position, parent identity, author, model,
  source file/hash and import time remain separate. Thread titles are searchable;
  this reader does not claim full-content search or reconstruct branch chronology.

One feature spine serves the browser, authenticated API and CLI:

| Operation | API under `/v1/dreamer/secondbrain` | CLI |
| --- | --- | --- |
| Title discovery | `GET /threads?platform=notebooklm&q=Hapa&after=…` | `secondbrain-threads --platform notebooklm --query Hapa --after …` |
| Thread page | `GET /conversation?id=…&after=…` | `secondbrain-conversation ID --after ROW_ID` |
| Exact message page | `GET /message?id=…&offset=0&limit=10000` | `secondbrain-message ID --offset 0 --limit 10000` |
| Save inspected passage | `POST /pin` | `secondbrain-pin FILE --request-key KEY [--dry-run]` |

Pin input contains `message_id`, `offset`, `limit` and the exact reader `digest`.
The shared expansion route rechecks that inspected revision before opening more
source. Changed text or attribution refuses expansion while preserving the saved
citation; this is not automatic whole-corpus correction propagation. Accepted
request replay returns its durable receipt even if the native source is offline.
Dry-run describes effects; full pin validation occurs on apply.

Registration is the explicit additive `scripts/configure_local.py
--add-secondbrain-chats` migration, bound to the existing knowledge owner's DB
device/inode. Native SQL stays query-only with the existing deadline. Pages admit
at most 50 threads/messages, 10,000 Unicode characters/message and 8,192 metadata
characters per message/thread; combined message provenance is capped at 96 KiB.
No process, thread, model, corpus copy or native write is introduced. Compact
citations use Dreamer's existing 128 MiB aggregate control ceiling and 8 MiB
reserve. Original evidence stays with Second Brain; no additional media cache.

Qualification: eight focused scenarios cover proxy/empty/unknown-time behavior,
native IDs and paging, Unicode pins, source immutability, attribution drift,
two interrupted transactions with replay, binding/size guards, and shared cycle
continuation. The real Hapa notebook citation completed mining → attributed review
→ narrative → context in `cycle:66b213fe6f4972b3364f41bf`, recorded in
`outputs/hapa-dreamer/secondbrain-cultivation-receipt.json`. Its empty Card output
explicitly avoids manufacturing a duplicate concept. Browser verification covered
title filtering, empty-filter family switching, exact text, source pinning, seeded
mining, Antigravity proxy labels and 390px layout; sampled console errors were
empty. This proves the saved-source journey, not all-source capture or unattended
mining. Existing capture controls and media holds remain unchanged.

## Native Volume campaign

The registered `turns-library` adapter reads the existing owner campaign queue and its compact catalog. It reads at most 200 catalog entries/request with a two-second scan allowance, returns at most 20 entries and freezes the catalog watermark for pagination. Exact batch publications are bounded to 128 KiB, their result digests are verified, and frozen input packets are verified by SHA-256 with their native 100,000/120,000-byte ceilings. Only two explicitly registered packet directories are admitted. No copied catalog, raw media, model or native writer is created. Per-request packet reuse is transient; at most 200 bounded packets could be examined (24 MB upper input footprint), within the existing 256 MiB estimated parse envelope. This Volume adapter loads no semantic whole edition. The separate [semantic history reader](SEMANTIC_HISTORY.md) now projects bounded fields inside native SQLite.

The native withhold policy is required and re-read on every Library request and pinned-Volume use. A Volume citing a withheld interpretation is withheld from Dreamer derived views; individual Chapter readers preserve a placeholder for the protected interpretation and retain separately authorized original pointers. Pinned native Volume references recheck this policy and exact content before evidence, authored records, set members or model manifests are exposed. Missing policy or changed packet fails closed; no empty-policy fallback. Source membership counts deduplicate exact ordered message revisions and never count repeated models as independent evidence.

The native campaign library is distinct from semantic Chapter/Topic/Body/Library editions and from Dreamer Narrative Chapter/Book/Volume manifests. A campaign Chapter is an enriched T/E input. Original source review, format validity and human acceptance remain independent. No archived prompt, campaign deadline or author declaration authorizes new execution.


## Captured passage → Lore, Cards and handoff — November 5

From a native reading unit, open a message and pin its exact passage. **Prepare
Lore + Cards from this passage** opens the existing cycle editor with that source
and evidence selected, stage9 co-production, stage10 queue preparation, dashboard
and context actions. The same action is available on saved evidence details.
Selections survive evidence searches even when absent from the first100 results.
Review the scope before saving; this convenience action starts no native worker.
The existing API/CLI `cycle-prepare` contract uses the same `sources`, `source_refs`
and stage actions. No second mining or authoring store is introduced.

The native Ledger now selects each conversation’s current index-observed edition
before expanding its text, preserving the original ranking, policy and immutable
references. Its published November5 edition has209,482 indexed-message watermark,
264,077 selected placements,16,252 provisional Turns and19,186 execution segments
across6,910 conversations. The previous edition and its citations remain intact.
A measured full dry run completed in8.4s after earlier25s timeouts; cold header
scanning alone measured20.579s. Actual publication plus owner readback took48.716s
and added91,959,296 logical bytes of owner metadata. This is a workload observation,
not a guaranteed latency or benchmark speedup. No full source/media copy was made.

One complete new captured user passage was exercised through the live browser:
exact unit → message → pin → authored Lore and six-field Tide Gardener design →
frozen queue → completed local cycle and saved context. A captured auto-review
message was separately verified as an execution segment, not a human Turn.
Publication covers the selected corpus; this authored example covers one passage.
Unattended mining, full candidate-category coverage, remaining source acquisition,
Photos cultivation and live paid artwork qualification remain open.

The selected-evidence action **Mine candidates from this evidence** now carries
that passage into the same cycle with stage 0 mining before reviewed Lore/Card
co-production. See [MINING.md](MINING.md) for the delivered agent-assisted route.
The earlier unattended-mining limitation remains: this does not dispatch a model
or mine the corpus on page load.


## Named citations and return context — November 5

Authored records now return ordered `citations` metadata (exact evidence ID,
title, source, kind and revision) through the existing record reader shared by
API/CLI. Inherited/native access checks precede this metadata; no source body or
new store is added. Narrative reuses its existing citation metadata.

Source buttons name their destination. Returning through exact source expansion,
saved evidence and the original record keeps the selected edition, scroll and
keyboard focus. Truth corrections and claim-review forms return to the original
observation. Unknown lineage coverage is described as unknown; it no longer
asserts observed changes. The requested prose precedes supporting notices.

Qualification reuses the413-test passing suite from this change, including two
exact-citation/access cases, and the in-process navigation proof covering duplicate
labels, missing sources and unknown-state language. Live catch-up returned to
synopsis5/source5 at scroll2895; Truth correction→named assessment→exact7,302-
character expansion→return restored the original control, and keyboard runtime
review return preserved scroll2278. No review, source or owner job was created
for these navigation checks. This closes the observed reading defects; complete
six-journey release acceptance remains open.

## Apple Notes into dream work — November 30

The registered `apple-notes` source reads existing Second Brain pilot Notes in
place. Overview's Notes collection offers **Browse indexed Apple Notes**; Search
includes **Apple Notes**. Open the saved plain text, continue its reading pages,
and choose **Use this passage in a dream** to retain the exact citation. Existing
mining, Lore/Card and author-input controls then use that citation. No Notes
capture, attachment export, inference or native write starts from these readers.

UI/API/CLI share `content/search?group=notes`, `content/read?group=notes&id=…`,
`content-search --group notes`, and `content-read notes ID --offset N`.
`pin-message FILE --request-key KEY` / `evidence/pin` accepts `source_id:
apple-notes`, `native_id`, `offset`, `limit` and the reader's `native_digest`.
Pages contain up to12,000 characters, with continuation; search pages continue
through the entire indexed collection. Native source IDs remain distinct from
agent notes and from copied quotations or conversations inside a Note.

Device/inode registration pins the owner database. A changed text hash, title or
native modification time invalidates stale citation expansion; a new rich-text
or attachment export does not invalidate unchanged plain text. Original pinned
passages remain dated evidence. Locked source records refuse reading. Notes stay
private and are not automatically published or attributed to the account holder.
Only selected text citations enter Dreamer's existing admitted control store;
there is no media mirror or new capture worker.

Lifecycle measurements now recognize saved Notes synthesis and completed dream
submissions by exact source identity. Current-text synthesis counts distinct Notes
with a cited narrative/finding/research/history/chapter output; one passage can
establish partial analysis, not complete interpretation of every attachment.
Historical unlinked work remains unresolved, so reported analysis/use counts are
lower bounds. Repeated use retains the existing per-submission counters.
