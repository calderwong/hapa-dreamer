# Hapa Card Library

Cards is the existing Dreamer menu, expanded from eight local designs into a
federated reader. It answers what exists, where it lives, what it is useful for,
what content/media is attached, and how to find/read it. No Card is authored,
republished, generated or deleted by browsing.

## November 8 — linked identities and source copies

The primary dashboard now separates **distinct Card identities**, **Cards present
in multiple sources**, **connected / registered source collections**, and **all
source records**. Default search groups explicit copies before pagination. Switch
Show to multi-source Cards or all source records without losing the source corpus.
Each result shows collection and record counts; its reader lists every linked
copy, opens each original, and discloses the identity keys explaining the match.

Linking uses owner plus local ID, the existing global Card envelope identity,
Atlas self Card IDs, Wiki frontmatter self IDs, exact Wiki source paths in Second
Brain, and the preserved Skills App identity in its documented Builder import.
A union joins transitive references (native → Atlas → Wiki → index). It never
uses Card title, source-card/parent/lineage pointers, or similar wording to merge.
The source table shows identities within each collection alongside record counts;
those per-source identity totals overlap and must not be added as a global total.

Distinct identity is not proof of unique semantic content. Single-record groups
stay visible. Turn-derived records with identical complete human input, assistant
response, title and image prompt are counted as duplicate candidates, not merged:
separate genuine occurrences can share content. This is stricter than the earlier
audit's input/response-only or title/prompt-only tests. No source record is deleted,
rewritten, or promoted. Native origin ingestion corrections remain separate work.

The identity map is rebuilt whenever a source edition changes; it shares the
existing service, observer and pause control. Compact identity keys and content
digests are included in the existing metadata budget; grouping holds references
to rows in memory, not a second corpus. No persisted native-text cache is added.
Overview uses the same identity totals with definition `linked-card-identities-v3`;
older raw-record measurements remain historical, separately labeled editions.
API/CLI accept `view=cards|multi|records` / `--view`; all use the same grouping.

## Inventory and meaning

| Collection | Meaning and reader |
| --- | --- |
| Builder Items | Native objects, tools, protocols and mechanics; full descriptive fields, utility, skills and prompts |
| Builder Avatars | Native character/identity Cards, background and linked assets |
| Builder Tarot | Native symbolic/context Cards, meaning, prompt notes and assets |
| Second Brain Turn Cards | Conversation-derived Cards, objective, prompt, Turn ID and capture reference; exact generated-asset links |
| Second Brain Wisdom | Lessons, principles, why they matter and supporting Turn IDs |
| Dev Proto | All rows in its native Card catalog, including sets and recorded deleted states |
| Atlas | All `kind=card` index records; a projection that overlaps native Cards |
| Wiki | All Markdown under the current Wiki Cards tree, including teaching/index pages and exports; not all are unique standards |
| Second Brain library index | All `source_system=hapa_cards` records and their complete saved text chunks; includes Wiki and skill-card copies |
| Hell Week | Saved v1/v2 designs only; planned totals are excluded. Empty v2 runs do not require media-store access |
| Dreamer | Current permitted design editions; existing authoring/evidence reader remains reachable |
| Anvil | All native forged Card rows, with their Card JSON decoded |
| Catalog governance | Native `hapa_cards` operator Avatars/protocols; generic inventory products are not silently reclassified |
| Overwind | Entire current authorized Card search catalog, stable cursor traversal, with exact acknowledged detail reads |

November 7 full-collection readback: **86,522 source records**,
all fourteen collections available. Counts are computed again from current owners;
they are not hard-coded. This total is deliberately **not unique Cards**: Atlas,
Wiki, Second Brain, Hell Week and Overwind can represent the same native identity.
The original November 7 view did not link these identities; the November 8 section above supersedes its raw-record headline.

Additional owner review: Lance's native `origin_heads` and `origin_outbox` each
contain zero records; its seven historical example/vector datasets are projections,
not additional native Card authorship. Its service was offline at inspection and
no worker was started. Lore has 25 Markdown entries of declared types CANON_ENTRY,
DAILY_PROGRESS, WISDOM_NUGGET, CAPTAIN_LOG, AGENT_REFLECTION or unspecified; these
are not silently promoted into durable Cards. This inventory is not a search of
every arbitrary backup, unregistered future producer, or vector dataset.

