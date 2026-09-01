# TF00 F3B2 transfer no-record terminal-reason technical dispatch

## Status

`accepted`. This is a distinct ProjectControl technical-dispatch plan following the accepted
`TF00-F3B2-TRANSFER-NORECORD-S` capability assessment. It freezes one candidate direction and an
exact technical namespace. The first independent review was `1 blocker / 2 major / 0 minor`; after
correction, the independent exact re-review on 2026-08-31 was `0 blocker / 0 major / 0 minor`.
The seven static candidate files now exist and the generated envelope remains absent; candidate
offline validation is in progress. Acceptance authorizes only this static candidate/review gate; it
does not authorize a candidate run, acquisition, retry, network access, observation, disposition, or
F3B3.

## Objective and bounded decision

The consumed r4 invocation remains `exit code 2 + no record`; its cause cannot be recovered. This
dispatch evaluates only whether a future distinct runner can expose a finite local terminal region
for such an exit without weakening cleanup, deadline, provenance, redaction, or authority
boundaries.

The candidate direction is an isolated runner with an in-memory terminal marker and a separate
`NO_RECORD_TERMINAL_REASON.json` envelope. The envelope is candidate-private, non-authoritative
diagnostic metadata. It is not `TRANSFER_FAILURE_RECORD.json`, an observation, phase attribution,
`RunOutcome`, disposition, report, Gate/Evidence, or platform fact. If a terminal region cannot be
proven safe to serialize after cleanup and final verification, the candidate must remain
`unobservable_fail_closed` with no envelope.

## Scope and exact candidate namespace

