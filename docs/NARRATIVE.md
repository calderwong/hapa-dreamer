# Narrative ledger and curation

Status: local ledger, curation and cycle integration delivered; whole-app release
and independent human qualification remain separate. See
[media/Narrative acceptance](MEDIA_NARRATIVE_ACCEPTANCE.md). Dreamer owns private narrative drafts,
hierarchy manifests and synopsis editions. Native Turns, Library interpretations
and canon remain at their existing owners. Accept means accepted for this local
narrative, not factual verification, canon promotion or native publication.

## Existing archive versus new Dreamer writing — November 6 correction

The previous Overview label “Readable story: 13 entries” counted only current
Dreamer-local `narrative_entry` heads. Those records were authored during this
build (November 4–5 Pacific), including selected Turn/Library/media interpretations
and creative Lore. It did not count the pre-existing historical archive. Calling
that the Hapa story was misleading; a full cross-collection historical narrative
has not been reconciled or accepted.

Overview and Narrative now show an **Existing Hapa archive** table with direct
reading links. The Volume inventory comes from the dated saved `turns-library`
source observation; hierarchy metadata is read from the existing native semantic
edition API. Counts are not hardcoded or summed. At verification: 2,587 Volume
records from 18,041 chapter inputs (430 saved batches, three author lanes in the
October 4 campaign); latest semantic edition has 7,477 chapters over Turn range
1–15,415, saved September 27 Pacific. Collections overlap and include non-Hapa
material. Volume records are synthesis objects, not necessarily full books.

Local writing counts, time charts and the selected-source summary are now labeled
as Dreamer-local. The archive remains with its owners; no copying, re-generation,
native worker resumption or policy change occurred. Syntax checks and live browser
checks cover the changed Overview/Narrative panels and direct chapter link.

Further existing writing was located through Second Brain article
`article:e1bb805dbd7da6c6`, “The Story of Hapa — private draft editions and current
knowledge”: two 36-chapter creative books, *The Unfinished Song* and *The Shores
We Keep*, with owner routes in Writers Room/Wisdom Studio. This source record
reports draft editions, not accepted canon or a verified complete build history.
Those books are not yet a dedicated Dreamer collection. Prioritize reconciling
existing historical content and making it readable before generating another
small replacement narrative or polishing acceptance checks.

Entries retain factual/interpretive/Lore layers, expressed ideas, participants,
time uncertainty, tensions, decisions, outcomes and open questions. Attribution
records author, agent instance, model, recipe, prompt reference and narrator
separately; unknown values are explicit. Related exact editions connect goals,
research, Cards and source-grounded sibling entries. Lore cannot establish facts.

Chapter → Book → Volume manifests pin ordered exact member editions, organizing
question, scope and omissions. Native Ledger reading units, semantic Chapters and
campaign Volumes keep their original levels; source mappings never rename them.
Overlapping members reuse exact citations; counts distinguish citation identities
from native source identities and never imply independent factual support.

Typed new editions retain the previous edition commitment and a change reason.
Accept/defer/reject and collection sealing append attributed review events. Sealing
freezes that exact manifest; subsequent changes are linked amendments/new editions.
Drafts do not replace the last accepted synopsis. A later explicit deferral or rejection of
an accepted edition withdraws its local selection, preserving review history.
Current source access governs every read and review; a restricted selected synopsis
is visibly unavailable rather than silently replaced with another draft.

Synopsis text is plain rendered text. Its body includes any intended headings,
captions and visible citation words. The record title, interface labels and hidden
link targets are metadata outside that body. Unicode-whitespace word counting
uses Python str.split, maximum500, with text digest and counter version. No silent
truncation or Markdown-dependent counter. Invalid replacements never commit.

## Process, storage and recovery review

Source recovery point c4b21a2 plus retained immutable control/event prefixes. No
schema migration, native write, subprocess, thread, model call, scheduler or media
copy. Use the existing bounded record transaction and append-only event journal;
review intent, optimistic review/publication checks, event and response commit
atomically. No ambiguous automatic retry; reuse the saved request key. Existing
128 MiB aggregate database/journal/control cap and8 MiB reserve apply.

One view admits at most1,000 narrative editions,1,000 review events,256 traversed
members and64 citations per authored edition; metadata/response ceilings are
4 MiB/240 KiB. An oversized view refuses explicitly. Per-query SQL bounds remain
five seconds, native permissions retain existing bounds. No full corpus or media
inventory. Current expected selected workload: five existing narrative records,
a handful of source-linked additions/corrections and one maintained synopsis.
One edit is at most256 KiB and reuses all referenced evidence. No new recovery
snapshot or independent-device restore claim. Existing HTTP/interruption harness
topology remains unchanged; new domain fixtures create no children.

