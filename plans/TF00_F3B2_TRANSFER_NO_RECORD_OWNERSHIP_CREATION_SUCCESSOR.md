# TF00 F3B2 transfer no-record ownership creation successor r5

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_norecord_r4` candidate. r4's plan reviews reached exact `0/0/0`, its 82
offline tests and static validation passed, and its frozen seven-file SHA-256 manifest remains
unchanged. Independent frozen-manifest candidate pre-review then returned `1 blocker / 2 major / 0
minor`. No candidate Commit was authorized or created, so that result is not an exact-Commit formal
acceptance review; its non-zero findings are sufficient to reject r4 and define this correction.

This plan authorizes no runtime. It received an independent exact `0 blocker / 0 major / 0 minor`
plan review before the r5 namespace was created. Exactly seven allowlisted static files are now
frozen with the manifest below. A repository-owner-authorized candidate Commit was later created and
failed formal exact-Commit review as recorded in the frozen result below.

## Evidenced findings and objective

Create a distinct `f3b2_transfer_diagnostic_norecord_r5` static candidate only after plan approval,
correcting exactly these three review findings while preserving the accepted base dispatch and
publication-order successor:

1. **Ownership acquisition and continuity.** r4 calls `mkdir` before it knows the created inode. A
   foreign replacement between `mkdir` and first `open/stat` can be adopted as `root_identity` and
   later used or deleted as owned. Raw descendant path use also cannot prove the acquired root
   identity remains the workspace used by the helper. r5 must require one trusted capability to
   atomically create-and-pin the lifecycle namespace and preserve its identity/descendant ownership
   for the entire helper-use and cleanup interval. The runner must not create a lifecycle root or
   descendant by raw pathname APIs and then infer ownership afterward.
2. **Capability evidence boundary.** r4's test adapter uses `stat` followed by raw removal and a
   close-then-stat plus ordinary overwrite-capable `rename`; those operations do not implement the
   capability contract. r5 tests may use a single-threaded model adapter only to test runner call
   order and outcome handling under assumed capability guarantees. They must label that evidence as
   a model, never as primitive conformance, Darwin support or identity/atomicity proof. Default
   Darwin remains unsupported. A real adapter requires a separate dependency/implementation slice.
3. **Complete offline matrix.** r5 must add the omitted terminal partition, second raw-byte verifier
   false, transfer-r4 lock mismatch, r24 member/AcceptanceRecord/binding stale-substitution matrix,
   and lifecycle allocation/resource overflow cases. Passing inherited counts does not substitute
   for individually attributable assertions.

r5 remains candidate-private and non-authoritative. It cannot classify the consumed historical
`exit code 2 + no record` invocation.

## Capability design boundary

### Required lifecycle interface

The capability gate remains side-effect-free and must succeed before scratch validation or any
candidate-owned filesystem creation. The lifecycle side of the interface must provide one opaque
owned-workspace object with all of these semantics:

- atomic create-and-pin under the exact pinned caller parent, returning the created identity from the
  same trusted linearization rather than from a later pathname lookup;
- an identity-stable helper path or equivalent capability-owned child operation for every lifecycle
  descendant used by the runner/helper; no raw `Path.mkdir`, inferred descendant ownership or
  pathname reopen can cross the interface;
- capability-owned regular-file/directory removal and final workspace release that preserve exact
  identity through each removal linearization point;
- explicit child/descriptors tracking, deadline propagation and fail-closed results; false,
  exception, replacement, parent drift or uncertainty never grants ownership of a foreign path;
- no release of the namespace guarantee until children are reaped, descriptors are closed, cleanup
  is proven and the runner has stopped using the helper path.

An implementation that can only `mkdir` then `open/stat`, uses a repository lock foreign actors need
not honor, or hands the helper a replaceable raw pathname does not satisfy the interface. The runner
must fail closed before creation when the complete interface is unavailable.

### Publication interface retained and clarified

The accepted publication-order successor remains unchanged. A trusted adapter may return a
`PreparedPublication` only after canonical bytes, self-Digest, both invocations of the same complete
raw-byte verifier, pinned source identity/bytes, pinned parent, final-name absence and unchanged
absolute deadline are proven. `commit()` performs exactly one identity-bound atomic no-replace move
as the last candidate operation. No callback result check, descriptor cleanup, verifier, deadline,
signal operation or rollback follows a successful commit.

The r5 model adapter may model this state transition in a quiescent test namespace, but its host
`rename`/removal calls are not evidence that the primitive contract is implemented. Tests must
separate runner protocol evidence from adapter conformance evidence in names and assertions.

## Candidate comparison and exclusion

- Python/Darwin `mkdir` then `open/stat` and `stat` then `unlink/rmdir` have the reviewed ownership
  gaps and are rejected.
- Ordinary `os.rename` can replace a destination and does not prove exact source bytes after an fd is
  closed; it is rejected as publication conformance evidence.
- A repository-local lock or naming convention cannot constrain foreign replacement and is rejected.
- Adding a native extension, daemon, package or helper would require version, license, source,
  security, supply-chain, upgrade and exit review not authorized here.
- An abstract trusted lifecycle/publication capability with default-unavailable Darwin behavior is
  the smallest correction that can make the runner's assumptions explicit without inventing a
  runtime compatibility claim.

## Applicable authoritative inputs

Applicable publication authority remains the accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md`, narrowed only by accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md`. The accepted no-record
assessment, F3B1 successor r4 helper, F3A artifact lock, transfer-diagnostic r4 runner/lock and r24
accepted package/verifier/trusted tuple remain read-only. r1-r4 plans and candidates are immutable
rejected implementation history only. `AGENTS.md`, `STATUS.md`, `plans/README.md` and this plan govern
Repository ProjectControl.

## Scope, non-goals, and ownership

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, `STATUS.md`, and the status text of the r4 successor
plan. The r5 technical writer was created only after exact plan review=`0/0/0` and owns
exactly these seven new paths:

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r5/tests/test_verify_no_record_diagnostic_unit.py`

