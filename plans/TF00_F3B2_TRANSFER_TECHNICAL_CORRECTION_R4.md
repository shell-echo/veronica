# TF00 F3B2 transfer diagnostic technical correction successor r4

## Status

`accepted`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_r3` candidate. The r3 candidate passed its static validation but its
independent exact review found one P1/Major: `run()` snapshots the interrupt/deadline state before
normal cleanup, so a signal arriving during `cleanup_lifecycle()` aborts cleanup without entering
`emergency_cleanup()`, which can leave the owned lifecycle root. No r3 file will be modified or
executed. This plan does not authorize network access, acquisition, retry, service execution,
record publication, or F3B3.

## Candidate validation state

The r4 namespace contains the seven allowlisted static files and no failure record. Thirty-four
offline tests, including signal handoff, deadline crossing, emergency fail-closed, publication,
ownership, ordinal, redaction, and digest cases, pass. The explicit record-absence verifier CLI,
in-memory compilation, exact-tree/no-Git, UTF-8/LF and residue checks, and `git diff --check` pass.
The candidate is frozen and has passed independent exact review at `0 blocker / 0 major / 0 minor`.
At that static-candidate closeout, network, retry, acquisition, observation, disposition, and F3B3
remained unauthorized; the later separately authorized bounded outcome is recorded below.

Frozen r4 file SHA-256 values:

- `README.md`: `10d4a53e5240e4a88ff2492b171bd4b3d049d94bb44b6677c90036cd0ff8a808`
- `FAILURE_PHASE_CONTRACT.md`: `332e7a3b8df4b77b6448e9d7334d820051275927fcacf29c0185840e68bdaa6b`
- `TRANSFER_DIAGNOSTIC_LOCK.md`: `597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5`
- `execute_transfer_diagnostic.py`: `df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa`
- `verify_transfer_diagnostic_unit.py`: `6284470fc01c8998fc581f559af5d2c5e2defcf4e7d68aa45dee55415f9ed570`
- `tests/test_execute_transfer_diagnostic.py`: `b182db9de2198bd03f1b42a598c4ff55d4b3f5034cd73173d02013049ea75561`
- `tests/test_verify_transfer_diagnostic_unit.py`: `a325c924dcdd00fe38ff215a0c00402388543c738483c109a118d6327bc258d3`

## Owner-authorized bounded acquisition outcome (2026-08-31)

After the four exact `0/0/0` review gates, 34 offline tests, record-absence verifier, frozen Digest,
and clean-worktree checks passed, the owner separately authorized exactly one bounded transfer
invocation. The runner exited fail closed with code `2` and published no
`TRANSFER_FAILURE_RECORD.json`, observation, or disposition. The lifecycle child was removed; the
empty caller scratch parent was removed after no open handle or associated runner process was
observed, and the worktree remained clean. No service, worker, workflow, T2, T3, or F3B3 started.

Without a record there is no contract-valid phase/code or reviewable attribution. Runtime duration
and exit code cannot identify a network, remote, artifact, TLS, cleanup, or system cause. The
record-specific post-run review has no review subject and is not claimed passed. The one-run
authorization is consumed; retry remains forbidden and F3B2 remains blocked.

## Finding and bounded objective

Close only the stale cleanup-branch race while preserving the accepted r24/F3A/F3B1/r4 bindings,
transfer-only scope, publication ownership rules, emergency deadline inheritance, and locked
ordinal bounds already present in r3. The successor must re-evaluate the signal/deadline state
after a normal-cleanup exception. If a signal or still-available parent deadline requires it, the
runner may invoke the existing single clamped emergency path against the same pinned lifecycle
state. Pinned descriptors must remain available until that decision and must be closed in every
exit branch. An expired parent deadline cannot open a new window or extend cleanup.

## Scope and exact allowlist

The r1, r2, and r3 namespaces and all accepted inputs remain read-only. The r4 candidate has this
exact review-time allowlist:

- `feasibility/tf00/f3b2_transfer_diagnostic_r4/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/TRANSFER_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/tests/test_execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/tests/test_verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r4/TRANSFER_FAILURE_RECORD.json` (must be absent
  during candidate review and can only be created after a later owner-authorized run)

The ProjectControl writer allowlist is exactly this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`. The r4 technical writer may
write only the seven static paths above after this plan has an independent exact `0/0/0` review.

## Required correction

