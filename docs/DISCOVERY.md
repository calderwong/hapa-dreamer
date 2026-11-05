# Unified discovery and frozen selections

Status: scoped live dashboard, API and CLI discovery verified, November 4, 2026. Owner: Hapa Dreamer. Search covers current
saved evidence and pinned passages, latest authored editions, runs and Card queue
items. The same phrase now also searches four native owner indexes in separately
scoped result groups (November 5 integration below). This does not imply complete
account or Photos acquisition.

Saved queries use literal, Unicode-casefolded title and saved-text matching,
explicit type/kind/source/state and declared-metadata filters, and title/date/
priority/literal-relevance ordering. Native concept membership is separately
labeled and described below. Source time and saved
time have separate meanings; unknown dates stay unknown and sort last. Date
filters use inclusive UTC calendar days and exclude unknown times. No semantic
ranking or independent-evidence count is implied. Exact identities break ties.

Pagination binds the normalized query to the selected local content/version
metadata and registered routes. A changed selection refuses continuation and asks
for a new search. Native access is rechecked on each request; restricted content
is excluded before text matching. Operational exclusion identities and reasons
are visible separately, regardless of the query. Filters are not restrictions.

A saved query stores criteria and reruns against current observations. A frozen
selection stores only exact selected identities, revisions/digests and the search
watermark. It does not silently acquire new members. Immutable record/evidence
members remain readable at their captured revision; mutable run/queue members
report a changed state instead of pretending their old payload was preserved.
Current access governs all reopening. Saving never dispatches a pipeline.

## Storage, recovery and process review

Source recovery point b8c362e plus the retained immutable local event/record
prefix; no schema change, native write, process/thread or whole-source copy.
At most 4,000 evidence rows and 1,000 each record heads/runs/queue items, 8 MiB
serialized selected rows, 128 source snapshots. Refuse oversized scope, never
present a truncated catalog as complete. Checks stop after a five-second request
budget between units; an individual native permission read retains its existing
two-second bound. Page maximum 40; saved selection maximum 100 identities; saved
view list pages 40. New private events share the existing 128 MiB aggregate
database/journal/control ceiling and 8 MiB commit reserve. No raw media or cache.

Each save atomically commits its event and idempotent response. Saved selections
are references, not another corpus. Unknown acknowledgement reuses the same
request key; no provider cost or owner dispatch. No scheduler, retry reset or
cleanup. Independent-device restore remains outside this qualification. Existing
single-child HTTP harness is unchanged; new domain tests create no children.

Current expected workload: about 2,300 saved evidence observations (older snapshots
are filtered), 30 record editions, five runs and one queue item. One search is a
bounded read; one saved view is a compact event. Measure actual complete-query
latency before claiming deployed performance. No fleet throughput estimate.

## Interfaces and source qualification

UI Search; authenticated GET `/v1/dreamer/discovery`, `/discovery/saved`,
`/discovery/detail?id=...`; POST `/discovery/save` with an idempotency key.
CLI `discover FILTERS.json [--after N --watermark HASH]`,
`save-discovery VIEW.json --request-key KEY`, `saved-discovery`, and
`discovery-detail ID`. Saved view mode is query or cohort; cohort members include
type, ID, exact revision and digest from search. Up to 100 selected members may
span pages of the same watermark. No selection is a batch execution instruction.

The complete source suite passed 114 cases in 4.386 seconds, including eight
discovery cases and the authenticated HTTP save/read/replay path. Six transport
cases passed. Tests cover native-policy changes without local writes, old-edition
recovery, current withdrawal, query-versus-cohort semantics, mutable run/queue
commitments, two lost-response replays across store reopening, byte admission,
dates, literal matching and cross-page exact selection. Lost-response replay is
not an independent-device restore or OS-kill claim. Test children and temporary
roots returned to baseline.

