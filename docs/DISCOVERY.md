# Unified discovery and frozen selections

Status: scoped live dashboard, API and CLI discovery verified, November 4, 2026. Owner: Hapa Dreamer. Search covers current
saved evidence and pinned passages, latest authored editions, runs and Card queue
items. Native full discussion/Library indexes remain separate linked readers;
this is not an account-wide or media-content search claim.

Queries use literal, Unicode-casefolded title and saved-text matching, explicit
type/kind/source/state filters, and title or date ordering. Source time and saved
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

Remaining DRM-43 scope includes broader native cross-source facets and media
asset discovery; full native discussion/Library indexes remain linked readers.
This scoped search does not imply complete ecosystem acquisition or independent
source support. Filtered omissions and source restrictions have separate counts.
## Selected-context continuation

An opened frozen selection offers **Prepare context from this selection**.
It passes the saved selection ID to the shared context compiler, retaining exact
membership, original search/date criteria, source watermarks and current access
notices. Saved queries must be executed and selected first. See [context](CONTEXT.md)
for the bounded packet, purpose/next-action proposal and export contract.
