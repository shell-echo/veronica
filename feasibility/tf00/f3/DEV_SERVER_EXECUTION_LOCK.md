# TF00 F3B2 loopback dev-server execution lock

This is a non-authoritative feasibility lock. It is not a Blueprint, Contract, Application
dependency lock, technology selection, Gate/Evidence result, compatibility promise, or maturity
claim. This exact candidate permits one bounded diagnostic retry only after all four pre-smoke reviews
are independently `0/0/0`.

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

1. `project_control_review`: the F3B2 ProjectControl correction successor has an independent
   `0 blocker / 0 major / 0 minor` review.
2. `previous_technical_candidate_review`: the prior exact five-path pre-smoke technical candidate
   has an independent `0 blocker / 0 major / 0 minor` review.
3. `runtime_handoff_correction_review`: the three-path runtime-handoff ProjectControl correction
   has an independent `0 blocker / 0 major / 0 minor` review.
4. `technical_correction_candidate_review`: this exact four-path timeout diagnostic candidate has an
   independent `0 blocker / 0 major / 0 minor` review.

The runner accepts no other review status. A missing, malformed, or non-zero gate is fail closed.
No gate is inferred from Git, a mutable worktree, a caller-supplied file, or a command output.

## Runtime and command boundary

The locked candidate is Temporal CLI `1.8.2` with embedded Server `1.31.2`, plus task-local Python
`3.14.7` and Temporal SDK `1.31.0`. Locked runtime: Python `3.14.7`. After the four review gates pass,
the runner reads the immutable F3A artifact lock and reuses the immutable F3B1 exact downloader,
safe extractor, offline hash installation, version inspection, process/resource and global-state
helpers. The acquisition helper is read without following links and its accepted byte Digest is
checked before execution. It acquires exactly the seven locked artifacts itself. It does not resolve
`latest`, retry, use a package manager or global install, read credentials, use a cache, or access an
unlisted host or registry.

Each locked artifact download is wrapped outside the immutable helper. A transfer failure reports only
the lock artifact ID, its locked initial host, and `phase=download-transfer`; the underlying exception
is retained only as an exception cause. The diagnostic text never includes a URL path/query, response
body, credential, temporary path, or persistent failure artifact. It does not identify a sub-operation
inside the immutable helper and cannot change the helper, URL, Digest, deadline, host, retry policy or
network boundary.

The caller supplies only the repository root and a task-local scratch parent. Before any network or
scratch side effect, the runner creates one 1560-second monotonic outer lifecycle deadline. It then
creates one exclusive lifecycle root below that scratch parent. Downloads, extracted CLI and Python,
the installed SDK `site-packages`, the full pre-smoke verifier projection, acquisition temporary files,
service SQLite files and smoke scratch all remain below that lifecycle root. The CLI, resolved regular
single-link Python executable, SDK root and runtime root are fail-closed children of it. The SDK root
is passed explicitly as the only
`PYTHONPATH`; no user or system site is consumed.

The only server command is `temporal server start-dev` with an explicitly allocated `127.0.0.1` or
`::1` address, a concrete loopback port, and a task-local SQLite database filename that is absolute
and below the scratch root. Wildcard and public binds, relative paths, home directories, global
caches, persistent directories, and production configuration are rejected. The command explicitly
uses `--headless`, `--ui-port 0`, and `--metrics-port 0`; headless mode plus a zero UI port closes
the UI/news and HTTP management surface, while a zero metrics port closes metrics. No additional
management or observation endpoint is permitted.

## Resource, deadline and cleanup boundary

The 1560-second single monotonic absolute outer deadline starts before any scratch or network side
effect and covers acquisition, service smoke, all root deletion, post-cleanup global/listener checks,
the final verifier, exclusive publication and rollback. Acquisition is limited to the first 1200
seconds measured from that same origin. The service smoke has one deadline of at most 300 seconds,
also capped at outer deadline minus a 60-second normal cleanup reserve. It covers version and
capability probes, start, readiness, stop, reap, SQLite cleanup, listener proof and smoke-root removal;
it is never reset between phases.

The runner owns the service process group. Signal delivery is deferred with `pthread_sigmask` only
while a newly created lifecycle/smoke root, child process group, or publication inode is registered
for cleanup; deferred `SIGTERM` or `SIGINT` is then delivered to the installed fail-closed handler.
Every F3B2 bounded or service child explicitly unblocks `SIGTERM` and `SIGINT` in its pre-exec limits
hook, so the parent's short registration mask is never inherited across exec.
Readiness observes early service exit through `waitid` with `WNOWAIT`; it never polls or reaps the
service leader before the same owned-group teardown completes.
The immutable F3B1 helper cannot expose its post-`Popen` local process state to this runner, so each
of its three exact, absolute-deadline-bounded child-producing calls instead starts with no existing
direct child and keeps `SIGTERM` and `SIGINT` deliverable. The wrapper uses Darwin
`proc_listchildpids` after any exceptional unwind to identify a child exposed in the immutable
helper's `Popen`-to-registration gap. An explicit enumeration-pending ownership state is registered
before every enumeration; emergency cleanup re-enumerates that state, and a repeated enumeration
failure remains owned and fails closed without deleting or clearing lifecycle-root ownership. Before
`SIGTERM`, the wrapper freezes each PID and PGID and never resolves a PGID from that PID again. Darwin
`waitid` with `WNOWAIT` observes direct-child exit without reaping; the frozen PID/PGID targets remain
reserved through any `SIGKILL` decision, and only then are direct children reaped. A normal return
must also have no direct child. Thus an interrupt stops the current helper call before a later
child-producing call can begin, every child inherits an unblocked interrupt signal mask, and PID
reuse cannot redirect escalation. The wrapper does not monkeypatch the helper or defer `SIGALRM`.
Normal success sends `SIGTERM`, waits a bounded five
seconds, sends `SIGKILL` when necessary, then waits and reaps the complete process group inside the
service deadline. On exception, signal, interruption or outer deadline, only one shared 30-second
emergency cleanup window may terminate/reap that group, roll back an observation and delete smoke,
acquisition and runtime roots. That window starts no probe, verifier, publication, retry, service or
new phase. Emergency root deletion starts only after acquisition-child and service-process ownership
are both proven cleared. A failed enumeration, termination or root deletion retains the corresponding
ownership state. Residue after the window is fail closed.

