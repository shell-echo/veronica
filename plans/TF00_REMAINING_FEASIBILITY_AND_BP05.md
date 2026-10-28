# Remaining feasibility and BP05 reconciliation

## Status and scope

`accepted / reviewed-closeout`. All four work items are complete; remaining actions: **0**. The owner requested autonomous completion of the
remaining project work. This successor has four work items: T5 provider replacement, T6 sandbox
lifecycle, T7 observability, and BP05 eligibility reconciliation. Review/fix cycles stay inside
these items; they are not new user-visible stages. An unknown is not completion of its hypothesis.
The writer continues independent items when another cannot safely execute.

T2/T3 bounded execution and standalone pass/pass are accepted. Preserve all previous records,
including failures and the immutable TF00 v2 report. This successor does not repeat consumed
invocations or inherit their dispatch permissions. Each new technical runtime candidate needs exact
independent review before execution; each received result needs independent review before acceptance.

## Applicable inputs

- Root AGENTS.md, STATUS.md and plans/README.md.
- Accepted Blueprint r24, particularly 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md T5/T6/T7;
  the full accepted tuple and verifier already consumed by t2_t3_bounded_runtime/run.py.
- Immutable F1 CANDIDATES.md and runner.py for T5/T7 families, three-run comparison and reducer.
- Accepted f5_baseline_v1 LOCKS.json, t6_reducer.py and fourteen T6 fixtures; current T6 families
  are apple-container, boxlite, docker-desktop and t6-reference-harness.
- TF00 v2 REPORT.md/TF00_RESULT.json and t2_t3_bounded_runtime/REPORT.md with its locked raw records.
- BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md and BP05_CONCLUSION_INDEPENDENT_READINESS.md.
- The final T6 Apple result correction and T7 artifact-admission outcome explain present gaps,
  not permission to execute their old candidates. The old F4 controller route is retired; its
  implementation restrictions are not inherited as a new feasibility requirement.

Unprefixed feasibility package names are under feasibility/tf00. External official sources provide
version/license/security/API facts only; accepted r24 remains the architecture authority.

## Ownership

One writer owns this plan, STATUS.md, plans/README.md and a new
feasibility/tf00/remaining_v1/ tree containing research, scoped experiment packages, tests, raw
observations and the combined report/BP05 assessment. Task-owned temporary directories are exclusively
created as .tf00-remaining-* directly under feasibility/tf00. Previous packages remain read-only.
Main checkout and unrelated .f4-research-capture-parent are untouched. No Blueprint, Contract,
Application, modules, host configuration or global package changes in this initial scope.
A positive BP05 eligibility assessment would require an indexed exact canonical-writer scope before
Blueprint edits; a negative/unknown assessment must preserve explicit blockers and recovery conditions.
Local commits remain owner-authorized. No push, remote publication or deployment is authorized here.
For final reconciliation this ownership also includes only current feasibility/status, source links,
next-action and historical/current distinction in plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md.
Its prospective architecture semantics and all canonical paths remain read-only. This narrow reader
update prevents the next reader from consuming the retired five-unknown vector as current.


## Work items and method

1. **T5:** implement two independent repository-owned synthetic providers: HTTP/SSE with persistent
   request/state handling and subprocess/stdio with command/lifetime handling. Reuse mature standard
   library HTTP, process, JSON and SQLite primitives; custom code is limited to synthetic providers,
   normalized adapters, fixture oracles and supervision. Compare against in-process mocks as a
   rejected sole proof: mocks cannot demonstrate replacement across the two required process models.
   Lock a minimal harness-only request/result/projection seam. Exercise actual transport, replacement,
   independent state/lifetime, cancellation, failure, duplicate/idempotency and private-object rejection.
   Three exact runs per family; both must pass without a core consumer change. Tests and observations
   may not become a Contract or PublicExtensionPort qualification.
2. **T6:** refresh official version/security/source and read-only local status. Compare the current
   three mature families and the mandatory reference. Prefer a reviewed existing Apple Container
   installation if it can safely coexist with foreign resources using exact task-owned names/labels,
   cached digest-locked inputs and complete per-resource cleanup. Never stop, upgrade or reconfigure
   a foreign daemon or container. If isolation/ownership or dependency/security inputs cannot be
   proved, record the precise blocker, assess task-local BoxLite/other admitted paths, and continue
   independent work. Do not substitute host sandbox tests for the mature T6 family. A detailed
   runtime scope must be added and independently reviewed before any container/VM mutation.
