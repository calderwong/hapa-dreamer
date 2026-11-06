# Bounded native artwork execution

Implemented; synthetic execution qualified, live paid acceptance unperformed. Dreamer connects the existing Builder Hell Week
engine; it does not implement another generator. An explicit allocation names
one acknowledged, frozen design handoff, image-request count, author, deadline
and separate permission to continue a paused native run. Model, quality, size
and exact prompts remain those of the saved packet. The allowance counts
requests, not dollars; model availability and actual billing remain unverified.

## Boundary design before execution

One Dreamer server owns one Electron main-only helper, with no renderer/window
or detached scheduler. The helper loads the pinned Builder engine, OS credential
resolver, external media store and native-session registrar. The pipeline may
spawn one bounded diskutil identity probe. Electron may create its platform
utility processes; these belong to the same new process group and must be
measured in the no-spend boundary proof. No process can reenter Dreamer. Fixed
argv, explicit role, PATH/HOME/UV_THREADPOOL_SIZE only; no inherited tokens,
NODE_OPTIONS, Electron-as-Node flag, shell, preload or test instrumentation.
The server owns pipes and polls them from its existing event loop. No Python
thread/worker pool is introduced. The existing explicit control reader may run
alongside the owned execution so pause remains usable.

Before each paid fetch the helper requests one permit over its private pipe.
Dreamer rechecks source permission, frozen configuration, remaining deadline
and the exact queue's local admission/review holds before allocating and before
each new paid request. Queue pause/cancel does not interrupt already admitted
work; its result may still register under the existing source/authority checks.
See [queue admission](CARD_CONTROLS.md#exact-queue-decisions-and-admission--november-5).
Dreamer also rechecks the request count, then durably charges the permit before
replying. Registration obtains a separate fresh source/configuration
permit before owner delivery without consuming an image allowance. A lost
permit is conservatively consumed; it never buys an automatic replay. Native
request/response receipts remain authoritative for provider outcome. Unknown
or rejected calls require native review and cannot be retried by this route.
Each new allocation is explicit; startup, page loads and lost acknowledgements
never start work. Source withdrawal prevents the next paid request. An in-flight
request may finish and persist its already-authorized result.

The entire frozen batch is at most128 designs/512KiB. An execution window is
360–1800seconds. Conservative new-request admission requires330seconds left
(image transport240s plus90s commit/registration margin); observed native
registration can exceed this forecast and then requires reconciliation. The
engine's finite lease and saved cursors yield remaining work. No promised
full-batch ETA without representative model timing. Parent shutdown/deadline
uses TERM,2s wait,KILL,2s wait, and reaps the owned process group. A native
request may remain billed/unknown after termination. No automatic restart.

Dreamer stores only compact allocation/permit/result events in its existing
128MiB control budget with8MiB commit reserve; at most64KiB child output per
execution. Pipes hold no media or credentials. Native originals remain external
under the existing2GiB store/20MiB admission margin; existing native128MiB
controls,384MiB legacy registration backups,32MiB owner previews and24MiB gallery
previews retain their limits. No copies, quota increases, backup consolidation,
restoration or storage-compliance claim. Legacy registration backup retention
is existing owner debt and is not redesigned by this integration.

Interrupted allocations remain visible and require explicit native readback
with no active worker before another allocation. Old permits, outputs, attempts
and deadlines remain in event history through repeated interruptions. Native
pause is separate from delivery acknowledgement and execution observation.


## Use and qualification

Acknowledged Builder handoff → **Allocate artwork requests** → review frozen
model/settings, select request count/window, name the actor, explicitly authorize
paid requests and independently choose whether this paused run may continue.
The unchecked defaults authorize neither spend nor resumption. **Start authorized
artwork** returns the owned execution immediately. Refresh execution state,
pause after the native step, inspect native outcomes and run the existing exact
artwork/custody readback. No generated result is borrowed from another run.

POST `/v1/dreamer/card-owner/execute` accepts `run_id`, `image_limit` (1–128 and
within frozen membership), `seconds` (360–1800), `author`,
`authorize_paid_requests:true`, `resume_paused:boolean`, and an idempotency key.
POST `/v1/dreamer/card-owner/execution-reconcile` accepts `run_id`; it checks the
native worker before resolving an interrupted allocation. It grants no retry or
new allocation. CLI `card-owner-execute FILE --request-key KEY [--dry-run]` and
`card-owner-execution-reconcile FILE --request-key KEY` use the same authenticated
foreground server on8824; they do not detach workers. Startup remains passive.

Configure once using `python3 -B scripts/configure_card_execution.py --apply`.
The existing Builder profile, executable identity, engine/storage pins and two
additional native modules are verified. Changed pins require explicit review;
configuration does not read keys, authorize spend or change native code.

Evidence: the207-test application suite passed in8.430seconds before the final
HTTP/registration cases; the subsequent targeted HTTP proof passed with a real
owned synthetic child while health and run reads stayed responsive. Native-engine
fixtures reused one response through two registration interruptions, then completed
without a second provider call. The first Electron probe timed out: Electron did
not set CommonJS `require.main` to the entry module. After zero-child cleanup,
explicit Electron argument identity fixed entry detection. The same isolated
no-spend proof passed, observed3 processes in its group, retained0 profile bytes,
removed its temporary profile and left0 group processes. No timeout was raised.
This proves startup/cleanup, not live provider access or artwork quality.

Learning delta: reuse the native engine and its receipts, but qualify the actual
runtime entry point. A passing Node import fixture did not prove Electron started
the adapter. This is a reusable execution-boundary lesson, not a new generator.
No restoration, worker resumption, provider purchase or native source edits were
performed during qualification. Source: this Codex implementation turn.

Final verification:209 application tests passed in10.580seconds, including the
complete HTTP responsiveness and fresh registration-permission cases. Desktop
and390px UI verified explicit unchecked spend/resume choices, frozen settings,
request limit and6–30minute window; page/scroll390px, dialog356px, no sampled
console warnings/errors. Existing native runs were not started.
