# TF00 F3B2 transfer no-record pre-load authority successor r9

## Status

`accepted` as a Repository ProjectControl plan after correction. The first independent exact plan
review returned `0 blocker / 3 major / 0 minor`; the corrected plan exact re-review returned
`0 blocker / 0 major / 0 minor`; and owner-authorized local Commit
`d6b3001d6506379d53af7ee9d45cb0c387fce688` passed independent exact-Commit review=`0 blocker / 0 major / 0 minor`. This acceptance covers the plan correction only. It authorizes no technical
writer, candidate file, runtime, network, artifact acquisition, retry, observation, disposition,
report or F3B3.

The r6, r7 and r8 bytes remain immutable rejected or unaccepted evidence. The valid current-state
review of that evidence was `2 blocker / 5 major / 0 minor`; the r8 technical paths were created
without the required plan review and owner authorization. This plan does not repair or reclassify
those bytes.

## Review status

The first independent exact plan review on 2026-09-02 returned `0 blocker / 3 major / 0 minor`.
The findings were: launcher authentication did not bind the executed bytes or cover post-auth
pathname replacement; final descriptor opens did not require a nonblocking FIFO-safe gate; and the
publication paragraph left the precommit verifier/self-Digest and atomic last-operation order
ambiguous. The r24 API was checked against the selected verifier: `verify_candidate()` returns only
`metadata`, ordered ADRs and the computed Blueprint Digest, while `parse_record()` returns and binds
the authority, record identity and record Digest. The corrected plan received an independent exact
re-review of `0 blocker / 0 major / 0 minor`, and the owner-authorized correction Commit above
received exact-Commit review=`0 blocker / 0 major / 0 minor`. Technical paths remain absent; any
technical writer or runtime action requires a separate indexed plan and authorization.

## Scope and objective

This plan defines a new static successor namespace that may be created only after this exact plan
passes independent review=`0 blocker / 0 major / 0 minor` and a separate repository-owner
authorization is obtained. It addresses the five technical Majors retained from the r8 review:

1. provide a reproducible caller-owned launcher source and an external trust root before any
   candidate or bootstrap code is loaded;
2. preserve the same authenticated manifest and candidate bytes from descriptor-relative reads
   through verifier and runner use;
3. consume the accepted r24 authority through its exact `verify_candidate()` contract, including
   the `metadata.declared_digest` binding, before `parse_record()` or helper use;
4. keep candidate inventory and every member read in one pinned descriptor namespace; and
5. provide separately attributable launcher, bootstrap, manifest, descriptor, inventory, parser,
   r24 and terminal matrices with read-order and close-ledger evidence.

The successor is static diagnostic evidence only. It must preserve the accepted no-record dispatch
and publication-order boundaries and must not infer the cause of the consumed r4 invocation.

## Non-goals

- Do not modify, execute, copy, vendor, upgrade, monkeypatch or rebind r4, r6, r7 or r8 bytes,
  legacy namespaces, F3A/F3B1 inputs, r24 inputs, locks, URLs, versions, limits, credentials or
  existing records/observations.
- Do not repair r8 in place, reuse its namespace, treat its tests as a launcher, or use a candidate
  Commit, Git history or mutable tree as a trust root.
- Do not access network, acquire artifacts, retry, start a service/worker/workflow, bind a socket,
  run T2/T3, publish an observation or failure record, create a disposition/report, dispatch F3B3,
  or form Blueprint/Contract/Application/Module/Gate/Evidence/BP05 input during this plan, its
  candidate creation, static validation or candidate review.
- Do not use proxy/interceptor, DNS/TLS probes, OS tracing, `sys.settrace`, raw exception data or a
  second acquisition as attribution.