3. **T7:** refresh official release assets, protocol revision and dependencies. Prefer a supported
   minimal native Collector artifact; compare a source build and a containerized official artifact
   if absent. A build requires separately locked toolchain/dependencies and a reviewed bounded build;
   a container requires qualified T6 isolation. Do not invent an artifact or call the reference a
   Collector. Implement the accepted twelve fixture groups only after a usable subject is admitted.
   This successor can replace a prior overly restrictive operational mechanism if the plan states
   the actual risk, enforceable boundary and tests before review; it cannot weaken r24 observations.
4. **BP05:** reconcile one current source per T1-T7, preserve failures/unknowns and source digests,
   assess affected conclusions separately by accepted owner. New positive T2/T3 evidence can support
   its corresponding cells; it does not erase historical unknowns or qualify T5/T6/T7. If an applicable
   hypothesis remains unknown, BP05 final acceptance and Contract remain blocked. Do not remove an
   obligation or declare not-applicable to force completion.

## Research and execution boundaries

Read-only research may use official vendor/project release, source, documentation, license, security,
registry and integrity endpoints. Capture selected metadata with explicit URLs and hashes; cap each
response at 4 MiB/30 seconds, no ambient proxy/authentication or target code execution. Source archives,
packages, images, builds and runtime acquisition are separate from metadata and require a locked,
reviewed technical candidate. No credentials, Keychain values, real providers or business data.
Read-only host inspection may hash/code-sign existing executables, read installed version metadata,
and query resource status without starting services. Keep account/resource identifiers out of reports
unless needed for exact task ownership; preserve only bounded non-secret summaries of foreign state.

For authored standard-library code, use the already present Python 3.9.6 under the reviewed macOS
sandbox boundary from t2_t3_bounded_runtime/control.py. Lock the reused input digest. For TCP subjects bind port zero
and retain the socket in its owning server process; T5 now uses an exclusively owned Unix socket; private directories separate owner/provider data.
No external network, unlisted subprocess, native injection, real credential or arbitrary user-file
access. Host Python is a trusted existing controller, not a newly acquired dependency; its age and
limited synthetic exposure remain explicit. No package installation. All new subjects receive exact
candidate review before an explicit bounded invocation.

Runtime envelopes must be specified per subject before review and stay within F1: at most six CPU,
12 GiB memory, 30 GiB scratch, 24 owned children, eight containers/two VMs, twelve loopback ports and
90 minutes. Prefer materially lower per-experiment caps. Distinguish hard limits from observed abort
thresholds; include controller/helpers, timeout/output/signal/reap/cleanup and raw failure publication.
Results distinguish infrastructure unknown, candidate exclusion and an independently confirmed
architecture veto. Positive unit tests alone never establish a hypothesis pass.

## Non-goals

No production readiness, platform Gate/Evidence, formal technology selection or compatibility
promise. No secrets or credential use, public listener, foreign resource mutation, daemon upgrade,
global installation, automatic generic retry or baseline semantic changes. No automatic canonical
Blueprint/BP05/Contract writer dispatch from a non-authoritative experiment report.

## Validation and review

Validate input digests/r24 consumption, changed paths, UTF-8/LF/final LF, git diff --check and
change-relevant tests. Include adversarial boundaries and actual failure/lifetime/transport tests.
Independent reviewers receive exact committed candidates for security/reliability changes and exact
raw result candidates. Corrections can occur in the current new package; received raw records stay
immutable. Record final review conclusions, deviations, cleanup and remaining risks in the report.
No project-wide custom validation framework, control revision chain or exhaustive content manifest.

## Stop conditions

Input drift, unclosed necessary review, unqualified dependencies, ambiguous ownership, inadequate
isolation/caps, missing evidence, unresolved side effects or required upstream semantics stop only
the affected action. Preserve reviewable work and complete independent actions. Update this plan
before materially changing inputs, method, scope, budgets or stop rules. Stop conditions never imply
permission to hide a failure or bypass a required review. A real external prerequisite must be stated
as a blocker with the minimal recovery action, not converted into an invented extra review stage.

## Rollback

Revert unconsumed implementation through an explicit repository change. After execution, terminate
and remove only exact task-owned processes/resources and temporary paths, with bounded cleanup and
retained raw records. Never delete foreign containers/images/networks, stop a pre-existing daemon or
rewrite accepted evidence/shared history. Preserve a residue inventory if cleanup cannot be proved.

## Deviation

This consolidated successor replaces the retired procedural routes; it does not reissue their
invocations. Coexistence with an existing daemon is being assessed rather than automatically treated
as impossible. T6 admission, technical and received-result reviews are now complete; its bounded
mutation completed and was cleaned. Source inspection established availability from exact inputs,
not from version numbers alone.