Do not modify r1-r4, accepted helper/runner/locks, F3A, r24, legacy records or observations. Do not
add a dependency/adapter, access network/artifacts, retry acquisition, start service/worker/workflow,
run T2/T3, publish a record, form observation/disposition/report, or dispatch F3B3.

## Required offline matrix

The r5 suite must preserve all applicable r4 cases and individually add or strengthen:

1. create-and-pin success model and every pre-identity replacement window; the foreign original and
   replacement remain untouched on mismatch, false, exception and uncertainty;
2. root replacement before child creation, during helper-path use and before cleanup; raw pathname
   child creation/use is rejected and the capability namespace guarantee is not inferred from stat;
3. setup, normal and emergency cleanup with file/directory false, exception, persistent residue,
   parent drift, descriptor close/retry and unreaped child outcomes;
4. a test boundary proving the model adapter is not selected by default and is not asserted as
   Darwin/primitive conformance; source scans reject raw lifecycle `mkdir/unlink/rmdir`, hard-link
   publication and ordinary rename as candidate implementation primitives;
5. pre-stage verifier and exact staged-reread verifier each returning `False` and raising, with the
   second verifier using the identical callable and exact bytes; every failure leaves final absent;
6. publication source bytes/identity, parent, destination absence, deadline and commit ordering;
   model false/exception/replacement and post-prepare drift never become primitive-safety evidence;
7. all nine terminal region/code pairs, their recordable versus `unobservable_fail_closed`
   partitions, `unknown`, parser and unexpected-result outcomes;
8. handler install/partial rollback, delivery during/after mask establishment and before handler
   restore, handler false/exception, pending after restore, mask handoff terminate/raise/return, and
   no candidate latch inspection after handoff;
9. lifecycle name-allocation exhaustion, deadline/resource overflow, helper trace/no-trace,
   listener/global drift and residue bounds;
10. each of seven candidate Digests; all six F3B1 Digests; F3A lock; transfer-r4 runner and lock
    mismatches independently; every r24 canonical decision/ADR member substitution, missing/extra
    member, verifier Digest, Blueprint Digest, AcceptanceRecord authority/id/Digest and stale binding;
11. missing/extra/duplicate/reordered envelope fields, self-Digest, raw-byte canonicality, exact
    schema/redaction, candidate-namespace legacy rejection, outside-namespace legacy byte identity,
    UTF-8/LF, exact-tree/current/no-Git and marker/legacy/bytecode/cache absence.

Tests using a model adapter must assert only runner protocol and fail-closed routing. They cannot be
cited as evidence that Darwin or any filesystem implements the capability.

