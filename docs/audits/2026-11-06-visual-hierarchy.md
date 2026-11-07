# Dreamer visual hierarchy audit — November 6

Scope: app shell, panels, tables/readers, shared details, Execution flow and its
capability inspector. Sources: web/style.css:2, web/human.css:2,
web/metrics.css:7, web/execution-flow.css:1, web/execution-flow.js:4.
Evidence: Calder's 8:16 PM screenshot of Photos & videos detail; existing live
execution-flow.png. User explicitly requests app-wide visual differentiation.

## Before

| Surface | Tokens / identity | Components | Motion | Operator usefulness | Protocol | Total |
| --- | --- | --- | --- | --- | --- | --- |
| Shared app and details | 1 | 1 | 2 | 1 | 2 | 7/10 B |
| Execution flow inspector | 1 | 0 | 2 | 1 | 2 | 6/10 C |

- P1 typography: 12–15px text and headings flatten meaningful distinctions.
  Main labels/values lack hierarchy; body prose competes with metadata.
- P1 content grouping: shared dark surfaces nearly merge; capability detail is
  an uninterrupted column without clear inputs, outcomes or action regions.
- P2 semantic identity: cyan dominates content, controls and flow; the existing
  NeonBlade category hues are mostly unused. Do not confuse category with status.

## Change direction

Keep the existing dark NeonBlade palette and functionality. Apply a coherent
16px reading base, 28–32px titles, 22px panel headings, 18px subsections and
14px supporting text. Strengthen surface separation and table row/header rhythm.
Use labeled category accents (protocol cyan, data/node blue, media violet,
Lore rose, work gold); reserve state labels and status chips for outcomes/holds.
Build a two-column capability inspector with a prominent workflow sentence,
input/output cards, execution block, distinct limitation callout and action area.
Preserve all content, links, controls, updates, keyboard and reduced-motion rules.

No backend/pipeline changes, new dependency, font download or data migration.
Verify actual desktop/narrow views, detail selection, chart labels and contrast;
reuse existing functional tests rather than rerun backend suites.