## Remaining risk

T5/T6/T7 entered unknown and now have independently accepted bounded pass support. Existing host
and dependency trust, synthetic coverage and observational resource budgets remain explicit limits.
BP05 still needs its own canonical design, target applicability and architecture acceptance.
The fixed user-visible scope remains these three investigations plus BP05 reconciliation.

## T5 dispatch specification

The authored t5/ package uses the existing locked host Python 3.9.6, no acquired packages. Its HTTP
provider owns an exclusive Unix socket for its lifetime, carries genuine HTTP/SSE over that socket,
and persists requests in SQLite. It is not a TCP endpoint or external-service compatibility claim. Its stdio provider
owns independent in-memory command state and NDJSON pipes. Their wire envelopes, state lifetimes and
transport implementations differ; one unchanged Consumer consumes only id/status/output through
separate adapters. Transport rows/sequence numbers are removed; private fields or wrong identities
inside normalized data are rejected before consumer facts change. This synthetic seam is not a
Veronica schema or compatibility contract.

Six exact runs (three per F1 family) cover ordinary results, idempotency, conflicting payload identity,
cancel-before-invoke, private-field injection, wrong identity, duplicate delivery, discarded response
and actual provider SIGKILL/restart with unavailable-provider fact preservation. A same-instance
Consumer is then switched HTTP -> stdio -> HTTP with equal normalized results. The F1 schedule is
width one, seed 96: duplicate-delivery in each of three runs. It was chosen before results because
that fault is applicable; response loss and process restart are additional explicit fixtures, not
claimed as F1 fault identifiers. Both families must pass. Infrastructure errors remain unknown.

One explicit reviewed-digest invocation, 180-second outer deadline, at most two provider children
and one observer concurrently, one thread of work per provider, 4 GiB aggregate observed RSS/scratch
abort thresholds, existing hard per-child CPU/file/descriptor/core limits, captured output caps from
control.Processes, and zero TCP listeners. Record the task-owned socket scope,
observe live provider listeners after each operation, reap all children and verify no TCP listeners
before scratch deletion/raw publication. Controller SIGINT/TERM/ALRM use the reviewed terminal signal
boundary; SIGKILL/host death remain a manual residue-recovery limitation. Failed raw records remain
immutable and no automatic retry occurs. T5 candidate review must precede actual provider execution.

Research update: official Collector v0.162.0 now includes native darwin_arm64 artifacts, including the
minimal otelcol-otlp distribution (11,382,048 bytes); previous asset absence is no longer current.
Its component/security/license/transport assessment and corrected static acquisition are complete.
Static-result review passed (0/0/0), admitting the exact acquired bytes; their later bounded T7
runtime completed and the binary was removed with its scratch. Apple Container 1.4.1 digest matched
the reviewed binary; T6 admission and coexistence controls were subsequently accepted for cached
vminit inputs. The previous Alpine route remains unavailable and was not executed.

T5 pre-execution review found two majors (offline orchestration coverage and terminal reduction
failure handling). The correction adds pure HTTP/stdio parity and fake-transport failure tests,
strict run identity/count/outcome reduction, guaranteed signal restoration, and raw-first publication
with reduction failures recorded as unknown. Actual same-policy file read/write, unlisted process,
non-loopback listener and prohibited outbound denial probes now precede provider runs. If storage
itself fails, retain any immutable raw/pending records, restore handlers and fail nonzero; an absent
RESULT is unaccepted unknown requiring manual recovery, never fabricated success. At that review the initial invocation was
unconsumed; it has since run and failed. All three T5 invocations are now consumed; unix-http completed with pass evidence.

T5 first invocation stopped during its HTTP-policy negative canary, before any provider run:
macOS allowed bind(0.0.0.0,0) but the probe had not called listen, so it did not test the specified
non-loopback listener boundary. Raw START/OBSERVATION/RESULT remain immutable at t5/; result unknown,
two probe children reaped and scratch removed. Corrected probe tests bind plus listen as one
operation; it must receive PermissionError. No policy is widened. The explicitly selected
`listen-probe` attempt subsequently passed corrected exact review and executed once, recording in
t5/attempts/listen-probe/. It stopped because wildcard listen was allowed; the records are preserved
and the invocation is consumed. The later unix-http correction also completed and is consumed.

## T7 static acquisition specification

