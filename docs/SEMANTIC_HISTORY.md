# Native semantic history

Dreamer reads Ledger's existing immutable HTLS1 editions through bounded SQLite
field projections. The owner retains its database, source IDs, saved outputs and
all prior editions. No worker, import, synthesis or owner write is dispatched.

## Native levels and exact source expansion

Library → Body → Topic → Chapter → reading Turn → original message. Topics may
also contain reading execution segments directly. Membership overlaps; ordinal
order is edition order, not necessarily event-time chronology. These objects are
separate from campaign Volumes and enriched T/E Chapter inputs, and from Dreamer's
own Narrative Entry/Chapter/Book/Volume hierarchy. All three remain named in UI.

Library → **Browse Chapters, Topics, Bodies & Libraries** offers edition and
level selection, literal search, exact pointers, paged members/parents, native
analysis and provenance, unique source counts and safe summary citations. Earlier
editions remain selectable. The selected edition is frozen across result pages.
Search uses SQLite's ASCII case folding; it does not claim semantic ranking.

| Operation | Authenticated API under `/v1/dreamer` | CLI |
|---|---|---|
| Edition history | GET `/semantic/editions` | `semantic-editions` |
| Level discovery | GET `/semantic/nodes?edition=…&level=…&q=…` | `semantic-nodes --edition … --level … --query …` |
| Exact node | GET `/semantic/node?pointer=…` | `semantic-node POINTER` |
| Unique source union | GET `/semantic/coverage?pointer=…` | `semantic-coverage POINTER` |
| Pin safe summary | POST `/semantic/pin` | `pin-semantic FILE --request-key KEY` |

The pin payload is `{ "source_id": "turns-ledger", "pointer": "HTLS1/…" }`.
A citation covers the selected summary, analysis, declared member counts and
provenance, not the entire native edition. Its original safe display and policy
observation are retained. Current reads verify the registered path and semantic
content digest; safe content changed by a later restriction cannot silently expose
an older unmasked pin. An unchanged parent remains readable when only its linked
source becomes flagged. Dynamic control metadata is not confused with a change to
that parent's text. A citation is not acceptance, canon or a durable Hapa Card.

## Precise visibility

The native Volume source adapter identifies `ornith/…` as a Ledger enrichment
result; `luna/…` refers to a different owner's result table. Do not strip all
prefixes and pretend those IDs share one namespace. Unknown policy namespaces
require review; the current separate Luna flag remains explicit in the response.

For declared linked Ornith results, the reader compares exact original label and
summary strings transiently and replaces only copied occurrences in displayed
name, summary or analysis fields. Notices identify the field, original result,
recorded reason and rule. Other text and navigation remain available. A Topic,
Body or Library is not hidden merely because it links to a flagged result.
No flagged payload enters logs, telemetry or a safe summary pin. This is specific
owner-policy handling, not a general credential detector or an assertion that all
other text has been vetted. Original-message access remains its separate reader.

Search evaluates visible text after replacement. Detail and search report field
notices and whole-node hiding separately. **Hidden & Restricted** describes the
rule and includes partially masked pinned outputs in its observed history. That
saved-pin audit is not claimed to enumerate every native semantic field.

## Counts, limits and evidence

Source coverage resolves unique structural keys through typed levels, then unions
exact message revision IDs across reading memberships. Two topics sharing a
Chapter, or repeated placements of a message, do not increase the unique message
count. Missing semantic keys, units or messages produce explicit partial counts.
No title similarity, model agreement or identical-text assumption establishes
source identity. Source membership is not proof of factual correctness or capture
completeness.

Limits: one native edition at most 64 MiB parsed inside SQLite; metadata pages of
five; results/members/parents of twenty; at most 200 query candidates checked per
page; text projections bounded before transfer. Coverage allows at most 100,000
nodes/units, 8 MiB structural projection per level and 2 MiB selection keys, under
the existing two-second native query deadline. Whole editions are never loaded
into Python or copied to disk. Timed/oversized reads refuse; they are not reported
as zero coverage. The native domain-lens source-category crosswalk remains with
Ledger; Dreamer preserves its parent edition and typed child memberships.

Actual source inspection: latest semantic edition
`semantic:466879b8c44563a9f24891b66020ab1a` has 7,477 Chapters, 44,704 Topics,
14 Bodies and four Libraries over its exact older reading edition. Build and
operate resolves 91,948 unique message revisions, 7,574 units and 134,878
placements. This is not the latest 198,142-message captured-corpus denominator.

A correlated parent lookup initially exceeded the two-second read deadline.
Extracting the selected key once removed repeated whole-document extraction;
all four flag-linked Chapters then resolved in 0.344–0.353 seconds. Three contain
four exact copied summary fragments replaced with notices; the fourth has no
copied fragment in its displayed fields. All parents remain navigable. Saved
safe citation and per-request RSS/timing evidence remain in ignored runtime
receipts; no sensitive originals were copied into this source repository.

## November 4 qualification

All 69 Python cases and six transport cases passed. The browser verified the
Hapa Protocol Topic → proposed Chapter → reading Turn → exact 157-character
original message, including dated role, branch placement and neighboring context.
The selected Topic resolves 655 unique message revisions across 137 units and
655 placements. Member buttons distinguish execution segments from Chapters and
Turns. Search generations prevent an older response from replacing a newer query.

The saved safe Chapter citation is now represented in visibility history as one
partially masked output, with its exact reason/reference and zero whole-output
hiding. The owner flags and original database were not altered. This completes
the scoped existing-history reader; recurring synthesis, new capture, global
correction propagation and authored narrative production remain separate work.

## Library dashboard — November 7

The Library landing page now combines source-backed inventory, a visual collection
map, actual named subject groups, a Chapter/Volume source-date timeline, date
coverage and word counts, current-day capture status, and a persistent collection
browser. Semantic Chapters/Topics/Bodies/Libraries, the Volume campaign's own
Chapter inputs, and Dreamer-authored Narrative are explained as distinct layers.
Their counts and words are not summed into a fictitious unique corpus total.

Data is reused from existing metrics, semantic edition/node and overview APIs.
The dashboard reads saved measurements every 15 seconds while Library is active;
native metric collection retains its existing five-minute observer cadence and
pause controls. One coalesced refresh owns one timeout, cancelled on navigation;
no worker, service restart or new corpus scan is introduced. Source failures keep
last-good data with explicit freshness/error text; missing measurements are not
zero. Subject names reload when the semantic edition or visibility policy changes.
The collection browser and chart selectors survive dashboard updates.

Timeline periods reuse the existing exact daily/weekly/monthly coverage aggregates
from pinned Turn dates. The chart is not publication activity. Source edition/save
dates remain labeled independently; today's unknown capture is not reported as
zero work. Coverage bars show records with at least one resolved date, with partial
and wholly undated counts separately visible. Full metric inspectors remain linked.

Subject groups retain the native edition's proposed grouping, names and source
reader; no new taxonomy is inferred from summaries. The dashboard states the
number shown versus total, and opens all groups through the existing paged reader
when the native page is incomplete. Original Volume catalog/search, hierarchy,
Turn reader and Narrative all remain accessible. UI, API and CLI still share the
existing native reading contracts; this is an integrated view over those contracts.
