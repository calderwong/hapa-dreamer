# Builder batch and pause controls

Delivered local selected-batch preparation and native cooperative pause/readback. Reuse the frozen comparison/member selection and
exact design import; Builder remains the artwork executor. This change adds
explicit selected-batch preparation and a typed pause/check route. It does not
start/resume generation, buy artwork or reset an uncertain provider request.

## Execution design before launch

Scope: one exact Dreamer-imported Builder run, bound to its frozen packet and
pinned native source/profile. A control operation reads local run/source/control
metadata and optionally asks the existing native engine to pause after its
current step. No corpus, media or external-volume read is necessary. Native
provider credentials, fetch and registration are replaced by refusing functions.
The helper cannot call start/resume or arbitrary commands. Native source is
unchanged. Existing code/config pins must continue to match.

Process: one synchronous Dreamer request → one fixed Node helper, depth1 and
fan-out1, no helper descendants. Reuse the reviewed owner subprocess boundary:
explicit executable and argv, PATH/HOME/role only, new process group,60s deadline
and2s TERM+2s KILL cleanup,75s saved lease. Native control writes should take
under1s on ordinary local storage (estimate, first actual timing pending);
slow/ambiguous outcomes hold for readback, never automatically retry. No scheduler
or detached worker. The global owner-action lease prevents concurrent Dreamer
imports and controls. Builder itself commits its current paid step before pause;
a pause receipt is not proof the active worker has already stopped.

Storage: existing128MiB Dreamer allocation with8MiB reserve, local journal/control
metadata only; native run/source reads bounded128KiB/1MiB and control4KiB. Native
pause replaces one small owner control via its atomic/fsynced API. Previous
control is captured in the action result; the intent precedes dispatch. Immutable
source19e1be3 and existing records/events remain reusable. No full-store backup,
media copy, restoration, eviction or native pipeline resume is included. Input
packet limit512KiB is inherited. Response metadata stays below16KiB.

Two interruption checks must preserve the old design-import acknowledgement,
original run history and a separately recorded uncertain control. A repeated
request key never repeats dispatch. New check reads the exact control after a
lost acknowledgement; only that readback resolves uncertainty. Published state
separates pause-requested from worker inactive and retains native pending calls.
An unresolved paid outcome never becomes retry permission.


## Use and parity

Cards → saved illustration run → **Prepare selected Builder batch**. Select exact
members and model/settings using the existing frozen-run editor, then review
quality/attribution and prepare the owner handoff. Check → import → check uses
the existing exact-design route. No source rediscovery or provider execution.
The original run remains intact; changed designs require an explicit branch.

An acknowledged handoff exposes **Check native execution controls** and **Pause
Builder after current step**. Display the dated native pause flag independently
from worker-active state, saved images, registered Cards, attempts and unresolved
provider calls. The importer’s acknowledgement and retry counters remain intact.
Historical control receipts remain in the existing run event history. A returned
pause flag is a cooperative request, not an assertion that an in-flight provider
request was cancelled or unbilled.

API POST `/v1/dreamer/card-owner/control`, payload `{run_id, action: "check" |
"pause"}`; CLI `card-owner-control FILE --request-key KEY [--dry-run]`. The same
journal commits intent before the fixed helper and result/readback afterward.
`start`, `resume` and paid retry are rejected by this route. It reuses the existing
registered owner modules, without changing native source/config or module pins.
Existing native UI/CLI own explicit generation and any duplicate-charge recovery.

## Verification

201 application tests passed in7.272s, including six new control cases: separate
import/control state, replay, two interrupted acknowledgements, drift/withdrawal,
exact subprocess arguments/receipt checks, CLI parity and a real native module
fixture. Fixture uses only a temporary local profile and fake storage; no network,
credentials or media. The initial temporary path used macOS's alias; resolving
that fixture path fixed the test without weakening redirected-path rejection.
Existing seven artwork-association checks remain green.

The real handoff control check completed in0.058s, with no active worker or paid
attempts. UI pause readback confirmed the native flag while design acknowledgement
and all prior import attempts remained intact. No native worker was resumed.
Selected-batch live delivery and final evidence are recorded in the sibling
outputs/hapa-dreamer/control-delivery-receipt.json.

Remaining: Dreamer does not yet start artwork execution, impose a monetary
budget, qualify live model availability or finish full DRM-40/44. Implement the
actual paid execution path with owner authority and nonblocking lifecycle before
claiming completion; do not replace this requirement with another telemetry pass.

Live batch acceptance: Whispers of the Heart remained on its exact reviewed
edition and prompt, became a separate frozen one-Card run, and was imported and
acknowledged through Builder. Packet3,255 bytes; zero images, registrations and
paid attempts. First import timed out in the existing10s disk identity probe
before any design import. No child/probe remained; one direct read-only probe
matched the registered external writable volume in0.35s. Reconciliation found
no import, then an explicit second import succeeded in about2s and exact readback
acknowledged it. Both attempts and three checks remain charged. The transient
probe cause is unresolved; no timeout, owner pin, quota or pause rule changed.
390px UI page/scroll widths390, dialog356; no horizontal overflow.