The dependency assessment in remaining_v1/T7_DEPENDENCY_ASSESSMENT.md locks the official minimal
OTLP Collector 0.162.0 darwin/arm64 archive (11,382,048 bytes, SHA-256
71075a935b43ea57b7f952609d60e09976faeb75c88b4057470769381f6aa852), its source/license/security review,
SBOM and checksum. No target execution is included. The captured Sigstore bundle subject is checked;
cryptographic signature/transparency-log verification is not claimed and publisher HTTPS remains the
supply-chain trust boundary. Protocol is separately pinned to opentelemetry-proto v1.10.0.

One explicit reviewed-digest acquisition: standard-library downloader without proxy/auth, HTTPS only
to github.com and its release-assets.githubusercontent.com/objects.githubusercontent.com CDN redirects,
5-second socket timeout, 90-second aggregate download acceptance deadline checked before and after
every read (including EOF), and 120-second main-phase signal deadline. A read may block up to its
5-second socket timeout but cannot be accepted after the aggregate deadline. Cleanup/publication has
a separate 20-second SIGALRM budget; expiration preserves any raw/pending record for manual recovery.
Archive byte count/hash must match before decompression. Cap expanded tar bytes at 65 MiB (including
headers), at most 16 entries, each at most 64 MiB; permit only plain otelcol-otlp/LICENSE/README.md
files, reject links/devices/directories/duplicates/path traversal. Check arm64 Mach-O header without
executing it, extract manually to exclusive .tf00-remaining-otel-* and set files read-only/non-executable.
Budget: one trusted controller, no children/VMs/containers/listeners, at most 256 MiB of bounded payload
buffers and 128 MiB owned disk. Retain exact archive/member hashes and exclusive root for the next
runtime review; failures remove only that owned root and retain raw error/cleanup record. SIGKILL or
storage failure requires manual residue recovery. No global installation or automatic retry.

The acquisition candidate and received static result each require independent review. Actual T7
fixture code/runtime scope follows admission; acquisition alone cannot make T7 pass. Existing T5
reviewed bytes and previous raw records are outside this acquisition's write scope.

T5 corrected-attempt review required exact predecessor binding: original START/OBSERVATION/RESULT
are now locked inputs; the new invocation validates the reviewed unknown/cleanup/no-provider-runs
state before writing START, records its predecessor result digest and refuses an existing/symlink
attempt directory. The original raw outcome was independently accepted as honest unknown.

## T5 Unix HTTP correction

The listen-probe result confirmed a real Seatbelt limitation: the HTTP policy allowed a wildcard
listener despite its localhost filter. It remains immutable unknown with no provider runs and
complete cleanup. Do not treat this as a successful isolation check. Source corroboration:
Bazel DarwinSandboxedSpawnRunner at 696734cfd3d338d04a885fa65b996ece43fe365c explains that the inbound
localhost filter includes local interfaces, not exclusively loopback. This is operational reference,
not architecture authority.

For T5 remove both TCP inbound and outbound permission. The HTTP provider now uses the standard
library UnixStreamServer plus BaseHTTPRequestHandler and real SSE responses on its sole task-owned
provider.sock; stdio remains an independent NDJSON pipe/state implementation. AF_UNIX traffic is
allowed only at that exact private socket path. Unix HTTP retains protocol semantics, independent
storage/lifetime, and unchanged normalized Consumer; T5 does not require Internet routing. Reject
non-socket/symlink occupants on restart and reject every TCP listener. The controller connects using
a short relative socket path to respect macOS's sockaddr length, restoring cwd in finally. Before
provider runs, the same actual policies must deny file read/write, unlisted exec, wildcard TCP
listen and loopback TCP connect. The failure is not hidden by weakening the canary.

The single `unix-http` attempt completed after corrected exact review with the same deadlines/resources,
writing t5/attempts/unix-http/ raw files. Its inputs bind both previous attempt records and START
identifies the most recent unknown predecessor. All three T5 invocations are consumed. No further T5
invocation is authorized or needed. Unix sockets were removed after exact owned-process reaping; no
shared socket or host configuration changed.

Unix HTTP offline regression now covers exact-path/no-TCP policy, relative AF_UNIX connection,
cwd/fd/socket cleanup on success and connection failure, regular-file/symlink/socket restart occupants,
missing/wrong socket and unexpected TCP listener. A disk-space error was observed during independent
review; T5 checks at least 128 MiB available before START (the fixed tiny synthetic workload), and T7
requires at least 1 GiB before acquisition. Host storage is a live external prerequisite; unrelated
files are not deleted to manufacture space.

