# Protocol guide — human reading and applicability

Owner: Hapa Dreamer. Implemented local prototype, November 7, 2026.
Entry: Overview → Protocols. Source: current Second Brain protocol-tagged articles.

## What the user gets

A composition chart distinguishes shared-standard articles, operating guides,
teaching Cards, dated evidence/reviews, story/creative references and navigation.
The total remains the actual source registry population, not a claim of distinct
standards. On initial review, 426 entries included 189 Book 1/2 story records and
one other creative-context record. Nothing was deleted or relabeled at its owner.

The three-entry reading path presents shared grounding, task entry and the
canonical operating standard. Nine activity-specific recommendations cover
process control, interruption, storage, efficient context, coherent delivery,
knowledge writeback, interface design, telemetry and service recovery. Each has a
purpose, trigger and rationale. This is editorial reading order, not new policy,
authorization or a compulsory preload of all recommendations.

The full catalog has purpose categories, reading-priority and record-type filters,
search across titles/purpose/owner/headings, alphabetical or recent-index ordering,
and visible 12-row pages. Search/filter applies to every indexed record; 12 is
presentation pagination, not a collection cap. Category bars show count divided
by the total. Every row opens immediately into an article reader with its purpose,
applicability, rationale, grouping basis, source owner/path/date and content digest.
The original indexed text is readable in 24,000-character pages; continuation
checks the content digest so edits cannot silently mix revisions. Source metadata
is collapsed separately from prose. Native current-source edits may postdate the
indexed copy; neither indexing nor categorization certifies runtime compliance.

## Classification and priority

`dreamer/protocol_guide.py` is the shared UI/API/CLI interpretation. It inspects
all protocol-tagged rows, source bodies, declared document types and source-owner
metadata. Reviewed exact source identities define the curated reading path;
explicit body markers distinguish draft references, route/title patterns identify
reports/teaching Cards, and documented capability families group other guides.
Unknown new families remain visible as Other operating references. There is no
inference that an unknown guide is a global requirement. Every row exposes its
classification basis and reading rationale; original tags and revisions stay intact.

Initial breakdown: 25 shared-standard articles, 147 operating guides, 11 teaching
Cards, 41 reports, 190 creative references and 12 navigation records. Articles may
be related versions or summaries of one standard; these are not unique-policy counts.
There are 10 populated purpose categories. New source content can change the counts.

## Refresh, limits and interfaces

The existing enabled five-minute metric observer rebuilds this guide; the existing
15-second UI refresh reads it. Filters and sorting survive view redraws. No model,
new scheduler, worker, import, media copy or background service was added. Analysis
reads at most 12 MiB of indexed article bodies in memory; the initial catalog is
about 3.15 million characters. Exceeding the budget retains the last good measurement
and surfaces the error. Compact interpretation is about 607 KB before compression,
inside the existing 12 MiB source / 24 MiB shared metric allowance. Full bodies stay
with Second Brain, not in Dreamer’s saved catalog.

- `GET /v1/dreamer/metrics?group=protocols`: guide, full compact catalog, existing paged items and history.
- `GET /v1/dreamer/protocols/article?id=SLUG&offset=0`: indexed source text and interpretation.
- `python -m dreamer metrics --group protocols`: same catalog.
- `python -m dreamer protocol-article SLUG --offset 0`: same reader.

Article lookup is restricted to current protocol-tagged rows; it accepts no file
path or arbitrary URL. The 256 Ki-character individual reader ceiling refuses
oversized records explicitly rather than silently truncating them. Browser source
rendering uses text nodes, not injected HTML. General measurement history and raw
article browsing remain accessible below the guide. Documentation stays separate.

## Verification

Six targeted guide cases cover creative/reference separation, standard priority,
unknown families, source excerpt selection, complete catalogs, refresh, missing
articles and paged source reads. The 13 affected metric cases also pass. Live
browser checks verified composition, filters (190 creative references), search,
full source reading and the 390px layout without horizontal overflow. Desktop
layout and quiet focus behavior were inspected; human design acceptance is separate.

## Top-level Hapa Protocols — November 7, 2026

**Hapa Protocols** is now a first-class navigation destination. Overview's Protocols
measurement links here. The master sweep is integrated into Dreamer, alongside
its existing indexed article reader; the standalone research HTML is no longer
the primary app experience.

The view separates counting units:

- **Source records** are occurrences in the requested Avatar Builder, Dev Proto,
  Second Brain and Wiki sweep, including saved subscriber projections and media
  variants. They are not unique adopted standards.
- **Named families** group related normalized names and reviewed aliases for
  browsing. Grouping retains original titles, native identities and source state;
  it neither merges records nor establishes semantic equivalence.
- **Reviewed entries** have authored purpose/application summaries. The complete
  catalog additionally retains source-stated applications, clearly labeled
  category-based suggestions, and explicit missing-purpose cases.

Find & apply defaults to the reviewed guide. All families remain searchable by
name, alias, purpose and application, with role, application-area, source and
sort controls, complete pagination and immediate family detail. Detail includes
source-specific descriptions, aliases, declared types, recorded state, digests
and native references. Deleted subscriber observations are not claims that a
native Card is deleted. Inventory & coverage supplies role and application-area
charts, per-source counts, application-basis counts and overlapping diagnostic
signals. Redundancy & naming embeds the complete reviewed comparison tables and
recommendations. The indexed reader retains the narrower Second Brain registry
and its genuine measurement history.

