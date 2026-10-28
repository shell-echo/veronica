# Bounded T2/T3 result

Status: **accepted after independent exact result review, 0 blocker / 0 major / 0 minor**.
Bounded execution qualification is accepted; standalone T2 and T3 dispositions are **pass/pass**.
This report covers the two gates in the current bounded-runtime plan: execution qualification
and the actual T2/T3 matrix. It does not change the immutable TF00 v2 result or approve BP05.

## Evidence and reproduction

The consumed receipt-patch invocation used reviewed implementation digest
`509b86390e89c547ef7cd840a5149b672b123b3b16b88a09230b0913cda5af17`.
The immutable records are:

| Record | SHA256 |
| --- | --- |
| [START](attempts/receipt-patch/START.json) | 7271c97506dcabc635eb9fc7bfcb8115008452bee3e4b42a7b759625aeaf156f |
| [OBSERVATION](attempts/receipt-patch/OBSERVATION.json) | 56ae40e79c54e9277bbd102ee10d8a5440455523bfb4498869921c8f199e0f43 |
| [RESULT](attempts/receipt-patch/RESULT.json) | 9f8ab1e7b7b909ddad8e8abadcc54ab2795810004ef235a7aa29ac89f1bb4752 |

OBSERVATION was saved after cleanup and before reduction. All its fields agree with RESULT;
recomputing the existing reducer produces the same pass/pass proposal. Raw top-level T2/T3
and preflight labels deliberately remain unknown/pending-review: immutable receipt fields are
not edited after review. This report records the subsequent review decision separately.
Default run.py verifies local inputs and r24 accepted consumption without target execution.
All four invocation record sets are consumed; no repeat acquisition or target execution is implied.

## Observed coverage

| Hypothesis / family | Runs | Named fixtures | Scheduled faults | Outcome |
| --- | ---: | ---: | ---: | --- |
| T2 / Python reference | 3 | 36 | 9 | all pass |
| T2 / Temporal | 3 | 36 | 9 | all pass |
| T3 / Python reference | 3 | 33 | 9 | all pass |
| T3 / Temporal | 3 | 33 | 9 | all pass |

All twelve distinct locked run identities completed in their required order: 138 named fixture
instances plus 36 scheduled fault instances, **174 pass / 0 fail / 0 unknown**, no execution errors.
The immutable F1 reducer proposes pass for both mature candidates and reference candidates and
pass for T2/T3. The reference alone cannot supply a mature-family pass.

Temporal observations include 24 distinct workers killed with SIGKILL: twelve before authoritative
commit and twelve after commit. Replacement readiness and the expected authoritative effects were
observed. All three migration fixtures restored only the seven-field owner envelope into a distinct
store, resumed on a v2 worker, and observed the v2 checkpoint format for new work. Old history is
scheduling/replay data, not a substitute for owner authority or a portable checkpoint.

The prior local-account invocation remains reviewed unknown, with its three migration failures and
query timeout intact. The changed command-scoped patch IDs address the adapter's cached old-version
selection. The new full matrix proves the corrected migration path; it does not erase the old failures.
No transient query classification was observed in this successful invocation. Exact cancelled-timeout
recovery is covered by host-only tests and the prior real error, not claimed as a newly observed retry.

## Execution qualification and cleanup

All seven artifact transfers verified their exact lengths and hashes: 82,521,441 bytes. Member and
runtime projection checks passed. Actual versions were CLI 1.9.1, Server 1.32.0, SDK 1.33.0 and
protobuf 7.36.2 on the locked task-local Python 3.12.14. SDK default-runtime rejection succeeded.

Six loopback server listeners were stable for more than one second before SDK import. Worker/client
listeners remained forbidden; 543 listener observation samples were recorded. Host negative controls
for files, external networking, process spawning, inbound listeners and native mapping passed.
The server-only local account service exception and exact ancestor metadata scope remained unchanged.

| Observation | Recorded value | Boundary |
| --- | ---: | --- |
| Peak aggregate sampled RSS | 420,691,968 bytes | 4 GiB observed abort threshold |
| Peak sampled scratch | 519,775,651 bytes | 4 GiB observed abort threshold |
| Peak live owned children | 4 | six-child structural envelope |
| Largest live resource sample gap | 0.174010208 seconds | five-second abort threshold |
| Resource samples | 8,801 | controller and helper processes included |
| Reaped process invocations | 1,709 | includes short-lived observer helpers |

All owned processes were reaped, listener ports were bindable after shutdown, and the private scratch
root was removed. Subsequent repository inspection found no .t2t3-bounded-* scratch. No global package
state was changed; downloaded packages and synthetic runtime data are absent after cleanup.

## Limits and next project work

This is a bounded synthetic feasibility result, not a production security/performance guarantee,
Blueprint freeze, Contract conformance or Application readiness. Older host/Python baselines,
source-to-binary trust, incomplete native/UI advisory mapping, observational resource thresholds and
same-user loopback interference remain limitations. The fixed active-checkpoint migration does not
establish arbitrary lifecycle migration or general server/database upgrade compatibility.

Independent review has accepted this report; this slice's two delivery gates are complete. The broader project
still has T5/T6/T7 unresolved and BP05 eligibility blocked. A later indexed slice must address those
obligations and reconcile accepted standalone evidence before BP05; this result alone cannot change
the older TF00 v2 disposition vector or authorize Contract/Application work.

## Review and closeout

The final independent review confirmed reduction, all 174 observations, actual faults, migration,
resource and cleanup evidence, and repeated the 65 tests/default verification. An initial current
status documentation finding was corrected and independently rechecked to 0/0/0. Both original
delivery gates are complete; zero actions remain in this slice and no further invocation is cleared.
All raw records, including the earlier failures and their pending-review labels, remain unchanged.
