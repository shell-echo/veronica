# TF00 F3B2 transfer diagnostic technical dispatch

## Status

`accepted`. This is a distinct ProjectControl technical-dispatch plan following the accepted
`TF00-F3B2-TRANSFER-S` capability assessment. It freezes one candidate direction: a new runner
reuses the immutable F3B1 r4 helper's optional `PhaseTrace` and publishes a separate redacted
failure record. It does not modify the helper, the r4 runner, any locked input, or any observation;
it does not authorize a technical candidate, acquisition, retry, network access, or F3B3. This plan
and its read-only assessment received independent exact review `0 blocker / 0 major / 0 minor`; the
acceptance closes only the ProjectControl dispatch boundary.

## Objective and bounded decision

The only observed r4 bounded-smoke fact is that the first locked artifact
`temporal-cli-1.8.2-darwin-arm64` failed at the outer `download-transfer` boundary on initial host
`github.com`, before service startup. The accepted helper already exposes a finite, sanitized local
phase trace, but the r4 runner does not pass a trace to `download_artifact()`.

This dispatch must define whether that existing trace can be safely carried by a distinct runner and
stored as candidate-private evidence for a future invocation. A successful design may narrow the
local phase boundary for a future failure; it cannot explain the 2026-08-30 timeout retroactively,
prove DNS/TLS/remote/network causes, or produce a feasibility disposition.

## Scope

The future technical candidate has one isolated namespace and this exact review-time allowlist:

- `feasibility/tf00/f3b2_transfer_diagnostic_r1/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/TRANSFER_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/tests/test_execute_transfer_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/tests/test_verify_transfer_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_r1/TRANSFER_FAILURE_RECORD.json` (must be absent during
  candidate review; the runner may create it only after one separately authorized run, complete
  cleanup, and final verification)

The candidate may read, but never write, the accepted r24 package, F3A artifact lock, F3B1 r4
helper/contract/runtime lock/verifier/tests/observation, and F3B2 r4 execution lock/runner/verifier/
tests. The candidate namespace must not overlap `f3b2_successor_r1` through `f3b2_successor_r4`,
legacy `f3b2`, or any accepted upstream path.

## Frozen technical requirements

1. **Helper boundary.** Load the exact immutable F3B1 r4 `acquire_runtime.py` in memory with
   bytecode disabled and verify its expected SHA-256 before use. Call its existing
   `PhaseTrace`, `download_artifact()`, URL validation, TLS context, lock parser, and cleanup
   helpers. Do not patch, copy, vendor, upgrade, monkeypatch, or reimplement the helper's network
   protocol. The candidate must pass a trace into each locked artifact call and retain only the
   helper's bounded event/failure payload.
2. **Transport boundary.** Reuse the accepted F3A artifact lock and F3B2 r4 execution envelope
   byte-for-byte: locked URLs and Digests, seven artifacts, exact versions, HTTPS/TLS policy,
   redirect allowlist, retry policy, no-proxy/no-credential environment, resource caps, and
   task-local scratch. No proxy, interceptor, DNS/TLS probe, extra endpoint, cache, package
   manager, or new dependency is permitted.
3. **Failure contract.** Freeze a finite phase enum equal to the helper's allowed acquisition
   phases: `preflight`, `connect`, `request`, `response-headers`, `redirect-validation`,
   `response-body`, `artifact-validation`, `archive-inspection`, `archive-extraction`,
   `runtime-probe`, `dependency-probe`, and `cleanup`. A failure code is one of `deadline`,
   `io-error`, `protocol-error`, `validation-error`, `resource-limit`, `cleanup-error`, or
   `unknown-phase`. The verifier must accept only a legal monotonic prefix of the immutable
   helper graph and reject skipped, duplicated, out-of-order, or unknown events.
4. **Redacted record schema.** `TRANSFER_FAILURE_RECORD.json` is canonical sorted UTF-8 JSON with
   final LF and a `record_sha256` self-digest over the document with that field omitted; the
   companion `record_digest_basis` is fixed to
   `canonical-json-with-record_sha256-omitted`. It may contain only: schema/record kind, the fixed
   upstream namespace and source Digests, candidate helper/contract/lock/runner/verifier/test
   Digests, exact locked `artifact_id`, locked `initial_host`, the ordered phase events, one finite
   failure `{phase, code}`, a boolean `cleanup_complete`, and explicit no-observation status. It
   must not contain raw exception text,
   URL/query, response headers/body, credentials, absolute paths, timestamps used as identity,
   process IDs, socket addresses, CLI/private output, workflow/history IDs, or any
   `RunOutcome`, `CandidateDisposition`, `HypothesisDisposition`, report, selection, or maturity
   field. A record is candidate-private and is not a `DEV_SERVER_OBSERVATION.json`.
   The exact top-level key set is frozen as
   `record_kind`, `schema_version`, `record_digest_basis`, `bindings`, `artifact`, `events`,
   `failure`, `cleanup_complete`, `observation_status`, and `record_sha256`; `observation_status`
   must equal `absent`. `events` reuse only the helper fields `scope`, `item_ordinal`,
   `hop_ordinal`, and `phase`; `failure` contains only `phase` and `code`; `artifact` contains only
   `id` and `initial_host`; `bindings` contains the fixed r24/F3A/F3B1 source bindings and the
   candidate file Digests. No additional key is valid.