## Applicable inputs and authority boundary

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted
`TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, the accepted no-record technical dispatch, the accepted
publication-order dispatch successor, the accepted r24/F3A/F3B1 r4 inputs, the r6/r7/r8 plans and
frozen evidence, the formal current-state `2 blocker / 5 major / 0 minor` review, and the accepted
review-provenance/rejected-asset consolidation closeout. These inputs are Repository control and
preservation context; rejected code is not an accepted Blueprint, Contract, Gate result or
Application input.

The accepted r24 authority must remain the exact selected package:

- revision `veronica-blueprint-kernel-v1-revision-0024`;
- canonical Blueprint Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e760`;
- authority `veronica-repository-owner`;
- AcceptanceRecord identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`;
- canonical record Digest `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`; and
- verifier `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py`
  with its accepted frozen Digest.

The r24 verifier is the authority. Candidate constants, a manifest value, a Git Commit, command
output or a recomputed current-tree value cannot replace it. The exact F3A lock, F3B1 r4 helper and
r4 transport/runner locks are consumed from their accepted inputs and are separately frozen by the
future review context; this plan does not invent replacement values.

## Future namespace and ownership

All paths below are future paths and must be absent before a technical writer is authorized:

- caller-owned launcher source: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_launcher.py`;
- external canonical manifest: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9.manifest.json`;
- pre-load bootstrap: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_bootstrap.py`; and
- exactly seven candidate files under `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9/`:
  `README.md`, `TERMINAL_REASON_CONTRACT.md`, `NO_RECORD_DIAGNOSTIC_LOCK.md`,
  `execute_no_record_diagnostic.py`, `verify_no_record_diagnostic_unit.py`,
  `tests/test_execute_no_record_diagnostic.py`, and
  `tests/test_verify_no_record_diagnostic_unit.py`.

The launcher source is outside the candidate namespace and is owned by a separate caller-owned
launcher-source boundary. Its exact source bytes and SHA-256 must be retained as review evidence;
the expected launcher Digest is supplied by the freeze/review context and never by candidate
arguments, candidate files or the manifest. The future technical writer owns only the bootstrap,
manifest and seven candidate files after the launcher source is frozen. The two ownership
boundaries are sequential and may not have concurrent writers. The ProjectControl writer owns only
this plan, `STATUS.md`, `plans/README.md` and the TF00 main plan. No path above is created by this
plan.

The candidate manifest lists exactly the seven candidate files and their frozen SHA-256 values. It
does not list or self-authenticate the launcher or bootstrap. No generated terminal-reason marker
or record is part of the candidate review; its absence is required.

## External launcher and authority order

The caller supplies exact, independently reviewed bytes and expected SHA-256 values for the
launcher source, bootstrap, manifest and accepted r24/F3A/F3B1/r4 inputs. The caller reads the
launcher source into one immutable byte object (or retains a descriptor-pinned source inode),
checks that exact object against the unchanged external launcher Digest, and must compile and
invoke those same authenticated bytes. It must not authenticate one pathname and then reopen or
execute that pathname. A post-auth source replacement must either leave the pinned bytes unchanged
or fail at a source-identity gate before compile; it must never redirect execution to replacement
bytes. The launcher must then:

1. capture one monotonic start and derive one absolute deadline as its first executable operation
   in the owner-authorized entry; module import and argument parsing remain outside the bounded
   run region and are classified separately;
2. validate the exact four review-gate keys/values and explicit owner authorization before helper
   load, network, scratch or artifact access;
3. pin the Repository root descriptor and read the launcher-named bootstrap path only by
   descriptor-relative, component-by-component `O_NOFOLLOW` traversal;
4. check the exact bootstrap bytes against the unchanged external bootstrap Digest before compile;
5. compile and call only those authenticated bootstrap bytes, retaining the pinned root until the
   bootstrap returns and the outer launcher finally closes it exactly once. The launcher source
   read/identity ledger records the single authenticated byte object, any retained source descriptor,
   and exactly one close for every opened descriptor.

The bootstrap must read the canonical manifest exactly once through the pinned root, check those
bytes against the unchanged external manifest Digest, parse those same bytes, then read and
authenticate the verifier and runner bytes named by that parsed manifest. It must pass an immutable
authority context containing the same manifest byte object, parsed bindings, authenticated member
bytes and a protected descriptor-relative reader capability. Candidate code receives no raw root
descriptor and may not reopen the root, manifest, verifier, runner or bootstrap by pathname.

The launcher and bootstrap are the reproducible pre-load trust chain. A direct candidate CLI,
candidate test import, bootstrap self-selection, recomputed same-tree Digest, Git object, mutable
default or manifest-selected launcher is rejected. A missing, stale, malformed, substituted or
recomputed external Digest fails before the corresponding source is compiled.

## Pinned descriptors and inventory

The authenticated bootstrap opens the candidate directory and its sole `tests` child from the
pinned root with `O_DIRECTORY | O_NOFOLLOW`. It retains the directory descriptors or an equivalent
launcher-owned reader capability until inventory, every named member read and the final close ledger
are complete. Inventory and member reads must use that same descriptor namespace; closing the
inventory descriptors and reopening paths from the root is forbidden.

