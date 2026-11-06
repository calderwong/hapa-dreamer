# Human usability overhaul — November 6

Calder's direct review overrides earlier agent-operated acceptance. Preserve all existing features and records. Prioritize understandable outcomes and content over receipt/check counters.

Before: tokens/identity 2, components 1, motion 1, operator usefulness 0, protocol gates 1: **5/10 C**. Evidence: web/app.js loadOverview foregrounds qualification paragraphs; web/discovery.js hides native hits and exposes many filters before results; web/library.js nativeVolume renders anonymous chapter links; web/work.js defaults to one of four saved boards. Collection membership is presented without readable member text in web/narrative.js. Existing expiry messages describe a dead end rather than unfinished work.

Build order: (1) outcome dashboard and time charts, (2) content-first Library/Narrative/Cards and discussion reading, (3) all-board and broader corpus queries, (4) durable open work independent of bounded execution windows, (5) integrated browser verification. No restoration, paid generation, or native-worker resumption. Source changes/Git and bounded synthetic tests only; no new corpus/media copies or persistent search mirror. Fleet reads stream at most 64 MiB of existing logs per request; page results and memory cache are bounded. Existing 128 MiB Dreamer control-store ceiling remains.

Acceptance: user can identify concrete outputs, read a chapter without hunting for IDs, inspect source→Lore→Card connections, view work across projects and over time, search underlying content with explicit coverage, and find unfinished media work without a task expiry. Advanced workflows remain available. Test the changed paths once at the integrated boundary; do not rerun unrelated acceptance suites.

## Delivered and checked

Implemented the order above. The initial focused 24-case run exposed one synthetic
fixture write error and one expectation tied to the old three-platform limit;
both were corrected and only those cases rerun. Added one cross-window media queue
case and one human/original conversation case; both passed. Extended the full-text
case to verify long-article continuation. Changed JS syntax and Python parsing
passed. Unrelated release/restoration suites were not repeated.

The running native app was checked through: Overview charts/flow; 199-board work
view; all eight search groups returning real Hapa matches; Library volume with
actual chapter summaries; Narrative chapter with immediate entry prose; complete
Card fields and source→design→Lore links; conversations from multiple platforms
with substantive text; all-window media counts and per-item failure detail. The
failed photo gives the actionable saved reason “Connect the registered evidence
drive,” with original failure data retained. At verification: photos 228 indexed,
3,522 pending and 1 failed; video 25,863 imported, 866 partially indexed, 754 failed,
53 backup review and 2 index exceptions. These are journaled queue states, not a
fresh census or a claim that processing is running. The old one-item latest window
is no longer presented as library-wide progress.

390px viewport: no horizontal page overflow; navigation remains accessible and
charts retain table alternatives. Desktop overview screenshot is retained at
`../../../outputs/hapa-dreamer/human-overview.jpg` outside the source checkout. Browser
console reported no errors during changed-path inspection. Human acceptance is
still pending; the user's negative review remains the latest human assessment.

No model/artwork/media worker was started, native pause cleared or source corpus
copied. Only Dreamer's single foreground web process was replaced, verifying no
children first. Three P0 revision cards (DRM-53/54/55) are in Review, and DRM-50
records the user's rejection. Earlier controls, records and histories are retained.

## Remaining product limits

The app does not yet capture every live chat window or finish whole-library media
processing. Searches cover registered local stores; full-text scanning may need
continuation and cannot find material not ingested. Narrative reading now exposes
existing content; it does not fabricate unwritten chapters. Native media work can
still need an execution grant, connected drive or explicit pause resolution; task
visibility does not claim to have fixed or resumed that underlying processing.
Native Card publication and the full integrated release remain open separately.