At most one server process-group child is started and at most eight group members may exist. The
bounded-child monitor uses Darwin `waitid` with `WNOWAIT` to prove the group leader exited without
reaping it, then uses Darwin's group-native `proc_listpgrppids` snapshot while the leader still
reserves PID/PGID identity. A snapshot with no member other than that unreaped leader becomes a
terminal ownership state; a captured descendant prevents settlement even if that PID exits before a
later user-space check. The runner records terminal state while interrupt signals are deferred, reaps
the leader on every normal or exceptional successor path, and never queries or signals the released
PGID again. TERM/KILL teardown uses the same group-native quiescence proof and never polls or reaps
the leader before the complete group is settled; failure retains the unreaped leader and reserved
PGID for retry. An empty snapshot with a still-running leader fails closed. Long-running service group
checks continue to require at least one member. The
runner uses a minimal task-local environment, no inherited proxy or credential settings, no global
state, and no network except one loopback TCP readiness probe and read-only listener snapshots.
The resource caps are at most 256 open files per child, 300 CPU seconds, a 1 GiB file-size limit, a
4 GiB process-group RSS limit, and 2 GiB total scratch bytes. The 2 GiB cap is one continuously
checked regular-file aggregate over the exclusive lifecycle root, including retained downloads,
extracted runtime, SDK, acquisition output, SQLite/sidecars and smoke scratch. Symlinks are not
followed or counted as regular bytes. The runtime and smoke do not receive separate allowances, and
other caller scratch-parent contents are not inputs. These values are inherited from the F3B1
envelope and may only be reduced by a successor; they are not an allowance to expand runtime or
storage.
The runner does not start a worker, workflow, activity, stream, timer, or T2/T3 fixture. It does
not produce `RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, a report, selection, or
maturity conclusion.

Before acquisition and after complete lifecycle cleanup the runner records a normalized listener
snapshot and a global cache/package state signature. The service also checks its listener delta.
Success requires the outer snapshots and signatures to be identical, the process group to be empty,
the SQLite file and sockets to be absent, and both smoke and complete lifecycle roots to be removed.
The four-file technical candidate byte signature must also remain unchanged from before acquisition
through final verification.
Any residue, unsupported flag, non-loopback bind, missing readiness, timeout, signal, drift or
incomplete cleanup is a failed/unknown execution and cannot create an observation.

## Observation contract

`DEV_SERVER_OBSERVATION.json` is absent before smoke. The low-level service smoke returns only
unpublished evidence. After and only after every smoke, readiness and teardown fact is `pass`, the
service process group, SQLite/socket, smoke root and complete acquisition/runtime lifecycle root are
gone, global state and listeners are unchanged, the pre-smoke verifier has passed, and the destination
does not exist, the runner creates it with an exclusive atomic create and file plus parent-directory
`fsync`. Before creation it takes a non-blocking exclusive advisory `flock` on the package directory;
every cooperating runner must hold that same lock across destination creation, the final verifier,
ownership recheck, commit or rollback. Publication uses the locked Darwin CarbonCore object-reference
API: `FSCreateFileUnicode` atomically creates the mode-0600 hidden temporary and returns its `FSRef`,
the data fork is written and flushed through that object reference, and `FSRenameUnicode` atomically
renames that exact object to the absent public leaf. The runner additionally records `(st_dev, st_ino)`
for commit-time path verification, but cleanup authority is the `FSRef`, never a pathname
observed after a check.

Darwin `F_UNLINKFROM` was rejected because it only performs another relative pathname lookup, and
file leases are unavailable to this unentitled process. Rollback instead calls `FSDeleteObject` on
the already-owned object reference. If another actor replaces either visible pathname, deletion
removes only the referenced owned object or returns file-not-found when that object is already gone;
it never resolves and deletes the replacement. Thus a pre-existing, replaced, or independently
created path whose object reference is not owned by this run is preserved, including a replacement
inserted after the last successful identity check. Every successful object deletion is followed by
parent-directory `fsync`; if deletion succeeds but `fsync` fails, the state retains a distinct
durability-pending flag and retries only the directory `fsync` even when the pathname is already
absent. Ownership and the directory lock are released only after that retry succeeds.
It immediately runs the final no-side-effect verifier without
constructing another projection or temporary root; verifier failure atomically rolls publication
back. After final verification, a first deferred section rechecks the owned destination and then
unblocks with the runner handler still installed, delivering all pending interrupt signals fail closed.
The atomic mask transition entering the second section is the success commit point; it releases the
directory lock and restores the caller's handlers before later interrupts are unblocked. Normal
cleanup and commit never replace interrupts with `SIG_IGN`. The JSON is canonical
sorted UTF-8 with one final LF. It contains normalized version, loopback/readiness, explicit disabled
UI/news/HTTP/metrics controls, acquisition/service/outer/cleanup deadline controls, process-group and
explicit runtime-root cleanup facts. It never contains an
absolute temporary path, secret, signed URL, CLI-private output, SQLite row, workflow/history/ID,
`RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, selection, report, or maturity claim.
An existing observation is never overwritten. Failed, timed-out, interrupted, or partial execution
must leave no observation.