Initial read of the actual private selection found 882 accessible items, omitted
1,416 older snapshot observations, and completed in 0.506 seconds. This measures
one local read, not full-account search or remote-source freshness. Native model
interpretations remain interpretations and matching results are not votes.

## Live dashboard qualification

The actual UI searched Graphify authored outputs (11 matches), saved reusable
criteria, reran them, and froze the exact research dossier and distinct-checkout
finding as a two-member selection. Reopening retained original revisions and
opened the research dossier with its current lineage warning and acknowledged
knowledge-delivery state. The first form locator did not match its native select;
a fresh DOM inspection and role-based locator succeeded. This was a verification
selector issue, not failed application dispatch.

Search previews were improved after inspection to show original prose fields
instead of clipped serialized data; all eight discovery cases passed afterward.
Keyboard Escape closed detail. At 390px viewport, body and main measured390px,
detail356px; the screenshot showed readable content and controls. Default viewport
restored, sampled browser warnings/errors empty. Saved query and cohort are
append-only private events with attributed author, current access and no provider
or pipeline side effects. No blanket dashboard or full-cycle acceptance is claimed.

Search/discussion acceptance for DRM-43 is qualified below, including capture-date,
freshness and saved capture/media run navigation. Native ordering retains its
explicit bounded-window scope. Whole-application and human-study acceptance remain
separate open work.
Saved-result facets and the concept → exact source → cohort/context journey are
now qualified below.
Native message, media-analysis, Library and captured-title search are now
integrated below. Filtered omissions and source restrictions remain distinct.
## Selected-context continuation

An opened frozen selection offers **Prepare context from this selection**.
It passes the saved selection ID to the shared context compiler, retaining exact
membership, original search/date criteria, source watermarks and current access
notices. Saved queries must be executed and selected first. See [context](CONTEXT.md)
for the bounded packet, purpose/next-action proposal and export contract.


## Native indexes in the same Search — November 5

One phrase now searches saved Dreamer items plus four expandable owner groups:

- Turns Ledger: literal message-content FTS; exact message → attribution,
  native placement, branches/revisions/execution and passage pinning.
- Raw Library: native photo/video analysis FTS and media-type filter; exact
  observation → asset revision, interval, recipe, review and Photos occurrences.
- Native Volume Library: title/scope/summary/tags/categories; exact Volume →
  cited Chapter inputs → original captured sources. Current owner policy and
  the existing derived-Volume guard apply before matching.
- Second Brain: captured NotebookLM, Antigravity and Gemini conversation titles,
  across the supported families only; exact conversation → original messages.
  This is title search, not a new full-text index. Task proxies and synthetic
  times remain attributed in the existing reader.

UI/API/CLI share `native_discovery.search`: authenticated GET
`/v1/dreamer/discovery/native?source=turns-ledger&q=Hapa&limit=12`, or
`discover-native --source turns-ledger --query Hapa --limit 12`.
Other source IDs are `photos-catalog`, `turns-library`, `second-brain-chats`.
Media accepts `media_kind=image|video` (CLI `--media-kind`). Continuation supplies
both returned `after` and `watermark`. At most20 items,200 query characters and
192KiB response per native page; existing owner query/time bounds remain.
Nonempty media queries require at least three characters. No native write,
new process/thread, model, index copy, raw-media read or schema migration.

Each group displays its matching mode, native order, exact source IDs, page
scope and omissions separately. There is no global cross-owner relevance/date
order. Saved-result filters apply to saved items; native metadata filters have
their own explicitly bounded candidate scope below. Empty bounded
pages can still have more candidates; unavailable sources are gaps, not zero
matches. Native Library exclusions name affected editions, policy/owner and
unknown actor/decision time. Media recorded time is analysis time; captured
conversation recorded time is import time, neither invented source-event time.