## Validation and staged gates

1. Confirm branch/HEAD, three trees, r4 manifest/review result, exact ownership and protected inputs.
2. Independent exact plan review returned `0 blocker / 0 major / 0 minor`; candidate creation may
   proceed inside the exact seven-path allowlist.
3. After plan acceptance, create exactly seven r5 static files and run the complete offline matrix,
   verifier CLI, in-memory compilation, exact-tree/current/no-Git, UTF-8/LF, redaction/residue and
   `git diff --check`. Freeze exact count and seven SHA-256 values.
4. With repository-owner authorization, create an exact candidate Commit and obtain independent
   exact-Commit review=`0/0/0`. A non-zero finding rejects r5 and requires another indexed successor.
5. Static acceptance does not authorize runtime. A future invocation requires a separately indexed
   runtime plan, reviewed usable adapter, independent entrypoint trust root and new owner approval.

## Frozen static candidate result

The seven-file candidate is frozen. The complete offline suite passed `95/95`: `65/65` runner tests
and `30/30` verifier tests. The matrix includes create-and-pin protocol and namespace-release order,
replacement/false/exception/resource routing, raw lifecycle/publication primitive absence, model
evidence boundaries, both identical raw-byte verifier calls, all nine terminal partitions, each
F3B1/r4/F3A/r24/candidate binding class, every r24 canonical member and ADR acceptance binding,
AcceptanceRecord authority/id/Digest, exact tree and envelope negatives.

Verifier CLI on the current tree and a complete no-Git copy both passed with the envelope absent.
In-memory compilation, UTF-8/LF checks, exact seven-file enumeration, marker/legacy/bytecode/cache
absence and `git diff --check` also passed. No runtime, network, artifact acquisition, service,
worker, workflow, T2/T3, record, observation, disposition, report or F3B3 action occurred.

| Static path | SHA-256 |
|---|---|
| `README.md` | `0addcb609fbe9bd5e0345270da5ee8ee3e8178f74895f97eb6f38e65e03a814e` |
| `TERMINAL_REASON_CONTRACT.md` | `4e03a63c07143bb88882755301ef4ad8d580c478fa8270c6cf121c11ce57cf49` |
| `NO_RECORD_DIAGNOSTIC_LOCK.md` | `26ddbbbcec4c4999b10c92e780d952a485450fff0668193dd0d9d6374a703c4f` |
| `execute_no_record_diagnostic.py` | `6f608f603707a4da628e2d78ab62db46e6b0e863d937dd74bb1c260ce5fa5ba4` |
| `verify_no_record_diagnostic_unit.py` | `22c7718204e9c81c6660c7449b0e2c3d050e2a3e9b55e0f79ad4f569e06bc6f1` |
| `tests/test_execute_no_record_diagnostic.py` | `b618f5a47104ed9f50da4b855f4d876b0389e7004808f3d1c53ae1a04f0ab8c1` |
| `tests/test_verify_no_record_diagnostic_unit.py` | `33b0fc1bbab84a00f1db200b9b4638a93f927c074250a160e1962480614900c9` |

One repository-owner-authorized local candidate Commit was created and received formal independent
exact-Commit review=`0 blocker / 1 major / 0 minor`. The named helper-no-trace test was masked by an
earlier empty-artifact-lock failure, and the unexpected `run()` result was not exercised through
`main()`. The non-zero verdict rejects r5. Its frozen technical files must not be modified; only the
indexed matrix-completeness successor may correct the findings. r5 is not accepted and authorizes no
runtime.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra path, raw post-create ownership inference, replaceable helper
path, adapter-model evidence presented as primitive proof, foreign-path mutation, unclosed namespace
guarantee, verifier/Digest failure, incomplete matrix, external side effect or non-zero review.
Preserve a reviewable diff. Before a candidate Commit, rollback is limited to this plan's allowlist;
after a shared Commit, use a new indexed successor rather than rewriting history.

The default Darwin runtime still lacks a usable reviewed lifecycle/removal/publication adapter, so a
safe r5 runner may do nothing beyond fail closed before scratch or filesystem creation. That limits
diagnostic utility and is not a reason to weaken ownership. Even a later usable candidate can
classify only its own invocation and cannot explain the consumed historical no-record result.
