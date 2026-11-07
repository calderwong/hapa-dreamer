# Protocol origins and contributions

Hapa Protocols → open a family → **How this protocol developed** connects
reviewed creation/contribution Turns with original human input, agent reports,
attachments, semantic Chapters, and the existing Volume campaign. The catalog
also offers **Explore a traced protocol history** as a direct entry to the trial.

## Delivered trial — November 7, 2026

Four families carry the reviewed May 31 history: For The Throat, Every Which Way,
With Flair, and Hapa Sequential Pass Protocol. Two captured Turns cover the
introduction of the three passes as Protocol Cards and their later promotion
into top-level Wiki/Second Brain navigation. Navigation is labeled an application
of the collection, not a change to each pass definition.

The exact human inputs map to reading Turns 7696 and 7697 in the latest semantic
edition, one semantic Chapter (4181), two campaign Chapter inputs and two Volumes:

- **Protocol and operator documentation need source content and truthful progress**
- **Knowledge navigation must expose provenance and count scope**

Older summaries lacked the source attachment. The original definitions were
recovered from the captured Second Brain tool-output message. This newly attached
evidence fills that gap without rewriting historical interpretations. Original
requests and agent reports remain readable in their native owner readers.

This is a working four-family trial, not a completed provenance audit of all
3,399 catalog families. All families have the history surface, exact native
result-link discovery, and paged literal-name investigation. Absent reviewed
links mean **not yet established**, not that no history exists. Native scored
links and search mentions are never automatically promoted to causal claims.

## Joining and refresh

Reviewed links live in the existing private protocol master directory's
`history-links.json`, schema `hapa.protocol-history/v1`. An event contains stable
family IDs, a native Turn ID, a reviewed relationship/explanation, reviewer/date,
and exact source-message IDs with text digests. Extend this registry after
reading the evidence; do not attach based only on matching names. Preserve older
review decisions when correcting an assertion.

Each read verifies source text and exposes missing/changed evidence. The reviewed
human message anchors exact `reading_members` membership across pinned reading
editions. Semantic Chapters use the ordinal in their declared reading edition;
Volume chapter inputs use exact frozen HTLN1 pointers. Equal ordinals in unrelated
editions do not match. Multiple editions of a single input do not create more
historical Turns. The semantic Chapter structure and campaign Chapter inputs are
different populations and have separate counters.

Source dates are original message dates; semantic edition and Volume save dates
remain separate. Containment says **this book includes this exchange**, not that
the entire book created the protocol. Full prose and source readers remain
available. Current native owner restrictions apply through the existing readers;
withheld links remain visible as restricted references.

The existing Protocols page timer rechecks an open history every five minutes
when focus is outside that panel. Reopen/Refresh protocol history rereads sources.
The shared Volume membership cache lasts at most five minutes and invalidates
immediately on owner-policy changes. No extra timer, background worker, capture,
model execution or native write is installed. A source failure is an error or
unknown membership, never a fabricated zero.

## Shared interfaces and storage

- `GET /v1/dreamer/protocols/history?id=FAMILY&watermark=INVENTORY_EDITION`
- `GET /v1/dreamer/protocols/history/mentions?id=FAMILY&after=CURSOR&limit=12`
- `python3 -B -m dreamer protocol-history FAMILY`
- `python3 -B -m dreamer protocol-history FAMILY --mentions --after CURSOR`

Family selection comes from the existing inventory; requests cannot supply a
file path or source database. Native associations require exact stored result
identity/path. Mentions are literal-name Ledger matches with continuation, not
an exhaustive semantic search of all captures.

Additional storage: ≤256 KiB private reference registry, ≤8 MiB serialized
shared in-memory membership index; sequential packet reads ≤64 MiB per rebuild,
one packet at a time. No raw corpus/media copies, new database, WAL, logs,
checkpoints or permanent media cache. Existing owner data is read-only. The
repository's Git history protects implementation; existing private output owner
retains references. No external media is relocated.

## Verification

Six targeted tests cover exact cross-edition membership, unrelated equal ordinal
rejection, changed/missing text, unknown membership on failure, literal mentions
remaining unreviewed, inventory guards and native identity matching. All 30
protocol tests passed; JavaScript syntax and diff checks passed. Live sources
resolved the counts above and original attachment. Browser inspection confirms
real human-message and Volume readers with return navigation. This does not
qualify other protocols' origins or establish human acceptance of the full app.

## Source origins and backlinks — November 7

Each source occurrence now explains its owner and role: Wiki document, Builder
Card, Dev Proto documentation/Card/Atlas projection, or Second Brain article,
Card or source file. **Where this source comes from** shows the exact file or
database/record selector, the inventory route, and buttons to read the stored
source and any resolved native source. Full readers retain source-origin and
protocol backlinks. Original documents, mirrors and indexed representations
remain separate; the record count is not a count of independent protocols.

History evidence has **Source origin & capture**, using the existing live
Ledger/Second Brain readers. It shows original platform, owner, conversation,
message/ingestion dates and native identity. Second Brain also exposes its
original capture file and recorded line reference, with links to the captured
message and surrounding conversation. These are existing saved captures, not
live remote chat windows. Dreamer-authored guide prose is labeled separately.

This is a static UI enhancement over existing APIs: no new source index, worker,
service restart or native writes. Verified Wiki origin → complete source → back,
and attachment → capture file/line → surrounding conversation route; earlier
backend lineage checks remain valid.