Pagination conservatively binds the criteria, registered configuration, DB/WAL
identity/size/nanosecond change times and Library policy digest. It checks before
and after the owner read and on continuation. Ordinary concurrent writes,
replacement, policy or query changes discard/refuse the page and require a new
search. This is a filesystem generation guard, not a cryptographic corpus digest
or persistent native snapshot. Native exact readers retain their own checks.
Open and pin exact evidence before adding it to a frozen cross-source cohort;
native search hits are not silently treated as immutable saved selections.

### Saved-search repair found during integration

The current catalog query now selects current source evidence and explicitly
pinned kinds in SQL **before** reading payloads or charging the row/byte limits.
Obsolete observations remain in history and are counted separately. The8MiB
selected-input cap is unchanged. The prior implementation loaded all revisions
first, so11,057,438bytes of3,938 historical/current rows prevented a search whose
854 eligible evidence rows occupy2,034,401bytes. These are dated November5
measurements, not fixed corpus limits. A regression fixture exceeds both the old
row and byte bounds with obsolete observations while preserving current matches,
watermark and serialized-input accounting.

Source baseline147b560; existing immutable Git/history and native owners retain
custody. Additional persistent storage is source/tests/docs and compact private
qualification metadata only; no cache or corpus snapshot. Read interruption loses
at most one bounded page; it cannot lose captured or authored results. The UI
keeps loading, source-error and retry states independent across owner groups.
Full application and DRM-43 acceptance remain open.


Qualification:311 application tests passed13.796s, including authenticated
native-route failures, exact identity/paging, concurrent native changes, policy
changes, unsupported families, media filters and obsolete-revision growth.
Real read-only UI/API/CLI/domain checks returned matching first pages from all
four owners; second pages retained watermarks and distinct IDs. Every selected
result opened its exact native reader. Saved Hapa search returned863 matches
from970 inspected current items and2,524,429 serialized bytes, with3,084 older
observations counted separately. App event history was unchanged by these reads.
Browser keyboard expansion and390px layout passed (body390, content379px;
no horizontal overflow); sampled console warnings/errors were empty. Proof:
`outputs/hapa-dreamer/native-discovery-acceptance.json` and the paired desktop/
narrow screenshots in the task workspace. No broader DRM-43 closure is claimed.


## Declared facets and concept membership — November 5

Search's **More saved-result filters** now supports source family, project ID,
goal ID, declared actor/model, run ID, media type, queue state, tag and declared
priority. These use explicit metadata from admitted records/evidence. Source
family includes an existing attribution profile's declared harness; actor labels
do not prove human identity. Goals use exact objective IDs; no association is
inferred from similar prose. Queue model facets come only from a run admitted by
the same source-access pass. Restricted records never contribute facet values.
`__unknown__` selects absent metadata. Older records without these fields remain
unknown; no corpus backfill or silent heuristic enrichment occurs.

Additional date meanings: evidence discovery means observation time; capture uses
only an explicit `captured_at`; update means a saved record edition or run/queue
update. Source and existing mixed saved-time meanings remain available. Missing
fields sort last and are excluded by nonempty date ranges. Filters use inclusive
UTC days. Priority ordering recognizes P0–P3 case-insensitively, then unknown.
Literal relevance gives100 for exact title or50 for contained title, plus at
most20 body occurrences; this is a transparent text heuristic, not semantic
similarity. Every order covers the entire admitted current saved scope and uses
exact identity tie-breaks. Query/watermark and frozen-cohort behavior are reused.

**Concepts & related sources** is a fifth expandable group in the same phrase
search. Choose Topics, Chapters, Bodies or Libraries; find a saved model-proposed
concept and traverse its native memberships to Chapters, reading units and exact
messages. Results need not repeat the concept label. This is semantic membership
exploration seeded by literal concept-label/summary search. It does not pretend
to perform query embeddings, synonym expansion or global semantic ranking.
Proposed groupings, overlaps, unknown times and original role attribution remain
visible. The existing semantic reader retains exact source controls and optional
unique-source coverage. Pin a summary or source passage, then freeze saved
identities and prepare context through the existing routes.

