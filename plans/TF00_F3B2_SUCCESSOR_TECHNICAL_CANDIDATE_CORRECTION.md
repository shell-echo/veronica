# TF00 F3B2 successor technical candidate correction

## Status

`blocked`. This is a distinct ProjectControl correction successor for the rejected
`f3b2_successor_r1` technical candidate. The rejected candidate received an independent
`0 blocker / 2 major / 0 minor` review and remains immutable rejected history; its exact
candidate identity is retained only in the transient review task context.
This correction plan received an independent `0 blocker / 0 major / 0 minor` review and its r2
technical candidate received an independent `0 blocker / 1 major / 0 minor` review. The r2
candidate remains immutable rejected history because signal restoration can exceed the declared
outer and emergency deadlines. This plan does not authorize artifact acquisition, network access,
service execution, observation publication, F3B2 retry, F3B3, T2/T3, or any disposition.

## Findings and objective

The rejected candidate has two independent Major findings:

1. `commit_owned_publication()` runs after the `absolute_deadline(outer_end)` context exits.
   Publication ownership verification, directory durability, lock release, and signal-handler
   restoration are therefore outside the declared 1560-second outer lifecycle deadline.
2. `verify_accepted_upstream()` checks only five AcceptanceRecord strings. It does not invoke the
   accepted r24 verifier to validate `decision: accepted`, ordered ADR bindings, field shape, or
   the AcceptanceRecord self-reference Digest.

The correction objective is to produce a distinct successor candidate that preserves all accepted
r4/F3A/r24/version/host/resource/cleanup boundaries while proving both missing controls.

## Scope

The new technical namespace is `feasibility/tf00/f3b2_successor_r2/`. Its exact review-time
allowlist is five static files:

- `feasibility/tf00/f3b2_successor_r2/README.md`
- `feasibility/tf00/f3b2_successor_r2/DEV_SERVER_EXECUTION_LOCK.md`
- `feasibility/tf00/f3b2_successor_r2/execute_dev_server.py`
- `feasibility/tf00/f3b2_successor_r2/verify_dev_server_unit.py`
- `feasibility/tf00/f3b2_successor_r2/tests/test_execute_dev_server.py`

`DEV_SERVER_OBSERVATION.json` remains absent during technical-candidate review and may be created
only by a separately reviewed runner after one owner-authorized bounded smoke and its full cleanup
and final verification. The r1 namespace, legacy F3B2, r4 successor, F3A artifact lock, r24
package, and all other accepted inputs remain read-only.

## Required corrections

1. Move the publication commit into the single absolute-deadline region, or pass an equivalent
   remaining-deadline guard through every ownership, fsync, lock-release, rollback, and signal
   restoration operation. The verifier must test source ordering and a synthetic expiry before
   observation commit.
2. Load the exact accepted r24 `verify_revision.py` from the selected package as a no-bytecode,
   no-Git module. Run its selected-package integrity checks and its `parse_record()` against the
   exact trusted tuple, including `decision: accepted`, ordered ADR bindings, canonical field
   count, and record self-reference Digest. No candidate-owned string scan may replace this
   authority.
3. Keep the r4 helper, contract, runtime lock, verifier, tests, observation digest, provenance,
   artifacts, phases, cleanup, F3A artifact-lock Digest, accepted r24 tuple, versions, and all
   F3B2 loopback/headless/SQLite/process-group controls digest-bound and fail closed.
4. Add synthetic tests for deadline expiry during publication, r24 decision tamper, ADR binding
   tamper, record Digest tamper, missing/extra fields, r1 namespace isolation, and the existing
   r4 observation/path/digest/redaction/cleanup matrix. Tests remain offline and do not start a
   service or child process.

## Non-goals

- Do not amend, delete, or rebind the rejected r1 candidate or modify the r1 namespace.
- Do not modify legacy F3B2/F3B1, r4 successor, F3A, accepted r24, F1/F2, Blueprint, Contract,
  Application, Module, or Gate/Evidence paths.
- Do not change artifact URLs or Digests, versions, host/redirect/TLS/retry/cache/package policy,
  resource limits, service flags, SQLite policy, or signal/process ownership policy.
- Do not access the network, download artifacts, create persistent scratch, bind a socket, start
  a service/worker/workflow, run T2/T3, retry F3B2, publish an observation, form a disposition,
  or dispatch F3B3 in the correction-plan or technical-candidate stages.

## Applicable inputs

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
`TF00_F3B2_SUCCESSOR_CONSUMPTION_CORRECTION.md`, the immutable rejected r1 candidate, accepted
r4 namespace and observation, accepted F3A artifact lock, accepted r24 package and verifier,
and the F1/F2/legacy F3B2 boundaries. The rejected candidate is a finding source only; it is not
an authority input and its bytes must not be rebound.

## Ownership and gates

The ProjectControl writer allowlist is this plan, `plans/README.md`, `STATUS.md`, and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. The technical writer, only after this plan is
independently accepted, may write the five r2 namespace files listed above. One writer owns this
technical boundary at a time.

The sequence is:

1. Independent review of this correction plan is complete at exact `0 blocker / 0 major / 0 minor`.
2. Write and freeze the r2 technical candidate; keep its observation absent.
3. Run its no-side-effect verifier, synthetic tests, no-Git projection, and residue checks.
4. Obtain an independent exact review of the r2 candidate commit. Any non-zero review preserves
   r2 as immutable rejected history and requires another indexed successor.
5. Only after that review may a separate owner authorization consider one bounded smoke. This
   correction does not grant that authorization.

## Validation

- Confirm branch/HEAD, staged/working/untracked state, execution baseline, and exact write paths.
- Verify the immutable rejected r1 candidate and all protected inputs are unchanged; confirm r1 and
  r2 observations are absent during candidate review.
- Run in-memory compilation, regular UTF-8/LF and secret checks, `git diff --check`, all relevant
  synthetic tests, and the exact no-Git projection without network or service side effects.
- Exercise authoritative r24 current/no-Git accepted-consumption and compare the exact trusted
  tuple, ADR sequence, decision, and record Digest; exercise r4 static/observation Digests and
  F3A lock byte equality.
- Review the exact immutable r2 candidate commit, not a mutable worktree. No validation result
  may be promoted to a feasibility disposition, Gate/Evidence result, compatibility promise,
  production status, or BP05 input.

## Stop conditions

- This plan or the r2 candidate review is not exact `0 blocker / 0 major / 0 minor`.
- Any protected input, namespace identity, digest, observation, scope, or deadline/publication
  ordering drifts, or authoritative r24 verification cannot run fail closed.
- Any path leaves the allowlist, a secret/raw error/path/header/body is persisted, a public
  listener or unauthorized process appears, or cleanup/residue cannot be proved.
- Any network, artifact, service, worker/workflow, T2/T3, retry, observation, disposition, or
  F3B3 action is attempted in this stage.

## Rollback, deviation and remaining risk

Deviation: none is accepted for this correction; the two Major findings above are required
corrections, not discretionary scope changes.

Before a candidate commit, uncommitted ProjectControl work may be removed only from the four
ProjectControl paths named in the ProjectControl writer allowlist, while uncommitted technical
work may be removed only from the five r2 paths named in the technical writer allowlist. A submitted
r2 failure is preserved as immutable rejected history and corrected by another explicit successor;
no shared history is rewritten and no accepted input is changed. Even an accepted r2 technical
candidate would prove only its static and pre-smoke controls; F3B2 remains blocked until a separate
smoke, post-run closeout, and any later feasibility disposition are independently authorized and
closed.
