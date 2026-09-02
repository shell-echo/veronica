# TF00 F3B2 transfer no-record matrix completeness successor r6

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_norecord_r5` candidate. r5's exact plan review passed `0 blocker / 0
major / 0 minor`, its frozen seven-file manifest and `95/95` offline suite passed all recorded
static checks, and its formal exact-Commit review then returned `0 blocker / 1 major / 0 minor`.
The non-zero verdict rejects r5. This plan creates no technical file and authorizes no runtime. Its
independent exact plan review is complete with `0 blocker / 0 major / 0 minor`. The ProjectControl
change must be committed with repository-owner authorization and clean three trees reconfirmed
before an r6 namespace may be created. That ProjectControl commit and clean-tree check completed;
the r6 seven-file static candidate is now frozen with the result below.

## Evidenced finding and objective

Create a distinct `f3b2_transfer_diagnostic_norecord_r6` static candidate only after plan approval,
correcting the two individually attributable coverage gaps in the r5 Major without changing the
accepted dispatch, lifecycle/publication capability design, terminal schema or runtime boundary:

1. r5's named helper-no-trace test supplies an empty artifact list. `_validate_artifact_lock()`
   rejects that input before the runner accesses `helper.PhaseTrace`, so the passing test is evidence
   only for the earlier artifact-lock gate. r6 must supply the exact seven locked artifact identities
   and total bytes, prove the `PhaseTrace` access is reached, and assert the resulting terminal route,
   cleanup/proof state and output behavior without relying on an earlier failure.
2. r5 tests the `unexpected-main-result` enum and pair mapping, but never makes `run()` return an
   unexpected value through `main()`. r6 must exercise that branch directly and assert exact exit
   code `2` and absence of candidate/legacy output.

These are test-evidence corrections. They do not justify weakening a gate or changing runner
behavior to make a test pass. r6 remains candidate-private and cannot classify the consumed
historical `exit code 2 + no record` invocation.

## Applicable authoritative inputs

Applicable authority remains the accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md`, narrowed by accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md`. The r5 ownership and
capability design is the immutable rejected technical predecessor for this correction, not an
accepted platform input. The accepted no-record assessment, F3B1 successor r4 helper, F3A artifact
lock, transfer-diagnostic r4 runner/lock and r24 accepted package/verifier/trusted tuple remain
read-only. `AGENTS.md`, `STATUS.md`, `plans/README.md` and this plan govern Repository
ProjectControl.

## Scope, non-goals, and ownership

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, `STATUS.md`, and r5 plan status text. After an exact
plan review=`0/0/0`, one r6 technical writer may own exactly these seven new paths:

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r6/tests/test_verify_no_record_diagnostic_unit.py`

Do not modify r1-r5, accepted helper/runner/locks, F3A, r24, legacy records or observations. Do not
add a dependency/adapter, access network/artifacts, retry acquisition, start service/worker/workflow,
run T2/T3, publish a runtime record, form observation/disposition/report, or dispatch F3B3.

## Required correction matrix

The r6 suite must preserve the complete applicable r5 matrix and add or correct exactly:

1. A valid locked-artifact document with all seven exact ids, exact order and `80194803` total bytes
   must pass `_validate_artifact_lock()` before the no-trace condition. Instrumentation must prove
   `PhaseTrace` access occurs exactly at the intended boundary. Because that access follows owned
   workspace creation while the in-memory stage is still `preflight`, a model run with successful
   cleanup, signal handoff and stable listener/global proof must return
   `terminal-envelope-published`; the exact envelope terminal must be `preflight` / `preflight-error`
   with candidate-private visibility and the legacy output must remain absent. The test must also
   assert the verifier/publication path it relies on and remove its model marker. A malformed/empty
   lock, capability-unavailable gate, stale static hash, failed cleanup/proof or other earlier failure
   invalidates this evidence.
2. `main()` must be called with a complete valid argument vector while `run()` returns a value
   outside `successful-acquisition-no-output` and `terminal-envelope-published`. The test must assert
   exit `2`, exact `run()` invocation and candidate/legacy output absence. Testing only enum/pair
   constants is insufficient.
3. Source/test assertions must state which gate was reached. Test names cannot claim a later branch
   if an earlier gate supplies the observed failure.

The test-only filesystem model remains runner-protocol evidence only. It is not Darwin support,
primitive conformance or identity/atomicity proof.

## Validation and staged gates

1. Confirm current branch/HEAD, clean three trees, exact rejected r5 manifest/review verdict,
   protected inputs and the seven-path r6 ownership boundary.