API `/discovery/native?source=turns-ledger&mode=concepts&level=topics&q=Avatar`
and CLI `discover-native --source turns-ledger --mode concepts --level topics
--query Avatar` share the domain. Pagination also binds mode, hierarchy level and
current semantic policy; actual edition and native cursor are returned. A policy,
query/level or native generation change refuses continuation. Existing semantic
bounds apply (at most200 candidates/page,20 returned, controls from the registered
owner). No new process, model, index, database schema or storage class is added;
source baselinee1ad9ee and the existing128MiB control allocation remain.

Qualification:317 full tests passed13.896s; final23 discovery cases passed after
attributed-family and concept-scope refinements. API/CLI/domain concept pages and
API/domain saved filters agree; second native pages retain distinct IDs and the
same watermark. Browser followed Avatar concept → Chapter → Bionic reading Turn
→ exact user message with unknown actor/time, pinned that page once, filtered it
by kind/unknown actor/relevance, froze one exact identity and prepared context.
The saved criteria and null source time survive the packet. Screenshot and
readback: `concept-facets-acceptance.json`, `concept-selection-context.json`,
`concept-selection-context.png`, `concept-filters-narrow.png` in the task outputs.
At390px, body390/content379/dialog343 had no horizontal overflow; sampled console
warnings/errors were empty. These are scoped product proofs, not full DRM-43 or
application acceptance. Do not recreate the saved selection on context pickup.

## Reusable native search settings — November 5

**Native search coverage** chooses discussion messages, media analysis, Library
Volumes, captured conversation titles and concept membership independently.
Media type and concept level are explicit form controls. Submit **Search ecosystem**
after changing them; **Save these criteria** persists the searched settings along
with the saved-item filters. Reopening restores the phrase, chosen groups, media
type and hierarchy level before querying current owner sources. Unselected groups
are named as not queried; unavailable selected sources retain their own errors.
A reusable query describes intended coverage, not successful acquisition or a
frozen native result set. Native modes and ordering remain group-specific.

The existing UI/API/CLI save/detail spine accepts optional `native` on query
payloads: `{"groups":["media","concepts"],"media_kind":"video",
"concept_level":"chapters"}`. Allowed groups are `messages`, `media`, `volumes`,
`conversations`, `concepts`; each appears at most once. Media kinds are empty,
`image`, `video`; concept levels are `topics`, `chapters`, `bodies`, `libraries`.
Enabled native coverage limits the shared phrase to200 characters. Saving and
opening details do not read native sources or require them to be available.
Saved details/list retain exact normalized intent; rerunning obtains fresh pages
and watermarks. Old views without `native` remain explicitly saved-items-only;
the UI does not invent historical coverage. An empty group list selects no native
search. Frozen cohorts reject native query settings and retain their existing
exact saved membership contract.

This adds a compact bounded field to the existing atomic discovery event and
idempotent receipt. No new store/schema, process, media/cache or result copy;
source baselinebf42edc plus immutable history retain the prior state. Existing
128MiB aggregate control allocation and8MiB commit reserve apply. One save writes
one event; ambiguous acknowledgements reuse its key. Restoration stays deferred.

Qualification:321 application tests passed14.037s, including HTTP save/reopen,
exact native-intent roundtrip, old-view compatibility, invalid payload atomicity,
and idempotent replay without native reads. The first broad run could not bind
its local fixture servers under restricted execution; children were reaped before
the permissioned full run. Browser saved **Avatar · videos and concept Chapters**
once, reloaded, reopened and reran with only media/concepts enabled, video-only
media and Chapter membership. Reopening the prior Graphify query selected no
native groups and visibly explained the legacy scope. Narrow body390/form347/
coverage343/dialog356px had no overflow; sampled console warnings/errors empty.
Proof: `native-query-acceptance.json`, `native-query-saved.png` and
`native-query-narrow.png` in task outputs. DRM-43 remains in progress for the
remaining native filtering/ordering and related-discussion review requirements.

