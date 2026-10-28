# TF00 F3B2 transfer diagnostic technical correction

## Status

`blocked`. This is a distinct ProjectControl correction successor for the rejected
`f3b2_transfer_diagnostic_r1` candidate. The r1 candidate's independent exact review found six
Major findings and it remains immutable rejected history; no r1 file will be modified. This plan
does not authorize acquisition, retry, network access, service execution, failure-record
publication, or F3B3. The correction plan's independent exact review is closed at
`0 blocker / 0 major / 0 minor`; the r2 candidate was then frozen for its separate candidate review,
which returned `0 blocker / 4 major / 0 minor`. r2 is immutable rejected history; no file in its
namespace will be modified or run.

## Findings and objective

The r1 candidate was useful as a boundary sketch but cannot be dispatched because:

1. Its outer deadline starts after preflight and does not guard cleanup, verification, publication,
   or signal handling; an interrupt can leave lifecycle scratch behind.
2. It checks listener/global state before deleting the lifecycle root and never proves the same state
   after deletion.
3. Its scratch-parent validation accepts arbitrary directories instead of a task-local, private
   caller-owned temporary parent.
4. Its verifier compares r24 constants but does not load the accepted r24 `verify_revision.py`, run
   `verify_candidate`, or call `parse_record` against the trusted tuple.
5. Its verifier accepts archive/runtime/dependency/cleanup events even though this candidate is
   transfer-only.
6. Its verifier has no CLI and its tests omit the required phase, redirect, tamper, cleanup,
   redaction, no-Git, and no-side-effect negative matrix.

The correction objective is to produce a distinct r2 candidate that closes these findings while
preserving the accepted r24/F3A/F3B1/r4 boundaries. It must remain acquisition-only and publish a
candidate-private failure record only after a legal transfer trace, complete cleanup, post-cleanup
proof, authoritative r24 verification, and final verifier success.

## Scope and exact allowlist

The r1 namespace and all accepted inputs remain read-only. The r2 candidate has this exact review-
time allowlist, and no other technical path:

- `feasibility/tf00/f3b2_transfer_diagnostic_r2/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/TRANSFER_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/tests/test_execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/tests/test_verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r2/TRANSFER_FAILURE_RECORD.json` (must be absent during
  candidate review; it is allowed only after a separate owner-authorized diagnostic run)

## Required corrections

1. **Lifecycle deadline and signals.** Establish one monotonic outer deadline at the first line of
   the runner entry point, before root/scratch validation, module loading, lock parsing, listener
   snapshots, or verifier calls. Thread a remaining-deadline guard through every normal cleanup,
   final verifier, atomic publication, rollback, and signal restoration operation. Install bounded
   SIGINT/SIGTERM handling before creating lifecycle state; use one clamped emergency cleanup window
   only to terminate/reap owned children and delete the owned root. An expired deadline cannot open a
   new window, publish a record, retry, or extend the lifecycle.
2. **Post-cleanup proof.** Capture pre-acquisition listener/global signatures without persistent
   output. After transfer, remove the lifecycle root, then perform a second listener snapshot using
   a no-scratch, pipe-only helper and recompute global state. The caller scratch parent must not be
   used as evidence or deleted. Publication is allowed only if pre/post signatures match and all
   owned children and roots are settled.
3. **Task-local scratch.** Require an absolute, non-symlink, single-owner directory with mode `0700`,
   a `veronica-tf00-caller-` prefix, and ancestry under the platform temporary directory. Reject the
   repository, candidate namespace, home directory, arbitrary absolute paths, symlinks, group/world
   writable parents, and caller-parent deletion. The runner may create and remove only its exclusive
   lifecycle child.
4. **Authoritative r24 consumption.** Load the exact accepted package's `verify_revision.py` in
   memory with bytecode disabled, verify its immutable SHA-256 and exact package tree, call its
   `verify_candidate` with the selected revision, canonical Blueprint Digest, `--require-accepted`,
   authority, record ID, and record Digest, then call its `parse_record` on `ACCEPTANCE_RECORD` with
   the returned metadata/ADR tuple. The candidate's constants are assertions only; they cannot
   replace this authority or a decision/ADR/record self-reference check.
