# TF00 F3B2 transfer diagnostic technical correction successor r3

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_r2` candidate. The r2 candidate's exact independent review returned
`0 blocker / 4 major / 0 minor`: signal restoration was not closed under the outer deadline,
publication could unlink non-owned temporary state and lacked a fully guarded rollback path,
emergency cleanup trusted names rather than creation ownership, and transfer ordinals above the
locked artifact set were accepted. No r2 file will be modified or executed. This plan does not
authorize network access, acquisition, retry, service execution, record publication, or F3B3.

## Candidate validation state

The r3 namespace now contains the seven allowlisted static files and no failure record. Thirty
offline tests, the explicit record-absence verifier CLI, in-memory compilation, exact-tree/no-Git,
UTF-8/LF and residue checks, and `git diff --check` pass. The technical candidate is frozen for
independent exact review; network, retry, acquisition, observation, disposition and F3B3 remain
unauthorized.

## Objective and bounded decision

Produce a new r3 static candidate that closes exactly those four findings while retaining the
accepted r24/F3A/F3B1/r4 boundaries and the transfer-only diagnostic scope. The candidate may only
narrow a local phase boundary for a future invocation; it cannot explain the 2026-08-30 timeout,
prove DNS/TLS/remote/network causation, or form a feasibility disposition.

## Scope and exact allowlist

The r2 namespace and all accepted inputs remain read-only. The r3 candidate has this exact
review-time allowlist:

- `feasibility/tf00/f3b2_transfer_diagnostic_r3/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/TRANSFER_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/tests/test_execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/tests/test_verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r3/TRANSFER_FAILURE_RECORD.json` (must be absent
during candidate review and can only be created after a later owner-authorized run)

The ProjectControl writer allowlist is exactly this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`. The r3 technical writer may
write only the seven static paths above after this plan has an independent exact `0/0/0` review.

## Required corrections

1. **Handler restoration and deadline.** Establish the monotonic deadline on the first executable
   line of the runner entry point and install SIGINT/SIGTERM handlers before lifecycle creation.
   Every normal cleanup, final verifier, publication, rollback, and restoration step must receive
   the same remaining-deadline context. Restoration is a constant-time operation that always
   restores the previous handlers, even when the parent deadline has expired; it must not create a
   timer, sleep, retry, or swallow a restoration failure. Installation must roll back a partially
   installed handler set. A signal or expired deadline may use only one emergency window clamped to
   the already remaining parent time.
2. **Owned publication transaction.** Create the publication temporary file with an exclusive,
   per-invocation name and retain an ownership token consisting of its device, inode, and creation
   flag. Guard every blocking or filesystem step with remaining time. Unlink only the exact file
   created by this invocation, never a pre-existing stale path or a replacement inode. If a
   post-link guard fails, perform an explicit best-effort rollback only after rechecking the token;
   report failure when rollback is uncertain and leave no record whenever proof is uncertain.
3. **Owned emergency cleanup.** Track a lifecycle state object created by this runner containing
   the caller-parent identity, lifecycle device/inode, creation token, and owned-child set. Emergency
   cleanup must verify that exact state before terminating/reaping children or deleting the root;
   a directory with a matching name but a different identity must be rejected and left untouched.
   The cleanup routine may only operate on that state and must not use listener/global probes or
   the caller parent as evidence.
4. **Locked ordinal bound.** The transfer verifier and record validator must require every artifact
   ordinal to satisfy `0 <= ordinal < len(lock.artifacts)` and require the final ordinal to map to
   the locked artifact ID and initial host. Synthetic tests must include a complete ordinal 0..6
   trace followed by ordinal 7 and reject it before any record can be accepted.

## Preserved boundaries and non-goals

- Reuse immutable F3B1 r4 `PhaseTrace`, `download_artifact`, URL/TLS/lock helpers and exact source
  Digests without modifying, copying, monkeypatching, or rebinding helper bytes.
- Keep transfer-only `run/preflight` plus artifact prefixes, one locked redirect hop, finite
  failure codes, canonical redacted record, no observation, no service/worker/workflow/T2/T3,
  task-local `0700` caller scratch, and post-cleanup listener/global proof.
- Do not modify r1/r2, legacy F3B2, r4 runner, F3A/F3B1/r24 inputs, URLs, hosts, versions,
  deadlines, limits, TLS, retry, cache, credentials, observation contracts, or ProjectControl
  history. Do not access network, acquire artifacts, create persistent scratch, publish a record,
  retry F3B2, dispatch F3B3, or infer the prior timeout during this plan or candidate review.

## Validation and staged gates

1. Obtain independent exact review of this plan at `0 blocker / 0 major / 0 minor`.
2. Create and freeze r3's seven static files with record absent. Run verifier CLI with explicit
   record absence, complete offline phase/ordinal/redirect and redaction matrix, deadline/signal/
   cleanup/publication ownership tests, candidate/source/r24/F3A/F3B1 Digest checks, in-memory
   compilation, exact-tree/no-Git/path/encoding/secret/residue checks, and `git diff --check`.
3. Obtain independent exact review of the immutable r3 candidate at `0/0/0`. **Closed as failed:**
   independent review returned `0 blocker / 1 major / 0 minor`: a signal arriving during normal
   cleanup is not re-evaluated, so `emergency_cleanup()` is skipped and the lifecycle root may
   remain. r3 is immutable rejected history and requires another indexed successor.
4. Only after both reviews and separate owner authorization may one bounded transfer acquisition be
   considered. A successful acquisition publishes no record and authorizes no F3B2 consumption.
   Any record requires a separate post-run closeout review at exact `0/0/0`; F3B2 remains blocked.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra path, deadline/signal escape, publication or cleanup ownership
uncertainty, ordinal overflow, raw data, failed r24 verification, non-zero review, or any network/
service side effect. Preserve the reviewable r3 diff; never repair r2 in place or retry. Uncommitted
rollback is limited to the ProjectControl allowlist; committed correction uses a new indexed
successor. The diagnostic can only identify a future locally emitted transfer phase and finite
code; it cannot establish a remote, DNS, TLS, network, artifact, or system root cause.