## Native metadata filters and candidate ordering — November 5

**Native metadata filters & order** filters exact declared family, actor, model
and tag values, with `__unknown__` for absent metadata. Media type and concept
level keep their existing controls. Native dates are either declared source-event
time or recorded analysis/import/publication time, chosen explicitly. UTC day
ranges exclude unknown dates; unknown/timezone-free values sort last. Media capture
dates remain in exact source/occurrence detail; they are not substituted with
analysis dates. Project/goal, review, run and queue metadata remain saved-result
facets; the native groups do not infer these associations.

Native **Owner order** without metadata filters preserves the original native
paging path. Custom title/date/literal-relevance ordering or metadata/date filters
reads at most four existing native pages of20 hits each. Each native reader keeps
its own candidate/query limits. Filtering and ordering cover only that window of
at most80 admitted hits, not every match in the native index. The UI and response
show admitted hits, matches, unknown dates, underlying inspected pages and whether
later candidates remain. An empty filtered window may have continuation. Later
windows follow native order and must not be described as a global date/relevance
ranking. Exact identity breaks sort ties; literal relevance uses the returned
title/excerpt, not an embedding score or full-body occurrence count.

Display pagination recomputes the same window and binds its exact item/exclusion/
continuation digest as well as source generation, policy, criteria and page size.
If an owner's time-bounded read produces a different window, continuation refuses
instead of silently skipping or duplicating results. The next window begins at
the exact native continuation. No result snapshot is stored. The read admits at
most1MiB serialized input metadata,192KiB response and four sequential owner calls.
It checks a five-second budget before each call; the existing native query bound
can finish after that check. A slow window refuses and recommends narrowing the
phrase or using owner order; it does not keep retrying or copy the index.

API `/discovery/native` adds `family`, `actor`, `model`, `tag`, `date_kind`
(`source_time|recorded_time`), `from`, `to`, and `sort`
(`native|title|newest|oldest|relevance`). CLI `discover-native` exposes the same
flags (`--date-kind`, `--from`, `--to`). Saved query `native.filters` uses these
exact keys; old queries default to owner order with no additional filters.
Only admitted native results contribute facet values; owner omission notices
remain separately attributable across all inspected pages.

Source baselinec4747de; no new store/schema, native write, process or storage class.
Existing control quotas and immutable source/history apply.327 application tests
passed14.876s, including80-hit window boundaries, distinct ordered continuation,
empty filtered windows with later matches, date/unknown/tie behavior, policy and
generation changes, candidate-window drift and nonadvancing-owner refusal.
Browser qualification corrected optional fields that initially inherited required
form validation; the final form submits with unused filters empty. A real video
query with unknown actor, recorded dates since2020 and newest ordering was saved
once, reloaded and reopened with exact criteria. API/CLI/domain pages agree; two
pages retain their window digest, distinct identities and nonincreasing dates.
Narrow body/form/coverage390/347/343px had no overflow; console sample empty.
Proof: `native-order-acceptance.json`, `native-order-saved.png`, and
`native-order-narrow.png`. Full DRM-43/application acceptance remains open.

## Related discussions and attributed decisions — November 5

Discussions → **Find related saved passages**, or any saved evidence detail →
**Find related discussions**, finds other discussion/Library passages cited by
the same current saved work. Each suggestion opens its exact passages and the
supporting work edition, explains co-citation and preserves original attribution
and dates. Native messages, captured export/task proxies and derived Library
interpretations remain visibly distinct. This is an inferred navigation relation,
not reconstruction of one conversation or evidence of agreement/causality.

Suggestions group by the exact endpoint pair. Repeated citations are additional
work references, not independent votes or fresh proposals. Existing decisions
remain attached even when another work cites the pair. **Save connection proposal**
freezes the original author, reason, uncertainty, endpoint revisions and selected
supporting edition. **Accept connection**, **Reject connection** and **Reopen for
review** append attributed editions with a reason and expected-revision check.
Earlier decisions remain readable. A review cannot rewrite the original proposal.
Acceptance means a local relationship assessment, not human product acceptance.

