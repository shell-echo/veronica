# Bounded T6 lifecycle experiment

This technical specification is included in candidate_digest. The indexed remaining-feasibility
plan and accepted r24/F5 baseline provide scope and fixture authority. T6 dependency admission is
independently accepted at 0/0/0; this candidate still needs exact technical review before build/VM.
One explicit reviewed-digest invocation, no automatic retry. DISPATCH_PLAN.md retains the exact
indexed-plan bytes; preflight requires the live indexed plan to match it before dispatch. All prior packages/records stay immutable.

## Subjects and ownership

Use installed Apple Container 1.4.1, cached vminit 0.45.0 and exact existing kernel/snapshot bytes.
The r24 accepted-consumption verifier, complete accepted F5 baseline verifier/closure, host tool files,
complete existing GOROOT tree
and external source/license/security assessment are locked by INPUTS.json. The existing host trust
and lack of independently rebuilt snapshot/kernel or binary SBOM remain explicit limitations.

The only external mutations are three sequential newly created containers named with a random
16-hex task nonce and index, labelled org.veronica.tf00.remaining-t6 with that nonce. Every mutation
requires an exact registered ID; ownership checks require exact ID+label. Collision never permits
consumption/deletion of existing resources. The existing daemon/foreign containers stay running.
Only task-owned per-container bundles may be removed, through the exact-ID API. No image/network/
volume operations, defaults changes, daemon restart, installation, registry auth or downloads.
Cached-only fetch passes max-concurrent-downloads=0, and the existing snapshot is verified before
create so no automatic shared unpack is required. The trusted management CLI talks to its existing
host daemon; it is not an untrusted guest or a claim of whole-daemon sandbox confinement.

Build one repository-authored guest probe with existing Go 1.26.8, standard library only, static
linux/arm64, CGO disabled, local toolchain, module/proxy/sumdb/telemetry disabled and task-local caches.
The build's Seatbelt policy denies network and unrelated files, permits fork only for the locked
Go compiler/linker/assembler execution paths, and uses one fresh process group. Verify output ELF64
arm64 without PT_INTERP/PT_DYNAMIC before mounting. No build runs during offline tests/preflight.

## Fixtures

Three Apple and three independent in-memory reference runs cover all fourteen baseline fixtures.
BoxLite/Docker receive three explicit unavailable/unknown records each, with no fabricated execution.
Reference scope checks are model predicates, never actual filesystem/VM isolation claims.
Expected-absence uses two contenders with the same expected head, serialized by transactional SQLite;
this demonstrates CAS conflict, not concurrent VM creation. Lease identity includes resource, subject,
scope, generation, random token and head; renew invalidates the old token. A synthetic monotonic test
clock drives expiry, and large wall-clock values have no effect. A real controller SIGKILL followed by
fresh-process SQLite reload must retain the grant and advance actual guest effects from one to two.
No grant, wrong subject, wrong scope and stale token are rejected before any additional CLI dispatch.

The guest root and probe mount are read-only, only /tmp is a 16 MiB writable tmpfs (with 1 MiB
/dev/shm), no network/DNS/published ports/SSH/Rosetta/nested virtualization and all capabilities dropped.
One VM/container at a time, CPU 1 and at most 512 MiB memory. Existing /mnt and /tmp mountpoints
avoid assuming the minimal read-only root can create new /fixture or /scratch directories. Guest checks deny a host-only canary,
root/probe writes and outbound TCP; allow scratch writes; enumerate only loopback; and demonstrate
synthetic credential scope without ambient credentials. Every operation passes one resource-bound lease adapter. Native dispatch rechecks the exact grant
immediately before each create/start/exec/stop/delete CLI call. Emergency cleanup instead uses the
harness owner authority for its own resources, with a fresh exact ID/label assertion; an expired
workload lease cannot prevent that cleanup duty.
The destroyed response is deliberately discarded after real stop/delete; caller knowledge stays
unknown/non-absent until fresh API/bundle/process inspection. This is lost-response injection, not a
claim that the daemon itself timed out. No raw uncertainty is treated as resource absence.

## Observation and terminal

