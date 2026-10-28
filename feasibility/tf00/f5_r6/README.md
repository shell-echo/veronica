# TF00 F5/T6 sandbox technical correction r6

This directory contains the pre-execution candidate for the one bounded F5/T6
experiment.  It is research infrastructure only.  It does not define a
Blueprint, Contract, Gate, Application dependency, production sandbox, or
maturity claim.

## Frozen inputs

- technical identity: `f5-sandbox-technical-candidate-r6`
- plan: `f5-sandbox-technical-correction-r6`
- accepted baseline: `f5-t6-baseline-v1`
- baseline `LOCKS.json` trust anchor:
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`
- accepted Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- rejected predecessor: `f5-sandbox-technical-candidate-r5`, whose six exact
  file digests and `LOCKS.json` trust anchor are preserved in `LOCKS.json`
- Docker candidate: `docker-desktop-4.87.0-local-v1`
- present but unqualified row: `apple-container-present-unqualified-local-v1`
- unavailable row: `boxlite-unavailable-local-v1`
- mandatory reference: `t6-reference-harness-v1`

`LOCKS.json` binds every static file, local executable, application metadata,
workload image digest, candidate identity, limit, and safety option.  The local
Apple Container CLI is locked by exact regular-file bytes and static
code-signing identity but is not invoked or treated as qualified.  Its two
alternate paths and the three conventional BoxLite paths are locked absent and
rechecked before execution; appearance of any such path stops the frozen matrix
rather than silently changing a row.  The
verifier consumes caller-provided bytes in its pure projection path; its current
filesystem path additionally rejects symlinks, non-regular files, extra static
files, dependency digest drift, and pre-execution runtime outputs.

## Execution boundary

Static verification and tests never call Docker.  Importing
`reference_harness.py` or `run_f5.py` has no side effect.  Only an explicit
top-level invocation of `run_f5.py` can reach the locked Docker CLI.  The
invocation requires the exact technical lock digest and a separate
`--confirm-docker-desktop-license-entitlement` assertion before any Docker
preflight or resource creation.  Absence of that assertion publishes an unrun
`unknown` result with zero Docker invocations.

The supervisor gives the worker 240 seconds and retains an independent 120
second cleanup reserve.  Ordinary Docker calls are limited to 15 seconds and
the workload to 60 seconds; every subprocess keeps two seconds of its own hard
deadline for TERM/KILL/reap, with no unbounded final wait.  The ownership
wrapper is entered immediately after `Popen` returns, before either pipe is
read or any stream, buffer, or helper is constructed.  Setup, selector, read,
pipe, wait, close, and result-construction exceptions all enter the same
exception cleanup: TERM, a 100 ms grace bounded by the original deadline,
KILL, leader reap, and process-group absence proof occur before the original
exception can escape.  If that proof cannot be made, the runner raises a typed
`UnreapedProcessError` carrying the exact PID and process-group mode.  stdout and stderr
are read incrementally and capped at 65,536 stored bytes per stream; the next
byte stops and reaps the process under the same deadline.  The outer worker,
create/recovery child, synthetic timeout child, scratch cleanup child, and each
direct worker Docker CLI call have an owned process group; leaf Docker CLI calls
inside create/recovery children remain inside that child's group.
Each of the three fixed runs uses a new exact name and labels under one 128-bit
invocation identity.
Cleanup can remove a container only after exact name, ID, unit label, run label,
index label, and generation label agree.  A mismatch is evidence of unknown
ownership and cannot authorize deletion.

The create child atomically saves the exact container identity and then exits
with code 73.  A fresh recovery child, bounded to 90 seconds inside the worker's
process group, must validate durable subject, scope,
generation, fencing-token digest, container ID, name, and labels before start.
The five frozen negative reconnect cases are evaluated at the adapter boundary;
their typed Docker CLI ledger counts must remain equal before and after the
rejection.

The workload uses the already cached official image
`docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`
with `--pull=never`.  It has no network, a read-only root filesystem, all
capabilities dropped, no-new-privileges, 0.5 CPU, 128 MiB memory, 32 PIDs, and a
16 MiB noexec tmpfs.  Its only mounts are three task-owned scratch paths: one
writable directory, one read-only fixture, and one read-only synthetic
credential.  It never mounts the Docker socket, home, devices, existing
volumes, or real credentials.  Only a digest of the synthetic credential may
enter evidence.

The destroy-timeout fixture uses an explicit monotonic state machine.  The
reference path derives its result by crossing the model deadline.  Each mature
run also observes an actual 200 ms subprocess timeout and feeds that observation
into the same model; timeout keeps cleanup `unknown`, prevents treating the
resource as absent, and blocks identity reuse.  The real task container is then
cleaned and must independently reach `succeeded`.

The worker writes provisional evidence only inside supervisor-owned system
temporary storage.  TERM and KILL are permitted only in the local call stack
that created the target `Popen`; local typed failures keep their bounded
emergency reap and exact PID/group mode.  A persisted numeric PID or PGID is
never treated as a stable process handle and is never used as a later signal
target for TERM, KILL, or any other nonzero signal.  Typed failures still bypass
the generic catches in each Docker run, supervisor container cleanup, and
scratch cleanup.  The layer that cannot prove absence performs no later cleanup
or publication.

When a nested worker process group remains unreaped after the worker's local
second chance, the worker atomically writes one closed-schema numeric absence
key and exits with code 76.  Key publication failure uses the distinct
fail-closed exit 77.  After the outer worker group is absent, the supervisor
validates the technical identity, invocation identity, PID, group mode, and
derived group ID, then only waits passively with signal 0 probes for that
numeric key to become absent.  It never calls a reap helper or sends a nonzero
signal across this persisted boundary.  PID/PGID reuse can therefore cause a
conservative timeout but cannot authorize a signal to the reused object.  A
missing, invalid, unexpected,
unrecorded, or still-present key suppresses container cleanup, scratch cleanup,
and publication.  A typed container-cleanup failure likewise suppresses scratch
cleanup and publication, while a typed scratch-cleanup failure suppresses
publication even after its own local emergency reap succeeds.

Once all applicable absence gates allow progress, cleanup reconciles all three
exact container names and runs scratch removal in a separate child capped at
30 seconds and by the shared 120 second deadline.  Only the exact direct child
of the system temporary directory whose name contains the current 128-bit run
identity can be removed.  The supervisor then publishes
`F5_OBSERVATION.json` and finally `F5_RESULT.json` with exclusive temporary
files and atomic replace.  These two files must be absent during this
pre-execution review.  If later created, they remain result candidates until a
separate independent exact result review.

## Dependency limits

Docker Desktop 4.87.0 is above the vendor's 4.86.0 fix for the 2026
`docker container cp` destination escape, but below current 4.91.0.  This
candidate does not use `docker cp`, does not assume Enhanced Container
Isolation, and cannot support a hostile multi-tenant conclusion.  Docker
Desktop licensing depends on the user's organization and use; an installed copy
does not prove entitlement.

`/usr/local/bin/container` is an Apple-signed regular Mach-O in this local
inventory, but this correction does not execute it, inspect a daemon, establish
its product version, or qualify it against the frozen T6 fixtures.  Its three
runs therefore remain explicit `unknown/candidate-unavailable`; binary presence
alone is not a maturity or feasibility result.

The locked Alpine digest is a local, official `linux/arm64/v8` image.  The
official image currently lists 3.23 as supported, while 3.24 is newer.  The
workload uses only BusyBox shell and filesystem primitives: no package manager,
OpenSSL, download, retag, or redistribution.

The locked Xcode Python is 3.9.6, which reached end of life.  It is restricted to
trusted repository-owned standard-library code and synthetic local input.  It
must be upgraded or replaced before any Application use.

The exact official source URLs used for the 2026-09-17 release, security,
license, image-support, and runtime-support checks are frozen in `LOCKS.json`.
They are provenance for this dispatch decision, not a promise that web content
or vendor terms will remain unchanged.

## Pre-execution checks

Run only the offline verifier and tests with the locked Python and
`PYTHONDONTWRITEBYTECODE=1`.  Do not invoke the top-level supervisor, `--worker`,
`--create-child`, or `--recover-child` during candidate review.  The tests may
invoke only `--cleanup-scratch` against their own synthetic task-named temporary
directory.  The exact verifier command additionally requires the published
technical `LOCKS.json` digest as an external trust anchor.

The offline tests use one random 128-bit suite namespace.  Every task-named
temporary directory is registered for unconditional cleanup before test data is
written.  Module setup and teardown independently scan that exact prefix;
teardown removes any residue before reporting failure.  Fault-injection tests
cover post-`Popen` stream setup, selector registration/wait, stream read,
process poll, and pipe close exceptions and prove the parent PID—and, for
selector wait, a spawned descendant PID—are gone before
`ProcessRunner.run()` returns control.  Additional tests require typed identity
on an unprovable local reap; cover Docker CLI, run-body, run-cleanup, supervisor
container cleanup, and scratch cleanup catch boundaries; prove that persisted
worker absence-key consumption never sends a nonzero signal or calls emergency reap; model a
reused/still-present numeric key as a conservative failure; and prove every
missing, invalid, or still-present key suppresses the remaining cleanup and
publication paths.