The inventory must contain exactly five regular files at candidate root and two below `tests`, in
the manifest's exact order. Unknown files, directories, symlinks, bytecode, caches and special
entries fail at the named inventory gate. Each intermediate component open is `O_DIRECTORY |
O_NOFOLLOW`; each final file open is `O_RDONLY | O_NONBLOCK | O_NOFOLLOW` (or an equivalent
reviewed, demonstrably bounded nonblocking primitive). Immediately after every final open, the
reader performs `fstat` and rejects anything that is not a single-link regular file before the
first read. A blocking final-open fallback is forbidden because a FIFO must return promptly at
the descriptor-type gate. Every intermediate and final descriptor is closed exactly once.
Ancestor replacement after root pinning, between inventory and member read, or during a member read
must either leave the pinned bytes unchanged or fail at a descriptor-pinning gate. It must never
redirect reads to a replacement tree or receive credit as a Digest-only failure.

## r24 and byte binding

Before loading the helper, touching the network, creating scratch or acquiring an artifact, the
authenticated verifier must validate the accepted r24 package and call its exact
`verify_candidate()` contract with the expected revision, canonical Blueprint Digest,
`require_accepted=True`, and the externally supplied trusted authority, AcceptanceRecord identity
and canonical record Digest fields present in the call context. The exact function returns only
`(metadata, ordered_adrs, computed_blueprint_digest)`. The verifier must compare
`metadata.revision_id`, `metadata.declared_digest`, the ordered ADR identities/Digests and the
computed Blueprint Digest to the accepted tuple; `metadata.declared_digest` is an independent
binding and is not derived from the current candidate bytes.

Only after that call succeeds may the verifier read the exact AcceptanceRecord and call
`parse_record(record, metadata.revision_id, computed_blueprint_digest, ordered_adrs)`. It must then
compare the returned authority, record identity and computed record Digest to the same external
trusted tuple. The verifier must prove this call order and reject a missing, late, substituted,
stale or tampered r24 decision, ADR, record Digest or declared Digest. The accepted r24
`verify_candidate()` result plus the subsequent exact `parse_record()` binding is the sole
authority; candidate reimplementation of either acceptance decision is not equivalent.

The bootstrap, verifier and runner must use the exact authenticated byte objects whose SHA-256
values were checked. The verifier recomputes candidate, helper, contract, runtime-lock, test, F3A,
r24 and envelope Digests only as consistency checks against the external freeze context. No Git
Commit, command output or current-tree regeneration can satisfy a frozen identity binding.

## Diagnostic and publication boundary

The candidate inherits the accepted no-record terminal enum, sanitized codes, deadline, signal,
cleanup, output ownership, publication order and no-record default from the accepted dispatch. It
must preserve the closed terminal mapping and the candidate-private envelope rules; no field may
become a phase attribution, observation, disposition, report, selection or maturity fact.

The in-memory marker remains private until cleanup, signal restoration, descriptor closure and final
listener/global proof complete. The candidate then constructs the canonical UTF-8/LF envelope,
computes and validates its self-Digest, runs the complete byte verifier, stages and rereads the
exact verified bytes through a pinned source descriptor, and reruns that verifier before commit.
Immediately before commit it re-proves source identity/bytes, pinned parent, final-name absence and
the unchanged deadline. Exactly one atomic no-replace move then publishes the already verified
source inode as the final name and is the last candidate operation. After that linearization point
there is no read, verifier, deadline check, signal restoration, cleanup or rollback obligation.
Any failure or uncertainty before that move fails closed without a marker or record. The candidate
never reads, writes or arbitrates the legacy `TRANSFER_FAILURE_RECORD.json` and never creates
`DEV_SERVER_OBSERVATION.json`.

## Required offline matrix

The future candidate's complete offline matrix must name the first rejecting gate, expected read
count, descriptor ownership and close ledger for every case. Generic exception assertions do not
earn matrix credit. The matrix must independently cover:

- launcher source missing/stale/malformed Digest, source drift, alternate source, direct
  self-selection, compile-before-authentication, and post-auth source pathname replacement; the
  matrix must prove one authenticated byte object is the one compiled/invoked, with source read and
  descriptor-close attribution;
