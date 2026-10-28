# Bounded T7 experiment specification

This specification is part of candidate_digest and the independently reviewed technical candidate.
The indexed plan TF00_REMAINING_FEASIBILITY_AND_BP05.md authorizes this successor's implementation;
no execution is allowed without an explicit exact reviewed digest. One invocation, no automatic retry.

## Inputs and inherited semantics

Use accepted Blueprint r24 with the locked accepted-consumption verifier, frozen F1 families/reducer,
and the twelve fixture groups and outcome/veto rules in the old F6/T7 readiness's sections
“Mandatory fixture matrix” and “Outcome、veto 与 reduction” (lines 85–121 in the locked file).
No part of the old readiness's “Runtime、network 与 cleanup 边界” (lines 123–145) is inherited.
In particular, its old 2 GiB, 65 KiB, process-group, publication-suppression and signal-replay mechanism
is replaced by the explicit bounds and terminal mechanism below. None of this changes r24 semantics,
the two required candidate families, three runs per family or T7's architecture veto conditions.
Source/license/security admission, protocol v1.10.0 and inert Collector 0.162.0 bytes are locked
through INPUTS.json; these are experiment inputs, never a formal technology selection.

## Comparison and policy

Run exactly three `otel-collector` and three `in-memory-telemetry-reference` runs, stable IDs
t7-collector-0/1/2 and t7-reference-0/1/2. F1 seed 96, width one selects duplicate-delivery for all
indexes; explicit additional fixtures include redaction, no-export, rejected/late/forged observations,
sampling, backend HTTP 400/503/429, short timeout, connection loss and physical Collector SIGKILL.
The reference tests the same projection observations in memory; it never claims native isolation.

Immutable synthetic authority is established before projection and is inaccessible through any
exporter write interface. It contains execution, authorization, receipt, audit, recording, event
and usage facts. Every positive observation is checked against an immutable identity/payload oracle
and gets stale/conflicting/wrong-lineage/digest/current-head and multiply-current counterparts.
Projection removes secret/classified/prompt attributes before transport. Model fields are optional.
Full/partial/zero sampling and no-export cannot alter authority. Telemetry duplication and reordered
delivery cannot create or settle usage. This does not measure production workload throughput.

## Isolation and resources

Collector's only receiver is exact private AF_UNIX receiver.sock, OTLP/HTTP JSON. No TCP inbound,
gRPC receiver, retry, sending/persistent queue, internal metrics/traces, cloud detection or ambient
proxy/authentication. One trusted controller HTTP capture thread binds 127.0.0.1:0 and retains the
socket. A fresh secrets.token_hex(16) nonce binds each run's capture; only its digest enters raw
records. The header and config stay within the private 0700 scratch tree. Outbound permission is
limited to that exact loopback port; Unix permission is limited to that exact socket path.

The native policy is deny-default, with one executable/native mapping and no process-fork permission.
Collector is therefore a direct owned child. The trusted Python negative probe uses identical
file-state and network rules with separate explicit Python/framework execution/read/map allowances;
it is not falsely described as byte-for-byte identical policy. Observe live Collector TCP listeners
separately and reject any. Other system files, unlisted exec, wildcard listen and forbidden TCP
connect are denied by actual probe before fixtures. No external network, credentials, VM or container.

Collector budget: six logical CPUs for controller/Collector/helpers, four simultaneous owned children,
4 GiB aggregate observed RSS, 512 MiB runtime scratch plus the fixed <128 MiB acquired input root,
one owned capture port for each Collector run (three allocations, which may reuse the same numeric
port sequentially). Reference: one logical CPU and zero ports. These are declared/observed budgets,
not host affinity or hard RSS quotas. GOMAXPROCS=2 constrains Go parallelism only. Existing per-child
CPU-seconds/file/fd/core hard limits apply. F1 scratch rounds up to 1 GiB and runtime to seven minutes
to include 360 seconds of main work plus 30 seconds of terminal work. At least 1 GiB free before START.
Each RunRecord names only its own port, never other runs' ports. Lifecycle times are local monotonic
observations, not cross-host order. Payload <=128 KiB, capture <=2 MiB/run and 64 requests, response
<=8 KiB; child output <=1 MiB/stream and <=16 MiB aggregate. One synchronous export, no persistent queue.

## Terminal, evidence and cleanup

SIGINT/TERM/HUP/ALRM during main work become errors/unknown. Terminal disables repeated handled
signals and uses a dedicated 30-second SIGALRM BaseException; it is never swallowed to continue
publication after timeout. Original handlers are restored. No replay of the original signal is
promised. SIGKILL/host/storage failure requires explicit manual residue recovery.

Stop/kill and reap every owned direct child; drain all registered output pipes to EOF under output
caps before scanning complete logs and asserting secret absence. EOF/cap failure yields unknown.
Close capture sockets and join the thread, prove the endpoint can be rebound, scan capture/log/scratch
for synthetic sentinels, then remove only the exclusive runtime scratch and the exact admitted
acquisition root. The latter's four file identities/modes/digests are rechecked before deletion.
Neither artifact root is an indefinite cache. Any unproven cleanup retains explicit paths and prevents
pass. Raw static acquisition records and all historical attempts remain immutable.

Publish raw OBSERVATION before reduction, then RESULT; publication is exclusive and never overwrites
an issued record. Missing output, errors, wrong run identity/count, incomplete fixture coverage,
cleanup failure or incomplete family comparison yields unknown. Only independently reviewed real
Collector plus reference pass evidence can support standalone T7 pass. Result review is required
before acceptance. Canonical Blueprint/BP05/Contract conclusions are outside this experiment.
