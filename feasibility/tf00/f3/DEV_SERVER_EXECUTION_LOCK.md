# TF00 F3B2 loopback dev-server execution lock

This is a non-authoritative feasibility lock. It is not a Blueprint, Contract, Application
dependency lock, technology selection, Gate/Evidence result, compatibility promise, or maturity
claim. It permits one bounded smoke only after both pre-smoke reviews are independently `0/0/0`.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F3A artifact lock Digest: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 runtime observation is an immutable, read-only input. Its CLI is `1.8.2`, its embedded
  Server is `1.31.2`, its task-local Python is `3.14.7`, and its Temporal SDK is `1.31.0`.

## Pre-smoke gates

1. The F3B2 ProjectControl correction successor has an independent `0 blocker / 0 major / 0 minor`
   review.
2. This exact five-path technical candidate has an independent `0 blocker / 0 major / 0 minor`
   review.

The runner accepts no other review status. A missing, malformed, or non-zero gate is fail closed.
Neither gate is inferred from Git, a mutable worktree, a caller-supplied file, or a command output.

## Runtime and command boundary

The locked candidate is Temporal CLI `1.8.2` with embedded Server `1.31.2`, plus task-local Python
`3.14.7` and Temporal SDK `1.31.0`. Locked runtime: Python `3.14.7`. The runner receives an already acquired task-local CLI and
Python runtime; it does not resolve `latest`, use a package manager, read credentials, or access a
registry. Runtime roots are regular, non-symlink, single-link directories below a task-local scratch
area and are removed by the caller after the run.

The only server command is `temporal server start-dev` with an explicitly allocated `127.0.0.1` or
`::1` address, a concrete loopback port, and a task-local SQLite database filename that is absolute
and below the scratch root. Wildcard and public binds, relative paths, home directories, global
caches, persistent directories, and production configuration are rejected. The command explicitly
uses `--headless`, `--ui-port 0`, and `--metrics-port 0`; headless mode plus a zero UI port closes
the UI/news and HTTP management surface, while a zero metrics port closes metrics. No additional
management or observation endpoint is permitted.

## Resource, deadline and cleanup boundary

The smoke has a single monotonic absolute deadline of 300 seconds covering version probes, start,
readiness, teardown and normal cleanup. It cannot be reset between phases. The runner owns the
service process group. On timeout, exception, signal or interruption it sends `SIGTERM`, waits a
bounded five seconds, then sends `SIGKILL` when necessary, waits and reaps the complete process
group. If the absolute deadline expires during cleanup, the runner retains one shared emergency
cleanup window of at most twenty seconds for the two signal stages plus leader/pipe reap; it never
starts a new phase, resets the clock, or extends the smoke deadline.

At most one server process-group child is started and at most eight group members may exist. The
runner uses a minimal task-local environment, no inherited proxy or credential settings, no global
state, and no network except one loopback TCP readiness probe and read-only listener snapshots.
The resource caps are at most 256 open files per child, 300 CPU seconds, a 1 GiB file-size limit, a
4 GiB process-group RSS limit, and 2 GiB total scratch bytes. These values are inherited from the
F3B1 envelope and may only be reduced by a successor; they are not an allowance to expand runtime
or storage.
The runner does not start a worker, workflow, activity, stream, timer, or T2/T3 fixture. It does
not produce `RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, a report, selection, or
maturity conclusion.

Before start and after cleanup the runner records a normalized listener snapshot. Success requires
the snapshots to be identical, the process group to be empty, the SQLite file and sockets to be
absent, and the task-local scratch root to be removed. Any residue, unsupported flag, non-loopback
bind, missing readiness, timeout, signal, or incomplete cleanup is a failed/unknown execution and
cannot create an observation.

## Observation contract

`DEV_SERVER_OBSERVATION.json` is absent before smoke. After and only after every smoke, readiness,
teardown and cleanup fact is `pass`, the candidate verifier has passed, and the destination does not
exist, the runner creates it with an exclusive atomic create and `fsync`. The JSON is canonical
sorted UTF-8 with one final LF. It contains normalized version, loopback/readiness, explicit disabled
UI/news/HTTP/metrics controls, deadline, process-group and cleanup facts. It never contains an
absolute temporary path, secret, signed URL, CLI-private output, SQLite row, workflow/history/ID,
`RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, selection, report, or maturity claim.
An existing observation is never overwritten. Failed, timed-out, interrupted, or partial execution
must leave no observation.
