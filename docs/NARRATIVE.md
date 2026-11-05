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
