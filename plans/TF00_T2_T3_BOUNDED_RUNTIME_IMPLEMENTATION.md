# TF00 T2/T3 bounded runtime implementation

## Status and scope

`in_progress / technical-candidate-review-pending`. The owner requested autonomous completion of the remaining work.
This plan contains the remaining two delivery gates: execution qualification, then actual T2/T3
experiments. It does not add architecture stages. The component/license assessment is accepted
for planning only, with final independent review 0/0/0; execution has not been cleared.

Implement one bounded local experiment package, validate its controls and fixtures, submit the
exact candidate to independent review, then run only if all preexecution checks pass. Retain
observations and a reviewed result, including honest unknown/failure outcomes. Correct unaccepted
implementation in place; received raw evidence remains immutable. An unresolved execution blocker
stops target execution, while safe offline implementation work can continue.

## Applicable inputs

- Root AGENTS.md, STATUS.md and plans/README.md.
- [Component/license assessment](TF00_T2_T3_COMPONENT_LICENSE_ASSESSMENT.md), its ASSESSMENT.md
  and raw source/inventory/advisory/license records under t2_t3_qualification_assessment_v1.
- Accepted Blueprint r24 reliability member and its AcceptanceRecord, consumed through the
  existing r24 verifier. This plan introduces no platform semantics.
- F1 CANDIDATES.md and runner.py: comparison families, runs, resource envelope and reducer.
- t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json, reference_boundary.py and MIGRATION_FIXTURE.json;
  t2_t3_runtime_v2/LOCKS.json and its two fixture contracts. Preserve these immutable inputs.
- Reviewed static results: t2_t3_prebuilt_supplement_v9/RESULT.md and
  t2_t3_prebuilt_recovery_v1/RESULT.md; they retain exact artifacts, file/native manifests,
  provenance, notices and the validated Python install-only projection.

Paths without a prefix above are under feasibility/tf00. Input digests are already recorded in
these self-contained accepted records; implementation checks them before consumption. Repository
execution commits stay in task context, not long-term content inputs.

## Ownership and non-goals

One writer owns this plan, STATUS.md, plans/README.md and
`feasibility/tf00/t2_t3_bounded_runtime/` (implementation, tests, configuration and eventual report).
Temporary files may only occupy `.t2t3-bounded-*` directly under feasibility/tf00, with private mode
and exclusive creation. No edits to accepted predecessors, main checkout or unrelated untracked work.

No Blueprint/Contract/Application change, BP05 clearance, production claim, public service,
credentials, OS upgrade/settings change, global package/cache mutation, push or external publication.
No retry of consumed older helpers. The legacy runtime_v2 placeholder stays immutable.

## Implementation method and alternatives

Use the qualified Temporal CLI 1.9.1 / Server 1.32.0 / Python SDK 1.33.0 as the durable candidate.
Use the Python standard library for the comparison harness and local synthetic authority store;
the reference cannot satisfy the mature-family pass rule. Temporal's workflow persistence, signals,
timers and worker replay are reused instead of implementing a new durable engine. The local store
is only an experimental projection of locked fields, never a new Veronica Contract.

Use the existing reviewed publisher manifests and Python tar/zip readers for acquisition, with
manual allowlisted member materialization; never run an archive installer or pip. Use macOS's
built-in process sandbox for filesystem/network restrictions, subprocess supervision for ownership,
and standard limits for descriptors/core/file size/CPU time. A container/VM changes the locked
Darwin target and adds unresolved T6 dependencies; it is not silently substituted. Custom glue is
limited to manifest comparison, fixture orchestration, control checks and observation reduction.

## Execution qualification

Before target code is imported or started, independently review the complete candidate against all
six mandatory requirements in ASSESSMENT.md. Offline/host-native synthetic tests may run while
writing; they cannot import a downloaded target, fetch an artifact or claim target qualification.

- Default invocation verifies inputs/offline configuration only. Runtime dispatch must explicitly
  bind the reviewed candidate and consume an exclusive invocation record before any acquisition.
- Separate acquisition and runtime. A fresh allowance covers exactly seven already inspected
  artifacts (Python install-only, CLI and five wheels), 82,521,441 bytes total; no source/build,
  version selection, extra package, metadata query or retry. At most three redirects per initial
  GitHub URL, only HTTPS github.com -> release-assets.githubusercontent.com. PyPI file URLs do
  not redirect. Proxy/ambient credential use is disabled. Each transfer has a 180-second deadline;
  acquisition total 20 minutes and exact whole-file length/SHA checks precede extraction.
  This explicit allowance is separate from the consumed 477,819,343-byte historical transfer.
- Every extracted path/type/size/digest matches the accepted manifest. Reject duplicate/escaping
  paths, unexpected links, special files and overlapping writes. Preserve all notices; package
  roots remain separate. Runtime gets only required selected roots, never pip/vendor/build/UI.