T7 acquisition review correction closes error-path success (any exception clears qualification,
retained bytes/root existence and no errors are all required), checks >=1 GiB on the acquisition
filesystem before consuming START, adds post-read deadline enforcement, and separates the 120-second
main phase from a 20-second terminal phase. Offline lifecycle tests must cover these boundaries.
The byte-count typo for the already-hashed release metadata is corrected. Official raw source bytes
remain unmodified: gonum-test-license.txt has an upstream extra final blank line, a documented
raw-source-only exception to diff whitespace checking; authored files still require a clean check.
A failed acquisition disk prerequisite is pre-dispatch blocked, not a consumed runtime or T7 result.

## T5 completion

Standalone **T5=pass** is supported by independently reviewed six-run evidence, 54 fixture groups,
six real SIGKILLs, three unchanged-Consumer replacement results and ten sandbox denials. Cleanup
closed; original failures remain unknown history. The result review's only remaining finding was
stale plan dispatch wording, corrected here without changing technical or raw bytes. T5 has zero
remaining invocations. T6 and T7 have also completed; final BP05 eligibility reconciliation
and closeout are also independently accepted.

T7 terminal-timeout correction: its dedicated BaseException propagates through cleanup, skipping
publication once the shared 20-second terminal budget is exhausted. Signals still restore through
the outer context. Regressions inject interruption after qualified=True and actual terminal-handler
failure during cleanup, verifying non-success, no subsequent publication and handler restoration.

T7 first static acquisition is consumed and failed closed after the official archive's byte count
and SHA matched: the inspector required both the executable and a bundled LICENSE, and the raw
error proves at least one required member was missing. The original failure did not retain member
names, so that attempt cannot identify the missing member. The corrected inspection recorded them
and was accepted before T7 runtime. The failed acquisition executed no target; its acquired scratch
was deleted and raw START/RESULT preserved.
The source/license assessment already locks the official Apache-2.0 text separately. The corrected
inspector requires the exact arm64 executable and permits only the same three plain filenames;
if LICENSE is not bundled, it copies the separately locked publisher license beside the inert binary
and records that hash. No new source or unreviewed license is introduced.

The single `binary-only` corrected acquisition passed exact review and completed, binding the prior
START/RESULT hashes and exact cleaned failure in exclusive attempts/binary-only/ records. Both
acquisitions are consumed. The new result records README.md and the arm64 binary, confirming the
same exact archive omitted LICENSE; the locked publisher license is retained separately. No target
executed and no further acquisition is needed. Static-result review precedes runtime implementation.

## T7 runtime specification

After static admission review, implement a harness-only projection and compare three real Collector
runs with three in-memory reference runs, covering the twelve fixture groups in the prior T7
readiness input. Do not reuse its consumed invocation or procedural controller. Adopt the current
Collector's official confighttp ServerConfig `transport: unix` capability (versioned source retained
in metadata/otel-http-server.go): receive OTLP/HTTP JSON on an exclusive relative receiver.sock in
its private working directory. There is no TCP receiver, bind-release race or native port-discovery
assumption. A trusted controller-owned HTTP capture sink binds 127.0.0.1:0 and retains its socket;
the Collector may connect only to that exact loopback port and use its one exact AF_UNIX socket.
Deny TCP inbound, other outbound, unlisted execution/native mapping and unrelated files. Require
actual same-policy denial probes and zero Collector TCP listeners. Keep the acquired archive inert;
copy the hash-verified binary into runtime scratch before setting its executable bit.

Only OTLP/HTTP receiver/exporter is enabled. Disable gRPC receiver, retry, persistent/sending queues,
internal metrics/traces, cloud/resource discovery and proxy/authentication. Fixed config and synthetic
nonce identify the capture sink. Cap payload/request/response and captured bytes; inspect raw capture
rather than equating HTTP acceptance with delivery. Authoritative synthetic state/usage is established
before projection and cannot be mutated through exporter/Collector interfaces. Sampling, redaction
and no-export happen before invoking transport. Validate trace/span, lineage, digest and current head
against expected input; rejected observations never participate in authority. Model fields remain
optional. The reference executes the same required observations in memory and is not a Collector.

The runtime matrix includes parent/link correlation for model and non-model operations; transformation,
sandbox and artifact boundaries; wait/resume/callback/poll; locally ordered interval projections;
full/partial/zero sampling; secret/classified-field redaction; no-export invocation count zero;
real downstream HTTP rejection, timeout, backpressure and connection loss; one-way usage projection
under missing/duplicate/delayed telemetry; forged/stale/wrong-lineage/digest/head rejection; and
unavailable Collector, malformed/extra export, duplicate callback and reordered observation. Every
positive projection gets invalid-identity/lineage/digest/head counterparts. Duplicate/out-of-order
telemetry must not create authoritative events or usage. Infrastructure or cleanup uncertainty remains
unknown; neither reference nor unit tests alone make T7 pass.

