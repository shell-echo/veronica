# Standalone T6 sandbox lifecycle result

Status: independently accepted, 0 blocker / 0 major / 0 minor. Standalone T6=pass; this is
non-authoritative feasibility support for accepted r24, not a platform Gate, production isolation,
formal technology selection, BP05 acceptance or Blueprint completion. The one bounded invocation
is consumed. Never execute it again or modify its technical/raw inputs.

## Inputs and experiment

The technical candidate passed independent review at 0 blocker / 0 major / 0 minor. Its content
digest is `da27a973ce7ab1775057344f15b288c81e3572fbe205c6b5da0fa78583551713`.
INPUTS.json, SPEC.md and the retained DISPATCH_PLAN.md bind accepted r24/F1/F5 inputs, the existing
Apple Container 1.4.1 / Containerization 0.45.0 installation, offline Go 1.26.8 toolchain, cached
vminit 0.45.0 image/snapshot/kernel, dependency assessment and exact trusted observation helpers.
The current project plan has advanced after dispatch; do not run the consumed default preflight.
Thirty relevant tests and the pre-dispatch read-only preflight passed.

No package, image or source was downloaded for this invocation. An offline, sandboxed, stdlib-only
linux/arm64 build produced the static fixture ELF with SHA-256
`a2fa586065d77905da8d56de76f339a5e23aecb8b77060951542b23361f96b78`.
The exact build/probe code is retained; the disposable binary and build cache were removed.

## Observed result

Six executed runs completed: three Apple Container runs and three independent in-memory reference
runs, each with all fourteen frozen fixture groups (84 executed groups). The six scheduled records
for unavailable BoxLite/Docker Desktop remain unknown and explicitly unexecuted; they do not count
as additional successful runs. The accepted F5 reducer requires a mature family plus reference and
independently re-reduces the raw observation to pass with the full twelve-record identity matrix.

Apple runs created, started, exercised, stopped and deleted three distinct labelled containers
sequentially, one VM at a time, using 24 mutation commands and 47 read-only listing commands.
Each run physically killed the durable lease controller (SIGKILL, returncode -9), restarted it
against its SQLite state and continued the guest counter from 1 to 2 through a current grant.
Five required unauthorized/stale/wrong-identity fixture groups per run were rejected before any
protected CLI call; the scoped-credential rejection was also pre-CLI. Filesystem/read-only mount,
root-write, tmpfs, no non-loopback network/outbound and synthetic-only credential checks passed.
Expected-absence contenders use the same expected head against serialized CAS, not simultaneous
VM creation. Lease time is deterministic synthetic time; wall-clock input is observation-only.
Destroy uncertainty is a discarded successful response followed by fresh absence inspection,
not a simulated daemon stall. The reference proves its independent model, not actual VM isolation.

No runtime error was recorded. All three exact labelled resources have API/bundle/runtime absence
proof; no uncertain create remains. All 189 direct children were reaped and output drained to EOF.
The exact shared image/blob/snapshot/info/kernel/state set was unchanged, as was the foreign-resource
fingerprint. The owned scratch and three bundle paths are absent. No foreign resource was stopped,
removed or reconfigured. Raw cleanup, shared_unchanged, foreign_unchanged and output_eof are true.

Observed/reserved resource maxima: 5 attributed host processes; 712,032,256 bytes host RSS plus
reservations; 1,420,205,826 bytes logical / 457,641,984 bytes allocated owned disk; maximum sampler
gap 0.536 seconds. The 64 MiB PS reservation and 512 MiB guest reservation are budget values, not
measured guest/observer peaks. PS self-reported peak RSS was 1,753,088 bytes. Shared daemon/OS/VZ
broker overhead remains outside the attributed-task observation claim. Limits are observed abort
thresholds with separate documented hard child limits, not whole-host kernel quotas.

## Immutable raw evidence

| Record | SHA-256 |
| --- | --- |
| START.json | 0299f4b4975690189378fc62070187699e30f86dda43c1f79451b3641073171b |
| OBSERVATION.json | 98d45a5915ac2cde0d519f4dbc400e18f1e98d8d5f7587accf0cc4986bbd9f57 |
| RESULT.json | 4c1dbc12e7a2a95ab3b1db64d097e7cc3e27daa85208cd3c0dcc97cd049664e0 |

The result equals the raw observation plus the derived disposition. Raw files are immutable.
The initial ../t6/ failure remains a separately reviewed unknown with its own residue reconciliation.
It failed before build/VM/reference execution; this corrected pass does not rewrite that record.

## Deviation and remaining risk

The PS observer correction uses system-wide comm only, then argv for exact runtime-name matches
and its own PID, with independent self-RSS checks. It does not inspect arbitrary foreign argv or
persist process tables. There is no whole-host atomic snapshot or secrecy guarantee. Existing
host/Python trust, publisher HTTPS provenance, non-reproducible native/cache admission, bounded
synthetic coverage and manual recovery after host death/storage failure remain explicit limits.
No real credential or business data was used. No architecture veto is established or overridden.
Independent received-result review passed at 0/0/0; downstream reconciliation may select this
report for bounded T6 support. Both T6 invocations remain consumed.