## Navigation and value

Source buttons filter the whole collection. Type facets, image/video-reference
filters and descriptions/abilities/prompts filters combine with whitespace-separated
literal search terms. Search covers the complete saved descriptive text, tags and
source fields admitted by each adapter, not only the visible 24 results. Embedded
binary data URLs are omitted from search and display; originals stay native.

Content & artwork ordering uses field presence, then descriptive names and native
versus projection role; it does not invent a quality rating. The other sorts apply
to all matching records before paging. Native quality/rank is displayed only when
supplied. Utility is the saved Card purpose/mechanics, not a fabricated financial
valuation. Wiki previews prefer saved Description/Summary and application/example sections over retrieval IDs.
Full readers preserve structured native content, source identity,
location, creation/update dates, provenance and original Markdown.

Counts for image/video references are not verified-file counts. The fleet search
projection does not supply media fields, so its media coverage is **unknown**, not
zero; these records are excluded from the no-media filter. Native images are
served only from the existing registered media roots. Available original images
up to 2 MiB may appear lazily in grid previews. Details show eight media references
at a time, with further pages; individual image reads retain the existing 16 MiB
limit. Remote references open their original link; no external image fetch or
local media mirror is introduced.

Monthly charts use native creation dates for the current selection. Wiki file
modification, Atlas/Second Brain indexing and Overwind observation times are not
substituted as creation activity. Unknown dates are not filled with zero. Copies
across native stores remain possible. Overview's Cards measurement switches to
the same complete federation when all collections have a successful reading;
`linked-card-identities-v3` distinguishes the corrected identity metric from prior record-count measurements.

## Updates, bounds and ownership

The existing single Dreamer service builds one read-only in-memory catalog in
small iterator steps. The first fourteen-source read measured approximately
66 seconds without server idle scheduling; the interactive server yields between
steps and shows which collections are pending. The whole native source workload
includes about 435 MiB of Builder JSON, 11,220 Wiki pages (~48 MiB), the existing
SQL Card tables, six Hell Week run controls and the existing fleet catalog.

After first opening, source fingerprints are checked at five-minute intervals
under the existing enabled metadata observer, even if this browser tab closes.
Unchanged sources are reused. Changed sources replace only their own complete
reading. The view polls every 15 seconds (two seconds while initial collections
are loading); one request is in flight and unchanged results retain their DOM and
images. Navigation cancels the view timer. Existing observer Pause stops further
background reads. Failures retain the last good source and a visible reason;
retries are no more frequent than five minutes. Manual refresh rereads the saved
view, not an import or generation pipeline.

Initial allocation for this new reader is **256 MiB serialized metadata**, shared
across retained and building source editions; compressed searchable prose is in
memory only. Python object overhead and a maximum 96 MiB transient native record
are additional RAM; forecast total working memory remains below 1 GiB. Existing
Dreamer persistent data budgets are unchanged: no new database, WAL, log, source
snapshot, image, video or full-corpus disk copy is written. The existing observer
persists only its bounded numeric summary/history. The cache is disposable: a
service restart rereads native owners; accepted Cards and source history remain
with their original owners. This is not a durable capture/processing pipeline.

No new thread, subprocess, GUI launch or scheduled job is introduced. Fleet reads
use only the exact loopback owner with server-side credentials, reject redirects,
and cap each response at 8 MiB. Cursor repetition refuses rather than looping;
500 pages is an explicit growth guard with a visible failure, not a silent result
cap. Other source or aggregate bounds also retain the last successful reading.
The previous source commit and unchanged native stores are the rollback point.

## Interfaces and checks

UI, authenticated API and CLI share `dreamer/card_library.py`. API endpoints are
`/v1/dreamer/card-library`, `/detail` and `/image` below that library route. The CLI
commands are `card-library` and `card-library-detail`. Source IDs appear in the
API/CLI source list; detail requires a catalog ID, not an arbitrary filesystem path.

Focused tests cover search beyond the first page, full-population sorting/paging,
combined content filters, separate duplicate occurrences, unknown sources,
decoded native payloads, binary-data exclusion, source changes, shared-budget
failure and retention/backoff. Browser verification is recorded in the current
handoff; it is separate from Calder's acceptance and the broader release.