### Freshness and scope

The four-owner research edition is read from the existing private registered
artifact `../outputs/hapa-protocol-master/master.json`; it is not copied into
another database or bundled with public source. The page checks this completed
edition every 15 seconds while open, with a manual check. File changes invalidate
the bounded cache; changed content returns a new digest. No new native sweep,
worker or schedule is launched by opening/checking the view. The completed sweep
time and current check time are separately displayed. Source collection remains
the deliberate workflow documented beside the artifact. This limitation is
visible; automatic all-source recollection is not claimed.

The independent Second Brain registry continues under the existing metadata
observer. While its reader is open, new measurements update without resetting
focused search controls. A failed inventory read leaves the displayed edition
visible with an error; absence does not become zero. No invented historical
series is drawn for the one completed master edition.

One in-flight UI check, one successor timer, and an active-view token bound
polling to the current view. Manual checks cancel the pending timer. Navigation
cancels it; polling never starts a process or opens a window. The server reads at
most 24 MiB for the master and 128 KiB for review text; API pages contain at most
100 families or source representations. Every source membership must reconcile
and occur in exactly one presentation family. The master artifact remains private.

### Shared interfaces

- `GET /v1/dreamer/protocols/inventory?watermark=…`: totals, counting scope,
  role/category/source breakdowns, collection coverage and completed edition.
- `GET /v1/dreamer/protocols/families`: `q`, `role`, `category`, `reviewed=yes`,
  `source`, `flag`, `order=priority|title|records`, `after`, `limit`.
  `flag=multiple-records` selects all families with more than one occurrence.
- The same family endpoint with `id=HP-…` pages source representations.
  A supplied old `watermark` refuses mixed-edition pagination.
- `GET /v1/dreamer/protocols/review`: the existing authored naming/overlap review.
- CLI: `python -B -m dreamer protocols`, `protocols --review`, and
  `protocol-families` with the same named flags.

These are authenticated, read-only views of fixed registered artifacts. Family
IDs cannot request arbitrary files. Original source readers and histories remain.

## Practical depth and original-source reading — November 7, 2026

Open **Hapa Protocols → Find & apply → an entry**. The 106 reviewed entries now
have individually authored practical explanations: meaning, application steps,
an explicitly illustrative worked example, expected outcome and exceptions.
The initial guide edition contains 19,599 words across 70 operating protocols,
22 teaching Cards, five workflows and nine supporting/index records. Supporting
records explain their role and route to substantive guidance; they are not
promoted into operating authority. Thin original content is stated honestly.

The expanded guide appears before identity/representation details. A section
navigator, numbered steps and distinct example/outcome panels make it readable.
Search includes the guide body, so examples and application details are discoverable.
The other 3,293 named families retain their source-derived descriptions and source
reading; they have not been falsely marked as expanded or reviewed.

**Read complete source** opens the selected original document; each representation
also has its own read action and, where resolved, a native-source action. Markdown
files and indexed articles retain their full text. Card readers expose complete
supported descriptive fields, including mechanics, skills and prompts, without
copying media or exposing internal runtime/credential metadata. Long text continues
in 24,000-character pages with a source digest guard. A changed source interrupts
pagination instead of mixing revisions. The reader compares the representative
source with the guide's authored receipt and flags drift when that source is opened.
Missing, empty, unsupported and oversized sources produce visible explanations;
they never become invented instructions. Back navigation returns to the family.

### Interfaces and refresh

- `GET /v1/dreamer/protocols/families?id=...` returns `guide` and `guide_edition`.
- `protocol-families --id ...` returns the same practical guide.
- `GET /v1/dreamer/protocols/source?id=...&ordinal=0&resolved=0&offset=0&digest=...&watermark=...`
  reads an exact inventory member, never an arbitrary supplied filesystem path.
- `protocol-source FAMILY --ordinal 0 [--resolved] [--offset N --digest SHA]`
  is the same source reader through the CLI.
- Inventory telemetry includes expanded guide count and authored word count,
  separately from source observations, named families and reviewed syntheses.

The existing 15-second completed-edition check now includes the private guidebook.
Updating guides changes the edition and search automatically; opening an original
source reads its current text. The authored guide is not regenerated by a poll.
Source collection and substantive guide revision remain deliberate work. A changed
master is visibly distinguished from the guide's source edition.

### Ownership, size and execution

Private authored text stays in `../outputs/hapa-protocol-master/guides.json`;
`depth/guides.md` and digest receipts retain its preparation history. Application
Git contains only reader code and synthetic fixtures. Guide loading is capped at
2 MiB, original text at 4 MiB, and Builder JSON scanning at 128 MiB with a 4 MiB
per-record bound. No full native store is copied. The complete existing research
output plus this addition remains under 47 MiB, below its 48 MiB aggregate ceiling.

This is passive reading: no model calls, native writes, new worker, schedule or
GUI launcher. Existing polling remains one in-flight request under the same view.
Source prose is rendered as text nodes, never trusted HTML or executable commands.