The shared domain `discussions.suggestions` serves authenticated GET
`/v1/dreamer/discussions/related?anchor=EVIDENCE_ID` and CLI
`related-discussions --anchor EVIDENCE_ID`. Pagination uses `after`, `limit` and
`watermark` (CLI flags of the same names). Save/review uses existing POST
`/v1/dreamer/records`, `save-record FILE --request-key KEY`, and record/history
readers; kind `discussion_link`, schema `hapa.dreamer.discussion-link.v1`.
The saved graph uses existing exact-target readers and an accessible table.

Current scope: at most200 current co-citing work editions/2MiB metadata,
1,000 distinct pairs,30 suggestions per page,192KiB response; five-second admission
checks between work editions. Show at most eight supporting references per pair
with explicit omitted counts. Access precedes display; excluded work retains
identity, reason, owner and inspected scope without restricted titles/text.
Unknown decision author/time remain unknown. Discussion links never generate
their own corroboration. Changes to relevant work, decisions or access invalidate
continuation. No native conversation mutation, model, corpus copy, new store,
schema migration or process path. Existing128MiB control allocation/8MiB commit
reserve and immutable history apply; source baseline7aa2def.

Qualification:336 tests passed13.612s, including proposal/accept/reject history,
stale review refusal, unchanged original evidence/authorship, repeated citation
grouping, withdrawal, pagination changes and idempotent replay. The real browser
read two saved human messages, saved an agent-attributed proposal, accepted it as
a navigation aid and reopened its original edition. API/CLI/domain suggestions
match; historical/current API and domain records agree; reads leave event history
unchanged. Five pairs arose from11 inspected works. At390px, body390/dialog343px
had no page overflow; the evidence table has its own horizontal scroll. Sampled
console was empty. Proof: `discussion-review-acceptance.json` and desktop/narrow
screenshots in task outputs. Reuse discussion:08ac8b720450036257d329b4, editions1–2;
do not recreate it for qualification. Full DRM-43/application acceptance is open.


## Capture dates and saved-result freshness — November 5

Search now offers native **Media capture metadata · precision interval** ordering
and UTC date ranges. A bounded adapter uses Raw Library's current metadata-head,
review and hash-bound Photos fallback contract. Explicitly zoned Photos dates or
EXIF timestamps with an offset produce a precision interval; sorting uses its
lower bound. Overlapping intervals do not prove sequence or camera-clock accuracy.
Rejected, conflicting, unzoned, historical-revision or identity-conflicting dates
remain unknown. Multiple Photos occurrences sharing one asset remain distinct;
the shared file receives no invented single capture date. The result exposes
assertions, state and occurrence scope separately from analysis-recorded time.

At most80 exact asset/revision pairs,128 occurrence references per asset,
48,000 characters per metadata record,2MiB aggregate input and192KiB date response
are admitted through the existing query-only SQLite reader. No native index is
installed or populated. Four-page/80-hit native candidate ordering and exact
window cursors remain unchanged. New media pins retain the inspected capture
assertions in their locator; old citations are not silently rewritten.

Saved Search adds **Freshness · last successful read / saved update**. Current
snapshot evidence uses the last successful owner read, pinned passages use their
inspection time, and authored records/runs/queues use their saved update. A failed
refresh retains the last good time and exposes stale status. Freshness does not
prove a remote source is current. This metadata participates in the watermark.
Saved queries preserve both date choices and their original scope.