2. Independent exact plan review returned `0 blocker / 0 major / 0 minor`. Commit the ProjectControl
   change only with repository-owner authorization and reconfirm clean three trees before creating
   the r6 namespace.
3. Create exactly seven r6 static files, preserve all r5 tests, correct the two cases above, then run
   the complete offline suite, verifier CLI, in-memory compilation, exact-tree/current/no-Git,
   UTF-8/LF, marker/legacy/bytecode/cache absence and `git diff --check`. Freeze exact count and seven
   SHA-256 values.
4. With separate repository-owner authorization, create an exact candidate Commit and obtain
   independent exact-Commit review=`0/0/0`. Any non-zero finding rejects r6 and requires another
   indexed successor.
5. Static acceptance would not authorize runtime. Any future invocation requires a separately
   indexed runtime plan, usable reviewed adapter, independent entrypoint trust root and new owner
   approval.

## Frozen static candidate result

Exactly seven r6 files are frozen. The complete offline suite passed `96/96`: `66/66` runner tests
and `30/30` verifier tests. The corrected no-trace test passes the exact seven-artifact lock,
instruments one `PhaseTrace` access, proves cleanup plus two listener/global proof calls, exercises
both verifier stages, checks the exact `preflight` / `preflight-error` envelope and removes its model
marker. The unexpected-result test drives a complete valid argument vector through `main()`, checks
the exact `run()` call and exit `2`, and proves candidate/legacy output absence.

Verifier CLI and the complete `96/96` suite passed both in the current tree and in a complete no-Git
copy. In-memory compilation, UTF-8/LF checks, exact seven-file enumeration,
marker/legacy/bytecode/cache absence and `git diff --check` also passed. The r6 runner differs from
r5 only in candidate namespace, frozen hash bindings and its revision comment; runner behavior is
unchanged. No runtime, network, artifact acquisition, service, worker, workflow, T2/T3, record,
observation, disposition, report or F3B3 action occurred.

| Static path | SHA-256 |
|---|---|
| `README.md` | `293f92ca2d73b0d8bc799a3a086f2593a24ad95f4aea1e9fa66c85a442143c1a` |
| `TERMINAL_REASON_CONTRACT.md` | `4e03a63c07143bb88882755301ef4ad8d580c478fa8270c6cf121c11ce57cf49` |
| `NO_RECORD_DIAGNOSTIC_LOCK.md` | `66e89e88f43d3a8a8b573249998443d565717ac134b26cf0911aa14b0aef431a` |
| `execute_no_record_diagnostic.py` | `ab80faa0e5a2f677c039314ef15673f4ffc10f07d4de366a9620c710dc264df1` |
| `verify_no_record_diagnostic_unit.py` | `51cef4d8733f22f64e4f9afcca574c2d8c9ae16c733d0bc8a6db22752b58cba1` |
| `tests/test_execute_no_record_diagnostic.py` | `b1b94f593af7b259addb01725fddf88b78b7a754a8cf8795ff448d2463f73c5a` |
| `tests/test_verify_no_record_diagnostic_unit.py` | `33b0fc1bbab84a00f1db200b9b4638a93f927c074250a160e1962480614900c9` |

A pre-Commit frozen-manifest audit returned `0 blocker / 1 major / 0 minor`. The candidate verifier
derives its candidate Digest map from the files currently present instead of comparing those bytes
with an independently frozen manifest. In a complete no-Git copy, changing only r6 `README.md` and
then running the absent-envelope verifier still returned success. The `96/96` suite therefore proves
only that the current tree is internally consistent; it does not prove that the candidate still has
the reviewed identity.

The Major rejects r6 before a candidate Commit. No r6 candidate Commit is authorized or created,
the seven technical files remain immutable, and only the indexed frozen-manifest-authority r7
successor may correct this finding. r6 is not accepted and authorizes no runtime.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra path, r5 modification, an earlier gate masking either target
case, changed runner behavior not required by an evidenced finding, verifier/Digest failure,
incomplete inherited matrix, external side effect or non-zero review. Preserve a reviewable diff.
Before a candidate Commit, rollback is limited to this plan's allowlist; after a shared Commit, use a
new indexed successor rather than rewriting history.

The default Darwin runtime still lacks a usable reviewed lifecycle/removal/publication adapter, so a
safe candidate fails closed before scratch or filesystem creation. Correcting two test-evidence gaps
does not make such an adapter exist, authorize runtime or explain the historical no-record result.