- bootstrap missing/drift, import-before-bootstrap, root pin/close order, expected-Digest failure,
  bootstrap return failure and root replacement;
- manifest missing/drift, regenerated manifest plus recomputed Digest, duplicate keys, schema,
  path, byte, size, UTF-8/LF and final-LF gates;
- verifier/runner exact-byte load, candidate inventory, retained descriptor reads, ancestor
  replacement between inventory/member read, extra/missing/symlink/special entries, a regular-file
  to FIFO/special replacement after inventory but before member read, prompt nonblocking rejection
  before any read, and every intermediate/final descriptor close;
- r24 `verify_candidate()` call order and exact three-value return contract, `require_accepted`,
  revision/Blueprint bindings, ordered ADRs, computed Blueprint Digest, followed only then by
  `parse_record()` authority/record bindings, and isolated `metadata.declared_digest` replacement
  before `parse_record()`;
- every candidate/helper/contract/runtime-lock/test/F3A/r24/launcher/bootstrap/manifest Digest
  mismatch, namespace substitution, stale external value and Git-dependent provenance;
- inherited signal, preflight, acquisition-before-record, cleanup, proof, publication/rollback,
  precommit envelope/self-Digest verification, atomic no-replace last-operation and no-postcommit
  obligations, unexpected-main-result and unknown terminal regions, with no-record-on-uncertainty;
- raw exception, URL/query, header/body, credential, path, PID, socket, private-object and
  workflow/history redaction; and
- no-Git projection, exact path allowlist, marker/legacy-record absence, resource/deadline limits,
  persistent residue and successful-run no-output behavior.

Every negative case must identify whether launcher, bootstrap, authenticated parser, descriptor
pinning, inventory, r24 authority, candidate verifier, runner or envelope validation rejected the
input. A preceding Digest failure cannot receive parser, r24 or descriptor credit. The test harness
must obtain candidate modules only through the authenticated launcher/bootstrap chain; no test may
import candidate code at module scope.

## Validation and staged gates

1. Reconfirm branch/HEAD, clean three trees, the accepted inputs, r6-r8 frozen hashes, the exact
   future ten-path allowlist and absence of all r9 paths.
2. **Closed for this plan:** corrected independent exact plan review=`0 blocker / 0 major / 0 minor`
   and exact-Commit review of `d6b3001d6506379d53af7ee9d45cb0c387fce688`=`0 blocker / 0 major / 0 minor`. Any future non-zero finding permits only a distinct ProjectControl correction and
   re-review; this closeout does not authorize technical files.
3. Freeze the launcher source bytes and externally supplied launcher/bootstrap/manifest/r24 Digests
   in the review context. Obtain separate repository-owner authorization for the caller-owned
   launcher-source step and the future technical writer.
4. Create the ten future paths only after gates 1-3, run the complete synthetic offline matrix,
   verifier CLI, in-memory compilation from authenticated bytes, exact-tree/no-Git, UTF-8/LF,
   redaction, descriptor-ledger, marker/legacy/bytecode/cache absence and `git diff --check` checks.
   Do not run the rejected code or access runtime/network/acquisition.
5. Freeze the exact launcher, bootstrap, manifest and seven candidate bytes and obtain an
   independent exact technical-candidate review=`0 blocker / 0 major / 0 minor`. Any finding,
   drift or output rejects the candidate and requires a distinct indexed successor.
6. Static acceptance would not authorize runtime. Any future invocation requires a separately
   indexed runtime plan, a usable reviewed adapter, a separate owner authorization and a new
   post-run closeout review. It may not retry consumed r4 or authorize F3B3.

## Stop conditions, rollback and remaining risk

Stop on protected-input drift, missing or non-reproducible launcher source, external-Digest drift,
path-set drift, direct self-selection, late r24 verification, `metadata.declared_digest` mismatch,
descriptor reopen, incomplete close ledger, generic matrix attribution, non-zero review, output,
runtime/external side effect or any unauthorized writer. Preserve the reviewable diff.

Before any future technical Commit, rollback means leaving the future paths absent or, with explicit
owner direction, removing only that unaccepted successor. After a shared Commit, correct mistakes
with a new indexed successor; never amend or rewrite shared history. This plan does not make r8
acceptable, explain the historical no-record invocation, prove Darwin primitive conformance or
form a TF00 report, BP05 input, Contract, Application or production conclusion.