Qualification:343 tests passed14.891s. Cases cover offsets/precision/conflicts,
hash and occurrence identity, metadata rejection without fallback resurrection,
obsolete analysis heads, pagination/date filters, pin-to-saved-search, bounded
refusal and successful versus failed freshness checks. The actual UI saved and
reopened the settings, pinned one video analysis passage, and found it again by
its June23,2025 capture day, distinct from November2026 analysis and inspection.
Native API/CLI/domain pages agree; saved API/domain output agrees apart from
measured request duration. Two pages have distinct IDs, ordered dates and the same
window digest. Readback appended no events. Narrow body390/main379/form347px;
sampled browser console empty. This is agent qualification, not human acceptance.

Reuse query `discovery:98f07c942303900b5d8975a1` and evidence
`ev:5d7794af9c9a853eedf213c0404bf967`; do not recreate them. Private proof:
`capture-dates-acceptance.json`, `capture-dates-saved.png`,
`capture-dates-narrow.png` in task outputs. No native worker or restoration ran.


## Saved run navigation and DRM-43 acceptance — November 5

Search now includes capture previews, capture execution and media delivery runs.
These reuse their existing exact run readers and saved receipts. Capture results
link back to the original preview; media outcomes link to exact observations.
Capture history checks the registered owner route without requiring a running
worker, enabled execution, current source code or an available native database.
A rerouted or unregistered source refuses; temporary offline progress retains the
saved receipt with its explicit current-read failure. Media uses its existing
frozen route/configuration checks. Frozen selections recheck these same policies.
No process path, native write, schema, worker, retry or corpus copy is added.

347 tests passed13.006s, including four new saved-run cases. All ten previously
omitted runs (four previews, two captures, four media selections) now appear in
actual Search. Their API/CLI/domain detail agrees and reads append no events.
Browser Search → capture result → original257-file preview and Search → native
stills outcome → IMG_1890.PNG exact observation both passed. Narrow body390px,
dialog356px with343px scroll width; sampled console empty. No qualification writes
or native execution were needed. Proof `search-runs-acceptance.json` and
`search-capture-run.png`, `search-media-evidence.png`, `search-run-narrow.png`.
Two retained media observations were readable; one historical video observation
returned the existing explicit `source_limit` for oversized analysis provenance.
Its saved run/receipt remains readable. This is unavailable-source behavior, not
successful full source expansion or a claim of exhaustive media coverage.

The requirement-level acceptance combines current source/tests with the existing
real workflow proofs; it does not repeat their saved mutations:

| DRM-43 acceptance | Implemented behavior and evidence |
| --- | --- |
| Typed facets/dates, ranking and stable watermarks | `discovery.py`, `native_discovery.py`, `media_dates.py`; saved/native query, facets and date tests; `native-order-acceptance.json`, `concept-facets-acceptance.json`, `capture-dates-acceptance.json`. Explicit literal versus concept modes; full admitted saved scope versus bounded native candidates; unknowns and identity ties. |
| Query versus cohort; attributed branches and inferred links | Query criteria preserve source coverage; cohorts bind exact editions/commitments. `source_structure.py`, `discussions.py` and their tests preserve native branch/execution attribution and inferred co-citation review history. Real concept → source → cohort/context and discussion proposal → decision → original edition proofs remain valid. |
| History/Lore/media/Card/work to authorized evidence | Existing exact readers are used by `discoveryOpen`, record/run detail and frozen-selection detail. Native-source and concept proofs cover original history; Graphify query/cohort proof covers authored work; saved-record/queue access tests cover exact Card editions; media/run proof above covers original receipt and observation. Source restriction, changed revision and oversized-source errors remain visible. |
| Restriction/omission identity, owner/rule, inspected scope and unknown attribution | Existing `visibility.py`, native group notices and discovery coverage provide affected IDs, current-source rule, registered owner/source watermarks and inspected bounds. Policy-change/withdrawal/unknown tests remain passing. No new masking policy is introduced by this integration; the ten implementation omissions are removed. |

DRM-43's Search/discussion integration is accepted for the declared registered
sources and bounded metadata scope. Separate DRM-24 human comprehension and
DRM-50 complete-application release acceptance are not implied. UI-03 gallery and
specialized output presentation also retain their own board ownership.
