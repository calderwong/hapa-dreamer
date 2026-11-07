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
