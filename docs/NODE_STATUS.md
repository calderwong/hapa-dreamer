# Node status wherever nodes are referenced

The shared strip answers: GitHub publication, branch synchronization, documentation
coverage and Hapa protocol assessment. Each opens a human-readable explanation,
exact checkout, branch, dirty state, check dates and source checklist. The Nodes,
Truth and assessment tables bind exact paths. Other readable node mentions across
all pages and readers are annotated from current inventory aliases; ambiguous
names open all matching locations rather than selecting one. Raw code/JSON,
editable fields and navigation are not rewritten. Historical prose stays intact;
the adjacent strip explicitly describes current status.

Board rows and owning-work task cards use explicit board-to-repository mappings,
so a similarly named copy does not receive another checkout’s status. Boards
without a mapping say so. Friendly names such as “Subscriber App” also resolve;
multiple matching checkouts remain a choice. Prose annotations retain the node
name beside the four values when their status refreshes. Documentation badges
state Partial, Coverage present, or Not established alongside the indicator count;
Coverage present is source coverage, not a certified documentation review.

GitHub **On GitHub** requires a successful authenticated GitHub API read through
the installed `gh` account. No GitHub remote means **Not linked**, not proof there
is no unlinked publication. A failed read is unknown/unreachable, not absent.
The tracked remote/branch is selected first, then origin/current branch, then a
sole GitHub remote. If that branch cannot be read, GitHub’s actual default branch
is compared with an explicit fallback label; local branch publication is not inferred. Multiple otherwise-unresolved remotes and detached heads
remain explicit. Other configured GitHub remotes are retained in details.

Sync compares live GitHub's branch commit with local HEAD. Counts come from local
Git ancestry when both objects exist, otherwise GitHub's compare endpoint. Same,
GitHub behind, ahead, diverged, unpublished branch and unknown are distinct.
Working-tree changes are independent: even equal commits do not mean local work
has all been published. Dirty inspection includes untracked directory entries;
submodule internals are excluded. No fetch, push, pull or repository modification.
**Check this node now** queues an exact inventoried path through POST
`/v1/dreamer/node-status/check` or CLI `node-status-refresh --path PATH`.

Documentation reuses the 15 current source indicators and actual file/word counts.
Protocol reuses UI/CLI/API checks and links their exact findings. Keyword/source
coverage is **review needed**, never a certified behavioral pass. This feature
reports the existing assessment; it does not run all apps or certify them.

## Updating and interfaces

`GET /v1/dreamer/node-status[?path=...][&watermark=...]` and CLI `node-status
[--path /absolute/root]` share the saved reader. Browser refresh is every 15 seconds,
with compact unchanged responses. One observer rotates through the full node
inventory (no top-N cap), prioritizing current Node Map roots on first observation.
Every location is due again 30 minutes after its check; this is a target cadence,
not a guaranteed time if the backlog or network is slow. Existing measurement
pause/resume controls apply; Measure Nodes now also queues repository rechecks.
The six-hour documentation/protocol cadence remains independent. A failed probe
retains an explicitly dated last-good result. Pending and stale states stay visible.

## Process, storage and interruption contract

Owner: Dreamer's existing server loop. One file-based Python worker at a time,
using its exact interpreter with `-E -s -B` and role sentinel. It runs sequential
`/usr/bin/git` reads and `/opt/homebrew/bin/gh api` GETs. No shell. Maximum one
worker plus one command concurrently; `gh` may consult the OS credential helper.
Environment allowlist: PATH, HOME (existing GitHub account only), LANG, disabled
Git optional locks/global/system config and terminal prompts, disabled GH prompts
and pager, worker role. Repository fsmonitor/hooks/auto maintenance are disabled.
No inherited evaluation flags, loaders or authentication tokens; no token output.

Each command has a ten-second read timeout; each root has a 45-second watchdog,
not a task deadline. Parent owns a fresh process group, TERM/one-second grace/KILL
and wait on completion, timeout and shutdown. No automatic immediate retry;
failed roots remain recorded and re-enter the normal later cadence. Server stays
responsive while checking. Other app workers retain their separate existing limits.

Scope initially about 458 node locations; exact count follows measured inventory.
Most checks need local reads only; GitHub roots require 1–3 network reads. Initial
forecast: seconds per root normally, slower network up to the per-root watchdog;
roughly 15–45 minutes for the first rotation, to be refined from observed results.
No overall deadline. Each root commits before the next starts; interruption can
replay at most one root, never completed roots that are not yet due.

Compact latest/last-good metadata is capped at 4 MiB inside the existing 128 MiB
Dreamer aggregate control allocation, including normal database/journal admission.
Anonymous scratch is at most three 1 MiB streams (worker output plus one command's
stdout/stderr); worker file-size limits enforce stream bounds. No source/media
copies, fetched Git objects or persistent logs. Current Git source commit and
existing append-only histories remain recovery sources; no restoration work.

Verification uses a file-based fixture for real Git changes and mocked remote
responses, plus one real service/UI check. Reuse unaffected app checks. No broad
fleet runtime testing or native pipeline execution is part of this feature.

## Rollout interruption — November 6

Calder reported repeated foreground windows. The new checker was stopped and
`node_status_paused` was persisted; do not resume it without diagnosing the actual
trigger. Foreground Terminal restarts and preview interaction also stopped. Saved
results remain readable with a paused label. The exact source of repeated windows
is unconfirmed; GitHub authentication/OS prompts are a hypothesis, not a finding.
The dashboard may run headlessly with this checker paused. Do not use `open -a
Terminal` or manipulate Calder’s active browser for verification.

### Cause established and maintenance corrected

Calder identified the windows as Terminal. The inspected restart helper contained
`open -a Terminal` and was invoked repeatedly during maintenance. Each invocation
could open/foreground a new window; stopping the server did not close earlier
Terminal windows. This was repeated manual launch amplification; no autonomous
infinite restart loop was established. Earlier credential-prompt speculation was
not supported and is superseded by this finding. The helper now refuses execution.

The dashboard runs under one tool-managed process handle with no GUI launcher.
Repository probes execute the fixed Python/Git/GitHub CLI paths, not Terminal or
`open`. A regression check proves 100 successive polls start only one worker.
The temporary checker containment pause is cleared after that diagnosis and fix;
other native pauses are unchanged. Window reuse/repetition checks are now in
global instructions, Hapa standards, process/dependency guidance and app AGENTS.
Terminal remains allowed when useful and controlled, per Calder's clarification.


Origin details inherit the retained source reviews described in
[Repository assessment](REPOSITORY_ASSESSMENT.md). The same node identity and
assessment are used from the status strip, Nodes/Boards, Truth and Execution flow.
GitHub sync, documentation and protocol indicators remain independent: resolving
origin does not change them to passing.

## Card-grid placement — November 7

Automatic status annotations for full Card buttons/links stay in a single grid
cell with the originating Card. An attached **Nodes mentioned in this item**
footer holds the separate status controls; clicking the Card still opens its
content, and clicking status still opens the repository assessment. Multiple
node mentions reuse that footer, and repeated annotation does not add grid cells.
Inline mentions retain their existing placement. This fixes the Library's
hapa-music-viz strip appearing as a detached, mostly empty Card-sized column.

Regression: `node tests/test_node_status_placement.cjs`; real Library Volume and
repository-status opening checked. Static files only; no service restart.