After this plan receives an independent exact `0 blocker / 0 major / 0 minor` review, one technical
candidate may be created in this distinct namespace:

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/tests/test_verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/NO_RECORD_TERMINAL_REASON.json` (must be
  absent during candidate review; it may be created only after a later separate owner-authorized
  bounded run, cleanup proof, and final verification)

The candidate may read, but never modify, the accepted r24 tuple, F3A lock, F3B1 r4 helper/
contract/runtime lock/verifier/tests/observation, F3B2 r4 execution lock/runner/verifier/tests,
the accepted no-record assessment, and all legacy/rejected namespaces. The namespace must not
overlap any existing `f3b2_transfer_diagnostic_r1-r4`, `f3b2_successor_r1-r4`, legacy F3B2, or
accepted upstream path.

## Frozen technical requirements

1. **Separate runner and helper boundary.** The candidate owns a new runner and finite terminal
   marker. During a separately owner-authorized candidate run only, it may load the exact immutable
   F3B1 r4 helper in memory with bytecode disabled and verify its locked SHA-256 before use. It may
   then reuse the helper's `PhaseTrace`, `download_artifact()`, URL/TLS/lock helpers, and bounded
   cleanup primitives, but must not modify, copy, vendor, upgrade, monkeypatch, or rebind helper
   bytes or the immutable r4 runner. No dispatch or candidate-review step executes either immutable
   input.
2. **Terminal-region enum.** The contract must freeze this closed enum, with `unknown` as the only
   fallback: `cli-argument`, `signal-setup`, `preflight`, `acquisition-before-record`,
   `cleanup-or-signal-restoration`, `post-cleanup-proof`,
   `record-construction-publication-rollback`, and `unexpected-main-result`. A region describes
   only the candidate's local control-flow boundary; it never names DNS, TLS, remote, network,
   artifact, operating-system, or architecture root cause.
3. **Finite terminal codes.** The envelope may use only these sanitized codes:
   `argument-error`, `signal-setup-error`, `preflight-error`, `acquisition-unrecordable`,
   `cleanup-error`, `proof-error`, `publication-or-rollback-error`, `unexpected-result`, and
   `unknown`. Raw exception class/text, errno, URL, host detail beyond the locked artifact field,
   path, header/body, process state, and private object state are forbidden.
4. **Recordability partition.** The offline matrix must classify every enum member as either
   `recordable_after_cleanup` or `unobservable_fail_closed`. An envelope may be published only
   when the terminal marker is finite, the output destination is trusted, all owned children and
   lifecycle scratch are removed, pinned descriptors are closed, listener/global proof succeeds,
   the candidate verifier passes, and the candidate output itself can be atomically committed and
   verified within the same deadline. Cleanup, post-cleanup proof, publication/rollback, and
   `unknown` failures must default to `unobservable_fail_closed` when any obligation is uncertain;
   an offline test double must not turn those branches into runtime attribution.
   The dispatch freezes the default partition as `recordable_after_cleanup` for `signal-setup`,
   `preflight`, and `acquisition-before-record`, and `unobservable_fail_closed` for
   `cli-argument`, `cleanup-or-signal-restoration`, `post-cleanup-proof`,
   `record-construction-publication-rollback`, `unexpected-main-result`, and `unknown`.
   `cli-argument` is fail-closed because it occurs outside the owner-authorized `run()` deadline
   and before the cleanup/proof/publication chain. Any uncertainty overrides the default and selects
   `unobservable_fail_closed`.
5. **Signal and process boundary.** The candidate must explicitly exercise argument-parser failure,
   signal-handler installation/partial rollback, and the race before the main `try/finally`, as well
   as all in-`run()` regions. Signal restoration, emergency cleanup, descriptor closure, child
   reaping, and parent ownership must remain bounded and fail closed. No signal path may open a new
   timer, extend the outer deadline, probe global/listener state after expiry, or delete the caller's
   parent.
6. **Canonical envelope.** `NO_RECORD_TERMINAL_REASON.json` must be sorted UTF-8 JSON with final LF
   and a `record_sha256` self-digest over the document with that field omitted. Its exact top-level
   keys are `record_kind`, `schema_version`, `record_digest_basis`, `bindings`, `terminal`,
   `cleanup_complete`, `observation_status`, and `record_sha256`, with no extra, missing, duplicate,
   or reordered fields. The exact values and types are: `record_kind` is the string
   `tf00-f3b2-transfer-no-record-terminal-reason-v1`; `schema_version` is integer `1` (not a string);
   `record_digest_basis` is the string `canonical-json-with-record_sha256-omitted`;
   `cleanup_complete` is boolean `true`; `observation_status` is the string `absent`; and
   `record_sha256` matches `sha256:` followed by exactly 64 lowercase hexadecimal characters.
   `terminal` contains exactly `region`, `code`, and `visibility`; `visibility` is fixed to
   `candidate-private`. `bindings` contains exactly `r24`, `f3a`, `f3b1`, `r4`, and `candidate`.
   `r24` contains exactly `revision`, `blueprint_digest`, `authority`, `record_id`, `record_digest`,
   `verifier_path`, and `verifier_sha256`, bound respectively to
   `veronica-blueprint-kernel-v1-revision-0024`,
   `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e760`,
   `veronica-repository-owner`, `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`,
   `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`,
   `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py`, and
   `sha256:04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d`.
   `f3a` contains exactly `artifact_lock_path`=`feasibility/tf00/f3/artifacts.lock.json` and
   `artifact_lock_sha256`=`sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`.
   `f3b1` contains exactly `namespace`, `contract_id`, `helper_sha256`, `contract_sha256`,
   `runtime_lock_sha256`, `verifier_sha256`, `test_execute_sha256`, and `test_verify_sha256`,
   bound to `feasibility/tf00/f3b1_successor_r4`, `tf00-f3b1-successor-failure-phase-v4`,
   `sha256:727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf`,
   `sha256:5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88`,
   `sha256:3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db`,
   `sha256:cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760`,
   `sha256:e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7`, and
   `sha256:ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233`.
   `r4` contains exactly `runner_path`, `runner_sha256`, `lock_path`, `lock_sha256`, and
   `outer_deadline_seconds`, bound to
   `feasibility/tf00/f3b2_transfer_diagnostic_r4/execute_transfer_diagnostic.py`,
   `sha256:df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa`,
   `feasibility/tf00/f3b2_transfer_diagnostic_r4/TRANSFER_DIAGNOSTIC_LOCK.md`,
   `sha256:597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5`, and integer `1560`.
   `candidate` contains exactly `file_sha256`, whose keys are exactly these seven paths (the marker is
   excluded to avoid recursive self-digest): `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/README.md`,
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/TERMINAL_REASON_CONTRACT.md`,
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/NO_RECORD_DIAGNOSTIC_LOCK.md`,
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/execute_no_record_diagnostic.py`,
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/verify_no_record_diagnostic_unit.py`,
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/tests/test_execute_no_record_diagnostic.py`, and
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r1/tests/test_verify_no_record_diagnostic_unit.py`;
   the marker is not a binding. Every value is a `sha256:` plus 64 lowercase hexadecimal characters.
   The envelope must contain no timestamp used as identity, PID, socket/listener address, absolute path, credential, raw output, URL/query,
   response data, workflow/history ID, `TRANSFER_FAILURE_RECORD` fields, observation fields other
   than `observation_status=absent`, disposition, report, selection, or maturity field.
7. **Publication ordering.** The marker stays in memory until cleanup, signal restoration, final
   listener/global proof, candidate verifier, canonical envelope construction, atomic publication,
   and self-digest verification. A failed or uncertain envelope publication must not leave a
   candidate record and must preserve the original exit-2/no-record outcome. The new namespace never
   reads, writes, or arbitrates `TRANSFER_FAILURE_RECORD.json`; that legacy filename is outside its
   allowlist, so no legacy record can suppress or authorize this envelope. A successful acquisition
   produces neither record and does not start service/worker/workflow/T2/T3.
8. **Deadline and transport.** Reuse the r4 outer monotonic deadline and locked transport envelope
   byte-for-byte. The deadline is exactly integer `1560` seconds, sourced from immutable r4 runner
   constant `OUTER_DEADLINE_SECONDS` and bound to runner SHA-256
   `sha256:df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa`; it is not a new or
   configurable value. The owner-authorized `run()` execution entry's first executable operation
   must capture one monotonic start and derive the absolute deadline; module import and CLI argument
   parsing are outside that entry and remain covered by the `cli-argument` region. Exact artifact
   cardinality is seven, in this order:
   `temporal-cli-1.8.2-darwin-arm64`, `cpython-3.14.7-20260814-darwin-arm64`,
   `temporalio-1.31.0-cp310-abi3-darwin-arm64`, `nexus-rpc-1.4.0-py3-none-any`,
   `protobuf-7.36.0-py3-none-any`, `types-protobuf-7.35.1.20260825-py3-none-any`,
   `typing-extensions-4.16.0-py3-none-any`; the loaded F3A lock must assert exactly this order and
   its accepted total bytes. Reuse exact URLs/Digests, HTTPS/TLS, redirect policy, no-proxy/
   no-credential environment, resource caps, task-local scratch, and no extra dependency.
   Acquisition, cleanup, proof, verification, publication, rollback, and signal restoration all
   share this deadline. No proxy, interceptor, DNS/TLS probe, extra endpoint, cache, package manager,
   or additional acquisition is allowed.
9. **Authoritative r24 provenance.** Before loading the helper, touching the network, creating
   acquisition scratch, or acquiring an artifact, the candidate must validate all four review gates,
   the explicit `--owner-authorized` flag, all candidate/immutable Digests, the F3A lock, and r24.
   It must load the exact selected-package
   `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py` in
   memory with bytecode disabled, verify its locked SHA-256 and exact package tree, and call its
   `verify_candidate()` before `parse_record()` on the exact `ACCEPTANCE_RECORD`. The call must use
   the expected revision, canonical Blueprint Digest, `require_accepted=True`, trusted authority,
   record ID, and record Digest; returned metadata, ordered ADR bindings, authority, record ID, and
   computed self-reference Digest must match the trusted tuple. Candidate constants are assertions
   only and cannot replace this authority. Any missing, reordered, late, or substitute validation
   fails closed before helper load/network/acquisition.
10. **Candidate provenance and isolation.** The candidate verifier must recompute candidate file
   Digests, immutable helper/contract/runtime-lock/verifier/test Digests, the F3A lock Digest, the
   accepted r24 verifier/package bindings, and the envelope self-digest. No Git commit, command
   output, mutable default, or unverified path may substitute for provenance. The envelope remains
   private to this candidate and can never be consumed by legacy F3B2 or used to close F3B2.

11. **Executable gate and terminal mapping.** The invocation must require exactly these review-gate
    keys and values, with no missing, extra, substituted, or reordered key: `project_control=0/0/0`,
    `previous_candidate=0/0/0`, `dispatch=0/0/0`, and `technical_candidate=0/0/0`, plus an explicit
    `--owner-authorized` flag. Gate validation and owner authorization occur after the first
    monotonic deadline capture but before helper load, network, scratch acquisition, or artifact
    access; late validation is a failure. The closed region/code pairing is:
    `cli-argument`/`argument-error`, `signal-setup`/`signal-setup-error`, `preflight`/`preflight-error`,
    `acquisition-before-record`/`acquisition-unrecordable`,
    `cleanup-or-signal-restoration`/`cleanup-error`, `post-cleanup-proof`/`proof-error`,
    `record-construction-publication-rollback`/`publication-or-rollback-error`,
    `unexpected-main-result`/`unexpected-result`, and `unknown`/`unknown`. A mismatched region/code
    pair, unknown field, or raw exception-derived value fails closed.

## Offline validation matrix

All candidate validation is offline and synthetic; no test may access the network, acquire an
artifact, start a service, bind a socket, inspect credentials, or create a persistent runtime.
The exact matrix must cover:

- parser argument failure, signal-handler installation success/failure, partial rollback, and the
  pre-`try/finally` SIGINT/SIGTERM boundary;
- each terminal-region enum member, each finite code, `unknown`, and every legal recordable versus
  fail-closed classification;
- acquisition with and without a legal helper trace, cleanup success/failure, deadline expiry,
  emergency cleanup, descriptor closure, child reaping, caller-parent protection, listener/global
  drift, and no-record-on-uncertain-cleanup/proof;
- publication ordering, atomic ownership, rollback, publication deadline, output self-digest,
  missing/extra/duplicate/reordered fields, presence of a legacy `TRANSFER_FAILURE_RECORD.json`
  proving the candidate does not read or alter it, and successful-run no-output behavior;
- raw exception/URL/query/header/body/secret/path/PID/socket/private-object redaction;
- every candidate/helper/contract/runtime-lock/verifier/test/F3A/r24 Digest mismatch, stale
  binding, namespace substitution, r24 decision/ADR/record-Digest tamper, and Git-dependent
  provenance;
- symlink/non-regular input, scratch escape, resource/deadline overflow, UTF-8/LF/final-LF,
  no-Git projection, exact path allowlist, record absence before review, and persistent residue.

## Non-goals

- Do not modify the immutable r4 runner/helper, any legacy or rejected namespace, F3A/F3B1/r24
  input, lock, URL, Digest, version, host, deadline, limit, TLS, retry, cache, credential, service
  flag, observation, or existing failure record. Do not execute the immutable runner/helper during
  this dispatch or candidate review; a future candidate run may call only the exact helper after
  both reviews and separate owner authorization.
- Do not infer or publish the consumed r4 invocation's cause; do not classify DNS, TLS, remote,
  network, artifact, operating-system, or Veronica architecture health.
- Do not access network, acquire artifacts, retry, start service/worker/workflow, bind a socket, run
  T2/T3, publish `DEV_SERVER_OBSERVATION.json`, create disposition/report, dispatch F3B3, or form
  Blueprint/Contract/Application/Module/Gate/Evidence/BP05 input during this dispatch or candidate
  review.
- Do not use raw stderr/stdout, OS tracing/debugging, proxy/interceptor, extra network probes,
  `sys.settrace`, or a second acquisition as an attribution mechanism.

## Applicable inputs and ownership

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, the accepted
no-record capability assessment, the accepted transfer diagnostic dispatch, the r4 correction plan,
accepted r24/F3A/F3B1 inputs, and legacy/rejected transfer namespaces. The ProjectControl writer
owns exactly this plan, `plans/README.md`, `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and
`STATUS.md`. The future technical writer owns only the eight candidate paths above after plan review;
all other paths remain read-only.