## Shared surfaces

Narrative opens the selected synopsis, timeline and table of contents. Read exact
editions, expand their evidence, follow related work and preserved amendments,
compare a proposed synopsis with the accepted one, and save attributed reviews.
Create or amend entries and ordered collections; seal an accepted collection.
The private export shows readable selected prose and its exact citation manifest.
Changes accepts a journal cursor; browsing does not silently write a read marker.

CLI readers: `narrative`, `current-synopsis`, `narrative-detail ID --revision N`,
`narrative-changes --after N`. `save-record FILE --request-key KEY` proposes an
edition. `narrative-review FILE --request-key KEY` appends an attributed decision;
`narrative-export FILE` returns a selected private manifest. API equivalents are
authenticated `/v1/dreamer/narrative`, `/current`, `/detail`, `/changes`, `/review`
and `/export`; the latter suffixes are under `/v1/dreamer/narrative`. Existing
POST `/v1/dreamer/records` creates editions. Reviews bind exact record commitments
and expected review/selected synopsis state, refusing concurrent changes.

Excluded editions retain visible identities/reasons. A selected synopsis becoming
restricted reports accepted-unavailable. A new draft never silently replaces it.
Unknown chronology, incomplete source coverage and omitted scope remain visible.
Native flags remain at their owner; local curation cannot override them.

Full native narrative publication and independent compression-quality acceptance
remain separately tracked work. Integrated cycle proposals are described below. Authored local
curation must not imply that every source or historical period was covered.

## Selected live qualification — November 4, 2026 (Pacific)

Source 97d6cdd introduced the shared contract. Eight real authored editions use
three pinned human messages and one pinned Library Volume. The selected synopsis
record:913620dcded5fc8db24c8f19 edition2 contains261 words; a Codex-attributed UI
review selected it locally. Volume record:5321e2f8271ad5b60f7e51c1 edition1 was
accepted and sealed through the UI. Its seven exact record editions cite four
native identities. The prior Book edition still pins the prior Chapter edition;
corrections did not rewrite earlier membership or sources.

The Library comparison preserves its packet-scoped absence statement alongside
the recovered original human Avatar request. It explicitly leaves implementation
unverified and model interpretation non-independent. An undated creative entry
links to its factual sibling. These are four selected origins, not an ecosystem
history census or independent human quality acceptance.

UI qualification covered selected synopsis acceptance, volume review/seal,
readable private export, keyboard Escape and390px layout (body390, main379).
Default viewport restored; no captured browser warnings/errors. The selected
seven-edition export serialized37,233bytes. Context retained the accepted synopsis
within23,568bytes of its24,000-byte budget before the later Card candidate.
Evidence and private receipts remain in ignored data; screenshot is at the
workspace outputs/hapa-dreamer/NARRATIVE_PREVIEW.png.

Tests:123 cases passed in4.627s; nine narrative cases passed after exact-member
input validation; six browser-transport cases passed. Coverage includes500/501
non-ASCII-whitespace boundaries, accepted-old versus draft-new selection,
optimistic review conflicts, malformed references, amendment/seal preservation,
withdrawal visibility, private export and replay after reopening. Existing HTTP
and sequential process-interruption fixtures ran; this adds no independent-disk
restore or new process-kill claim. User-facing previews explicitly say when they
are excerpts and route to the complete exact edition.

Lore co-production also prepared The Source Lantern: six-field candidate
record:cd613c96c24bacdeded77909 edition1, exact set record:bda98a4c171d1fecd5e05921,
design-review run art:1ce6aa72747b830f69d4736f. It retains the image prompt and
same-source narrative references. Model selection is visibly pending; no provider
was called and no native durable Card, origin core or artwork is claimed.

## Source-linked compression fidelity — November 5

**Assess fidelity against sources** compares one exact edition with the evidence
it cites directly or through pinned members. Add 1–24 checks for caveats, dissent,
negative results, open questions, intention changes, source dependence or material
claims. Each records an exact source quote, target prose field, matching summary
quote (blank for an omission), outcome, criticality and reviewer explanation.
Source membership, current access and verbatim quote matches are checked before
one atomic append. Semantic support is the attributed reviewer's judgment.

