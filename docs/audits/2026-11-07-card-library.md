# Card Library design review — November 7

Scope: existing Cards route, `web/human.js` old `loadCards`; new
`web/card-library.js`, `web/card-library.css`, existing app navigation/readers.
Evidence: Calder's 6:00 PM screenshot and exact source inspection.

| Surface | Tokens / identity | Cards | Motion | Operator use | Protocol | Total |
| --- | --- | --- | --- | --- | --- | --- |
| Before: local-only Cards | 2 | 1 | 2 | 0 | 1 | 6/10 · C |

P1: eight Dreamer designs stood in for the much larger ecosystem Card Library.
Local filtering could not retrieve native Cards, and the view lacked collection,
media and useful-content counts. Source locations were not navigable collections.
This is an incomplete user journey, not a missing decorative effect.

Implementation keeps NeonBlade colors and typography, adds explicit measurement
units, source roles/counts, useful-content paths, actual artwork and full readers,
and puts search before the larger diagnostic charts. Source detail is expandable;
counts and source-filter buttons stay visible. Native and projection populations
remain distinguishable. No decorative animation. Controls are labeled, keyboard
accessible and responsive; the existing modal makes selection immediately visible.

Final rendered verification and acceptance status live in the current handoff.

November 7 rendered verification: 14/14 connected collections, 86,522 source
records, 46,573 with image references, 15,065 with video references; Overwind's
2,148 records explicitly have unknown media coverage. Overview uses the identical
federated definition. Native Builder artwork and full text read successfully.
Wiki search “triadic consul” returns 43 results; Name A–Z and next page show
25–43 with 19 Cards. Previews now use actual descriptions and application examples
instead of retrieval IDs. Automatic checked time advances with filters retained.
At 390px, document width is 390px with no horizontal page overflow. Desktop
visual review confirms readable hierarchy, colored metrics and preserved tools.
Seven focused tests pass. Human acceptance remains pending.

## November 8 identity correction

The November 7 source-record headline was misleading as a Card inventory. The
updated primary tiles separate linked Card identities, multi-source Cards, source
collections and all record occurrences. Source tables show identities and records
side by side. Every Card includes source/record counts and its reader opens all
linked copies with the exact linking keys. Identity and raw-record browse modes
share full-corpus search; source filtering does not hide the other linked copies.

Names and derivation links do not merge identities. Identical Turn content remains
a separately counted review candidate. This is an identity-level unique count,
not a claim that semantic duplication has been resolved in upstream generation.
Five targeted identity cases pass alongside the existing seven reader cases.
Final live totals, UI evidence and process handle are in the current handoff.