- Use a fresh private environment, explicit executable/import roots, no site processing or bytecode
  writes, no inherited proxy/DYLD/PYTHON/Temporal configuration. Compare native paths/digests and
  dependencies to reviewed static facts. Sandbox denies arbitrary native/plugin paths, project/user
  file reads, global writes and non-loopback networking; test denials using task-created canaries
  and reserved test addresses, never user secrets or an actual external service.
- Explicit SDK Runtime uses nested TelemetryConfig(logging=None, metrics=None),
  disable_environment_info=True, prevent_default before use and no set_default. All clients/workers
  use that Runtime. No TLS, remote auth, OpenPGP, archives/XML or external SQL enters fixtures.
- CLI uses loopback gRPC plus its inseparable local HTTP API and metrics listeners. No UI,
  exporter, Nexus endpoint, HTTP client operation or metrics scraping is used. The reviewed topology
  revision below must pass before this replaces the older no-HTTP constraint. Explicitly assign
  frontend/HTTP/metrics ports; identify internal gRPC endpoints from actual config/listeners.
- Host baseline is checked again. The known older-host sandbox issues remain a limitation against
  malicious native software. Reviewed publisher code with fixed synthetic inputs does not exercise
  arbitrary-code/plugin, entitlement/quarantine or app-installation mechanisms. This is not a global
  patch clearance. Any concrete applicable exposure that cannot be contained prevents execution.

## Resource and lifecycle boundary

Keep the original 90-minute total runtime ceiling, 4 GiB scratch envelope, 4 GiB aggregate observed
RSS threshold, six-child structural envelope, two-CPU work setting, no container/VM and at most
six loopback listeners, including the previously omitted internal gRPC services. This replaces
only the old three-listener budget, remains below the F1 12-port ceiling and needs review below.
Use 2-way runtime concurrency settings, not a false macOS CPU affinity guarantee. RSS sampling is
an abort threshold, not a kernel hard cap; record sample coverage and gaps. Per-process CPU time,
core=0, descriptor and file-size limits are hard where the host supports them. This explicitly
corrects any interpretation of older budget numbers as unimplementable aggregate kernel limits.

All released target processes are direct owned children or an explicitly reviewed fixed process
structure, with child spawning denied in target sandboxes. Keep process identity until reaped,
use bounded TERM/KILL handling, cap captured output, and clean the task directory only after all
owned processes/listeners are absent. Test timeout, caller interruption, early failure and output
flood. SIGKILL/host death can bypass caller cleanup: record residual state and require inspection
before any further attempt; never promise a Python finally block handles machine death.

## Experiment semantics and comparison

Implement all 12 T2 and 11 T3 fixture names exactly as locked, three runs per hypothesis/family,
with distinct identities and observations. Use the F1 deterministic fault schedules and reducer.
Each fixture declares its actual operation/fault, expected invariant and veto. Expected results
must not be computed only by the same transition function being tested.

T2 tests durable wait/timer observation, forward/backward injected observation-clock skew,
pause/resume, cancellation/revocation versus late completion, actual worker death before/after a
checkpoint, fenced stale writes, portable watermark export and worker/workflow-version replacement
on the same locked server. No host clock change or database schema migration. A framework history
or timer can trigger work but cannot replace the synthetic owner revision/generation checks.

T3 tests disconnect, stop/cancel acknowledgement, separately owned late usage, partial/final
receipts, duplicate/reordered/overlapping chunks, cursor mismatch, bounded backpressure and actual
consumer death/cleanup. Semantic application is idempotent and checks cancellation at commit;
transport observation is separate from delivery/usage authority. Migration compares exported
platform fields across independently restarted versions and the reference, not private history.

Failure to exercise a required real fault is unknown, not pass. A stable veto may exclude a
candidate; transport/setup/qualification failure cannot establish semantic exclusion. Actual
observations and cleanup evidence precede reduction and independent result review. T2/T3 stay
unknown until reviewed observations justify a changed standalone result; TF00 v2 stays immutable.

## Validation

Run git diff --check, actual-path/format checks and relevant tests for manifest/scope drift, malicious
archive paths, native/search injection, default-runtime prevention, forbidden I/O, timeout/output
flood/cleanup, fixture positive and adversarial cases, and exact run identity/count/reduction.
Review exact candidate before acquisition/target execution. Recheck static inputs and candidate
before dispatch. Review received result separately; do not equate successful unit tests with real
Temporal faults or architectural maturity. No dedicated project-wide validation framework is added.

## Stop conditions

Unclosed necessary review, input/candidate drift, unavailable required isolation, concrete unresolved
host/native exposure, insufficient caps, acquisition error, unexpected import/listener/child,
missing observations, ambiguous authority or cleanup residual stops the affected action. Preserve
reviewable code and honest state. Update this plan before any material scope/budget change; do not
silently rerun a consumed invocation or manufacture evidence to close a gate.

## Rollback