## Staged gates

1. **Completed.** This ProjectControl plan received an independent exact re-review on 2026-08-31
   with `0 blocker / 0 major / 0 minor`. The candidate namespace remains absent; no technical writer
   has been created or authorized to run.
2. **In progress.** The seven static files have been created with
   `NO_RECORD_TERMINAL_REASON.json` absent. The current pre-review verifier, source/memory
   compilation, exact-tree/no-Git, encoding, redaction, path, Digest, and residue checks include 26
   passing offline tests; the complete matrix and independent technical-candidate review remain
   pending.
3. Obtain an independent exact review of the immutable technical candidate at `0/0/0`. Any finding,
   drift, or output during review stops the candidate; corrections require a distinct indexed
   successor, not in-place repair.
4. Only after both reviews and separate owner authorization may one bounded diagnostic acquisition
   be considered. The authorization is for the candidate's locked acquisition path only and never
   authorizes retry of consumed r4, service/workflow/T2/T3, observation, disposition, or F3B3.
5. If an envelope is published, a separate post-run closeout review must verify its self-digest,
   provenance, redaction, cleanup proof, `observation_status=absent`, and no-Git projection at
   exact `0/0/0` before any successor may consume it. F3B2 remains blocked throughout.

## Validation, stop, rollback, and remaining risk

Validation must include branch/HEAD and three-tree state, exact four-path ProjectControl scope,
candidate namespace absence before review, regular UTF-8/LF, `git diff --check`, all offline matrix
tests, current/no-Git upstream verifier checks, seven r4 SHA-256 values, record/observation absence,
secret scan, and process/socket/scratch residue checks. Any protected-input drift, extra path,
non-zero review, raw data leak, deadline escape, unowned child, caller-parent mutation,
listener/global-state drift, cleanup uncertainty, or external side effect stops the stage and
preserves the reviewable diff.

Before commit, rollback is limited to the four ProjectControl paths. After commit, corrections use
a new indexed successor; no in-place repair, retry, or history rewrite is allowed. The candidate
may legitimately leave every region `unobservable_fail_closed`; a finite envelope, even when
published, only describes that future local invocation and cannot change the consumed r4 result or
authorize F3B2/F3B3.
