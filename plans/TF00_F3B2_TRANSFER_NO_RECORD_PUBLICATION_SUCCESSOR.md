# TF00 F3B2 transfer no-record publication and coverage successor r3

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable
`f3b2_transfer_diagnostic_norecord_r2` candidate. Before its exact candidate review, an
independent technical audit found that publication rollback still obeys an already-expired
outer deadline: a marker can be linked and then remain when the guard or temporary cleanup
fails. The final signal-mask rollback has the same residue risk. The audit also found that a
first descriptor-close failure can abort tree cleanup even when a later close succeeds, and that
the r2 test count does not yet demonstrate the complete inherited offline matrix required by the
accepted dispatch. r2 is immutable rejected history; it must not be repaired in place or run.

The independent exact plan review completed on 2026-08-31 with `0 blocker / 0 major / 0 minor`.
The seven-file r3 candidate was then frozen. Sixty offline tests, verifier CLI with
`--envelope absent`, in-memory compilation, exact-tree/current/no-Git verification, marker/legacy
record/bytecode absence, and `git diff --check` pass. The immutable candidate exact review on
2026-09-01 returned `2 blocker / 2 major / 0 minor`: lifecycle setup rollback can delete a
replacement foreign directory; default Darwin publication can link a valid marker before learning
that identity-preserving removal is unavailable and then leave both marker and temporary residue;
a delivered signal can be missed between the last latch read and mask establishment; and the
60-test suite does not prove the complete inherited matrix. r3 is immutable rejected history. It
must not be repaired in place, executed, or used as an accepted input.

This successor does not authorize network access, acquisition, retry, service execution, record
publication, observation, disposition, report, or F3B3.

## Objective and bounded scope

Create a distinct `f3b2_transfer_diagnostic_norecord_r3` static candidate that retains every
accepted r2 signal, provenance, ownership, redaction, deadline, and terminal-enum boundary while
closing only the newly evidenced publication/cleanup and validation gaps:

1. Once an owned marker inode has been linked, rollback and temporary-file cleanup must use an
   ownership-pinned, finite cleanup handoff that does not silently stop because the parent
   diagnostic deadline has expired. It may not open a new timer, extend acquisition, or touch a
   foreign path. Every success, verification failure, pending-signal failure, unmask failure,
   exception, and deadline-crossing publication branch must either prove the marker and temporary
   inode are gone or remain `unobservable_fail_closed` with no publishable record. The original
   exit-2/no-record result remains unchanged.
2. A normal cleanup path that fails while closing an owned descriptor must preserve the pinned
   lifecycle state and perform a bounded second handoff after descriptor closure is retried. If
   all owned descriptors subsequently close, tree cleanup must still run against the same pinned
   parent/root identities. A persistent close or tree failure remains fail closed and may leave
   explicitly unpublishable residue; it must never publish an envelope or remove the caller
   parent. Recursive cleanup must never use an unpinned regular-file fallback: if an entry cannot
   be opened and identity-pinned, it remains untouched and cleanup fails closed. Because POSIX
   `stat` plus pathname `unlink/rmdir` is not an atomic compare-and-delete, the candidate must
   either use a platform primitive that preserves the pinned identity through removal or decline
   the removal and retain residue. A repeated identity/type check is still required immediately
   before any supported removal, and replacement-injection tests must prove that an unprovable
   foreign entry is preserved rather than deleted.
3. Expand deterministic offline tests to demonstrate the complete matrix inherited from the
   accepted technical dispatch: parser and pre-`try/finally` signal boundaries; handler success,
   partial rollback, and pending signals; every region/code and `unknown` outcome; helper
   trace/no-trace; cleanup, deadline, emergency, child-reap, descriptor, parent-identity and
   residue paths; listener/global drift; publication ownership, deadline, rollback, self-digest,
   missing/extra/duplicate/reordered fields; legacy-record isolation; complete redaction; every
   candidate/upstream/F3A/r24 digest and binding mismatch; resource/deadline overflow; UTF-8/LF,
   exact-tree/no-Git, and persistent-residue checks. Tests remain offline and synthetic.

No r2 behavior outside these corrections may change. The candidate remains candidate-private and
non-authoritative and cannot retroactively classify the consumed r4 `exit code 2 + no record`
invocation.

## Frozen candidate manifest

The following values were recorded on 2026-09-01 after the complete static validation. These are
the only seven candidate identity inputs; the generated marker is excluded. Any byte drift stops
the review and requires a new indexed successor.

