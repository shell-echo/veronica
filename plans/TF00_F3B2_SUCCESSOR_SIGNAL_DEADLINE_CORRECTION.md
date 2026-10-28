# TF00 F3B2 successor signal-restoration deadline correction

## Status

`blocked`. This is a distinct ProjectControl correction successor for the rejected r2 technical
candidate. Its independent review found `0 blocker / 1 major / 0 minor`: failure and cleanup paths
restore signal handlers after the outer or emergency `absolute_deadline` context has already exited.
The r2 candidate remains immutable rejected history. This plan received an independent
`0 blocker / 0 major / 0 minor` review, but its r3 candidate received an independent
`0 blocker / 1 major / 0 minor` review: emergency cleanup can restart a 30-second timer after the
outer alarm has already fired, extending beyond the declared outer deadline. The r3 candidate
remains immutable rejected history.

## Findings and objective

The r2 success path now commits publication inside the 1560-second outer deadline, but two cleanup
boundaries still escape their declared deadlines:

1. `run_acquired_smoke()` restores the caller's signal handlers from an outer `finally` after the
   outer deadline context exits.
2. `emergency_lifecycle_cleanup()` enters `ignored_interrupt_signals()` before the emergency
   deadline context, so that context restores signal handlers after the 30-second deadline exits.

The correction objective is to make every signal-handler restoration and cleanup ownership
transition execute while its declared outer or emergency absolute deadline is active, with
synthetic expiry coverage and no new runtime scope. Existing handler installation and interrupt
masking boundaries remain unchanged except for the context-exit ordering needed to cover restoration.

## Scope

The new technical namespace is `feasibility/tf00/f3b2_successor_r3/`. Its exact review-time
allowlist is five static files:

- `feasibility/tf00/f3b2_successor_r3/README.md`
- `feasibility/tf00/f3b2_successor_r3/DEV_SERVER_EXECUTION_LOCK.md`
- `feasibility/tf00/f3b2_successor_r3/execute_dev_server.py`
- `feasibility/tf00/f3b2_successor_r3/verify_dev_server_unit.py`
- `feasibility/tf00/f3b2_successor_r3/tests/test_execute_dev_server.py`

`DEV_SERVER_OBSERVATION.json` remains absent during technical-candidate review. The r2/r1
namespaces, legacy F3B2, r4 successor, F3A artifact lock, r24 package and all other accepted
inputs remain read-only.

## Required corrections

1. Restructure `run_acquired_smoke()` so its success and failure finalization, including emergency
   cleanup and fallback signal restoration, remains inside the single outer `absolute_deadline`
   region. No handler restoration may occur after that region exits; expiry must fail closed while
   preserving cleanup ownership.
2. Reverse emergency context ownership or otherwise bind it explicitly so
   `ignored_interrupt_signals()` restores handlers before the emergency `absolute_deadline` exits.
   The same deadline must guard its entry rollback and restoration paths.
3. Keep all r2 fixes: publication commit and its ownership/fsync/lock/signal phases remain inside
   the outer deadline; authoritative r24 verification still calls the selected `verify_revision.py`
   and `parse_record()`; r4/F3A/r24/version/resource/cleanup/namespace boundaries remain digest-bound.
4. Add offline synthetic tests for normal-finally restoration at deadline expiry, emergency context
   ordering/expiry, and existing publication, r24 tamper, r4 observation, cleanup, redaction and
   r1-isolation matrices. Tests must not access network, start a process/service, bind a socket,
   create persistent scratch or publish an observation.

## Non-goals

- Do not amend, delete or rebind the rejected r2/r1 candidates or modify their namespaces.
- Do not modify legacy F3B2/F3B1, r4 successor, F3A, accepted r24, F1/F2, Blueprint, Contract,
  Application, Module or Gate/Evidence paths.
- Do not change artifact URLs/Digests, versions, host/redirect/TLS/retry/cache/package policy,
  resource limits, service flags, SQLite policy, publication semantics or process ownership policy.
- Do not access network, download artifacts, create persistent scratch, bind sockets, start a
  service/worker/workflow, run T2/T3, retry F3B2, publish observation, form disposition or dispatch
  F3B3 at plan or technical-candidate stages.

## Applicable inputs

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
publication/consumption correction plan, the immutable rejected r2 candidate, accepted r4 namespace
and observation, accepted F3A artifact lock, accepted r24 package/verifier, and F1/F2/legacy F3B2
boundaries. The r2 review is a finding source only; it is not an authority input and its bytes must
not be rebound.

## Ownership and gates

The ProjectControl writer allowlist is this plan, `plans/README.md`, `STATUS.md`, and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. Only after this plan receives an independent exact
`0 blocker / 0 major / 0 minor` review may a technical writer create the five r3 files. One writer
owns this technical boundary at a time.

The sequence is:

1. Independent review of this correction plan is complete at exact `0 blocker / 0 major / 0 minor`.
2. Write and freeze the r3 technical candidate with observation absent.
3. Run no-side-effect verifier, synthetic tests, no-Git projection, in-memory compilation and
   residue checks.
4. Obtain independent review of the exact immutable r3 candidate commit; any non-zero review keeps
   r3 rejected and requires another indexed successor.
5. Only after that review may separate owner authorization consider one bounded smoke.

## Validation

- Confirm branch/HEAD, three-tree state, worktree topology, exact write paths and protected-input
  Digests before writing.
- Verify r2/r1 candidates and all accepted inputs remain unchanged; r3 observation is absent.
- Run `git diff --check`, in-memory compilation with bytecode disabled, all synthetic tests, exact
  no-Git projection, path/secret/residue checks and deadline/context source-order assertions.
- Review the exact immutable r3 candidate commit. No validation result may be promoted to a
  feasibility disposition, Gate/Evidence result, compatibility promise, production status or BP05
  input.

## Stop conditions

- This plan or the r3 candidate review is not exact `0 blocker / 0 major / 0 minor`.
- Any deadline/context ordering, handler restoration, protected input, namespace, observation,
  scope or digest drifts, or deadline enforcement cannot be proven fail closed.
- Any path leaves the allowlist, secret/raw error/path/header/body is persisted, public listener or
  unauthorized process appears, or cleanup/residue cannot be proved.
- Any network, artifact, service, worker/workflow, T2/T3, retry, observation, disposition or F3B3
  action is attempted in this stage.

## Rollback, deviation and remaining risk

Deviation: none is accepted; this correction only closes the identified deadline coverage finding.
Before a candidate commit, uncommitted ProjectControl work may be removed only from the four
ProjectControl paths named above; uncommitted technical work may be removed only from the five r3
paths. A submitted r3 failure remains immutable rejected history and is corrected by another
explicit successor; no shared history or accepted input is rewritten. Even an accepted r3
technical candidate proves only static/pre-smoke controls; F3B2 remains blocked until separately
authorized smoke, post-run closeout and any later disposition are independently closed.