Fidelity is separate from schema validity, coverage and local curation. States
are not assessed, needs revision, inconclusive, or preserved in reviewed sample.
An omission does not rewrite or unselect prose. New corrected editions retain
old citations and pinned membership; fidelity reviews do not carry over silently.
Each new Volume's assessment returns to the cited evidence beneath its pinned
Chapters. Agreement between models never creates independent source support.

CLI `narrative-fidelity FILE --request-key KEY` and POST
`/v1/dreamer/narrative/fidelity` use the same domain action. Supply `record`
(id/revision/digest), `author`, `scope`, `expected_fidelity_seq` and `checks`.
A check contains `category`, `outcome` (preserved/omitted/distorted/unresolved),
`critical`, `evidence_id`, `source_quote`, `field`, `summary_quote`, and `reason`.
Quotes/reason/scope are capped at 2,000 characters. Exact request replay returns
its saved result; concurrent assessment changes refuse. Detail, current synopsis,
changes, selected export and context expose the review through existing readers.
No new store, native write, model execution or background process is added.

Live qualification found an omitted empty-focal execution caveat in synopsis 2.
Corrected Chapter 3, Book 3, Volume 2 and synopsis 3 preserve that negative result,
unverified research/storage claims and the packet-versus-corpus disagreement.
The selected synopsis is 282 words. Earlier editions and the sealed Volume 1
remain readable; all four sources expand. The browser saved the omission review,
then verified the corrected sample, old edition, keyboard source access and
390px layout (document 390, dialog/scroll 343). API/CLI/domain readback agrees.
These are selected agent reviews, not independent human or whole-history proof.

The 298-test suite passed; final five fidelity and two context cases passed after
small validation/context refinements. Coverage includes correction propagation,
old citations, two model interpretations sharing one origin, review conflicts,
atomic quote/access refusal and mandatory context qualifiers. Six transport
checks retain authentication/replay behavior. Private receipt and screenshots:
`outputs/hapa-dreamer/fidelity-acceptance.json`, `fidelity-review.png`,
`fidelity-narrow.png` and `fidelity-context.png` in the parent workspace.


## Maintained Narrative in Lore/Card cycles — November 5

New UI Lore/Card cycles use `maintain_narrative: true`. First save or reuse a
complete attributed Lore edition through the existing Narrative editor, including
its source-grounded sibling. Save Card consideration in the same cycle: new
six-field designs, exact existing concepts, or an explicit no-candidate reason.
That work commits before the hierarchy proposal phase and stays readable while
Chapter, Book, Volume and synopsis decisions are unfinished.

**Complete Narrative proposals** then records an exact proposed edition or an
attributed no-change reason for each of the four levels. Create/amend opens the
existing editor and returns to the same proposal form with prior choices retained.
Each proposed edition must cite the cycle's evidence directly or through pinned
contents; historical members may retain their older sources. Use meaningful
changes to decide boundaries. An unchanged level creates no empty collection.
Pickers show up to 100 current editions and retain newly saved exact editions.

Completing proposals does not select a new synopsis automatically. The cycle
shows current local curation/fidelity states and opens each exact edition for
accept, edit, defer or reject. Review returns to the originating cycle. The last
accepted synopsis remains until an explicit attributed decision selects another.
The saved context includes all four proposal decisions and a dated review snapshot;
later reviews update the live cycle, never the historical handoff.

UI/API/CLI share the existing `cycles/prepare` and `cycles/advance` actions:
prepare stage9 with `action: lore_cards, maintain_narrative: true`; first advance
supplies `bundle.narrative_record` (exact id/revision/digest) or a new typed
`bundle.narrative`, alongside the ordinary Card bundle. The pending stage reports
`narrative_phase: awaiting_proposals`. The next advance supplies
`narrative_proposals: {actor, decisions}` with chapter/book/volume/synopsis keys;
each has `disposition: proposed|unchanged`, `reason`, and an exact `record` when
proposed. Completion reports `proposals_complete`. The existing `run` reader
returns `narrative_review_state`. Legacy plans without the flag preserve their
original behavior; no saved cycle is silently migrated.

No new store, schema migration, native dispatch, model, media copy or worker.
Each phase reuses the bounded transaction and request-key replay. Completed Lore
and Card outputs survive interrupted proposal commits. At most six stage9 output
references and four decisions are added under the existing control/response caps.
Source rollback is871d73e plus retained immutable editions/events. The selected
real authored work reserved2MiB incremental control growth within the128MiB cap;
admission showed22,301,888bytes used and80,224,256bytes database growth available.

