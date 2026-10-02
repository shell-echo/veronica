# Bounded T2/T3 experiment package

Status: three invocations consumed; latest reached runtime preflight but had migration failures and a final-run query timeout. Third result accepted as reviewed unknown; receipt/patch correction passed independent 0/0/0 and one full-matrix invocation is cleared.
See the [current plan](../../../plans/TF00_T2_T3_BOUNDED_RUNTIME_IMPLEMENTATION.md).

The default `run.py` invocation only verifies exact local inputs and accepted r24 consumption.
It prints a candidate content digest and performs no target import, acquisition or listener start.
After independent review, a controller can explicitly consume one invocation with `--execute` and
`--reviewed-digest` equal to the reviewed package digest. A START record prevents automatic retry.
The argument binds bytes; it is not an automated substitute for the owner's authorization or review.

`artifacts.py` downloads seven fixed artifacts into private scratch, checks whole-file and every
selected member digest, and performs manual materialization without installers or pip.
`control.py` supplies task-local macOS policy, direct-child ownership, time/output/resource checks
and termination. The source-reviewed six-listener topology includes unused local HTTP/metrics;
UI, remote exporters, credentials and non-loopback traffic are excluded.

`model.py` is a synthetic owner-side transaction oracle. `cases.py` contains all 23 hand-written
fixture oracles. `target.py` and the two workflow versions connect those checks to actual Temporal
signals, timers and activities. The controller kills real workers in explicit pre/post-commit
windows, restarts them, and migrates an exported checkpoint into a distinct owner database for v2.
The Python reference labels its crash windows as simulations and cannot supply mature-family pass.

`reduce_result.py` validates exact run/fixture identities and uses the immutable F1 reducer.
Its output remains a proposal until independent review checks actual observations. Unit-test
records are synthetic and never published as real T2/T3 evidence. Failed setup/control/cleanup
keeps the experiment unknown. The previous TF00 v2 result and runtime_v2 placeholder remain intact.

The original START.json, OBSERVATION.json and RESULT.json preserve the first invocation. Seven
artifacts verified; CLI version probe succeeded, server SQLite initialization failed before readiness.
SDK and T2/T3 fixtures did not start, cleanup passed, and dispositions remain unknown. The original
HOST_PROBE.json is earlier host-only diagnostic evidence.

The corrected candidate separates server/owner/controller directories, uses a deterministic runtime
projection without pip/vendor/Tcl content, and permits executable mapping only of projected native
files plus the host dyld bootstrap closure. Six stable server listeners must precede SDK import;
workers/clients cannot listen. Controller and observer helpers participate in sampled RSS.

Fixed F1 schedules now drive three actual fault slots per run; all named fixtures additionally run
in locked order. Portable T2 exports contain exact authority fields with locked schema metadata;
internal phase/maps are not exported. Stable candidate vetoes can be reduced as excluded, while
setup failures remain unknown and architectural failure requires independent confirmation.

Raw observations are atomically saved before reduction. Terminal cleanup/publication keeps handled
signals controlled, and publication failure retains raw/pending evidence for inspection. No retry
is implicit. The corrected candidate passed independent exact review 0/0/0; actual result review remains required.

The ancestor-metadata correction permits only named ancestors of allowlisted paths. The second
invocation passed the former SQLite error and then failed the server's mandatory current-account
resource detector. Its immutable records live under attempts/metadata-ancestor; cleanup passed,
SDK/fixtures did not start, and T2/T3 remain unknown.

The current correction permits only the server to look up the literal local OpenDirectory libinfo
service. ACCOUNT_DIAGNOSTIC.json preserves the host-only negative/positive current-UID test without
account profile values. The UID was separately confirmed in the local directory. This is trusted
fixed-code use, not confinement against malicious native account enumeration. Python SDK telemetry
stays disabled; file/native/process/external-network boundaries remain enforced.

After exact independent review, one explicit --attempt local-account may consume a fresh fixed
seven-artifact allowance and publish its separate attempts/local-account records. The previous
record sets remain immutable and uncallable; there is no generic retry. Fifty-nine offline/host-only
tests cover current-UID lookup, unchanged denials and predecessor/consumed-attempt guards.

The third invocation's raw records under attempts/local-account preserve eleven completed runs,
three repeated T2 migration format failures, and an interrupted final T3 run. Cleanup succeeded.
The workflow adapter reused a memoized patch ID across old/new commands. Its correction scopes
patch IDs to deterministic command identities; it retains old replay inputs and exercises v2 for
new commands. Host API-double tests reproduce the defect and check old/new/replayed-v2 behavior.
They do not substitute for actual Temporal replay evidence.

The receipt poller additionally recognizes only the observed CANCELLED / Timeout expired / empty
status tuple as a transient read-only query timeout. Task cancellation, other cancellation messages
and error details propagate. The total deadline/cap and command signal count remain unchanged;
recoverable classifications are included in receipt observations. One explicitly reviewed
receipt-patch invocation is proposed, with a complete fresh matrix and separate immutable records.
