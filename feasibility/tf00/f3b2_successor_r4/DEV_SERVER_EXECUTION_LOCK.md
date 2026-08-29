# TF00 F3B2 successor loopback dev-server execution lock

This is a non-authoritative successor feasibility lock. It is not a Blueprint, Contract,
Application dependency lock, technology selection, Gate/Evidence result, compatibility promise,
or maturity claim. This exact candidate permits no execution until its technical candidate review
and all ProjectControl gates are independently `0 blocker / 0 major / 0 minor`; after those gates,
the owner may authorize at most one bounded smoke.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F3A artifact lock Digest: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 successor namespace: `feasibility/tf00/f3b1_successor_r4`
- F3B1 successor contract: `tf00-f3b1-successor-failure-phase-v4`
- F3B1 successor observation Digest: `sha256:ccc0f305ad16b883c1e8c7cd2ed9467d49ab231d1731fdd98889222df0156531`
- Locked runtime: CLI `1.8.2`, embedded Server `1.31.2`, Python `3.14.7`, Temporal SDK `1.31.0`.

The r4 helper, phase contract, runtime lock, verifier, tests, artifact lock and observation are
immutable read-only inputs. The successor verifier must recompute every source Digest and the
observation Digest; it also loads the selected r24 `verify_revision.py` in memory and runs its
accepted-consumption checks and `parse_record()` against the trusted tuple. No caller-supplied path,
Git commit, command output or mutable default may stand in for a binding.

## Pre-smoke gates

The runner accepts only exact `0/0/0` values for `project_control_review`,
`previous_technical_candidate_review`, `runtime_handoff_correction_review` and
`technical_correction_candidate_review`. A missing, malformed or
non-zero gate is fail closed. Gate status is not inferred from Git or from a command output.

## Runtime, server and cleanup boundary

The candidate uses the locked r4 acquisition helper and F3A artifact lock without changing URLs,
Digests, versions, hosts, redirect policy, TLS policy, retry policy, cache, package manager,
credentials or resource limits. Acquisition remains limited to exactly the seven locked artifacts and
`80194803` bytes. The server is `temporal server start-dev` bound only to an explicitly allocated
`127.0.0.1` or `::1` port, with an absolute SQLite filename below one task-local scratch root.
`--headless`, `--ui-port 0`, `--metrics-port 0` and the disabled news/HTTP controls are explicit.
No public listener, worker, workflow, activity, stream, timer, T2/T3 fixture or external service
is allowed.

One monotonic outer lifecycle deadline of 1560 seconds covers acquisition, smoke, teardown,
cleanup, final verification, publication and rollback; acquisition is limited to the first 1200
seconds, with a 60-second normal cleanup reserve and shared 30-second emergency cleanup.
Normal failure finalization, emergency cleanup and all fallback signal-handler restoration remain
inside their active absolute-deadline context; emergency cleanup places the deadline context outside
the ignored-signal context so restoration occurs before the emergency deadline exits. Its effective
deadline is clamped to the parent outer deadline; an already-expired parent cannot install a fresh
emergency timer or extend the 1560-second lifecycle.
The runner owns every child process group and proves
PID/PGID settlement, listener and global-state stability, SQLite/socket absence, runtime/scratch
root removal, and candidate byte stability; teardown escalates from SIGTERM to SIGKILL. Signal, timeout, partial transfer, publication or
cleanup failure is fail closed and cannot create a consumable observation. Publication uses an
exclusive atomic create and occurs only after smoke/teardown/cleanup/final verification pass;
independent post-run closeout happens after publication and before consumption.

## Observation boundary

The candidate observation is candidate-private JSON. It contains only the locked r24/F3A bindings,
r4 successor provenance and observation Digest, normalized versions, loopback/readiness, explicit
disabled controls, deadlines, process-group and cleanup facts. It never contains raw errors,
temporary absolute paths, URL/query, headers/body, credentials, workflow/history IDs,
`RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, selection, report or maturity data.