5. **Failure publication ordering.** The runner must retain the trace in memory, terminate and reap
   every owned child, remove the lifecycle/download scratch root, verify global state and listener
   stability, rerun the candidate verifier, and only then atomically create the failure record.
   An acquisition error, timeout, or interrupt may produce a record only when the trace is a legal
   prefix, cleanup is proven complete, all digests and redaction checks pass, and the final verifier
   succeeds. Cleanup uncertainty, digest mismatch, malformed trace, publication failure, or final
   verifier failure means no record. A successful acquisition also produces no failure record and
   must not start a service, worker, workflow, T2, or T3.
6. **Deadline and ownership.** Use one monotonic outer lifecycle deadline inherited from the r4
   envelope; acquisition, cleanup, final verifier, publication, rollback, and signal restoration
   must remain within it. A single bounded emergency cleanup window may only terminate/reap and
   delete the owned root; it may not probe, publish, retry, or extend the deadline. The caller's
   scratch parent remains caller-owned and must not be deleted or used as evidence.
7. **Provenance.** The candidate verifier must recompute and compare every candidate file Digest,
   the immutable helper/contract/runtime-lock/verifier/test Digests, the F3A lock Digest, the r24
   accepted tuple, and the record self-digest. No Git commit, command output, mutable default, or
   unverified path may stand in for provenance. Legacy F3B2 and the existing r4 observation remain
   immutable and are never consumed by this record.

## Validation matrix

All candidate validation is offline, synthetic, and must not start a service or access the network.
The exact tests must cover:

- pre-smoke gate values requiring exact `0/0/0` and gate-before-network ordering;
- every legal phase prefix and failure code, including redirect hop ordering and artifact ordinal
  progression;
- unknown, skipped, duplicated, backwards, malformed, and cross-scope phase events;
- raw exception, URL/query, header/body, secret, absolute-path, PID, and private-output redaction;
- failure before, during, and after transfer; timeout/interrupt; cleanup incomplete; no-record-on-
  failure; and successful acquisition with no record or service;
- candidate/helper/contract/runtime-lock/verifier/test/F3A/r24/record Digest mismatch;
- canonical `record_sha256` self-digest, missing/extra fields, stale cleanup flag, observation-like fields,
  and `DEV_SERVER_OBSERVATION.json` isolation;
- source/license/security/upgrade/exit review of the reused helper and candidate code, with no new
  package, proxy, service, or external dependency;
- symlink/non-regular input, scratch escape, listener/global-state drift, no-Git exact-tree
  projection, UTF-8/LF, secret scan, and absence of persistent residue.

## Non-goals

- Do not modify or rebind the immutable helper, r4 runner, F3A/F3B1/r24 inputs, legacy or rejected
  namespaces, URLs, Digests, versions, hosts, deadlines, limits, TLS, retry, cache, credentials,
  service flags, or observation contracts.
- Do not perform a new retry of legacy F3B2, infer the 2026-08-30 timeout cause, add a proxy or
  transport observer, or introduce a new helper version.
- Do not acquire artifacts, access the network, create scratch, start service/worker/workflow,
  bind a socket, run T2/T3, publish `DEV_SERVER_OBSERVATION.json`, form a disposition/report, or
  dispatch F3B3 during this ProjectControl stage or technical-candidate review.
- Do not treat this plan, a candidate review, a failure record, or a future run as a Blueprint,
  Contract, Gate/Evidence result, technology selection, compatibility promise, BP05 input, or
  production maturity conclusion.

## Applicable inputs

- Root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
  `TF00_F3B2_TRANSFER_DIAGNOSTIC_SUCCESSOR.md`, and
  `TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.
- Accepted r24 tuple, F3A artifact lock, F3B1 r4 helper/contract/runtime lock/verifier/tests/
  observation, F3B2 r4 execution lock/runner/verifier/tests, and the accepted transfer-attribution
  assessment. All are read-only inputs.

## Ownership and staged gates

The ProjectControl writer allowlist is exactly this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`. One writer owns this boundary.

The required order is:

1. This plan's independent exact review is complete at `0 blocker / 0 major / 0 minor`.
2. Only after that review, create the seven static candidate files in the exact namespace above;
   keep `TRANSFER_FAILURE_RECORD.json` absent.
3. Run the offline verifier, synthetic tests, no-Git projection, byte stability, path, encoding,
   secret, listener, process, scratch, and observation-absence checks. Obtain a separate exact
   review of the immutable technical candidate, also `0/0/0`.
4. Only after both reviews and separate owner authorization may one bounded diagnostic acquisition
   be considered. It is limited to the locked artifact acquisition path; no service/worker/
   workflow/T2/T3 is allowed. A successful acquisition does not authorize F3B2 consumption.
5. After any record publication, an independent post-run reviewer must verify the record's own
   digest, provenance, redaction, cleanup proof, no-observation status, and no-Git projection at
   exact `0/0/0` before any future successor may consume it. F3B2 remains blocked throughout.

## Verification, stop, rollback, and remaining risk

Validation must include branch/HEAD and three-tree state, exact allowlist/path absence, regular
UTF-8/LF, `git diff --check`, no secret or residue, current/no-Git upstream verifier checks, and
the complete offline matrix above. Any protected-input drift, extra path, non-zero review, raw
data leak, deadline escape, unowned child, listener/global-state drift, cleanup uncertainty, or
attempted network/service side effect stops the stage and preserves the reviewable diff. The
technical candidate or record must remain immutable rejected history when a gate fails; a new
explicit successor is required and no in-place repair or retry is allowed. Uncommitted rollback
is limited to this ProjectControl allowlist; committed corrections use a new indexed successor.

The trace can only identify the last locally emitted phase and finite sanitized code for a future
invocation. It cannot establish a remote, DNS, TLS, network, artifact, or system root cause, and a
successful diagnostic run cannot convert F3B2's existing blocked result into a disposition.