Qualification:396 full application tests passed; the four targeted cycle cases
also passed after adding dated-context immutability coverage. The browser saved a
synopsis amendment, retained earlier proposal choices, completed the same cycle,
explicitly accepted the new synopsis and traversed its hierarchy/source links.
390px layout, keyboard navigation, API/CLI/domain parity and empty sampled error
logs passed. The synthetic server exited and removed159,994bytes of temporary data.

Real selected acceptance joined three human Turn citations, one Library Volume
and one existing video analysis. The Glimpse and the Echo now has a typed second
Lore edition with a source-grounded sibling. A new Chapter and Book join Volume3;
synopsis4 is358words. Earlier synopsis3 and sealed Volume1 remain readable.
One existing six-field Card is reused in a new occurrence/set and prepared queue;
no artwork or native publication ran. The cycle and its context retain all four
proposal decisions and attributed local reviews. This is selected agent-reviewed
integration, not complete historical coverage or independent human quality proof.
Private evidence: `outputs/hapa-dreamer/narrative-cycle-acceptance.json` and
`narrative-cycle-real-acceptance.json` in the parent workspace.

## Current ecosystem and progress edition — November 5

Synopsis5 of record:913620dcded5fc8db24c8f19 is a380-word current account of Hapa's
intentions, demonstrated selected outcomes, unfinished integration and scope.
The [current ecosystem assessment](CURRENT_ECOSYSTEM.md) compares17 exact owner
files with the earlier review: Ledger status and Overwatch README/core changed;
Graphify's six inspected files did not. Two attributed Truth correction proposals
record the changed conclusions. The old native observations remain unchanged.

A new factual entry, Chapter and Book join Volume4 while preserving both earlier
Books and all prior editions. Ten exact-source fidelity checks retain material
progress claims, the original dashboard intention, partial Photos coverage,
Library empty-focal and unverified-claim caveats, and sampled video uncertainty.
This is agent-attributed local curation, not independent human quality acceptance
or comprehensive ecosystem coverage. Native Lore/Card custody remains separate.

The served app shows the selected synopsis in Overview. Browser qualification
followed synopsis → Truth correction → assessment → exact source expansion,
and synopsis → original human Turn → return. Keyboard activation/Escape and the
preceding synopsis edition worked. At390px, the page measured390px and the detail
343px with no horizontal overflow; sampled warn/error logs were empty.
UI/API/CLI/domain agree on the saved edition; reads appended no Dreamer events.
The running app was reloaded once to load the new allowlisted source. An initial
bind refusal was checked for an exited old process and no listener before retry.

No application logic changed and the411-test implementation result is reused,
not reported as a fresh test run. Exact record, source and receipt hashes plus
live proof are in parent outputs/hapa-dreamer/current-ecosystem-{acceptance,live}.json.
This advances maintained content and selected navigation; it does not complete
the six full dashboard journeys or waive the remaining board dependencies.
# Growing narrative editions — November 15

Amendments can retain their own exact preceding edition's citations without
reattaching historical sources as a new agent input. Only newly introduced
citations must be in the current cycle/input batch. Current source permissions,
the expected revision, and append-only edition history still apply.

Typed Chapters/Books/Volumes admit up to64 **new** citations per amendment.
Their total membership is bounded by a128KiB serialized edition rather than
the former128-member count. Larger content should be organized into linked
Chapters/Books; no source or member is silently discarded.

Narrative detail reports complete union counts and the first40 coverage items.
**Read more source links** continues the same pinned edition. API
`GET /v1/dreamer/narrative/coverage?id=ID&revision=N&after=CURSOR&limit=40`
and CLI `narrative-coverage ID --revision N --after CURSOR` expose the same pages.
Direct contents remain navigable independently of the coverage page. The former
256-edition coverage cutoff is removed; the shared permission traversal's1024
edition safety boundary remains. This covers the current frozen media narrative,
not an unlimited single-volume graph.

Private export now returns `after` and `next_cursor`. Continue with the same
exact selected editions and the returned cursor. Each page contains up to32
editions with a96KiB target (one edition may be up to128KiB); citations and reviews
belong to that page. **Read next export page** exposes continuation in the UI.
The final page has a null cursor. A page is never described as the whole export.
Access is rechecked on every page, including restrictions in descendants.