Budget: 6 logical CPU budget, 4 GiB aggregate observed RSS abort threshold, 512 MiB runtime scratch plus the fixed <128 MiB acquisition input, four simultaneous
owned children including observers, one controller capture thread, zero containers/VMs and one retained
loopback sink port per run (three total allocations). At least 1 GiB free before START. Main phase
360 seconds, dedicated terminal phase 30 seconds with uncatchable timeout propagation. Collector
stdout/stderr each <=1 MiB, total <=16 MiB; child CPU/file/fd/core limits reuse reviewed control.py.
Reap owned children; shut down and close capture sockets/thread, prove endpoint reusable, scan capture
and logs for synthetic sentinels, remove only exact owned scratch, then publish raw observation and
reduction. SIGKILL/storage failure leaves unknown with explicit manual recovery. Record memory/time
thresholds as observed controls, not kernel hard RSS/real-time guarantees. Final exact technical
candidate review must precede any Collector execution. Both historical acquisition records and all
T5 raw/technical evidence remain unchanged.

T6 registry provenance research may exchange an unauthenticated, public pull-scoped registry token
only to read official image manifests/config metadata. It must never query Keychain, use account or
ambient credentials, log/store the transient token, download image layers or mutate a registry.
Bounded metadata limits and exact official HTTPS hosts continue to apply. The installed image store's
small public OCI descriptors/configs may be read and hashed without reading foreign container files.

T7 runtime implementation baseline: the matrix fixes seed 96 and width one (duplicate-delivery
for all three run indexes), with explicit additional export-failure fixtures. The harness uses an
immutable synthetic authority snapshot, no write-back interface, and exact expected observation
identities. This snapshot is a fixture oracle, not a Veronica implementation. Capacity is one
synchronous in-flight export, zero persistent queue; HTTP 429 is explicit backpressure, with
503, 400, delayed response and connection close tested separately. A single explicit runtime
invocation is permitted only after exact independent review; no retry is implied by a failure.

The T7 negative canary uses the identical file-state and network rules with a trusted Python probe;
only the probe executable/framework read/map allowances differ from the native Collector policy.
It therefore tests those boundaries, not byte-for-byte policy equivalence or native-binary behavior.
Collector TCP listener inspection is separately performed while it is alive. Synthetic authority
is already established before export, and exporter interfaces hold no mutable authority reference;
the experiment tests one-way projection and failure isolation, not production execution throughput.

## T6 proposed runtime specification

The current dependency assessment is remaining_v1/T6_DEPENDENCY_ASSESSMENT.md. Independent admission
review precedes runtime implementation, followed by exact technical review before any build/container
mutation. Prefer Apple 1.4.1 with the existing official vminit 0.45.0 image as both init and workload
rootfs, plus one read-only mounted static guest probe compiled with existing Go 1.26.8. This avoids
Alpine's absent shared snapshot. The image is not assumed to support this use until observed startup.
BoxLite remains a researched fallback; no acquisition or old invocation is implicitly granted.

The sole additional transient ownership is exact newly created task-labelled container bundles under
the existing daemon's containers directory. Runtime APIs may create/remove those resources; source
changes and all authored/build scratch remain in this checkout. This is not authorization to mutate
foreign bundles, shared images/snapshots/kernel, defaults, daemon configuration or external projects.
Every mutating CLI argument is derived from a registered exact owned ID, never an arbitrary name.
An expected-absence conflict must reject before consuming an existing resource. An uncertain create
must be reconciled by exact ID + label before further operation or deletion; no generic retry.

Three Apple and three independent reference runs cover exactly the fourteen accepted baseline
fixtures. A subprocess SQLite lease controller serializes expected-head acquisition, renew/expiry
CAS and generation/token/scope/subject binding. Actual controller SIGKILL and fresh-process reload
must preserve authorization across reconnect; stale/wrong-subject/wrong-scope/no-grant requests are
rejected before CLI invocation count changes. Fencing is checked before every guest operation.
A deterministic test clock supplies lease elapsed time; wall-clock changes are observation-only,
not a claim about kernel wall-clock changes. The reference uses an independent in-memory lease model.
BoxLite and Docker remain explicit unavailable candidates with the baseline-required three unknown
records each (not claimed as actual executions). At least Apple plus reference must pass for T6 pass.