Main deadline 600 seconds including build <=90 seconds; terminal <=60 seconds; CLI <=20 seconds.
Outer SIGINT/TERM/HUP/ALRM produces unknown; terminal uses a dedicated BaseException deadline and
restores original handlers. Host death/SIGKILL/storage failure may require manual exact-residue cleanup.
Host budget <=6 logical CPUs, <=8 attributed host processes including controller/observers/build
helpers/runtime descendants, <=4 GiB observed attributed host RSS plus a separate conservative
512 MiB guest-RAM reservation, and <=4 GiB both logical/allocated owned disk including cloned bundles.
At least 8 GiB free before START; one VM/container, zero owned TCP listeners. Process/RSS/disk are
observational thresholds, not hard kernel quotas. Go GOMAXPROCS=2 and build -p=1 are narrower controls.
Child CPU/file/fd/core limits and output limits reuse accepted control.py (1 MiB/stream, 16 MiB total).
Direct children and the build process group are sampled. Exact runtime executable/root/UUID argv
forms with or without trailing --debug identify daemon-spawned runtime roots. PID/start-time identity
and recursive PPID descendants are retained even after orphaning; PID reuse does not transfer ownership.
Those attributed processes are checked for listeners and final absence. Existing shared daemon/OS/VZ
broker overhead that cannot be attributed by lineage is a trusted host infrastructure limitation,
not included in an asserted all-system process/RSS bound or killed by this harness. Configured guest
RAM is reserved separately; no whole-host memory/isolation guarantee is made. Parents are reaped and
remaining owned group/runtime descendants must be absent; the controller cannot reap nonchildren.

Cleanup reconciles uncertain creates by exact ID+label, stops/deletes only owned resources, proves
API/bundle/runtime absence, reaps children, drains output and compares shared-state and foreign-state
fingerprints. The exact index/manifest/config/layer blobs, snapshot, snapshot-info, kernel and image
state file are rehashed with regular-file type, size, device/inode checks. An uncertain create remains
unresolved until labelled API publication proves the daemon completed creation, followed by owned
delete and absence. A negative listing alone cannot settle a delayed create; retain unknown and the
exact ID/bundle for manual reconciliation instead of claiming cleanup. Preserve residue and unknown if any
proof fails. Ordinary close/reap/remove/listing failures accumulate into unknown and do not skip raw publication.
Output EOF is asserted after the final host command drains. Raw OBSERVATION is exclusively published
before reduction/RESULT; storage failure retains any issued/pending record and cannot invent success. No pass without exact
matrix and clean terminal. Accepted baseline requires at least Apple plus reference pass; all other
candidates and limitations remain visible. Results require independent review and cannot establish
Blueprint freeze, platform Gate, Contract, production security or technology selection.

## Corrected observer invocation

The original t6/ invocation is consumed and preserved as unknown. It stopped at the first read-only
listing before reference fixtures, compilation or any container mutation. Its cleanup reconciliation
removed the empty exclusive scratch and proved the three named resources absent. No initial foreign
fingerprint was captured, so the old result does not claim foreign-state equality.

Read-only diagnosis showed macOS returns EPERM for proc_pid_rusage on /bin/ps while the existing
container CLI remains measurable. This successor uses one exact locked /bin/ps observer at a time,
with a three-second deadline and the existing hard CPU/fd/file/core plus output caps. During that
short process, resource accounting reserves 64 MiB rather than fabricating a direct RSS measurement.
The process table includes the observer itself; its self-reported RSS must exist and be <=64 MiB before
the table is consumed. The extra attributed-host budget also includes this reservation. Direct memory
observations and this reserved amount are explicitly distinguished; peak_rss is a budget value that
includes reservations, not a pure measured RSS maximum. No hard all-process RSS limit is claimed.
PID/start identity, runtime descendant observation, exact ownership and all previous fixture/cleanup
obligations remain. No /bin/ps arguments/environment or foreign process data are published; only
bounded task attribution and aggregate statistics are retained. A missing/oversized self observation
is unknown. This is one distinct corrected invocation after exact review, not a generic retry.

System-wide sampling uses comm only, never full foreign argv. Full commands are requested only for
exact container-runtime-linux executable-name matches. The sequential targeted observer uses the
existing trusted Python with -I -S to exec /bin/ps in place, adding its own PID to the selected list;
its own positive RSS must independently fit the reservation. The launcher receives only decimal
PIDs, has the same limits and creates no grandchild. Process-table races remain an observation
limitation; this is not a host-wide process secrecy or atomic-snapshot guarantee.
