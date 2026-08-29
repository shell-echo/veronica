# TF00 F3B2 successor emergency deadline inheritance correction

## Status

`accepted`. This is a distinct ProjectControl correction successor for the rejected r3 technical
candidate. Its independent review found `0 blocker / 1 major / 0 minor`: after the outer alarm fires,
`emergency_lifecycle_cleanup()` can observe no previous timer and start a fresh 30-second timer,
extending cleanup beyond the declared 1560-second outer lifecycle deadline. The r3 candidate remains
immutable rejected history. This plan must receive an independent `0 blocker / 0 major / 0 minor`
review. Its r4 technical candidate also received an independent `0 blocker / 0 major / 0 minor`
review and is accepted as the current static/pre-smoke successor candidate. It does not authorize
artifact acquisition, network access, service execution, observation publication or F3B2 retry.

### Technical candidate closeout

The r4 candidate is frozen at the five-path allowlist. All 83 offline synthetic tests, the pre-smoke
verifier with exact no-Git upstream projection, in-memory compilation, `git diff --check`, path,
secret and residue checks passed. The tests prove that an expired parent deadline does not enter a
new emergency `absolute_deadline`, that unresolved ownership is preserved rather than reported as
cleaned, and that a live parent with less than 30 seconds clamps the emergency deadline exactly.
The candidate observation remains absent. No network, artifact acquisition, service, process,
socket, worker/workflow, T2/T3, disposition or F3B3 action occurred.

## Findings and objective

The r3 candidate keeps normal and emergency signal restoration structurally inside their context
managers, but nested emergency cleanup can replace an already-fired outer `ITIMER_REAL` timer. The
correction objective is to preserve the single outer deadline as the parent bound: emergency cleanup
must never restart or extend the outer lifecycle timer after it expires, and every cleanup/restore
path must fail closed when no parent time remains.

## Scope

The new technical namespace is `feasibility/tf00/f3b2_successor_r4/`. Its exact review-time
allowlist is five static files:

- `feasibility/tf00/f3b2_successor_r4/README.md`
- `feasibility/tf00/f3b2_successor_r4/DEV_SERVER_EXECUTION_LOCK.md`
- `feasibility/tf00/f3b2_successor_r4/execute_dev_server.py`
- `feasibility/tf00/f3b2_successor_r4/verify_dev_server_unit.py`
- `feasibility/tf00/f3b2_successor_r4/tests/test_execute_dev_server.py`

`DEV_SERVER_OBSERVATION.json` remains absent during technical-candidate review. The r3/r2/r1
namespaces, legacy F3B2, accepted F3B1 r4 observation, F3A artifact lock, r24 package and all other
accepted inputs remain read-only.

## Required corrections

1. Pass the parent outer deadline into emergency cleanup and clamp any emergency budget to the
   parent's remaining time. If the parent timer has fired or no time remains, do not install a new
   timer; perform only bounded fail-closed bookkeeping and preserve unresolved cleanup ownership.
2. Ensure `absolute_deadline()` nesting cannot replace an expired parent timer with a fresh 30-second
   timer. Context exit must restore the parent's timer/handler state without extending lifecycle.
3. Keep all r3 fixes: normal-finally restoration before outer context exit, emergency ignored-signal
   restoration before emergency deadline exit, publication deadline guards, authoritative r24
   `verify_revision.py`/`parse_record()`, r4/F3A/r24 bindings and all resource/process/cleanup limits.
4. Add offline synthetic integration tests with outer `ITIMER_REAL` already fired/zero, proving no
   nested timer extension, emergency restoration ordering and fail-closed unresolved ownership. Keep
   the existing publication, r24 tamper, r4 observation, cleanup, redaction and namespace-isolation
   matrix. Tests must not access network, start a process/service, bind sockets, create persistent
   scratch or publish an observation.

## Non-goals

- Do not amend, delete or rebind rejected r3/r2/r1 candidates or modify their namespaces.
- Do not modify legacy F3B2/F3B1, accepted F3B1 r4 observation, F3A, accepted r24, F1/F2,
  Blueprint, Contract, Application, Module or Gate/Evidence paths.
- Do not change artifact URLs/Digests, versions, host/redirect/TLS/retry/cache/package policy,
  resource limits, service flags, SQLite policy, publication semantics or process ownership policy.
- Do not access network, download artifacts, create persistent scratch, bind sockets, start a
  service/worker/workflow, run T2/T3, retry F3B2, publish observation, form disposition or dispatch
  F3B3 at plan or technical-candidate stages.

## Applicable inputs

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
publication/consumption correction plan, the rejected r3 signal correction candidate, accepted F3B1
r4 namespace and observation, accepted F3A artifact lock, accepted r24 package/verifier, and F1/F2/
legacy F3B2 boundaries. The r3 review is a finding source only; it is not an authority input and its
bytes must not be rebound.

## Ownership and gates

The ProjectControl writer allowlist is this plan, `plans/README.md`, `STATUS.md`, and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. Only after this plan receives an independent exact
`0 blocker / 0 major / 0 minor` review may a technical writer create the five r4 files. One writer
owns this technical boundary at a time.

The sequence is:

1. Independent review of this correction plan is complete at exact `0 blocker / 0 major / 0 minor`.
2. Write and freeze the r4 technical candidate with observation absent.
3. Run no-side-effect verifier, synthetic tests, no-Git projection, in-memory compilation and
   residue checks.
4. Independent review of the exact immutable r4 candidate is complete at
   `0 blocker / 0 major / 0 minor`.
5. Only separate owner authorization may now consider one bounded smoke.

## Validation

- Confirm branch/HEAD, three-tree state, worktree topology, exact write paths and protected-input
  Digests before writing.
- Verify r3/r2/r1 candidates and all accepted inputs remain unchanged; r4 observation is absent.
- Run `git diff --check`, in-memory compilation with bytecode disabled, all synthetic tests, exact
  no-Git projection, path/secret/residue checks and parent/emergency deadline source-order assertions.
- Review the exact immutable r4 candidate commit. No validation result may be promoted to a feasibility
  disposition, Gate/Evidence result, compatibility promise, production status or BP05 input.

## Stop conditions

- This plan or the r4 candidate review is not exact `0 blocker / 0 major / 0 minor`.
- Any parent/emergency deadline inheritance, timer/context ordering, handler restoration, protected
  input, namespace, observation, scope or digest drifts, or expiry enforcement cannot be proven
  fail closed.
- Any path leaves the allowlist, secret/raw error/path/header/body is persisted, public listener or
  unauthorized process appears, or cleanup/residue cannot be proved.
- Any network, artifact, service, worker/workflow, T2/T3, retry, observation, disposition or F3B3
  action is attempted in this stage.

## Rollback, deviation and remaining risk

Deviation: none is accepted; this correction only closes parent-deadline inheritance and nested-timer
coverage. Before a candidate commit, uncommitted ProjectControl work may be removed only from the
four ProjectControl paths named above; uncommitted technical work may be removed only from the five
r4 paths. A submitted r4 failure remains immutable rejected history and is corrected by another
explicit successor; no shared history or accepted input is rewritten. Even an accepted r4 technical
candidate proves only static/pre-smoke controls; F3B2 remains blocked until separately authorized
smoke, post-run closeout and any later disposition are independently closed.