Before execution, rollback is an explicit follow-up repository change. During execution, terminate
only identity-owned children, prove cleanup, remove only the private task directory. Preserve raw
result/failure records; do not rewrite shared history or immutable predecessor evidence.

## Deviation

This implementation replaces a placeholder in a new package while preserving the accepted static
inputs. It corrects the old listener topology, records resource limits honestly and uses a fresh
exact acquisition allowance. Those operational refinements do not alter T2/T3 authority fields,
fixture obligations, vetoes, three-run comparison or Blueprint semantics.

## Remaining risk

The experimental adapters still need implementation and review. Older host/Python security fixes,
source-to-binary trust, incomplete UI/native advisory coverage, local-process interference and
observational memory/process sampling remain explicit preexecution considerations. A successful
bounded experiment would not prove production security, scalability or architecture completion.
T5/T6/T7 and BP05 remain outside this T2/T3 work and unresolved.

## Current source-discovered topology conflict

The exact CLI command passes HTTPPort through, automatically allocates metrics when zero, and
starts the devserver. The devserver replaces zero HTTPPort with a free port and configures four
gRPC services, with non-frontend ports selected dynamically. Server frontend enables HTTP whenever
HTTPPort is nonzero. Thus neither `--headless` nor zero port flags meet the proposed no-HTTP/no-metrics
boundary; the historical three-listener count omitted internal services. Target acquisition and
execution are stopped while resolving this concrete input conflict.

Primary sources read on 2026-10-03:
- https://raw.githubusercontent.com/temporalio/cli/1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde/internal/temporalcli/commands.server.go
- https://raw.githubusercontent.com/temporalio/cli/v1.9.1/internal/devserver/server.go
- https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/service/frontend/fx.go

A host-only synthetic sandbox probe may test whether explicit network-bind without network-inbound
can preserve process startup while rejecting incoming HTTP/metrics traffic. This is an alternative
under investigation, not an accepted substitution for the reviewed requirements. It uses only the
existing host interpreter, task-created canaries and loopback listeners, no target artifacts or
external packets. Record its real outcome. Any replacement topology/control must be reviewed before
lifting this stop. If unavailable, compare a separately qualified configurable server or a reviewed
scope change; do not silently start the current devserver under incorrect assumptions.

## Proposed topology resolution and host probe outcome

The corrected host-only probe completed both cases on macOS 26.6.2: network-bind without inbound
allowed bind but denied listen with EPERM; adding loopback inbound allowed listen. Both children
exited 0 and scratch was removed. The first syntax attempt used an unsupported literal IP filter
and both sandbox launches returned 65; it created no listener. The corrected filter is localhost.
Therefore socket filtering cannot preserve HTTP/metrics startup while disabling their listeners.
Do not claim the bind-only alternative works.

Selected proposal: retain the exact inspected CLI and allow its mandatory loopback HTTP/metrics
surfaces with synthetic content only, no clients/scraping/UI, no credentials or external traffic.
This explicitly supersedes the assessment's prohibition on any HTTP gateway for this implementation,
not its other exposure requirements. It does not make HTTP or telemetry a Veronica authority.
All native and advisory restrictions still apply. No remote OTel exporter or endpoint credential is
configured, so the recorded exporter/info-log advisory is not activated by the local metrics server.
SDK telemetry remains fully disabled. The six-listener cap includes four configured gRPC services
plus HTTP and metrics; actual sockets must all be owned and loopback, and any extra endpoint aborts.

Alternative configurable standalone server adds a different binary, configuration and dependency
qualification; source rebuilding changes inspected bytes and requires a build chain. Neither is
justified solely to avoid unused local synthetic-data endpoints. The fixed candidate with explicit
local exposure is the smaller change, contingent on independent security review and real controls.
A hostile same-user process could interfere with unauthenticated loopback ports; any interference
invalidates the run. This is an isolated experiment on the owner's trusted workstation, not a
multi-tenant or malicious-native-code security test. No production/sandbox-escape assurance follows.

Independent exact review of this scope/risk change returned 0/0/0; the topology revision is accepted. Offline fixtures can be developed,
but acquisition and target code remain stopped until the new boundary is accepted and the complete
implementation separately passes its required exact candidate review.

Offline synthetic owner-store implementation now has 16 passing adversarial tests. These are not
Temporal fixture runs and do not close either execution gate. Full implementation remains in progress.

## Technical candidate validation

The package now implements exact-artifact materialization, host sandbox/process controls, the
synthetic owner store, all 23 oracles, Temporal worker/client scheduling, actual crash/migration
orchestration and F1 reduction. Thirty-nine offline/host-only tests pass; default input verification
also passes r24 AcceptedConsumption. Format/path checks and git diff --check pass. No target was
acquired/imported/executed, and START/RESULT remain absent. Exact independent technical review is
pending. These tests are not the actual three-run Temporal comparison and do not close either gate.
