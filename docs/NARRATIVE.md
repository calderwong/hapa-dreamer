# Narrative ledger and curation

Status: implementation in progress. Dreamer owns private narrative drafts,
hierarchy manifests and synopsis editions. Native Turns, Library interpretations
and canon remain at their existing owners. Accept means accepted for this local
narrative, not factual verification, canon promotion or native publication.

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

Full native narrative publication, cycle-generated proposals and independent
compression-quality acceptance remain separately tracked work. Authored local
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