| Candidate path | SHA-256 |
|---|---|
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/README.md` | `sha256:423ab57ffbc3605f83f4e56a371b38a6e9f95f55ed1028bf6d1ee1489e776f73` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/TERMINAL_REASON_CONTRACT.md` | `sha256:21abc76a5a658845cb6ae414b727d2727b8d7b6c2cdd023addbb3239055080cf` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/NO_RECORD_DIAGNOSTIC_LOCK.md` | `sha256:3886d94a239d765d91f711b8ea6b70ee914f24fe91a2720915e44bfea59935ff` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/execute_no_record_diagnostic.py` | `sha256:075e7accf5ecd280418b2aa82765feb5d0c2b4c86a9b1affc5713c8b68c21d1a` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/verify_no_record_diagnostic_unit.py` | `sha256:afc64b7526082c04d980a2f616a3f30498db598bd4ef5dd31c67221591375385` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/tests/test_execute_no_record_diagnostic.py` | `sha256:295245c254e9fde5bfe720d70baca28032c6022a1e51ae052fb3e6b1e09531b5` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/tests/test_verify_no_record_diagnostic_unit.py` | `sha256:da209646dd40798b6754298a2cca1caaa415a4e64a0c0b7bf4a6fd8cfd800eab` |

## Applicable authoritative inputs

The accepted source of truth is `TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md`; r2 is an
immutable rejected implementation input only. Other read-only inputs are the accepted no-record
assessment, accepted F3B1 successor r4 helper, F3A artifact lock, F3B2 transfer-diagnostic r4
runner/lock, and accepted r24 package/verifier and trusted tuple. `AGENTS.md`, `STATUS.md`,
`plans/README.md`, and this plan govern Repository ProjectControl only; no Git history or
external project is an authority input.

## Non-goals and protected inputs

- Do not modify, copy back into, execute, or repair r1 or r2, the accepted helper, F3A lock, r4
  runner/lock, r24 package, legacy F3B2 paths, observations, records, or accepted upstream input.
- Do not access the network, acquire artifacts, retry the consumed invocation, start a service,
  worker, workflow, T2/T3 run, observation, disposition, report, or F3B3 dispatch.
- Do not expose raw exception text, URL/query, headers, response data, credentials, paths, PIDs,
  sockets, timestamps, or host-specific tracing. Do not infer a remote, DNS, TLS, network,
  artifact, cleanup, or system cause from the consumed no-record outcome.

## Exact ownership and allowlists

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, and `STATUS.md`.

After this plan receives an independent exact `0 blocker / 0 major / 0 minor` review, the
technical writer may create exactly these seven static paths under the new namespace:

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3/tests/test_verify_no_record_diagnostic_unit.py`

`NO_RECORD_TERMINAL_REASON.json` must be absent during review. The r3 verifier must bind its own
namespace and frozen seven-file Digest map; r1/r2 identity and Digests must not be rebound.

## Staged gates and validation

1. Obtain independent exact review of this plan at `0 blocker / 0 major / 0 minor`. A non-zero
   review stops this successor before candidate creation and requires another indexed successor.
2. After plan approval, create and freeze the seven r3 files. The runner-side candidate manifest
   and verifier source Digest must match the final plan manifest before helper load, network,
   scratch acquisition, or artifact access. Run the complete offline matrix named in Objective 3,
   plus verifier CLI with `--envelope absent`, in-memory compilation, UTF-8/LF, secret/residue,
   exact-path/no-Git and `git diff --check` checks. Record the exact final test count and all
   seven SHA-256 values. Marker and legacy failure record must remain absent.
3. The independent exact review of the immutable r3 candidate returned `2 blocker / 2 major / 0
   minor`. r3 is rejected and a new indexed successor is required; no in-place repair is allowed.
4. Static acceptance, if achieved, does not authorize acquisition or runtime. A future invocation
   would require a separately indexed plan with an independent entrypoint trust root and separate
   owner authorization. The consumed r4 authorization remains exhausted; F3B2 stays blocked.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, extra paths, signal-mask uncertainty, deadline escape, descriptor
or parent ownership uncertainty, marker/temp residue, unsafe publication/rollback, failed verifier
or Digest, network/process side effect, incomplete matrix evidence, or any non-zero review.
Preserve a reviewable diff. Before commit, rollback is limited to this plan's ProjectControl
allowlist; after commit, any correction requires another indexed successor.

Even a successful r3 candidate can expose only a finite, candidate-private local terminal reason
for its own future invocation. It cannot identify the cause of the consumed no-record outcome;
unsafe branches remain `unobservable_fail_closed`.