5. **Transfer-only trace.** Reuse the immutable F3B1 r4 `PhaseTrace` and `download_artifact` without
   changing helper bytes. The verifier must accept only `run/preflight` followed by artifact-scope
   events for increasing locked artifact ordinals, including at most one locked redirect hop, and
   reject archive/runtime/dependency/cleanup scopes. Failure phase must equal the final event and
   artifact ID/initial host must match the F3A lock. Raw exception, URL/query, header/body,
   credential, path, PID, socket, and private output remain prohibited.
6. **Closed verifier and matrix.** Give the verifier a CLI (`--root` and explicit record expectation)
   that returns nonzero on any failure and performs no network/service side effect. Enforce exact
   namespace files with no extra directories, recompute all candidate and immutable F3B1 Digests,
   verify the F3A lock, and run the accepted r24 verifier. Expand offline synthetic tests for every
   legal/illegal phase prefix and redirect/ordinal transition, all finite failure codes, deadline/
   interrupt/cleanup uncertainty/no-record, raw-field redaction, scratch/listener/global drift,
   r24 decision/ADR/record tamper, candidate/source Digest tamper, record self-digest and
   observation isolation, no-Git projection, and empty/extra path rejection.

## Non-goals

- Do not modify, copy, vendor, upgrade, monkeypatch, or rebind r1, the immutable helper, r4 runner,
  F3A/F3B1/r24 inputs, legacy/rejected namespaces, URLs, Digests, versions, hosts, deadlines,
  limits, TLS, retry, cache, credentials, service flags, or observation contracts.
- Do not access the network, acquire artifacts, create persistent scratch, start service/worker/
  workflow, bind a socket, run T2/T3, publish a record, form a disposition/report, retry F3B2, or
  dispatch F3B3 during this correction plan or r2 candidate review.
- Do not infer the cause of the 2026-08-30 timeout or promote a local trace/record to a feasibility,
  Blueprint, Contract, Gate/Evidence, compatibility, BP05, or production conclusion.

## Applicable inputs and ownership

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
`TF00-F3B2-TRANSFER-D` dispatch, the rejected r1 candidate, accepted r24/F3A/F3B1/r4 inputs, and
the transfer capability assessment. The ProjectControl writer allowlist is exactly this plan,
`plans/README.md`, `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`; one writer owns
it. The r2 technical writer may write only the eight paths in Scope after this plan is independently
reviewed at exact `0/0/0`.

## Staged gates and validation

1. Obtain an independent exact review of this correction plan at `0 blocker / 0 major / 0 minor`.
   **Closed:** independent reviewer returned `0 blocker / 0 major / 0 minor`; r2 creation was
   authorized by this gate.
2. Create and freeze the seven r2 static files; keep the record absent. Run the verifier CLI with
   explicit record absence, the full offline matrix, in-memory compilation, no-Git projection,
   source/license/security/upgrade/exit checks, exact path/encoding/secret/residue checks, and
   authoritative r24 accepted-consumption. **Closed for candidate handoff:** 23 offline tests,
   in-memory compilation, verifier CLI, exact-tree and `git diff --check` passed; no record or
   persistent residue exists.
3. Obtain an independent exact review of the immutable r2 candidate at `0/0/0`. **Closed as
   failed:** independent review returned `0 blocker / 4 major / 0 minor` for handler restoration
   deadline closure, publication temporary ownership/deadline rollback, emergency root ownership,
   and locked artifact ordinal upper-bound validation. r2 remains immutable rejected history; a new
   indexed successor is required.
4. Only after both reviews and separate owner authorization may one bounded acquisition be
   considered. It is limited to the locked artifact transfer path, never starts a service, and may
   publish a failure record only after post-cleanup proof and final verification. A successful
   acquisition publishes no record and does not authorize F3B2 consumption.
5. Any published record requires an independent post-run closeout review at exact `0/0/0`; until
   then F3B2 remains blocked and no F3B3 dispatch is permitted.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra path, deadline/signal escape, unowned child, scratch escape,
listener/global mismatch, raw data, failed authoritative r24 verification, non-zero review, or any
network/service side effect. Preserve the reviewable r2 diff; never repair r1 in place or retry.
Uncommitted rollback is limited to this plan's ProjectControl allowlist; committed correction uses a
new indexed successor. The trace can narrow only a future local transfer boundary and still cannot
prove DNS, TLS, remote, network, artifact, or system causation for the existing timeout.
