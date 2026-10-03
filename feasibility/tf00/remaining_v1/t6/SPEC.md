# Bounded T6 lifecycle experiment

This technical specification is included in candidate_digest. The indexed remaining-feasibility
plan and accepted r24/F5 baseline provide scope and fixture authority. T6 dependency admission is
independently accepted at 0/0/0; this candidate still needs exact technical review before build/VM.
One explicit reviewed-digest invocation, no automatic retry. All prior packages/records stay immutable.

## Subjects and ownership

Use installed Apple Container 1.4.1, cached vminit 0.45.0 and exact existing kernel/snapshot bytes.
The r24 accepted-consumption verifier, baseline reducer, host tool files, existing Go source/tool trees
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

The guest root and probe mount are read-only, only /scratch is a 16 MiB writable tmpfs (with 1 MiB
/dev/shm), no network/DNS/published ports/SSH/Rosetta/nested virtualization and all capabilities dropped.
One VM/container at a time, CPU 1 and at most 512 MiB memory. Guest checks deny a host-only canary,
root/probe writes and outbound TCP; allow scratch writes; enumerate only loopback; and demonstrate
synthetic credential scope without ambient credentials. Every operation passes the lease adapter.
The destroyed response is deliberately discarded after real stop/delete; caller knowledge stays
unknown/non-absent until fresh API/bundle/process inspection. This is lost-response injection, not a
claim that the daemon itself timed out. No raw uncertainty is treated as resource absence.

## Observation and terminal

Main deadline 600 seconds including build <=90 seconds; terminal <=60 seconds; CLI <=20 seconds.
Outer SIGINT/TERM/HUP/ALRM produces unknown; terminal uses a dedicated BaseException deadline and
restores original handlers. Host death/SIGKILL/storage failure may require manual exact-residue cleanup.
Host budget <=6 logical CPUs, <=8 owned processes including observers/build helpers, <=4 GiB observed
aggregate memory and <=4 GiB both logical/allocated owned disk including external cloned bundles.
At least 8 GiB free before START; one VM/container, zero owned TCP listeners. Process/RSS/disk are
observational thresholds, not hard kernel quotas. Go GOMAXPROCS=2 and build -p=1 are narrower controls.
Child CPU/file/fd/core limits and output limits reuse accepted control.py (1 MiB/stream, 16 MiB total).
Direct children and an owned build group are sampled; daemon-spawned exact owned runtime processes
are separately found by their fixed executable/root/UUID arguments. Parents are reaped and any
remaining owned group members must be absent; this does not claim the controller can reap nonchildren.

Cleanup reconciles uncertain creates by exact ID+label, stops/deletes only owned resources, proves
API/bundle/runtime absence, reaps children, drains output and compares shared-state and foreign-state
fingerprints. Exact shared snapshot/kernel inputs are rehashed. Preserve residue and unknown if any
proof fails. Raw OBSERVATION is exclusively published before reduction/RESULT. No pass without exact
matrix and clean terminal. Accepted baseline requires at least Apple plus reference pass; all other
candidates and limitations remain visible. Results require independent review and cannot establish
Blueprint freeze, platform Gate, Contract, production security or technology selection.