One resource at a time: explicit cached workload/init, explicit current kernel, CPU 1, memory 512 MiB,
read-only root and probe bind mount, cap-drop ALL, 16 MiB tmpfs, no network interfaces/DNS/published
ports/SSH/Rosetta. Guest probe checks read-only/wrong-path filesystem denial, no non-loopback interface
and failed outbound attempt, synthetic credential scope, and a counted effect protected by the lease.
Destroy-timeout is an injected lost-response observation, retaining unknown/non-absence until a new
exact inspection; it is not claimed to stall the daemon. Final stop/delete must prove API absence,
owned bundle absence, no matching owned runtime process, and unchanged shared/foreign inputs.

Envelope: <=6 logical CPU budget (not affinity), <=4 GiB observed task memory, <=4 GiB allocated and
<=4 GiB logical owned disk, <=8 owned host processes including build helpers, one container/one VM,
zero TCP listeners, >=8 GiB free before START. Build may use one owned process group for <=90 seconds,
2 Go scheduler threads and -p=1; runtime main <=600 seconds, terminal cleanup/publication <=60 seconds.
Per-command output <=1 MiB/stream, aggregate <=16 MiB; CLI timeout <=20 seconds, bounded group reap,
resource sampling and exact leftover inventory. Source/kernel/cache hashing is preflight read-only.
Owned rootfs/init clones are included in disk accounting; no whole-home or foreign-state scan.
No raw result can pass with unproven cleanup, missing host isolation evidence or changed foreign state.
The received result is independently reviewed before acceptance. Failure remains unknown with explicit
recovery conditions; it does not authorize a retry or an architecture veto without reproduction.

Raw upstream metadata/license/source bytes are preserved with URL and digest, including any upstream
whitespace/line endings; these are data-only exceptions to authored-text formatting checks. Standard
`git diff --check` is run and any such raw-only diagnostics are attributed rather than normalized.