1. **Re-evaluated cleanup handoff.** Add an explicit handoff from normal cleanup to the existing
   emergency cleanup when `cleanup_lifecycle()` raises and the signal state or parent deadline has
   changed during that call. The handoff must use the original `LifecycleState`, verify its pinned
   ownership, obey the same parent deadline, and never call listener/global probes or touch the
   caller parent. Preserve the original failure when emergency cleanup is unavailable or fails
   closed. Keep descriptor closure in an outer `finally` after the handoff, and retain the direct
   `cleanup_lifecycle()` API's default closure behavior for callers outside `run()`.
2. **Regression matrix.** Add offline tests with two explicit clock cases. When SIGINT/SIGTERM is
   injected while normal cleanup still has parent time remaining, assert that the emergency path is
   entered, the owned root is removed, pinned descriptors are closed, and a path replacement with a
foreign inode remains untouched, and assert that the handoff path skips all listener/global
post-cleanup probes. In a separate deterministic monotonic-clock case, let normal
   cleanup cross the parent deadline and assert that no emergency path, timer, or deadline extension
   is started after time is exhausted; the root may remain as a fail-closed residue, but descriptors
   must still close and the original cleanup error must be preserved. Add a failure-closed case
   proving that an unavailable or failed emergency path preserves the original cleanup error and
   leaves no publishable record. Retain all existing r3 deadline, publication, ownership, ordinal,
   redaction, digest, no-Git, and record-absence tests without weakening them.

## Preserved boundaries and non-goals

- Reuse the immutable F3B1 r4 helper, `PhaseTrace`, `download_artifact`, URL/TLS/lock helpers and
  exact source Digests without modifying, copying, monkeypatching, or rebinding helper bytes.
- Keep transfer-only `run/preflight` plus artifact prefixes, one locked redirect hop, finite
  failure codes, canonical redacted record, no observation, no service/worker/workflow/T2/T3,
  task-local `0700` caller scratch, and post-cleanup listener/global proof.
- Do not modify r1/r2/r3, legacy F3B2, the r4 runner, F3A/F3B1/r24 inputs, URLs, hosts, versions,
  deadlines, limits, TLS, retry, cache, credentials, observation contracts, or ProjectControl
  history. Do not access network, acquire artifacts, create persistent scratch, publish a record,
  retry F3B2, dispatch F3B3, or infer the prior timeout during this plan or candidate review.

## Applicable inputs and ownership

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
transfer diagnostic dispatch and assessment, rejected r1/r2/r3 candidates, and accepted
r24/F3A/F3B1/r4 inputs. The single ProjectControl writer owns this plan, its index row, the TF00
plan entry, and the status row. The r4 technical writer owns only the seven candidate paths after
plan review; an independent reviewer receives the exact immutable candidate snapshot.

## Staged gates and validation

1. Obtain an independent exact review of this plan at `0 blocker / 0 major / 0 minor`. **Closed:**
   the revised plan received an independent exact `0 blocker / 0 major / 0 minor` review.
2. Create and freeze the seven r4 static files with record absent. Run the full r3 offline suite
   plus the new cleanup-handoff tests, explicit record-absence verifier CLI, in-memory compilation,
   exact-tree/no-Git, UTF-8/LF, secret/residue, source-Digest and `git diff --check` checks.
   **Closed for candidate handoff:** 34 offline tests and all listed static checks pass; the
   failure record is absent.
3. Obtain an independent exact review of the immutable r4 candidate at `0/0/0`. **Closed:**
   independent review returned `0 blocker / 0 major / 0 minor`; r4 is accepted as a static
   technical correction candidate. Any later drift or non-zero re-review requires another indexed
   successor; no in-place repair is allowed.
4. Only after this plan and candidate review plus separate owner authorization may one bounded
   transfer acquisition be considered. **Consumed:** the single authorized invocation exited with
   code `2` and no record or observation. Cleanup and residue checks closed, but no phase attribution
   exists. Because there is no record, record-specific post-run review has no subject and is not
   claimed passed. No retry or F3B2 consumption is authorized; F3B2 remains blocked.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra path, descriptor ownership uncertainty, stale cleanup state,
deadline/signal escape, raw data, failed r24 verification, non-zero review, or any network/service
side effect. Preserve the reviewable r4 diff; never repair r3 in place or retry. Uncommitted
rollback is limited to this plan's ProjectControl allowlist; committed correction uses a new indexed
successor. Any deviation from the exact allowlist, handoff ordering, deadline inheritance, or
validation matrix stops the candidate, is recorded as a new ProjectControl finding, and requires a
distinct indexed successor rather than an in-place repair. The diagnostic can identify only a
future local transfer phase and finite code; it cannot establish a remote, DNS, TLS, network,
artifact, or system root cause for the prior timeout.