T7 correction consolidates the five runtime review findings inside the existing work item. The
exact experiment specification is t7/runtime/SPEC.md and is included in its technical digest.
Only the old readiness's twelve fixture groups/outcome rules are consumed; its old runtime/terminal
controller is replaced explicitly by this successor. Each Collector owns a random 128-bit capture
nonce and one run-local port; reference runs have none. The CPU budget covers the controller and
helpers (Go's GOMAXPROCS=2 is not a host CPU quota), and the declared seven-minute envelope includes
main plus terminal. Reaped child pipes must drain to EOF under caps before secret-absence claims.
The exact admitted acquisition root is consumed and removed alongside runtime scratch in every
post-START terminal; failure to remove either is unknown with residue recorded.

T7 runtime technical review closed at 0/0/0 after the five corrections. Its only invocation is
consumed with proposed standalone pass: six runs, 72 fixture groups, three physical Collector kills,
five sandbox denials and complete runtime/acquisition cleanup. Raw records and t7/REPORT.md passed
independent result review. Do not execute the package again or reacquire its consumed artifact.

T6 dependency/admission review closed at 0/0/0. The proposed runtime scope above is admitted for
implementation. Exact technical and received-result reviews subsequently passed for the corrected
observer package; its bounded build/container invocation completed and is consumed.

T7 received-result independent review passed at 0/0/0. Standalone T7=pass is accepted; six runs,
72 fixture groups and 1,020 invalid-identity variants support the bounded conclusion. Both scratch
roots are gone and the invocation remains consumed. T6 also completed; final BP05
reconciliation closeout is also complete in this fixed slice.

The original T6 technical specification is t6/SPEC.md and is included in its candidate digest. Its
26 tests and preflight preceded independent technical review and its failed read-only invocation.
The corrected observer package subsequently completed build/container execution. The host CLI/daemon boundary is
explicit; guest and build isolation are distinct. Competing expected-absence requests use the same
head against serialized SQLite CAS, not concurrent VM creation. Source Parser.swift confirms exact
tmpfs/entrypoint/capability arguments. Three unavailable records per unadmitted mature family remain
visible. Both the original and corrected invocations are consumed and cannot proceed again.

T6 technical review found six aggregated majors; they are corrected within the same work item.
Every protected operation now has a resource-bound current-grant gate, and every native mutation
rechecks it immediately before CLI dispatch. Exact-path loaded reuse modules, full accepted baseline
verification, the whole permitted GOROOT tree and a retained exact dispatch-plan snapshot close the
input boundary. Runtime argv allows the official optional --debug suffix, follows descendants and
retains PID/start identity through orphaning without claiming a reused PID. The <=8 process and
<=4 GiB observed memory bounds apply to attributed task host processes (including controller and
observers) plus a conservative 512 MiB guest reservation. Existing unassignable shared daemon/OS/VZ
broker overhead is an explicit trusted-host limitation, not a whole-system RSS/process guarantee;
it is never stopped by this task. This operational clarification changes no T6 fixture/veto semantic.
All four exact OCI blobs plus snapshot/info/kernel/state receive terminal integrity/type/identity
checks. Ordinary close/remove/listing failures preserve raw unknown; EOF follows the last child.
Unresolved create dispatch remains unknown despite a point-in-time negative listing, until labelled
API publication plus exact owned deletion/absence closes it. No blanket absence inference is allowed.
The probe uses existing /mnt and /tmp in the minimal image; only the /tmp mount is writable.
Twenty-six offline tests cover these corrections. Exact technical review preceded the original
invocation, now consumed. Each DISPATCH_PLAN.md preserves its own pre-execution indexed-plan input;
the live plan matched it at dispatch and has since advanced. Do not rerun a consumed preflight.

The first T6 invocation is consumed as unknown: macOS proc_pid_rusage returned EPERM for the
protected /bin/ps observer during the first read-only listing. No reference run, build, container
mutation or VM occurred. Original raw files remain immutable in remaining_v1/t6; the separately
recorded cleanup reconciliation proves task resource absence and removes its empty exclusive scratch.
The technical review's lone stale test-count Minor is corrected in this current plan.

The distinct remaining_v1/t6_ps_observer successor preserves the original technical and raw bytes.
It changes only observer accounting: exact installed /bin/ps bytes are locked; each <=3-second,
output-capped trusted observer gets a conservative 64 MiB live reservation, then must report its
own positive RSS <=64 MiB in the captured table before that table is usable. The <=4 GiB budget
includes this reservation and the existing guest reservation, not a claim of hard or wholly sampled
RSS. One PS helper at a time and <=8 attributed processes remain. Actual CLI/Go/runtime resources
still use direct observations. Current source, same whole Go tree, predecessor START/OBSERVATION/
RESULT/cleanup and exact technical specification are locked. The corrected invocation passed
independent exact review, executed once and is consumed. Failures remain unknown in their own records.

The observer review correction limits system-wide sampling to process names (comm), IDs and RSS.
Only PIDs whose exact executable name is the known container runtime receive a sequential targeted
argv query; arbitrary foreign argv is never requested. A minimal isolated existing-Python launcher
execs /bin/ps in the same direct-child PID and includes that PID in the targeted query, so each PS
must independently report its own RSS under the same reservation/deadline/output caps. This is
trusted observer code, not another runtime or dependency. Thirty tests include exact query scoping
and the actual read-only two-stage observer. No fixture or runtime envelope is relaxed.

T6 corrected observer technical review closed at 0/0/0. The distinct invocation is now consumed:
three Apple and three reference runs, 84 executed fixture groups, three physical controller kills,
24 mutation calls, six explicitly unavailable/unexecuted family records, no errors and complete
resource/scratch cleanup. Shared inputs and foreign state are unchanged. Thirty tests and raw
re-reduction passed. t6_ps_observer/REPORT.md and immutable raw passed independent result review
at 0/0/0, accepting standalone T6 pass within its declared bounds.
The first t6 unknown and owned-residue reconciliation were independently accepted as honest unknown.
No further invocation is authorized by either consumed technical package.

## Final reconciliation and closeout

T5, T6 and T7 are now independently accepted standalone pass (each result review 0/0/0), and all
owned resources have been cleaned. T6 initial unknown remains separate. Every technical/acquisition
invocation is consumed. The combined REPORT selects ten report/result hashes and one current report
per hypothesis: T1-T7 are pass within their declared scopes. Accepted BP05 eligibility is eligible
to plan an exact canonical candidate; architecture completeness, target applicability, Witness,
freeze-input and Evaluation design remain future BP05 obligations. Contract/Application are unstarted.

The fourth fixed item, final reconciliation review/closeout, passed independent review at 0/0/0.
The sole earlier reader-consistency Major was corrected without changing evidence or semantics.
All four items are complete and no further experiment is planned.
Current BP05 plan reader synchronization only replaces stale input/status text and preserves all
prospective semantic requirements. Review fixes stayed internal to this same item. Local commits are
authorized; no push, remote publication, canonical writer or production operation follows automatically.

Next project action: index the exact BP05 canonical-candidate slice using the current r24 tuple and
selected accepted reports. BP05 design/acceptance remains incomplete; this closeout does not write
Blueprint, decide missing target applicability, plan Contract or authorize another runtime invocation.
