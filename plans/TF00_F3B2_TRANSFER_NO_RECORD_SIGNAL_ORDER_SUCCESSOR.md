# F3B2 transfer no-record successor r2

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_norecord_r1` candidate. Its independent candidate audit found an
unsafe signal handoff and additional fail-closed/ownership gaps in the same terminal-reason
runner: the control-signal mask is established after caller-handler restoration; the candidate
verifier is loaded without a fixed Digest; descriptor-close errors are swallowed; an early
`KeyboardInterrupt` is not explicitly mapped to exit code `2`; lifecycle-directory creation can
leave a partial root; the caller parent is not pinned before creation; and an already-enumerated
directory entry can be replaced before recursive removal. The r1 namespace and all accepted
inputs remain immutable. This plan does not authorize network access, acquisition, retry, service
execution, record publication, or F3B3.

The independent exact plan review completed on 2026-08-31 with `0 blocker / 0 major / 0 minor`.
The seven static files were created and offline validation completed, but the immutable candidate
audit found publication rollback and cleanup-residue gaps plus incomplete inherited matrix
evidence. This candidate is rejected history; no in-place repair or runtime is allowed.

## Candidate validation state

The r2 namespace contains exactly the seven static files and no generated envelope or legacy
failure record. Thirty-seven offline unit tests pass; the explicit verifier CLI with
`--envelope absent`, in-memory compilation, exact-tree/no-Git path checks, marker/residue checks,
and `git diff --check` pass. No network, acquisition, service, worker, workflow, observation,
disposition, or report was started. The candidate audit found that publication rollback after the
outer deadline, final unmask rollback, and descriptor-close/tree-cleanup handoff can leave residue;
the inherited dispatch matrix is also not fully evidenced. The r2 candidate remains rejected.

## Objective and bounded scope

Create a distinct `f3b2_transfer_diagnostic_norecord_r2` static candidate that closes exactly the
identified local control-flow, provenance, and ownership gaps while retaining r1's accepted
finite terminal enum, redacted envelope, r24/F3A/F3B1/r4 bindings, one `1560`-second deadline,
artifact order, legacy-record isolation, and `unobservable_fail_closed` partition.

The r2 runner must:

1. Establish the control-signal mask before restoring caller handlers and keep it active through
   post-cleanup proof and every publication/rollback branch; restore the previous mask only after
   all those operations finish. The state machine is explicit: mask establishment succeeds before
   any handler restoration; a mask or handler failure leaves the mask in place, marks cleanup
   uncertain, and publishes nothing; a pending control signal observed while masked also marks the
   run unobservable; and a final unmask failure rolls back any marker while still masked, returns
   the fail-closed result, and never reports success. `signal.sigpending()` is required for both
   the pre-restore and pre-unmask checks; if it is unavailable or either check errors, the run is
   unobservable. Tests must prove there is no unmasked window, that masking spans proof/publication/
   rollback, and that pending-signal and unmask failures are fail-closed.
2. Pin the candidate verifier's exact source Digest in a fixed constant in the runner before
   loading it, and compare a fixed runner-side manifest for every other candidate static file
   before helper load, network, scratch acquisition, or artifact access. The canonical frozen
   manifest is the `Frozen candidate manifest` section of this plan; after the seven files are
   finalized, the ProjectControl writer records all seven values there and the technical verifier
   must recompute the same map. The runner-side constants are a checked copy of that manifest and
   any byte drift fails closed. This slice makes no runtime self-integrity claim for the entrypoint
   itself: static snapshot and plan-level manifest are the evidence, and any future invocation
   requires a separately indexed plan that supplies an independent trust root. No mutable
   verifier may bootstrap its own trust.
3. Treat any descriptor-close error as cleanup uncertainty. Preserve the descriptor state for
   fail-closed handling, close every descriptor in an outer handoff, and never publish when close
   success is not proven.
4. Map `KeyboardInterrupt` escaping the CLI invocation to exit code `2`; keep argument parsing,
   signal setup/partial rollback, and the pre-handler signal boundary in the offline matrix.
5. Create the owned lifecycle root through an already-open, identity-pinned caller-parent
   descriptor. If creation, mode setup, or identity capture fails after a directory is made,
   remove only that owned root under the same descriptor/deadline, or remain fail-closed with the
   residue explicitly unpublishable.
6. During recursive cleanup, capture each directory entry's non-following identity/type before
   opening it and compare the identity/type again before unlinking or descending. Any replacement,
   hard-link ambiguity, symlink, or close error stops cleanup and publication without touching a
   foreign tree.

No r1 behavior outside these corrections may change. The candidate remains candidate-private and
non-authoritative; it cannot retroactively classify the consumed r4 `exit code 2 + no record`
invocation.

## Applicable authoritative inputs

The source of truth for this successor is the accepted
`TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md` and its accepted no-record assessment. The
read-only implementation inputs are the immutable rejected r1 namespace and its lock/contract,
the accepted F3B1 successor r4 helper, F3A artifact lock, F3B2 transfer-diagnostic r4 runner and
lock, and accepted r24 package/verifier and trusted tuple. `AGENTS.md`, `STATUS.md`,
`plans/README.md`, and this plan govern Repository ProjectControl only; no external project or
Git history is an authority input.

## Frozen candidate manifest

The following seven keys are the only candidate identity inputs. Values are populated by the
ProjectControl writer after r2 files are finalized and before the immutable candidate review; a
missing value, a value not matching the static verifier, or any later drift stops the slice. The
generated `NO_RECORD_TERMINAL_REASON.json` marker is excluded.

| Candidate path | SHA-256 |
|---|---|
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/README.md` | `sha256:4f7ce16f83ee34f864e5ea7e7e3d9d28ec74bbd1480db58a50d0283a03d9b53a` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/TERMINAL_REASON_CONTRACT.md` | `sha256:21abc76a5a658845cb6ae414b727d2727b8d7b6c2cdd023addbb3239055080cf` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/NO_RECORD_DIAGNOSTIC_LOCK.md` | `sha256:d2e381e68bb92a0423f9dade591ae94b9475e0f6114dc3aa5bdd88e35f9820de` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/execute_no_record_diagnostic.py` | `sha256:2acbc7d6638d184cf7a1461db3a5c51a175de8f83bbb323f3d3ebf1376d2ad0b` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/verify_no_record_diagnostic_unit.py` | `sha256:9e724b4409366db3a383d7ea4e2041897753aa52480e95d1cd6191e8911605d0` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/tests/test_execute_no_record_diagnostic.py` | `sha256:65a1f9b42983269c7af9be91a2c3089a2d7d9287e2d39cf543fca619c4bc0ed5` |
| `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/tests/test_verify_no_record_diagnostic_unit.py` | `sha256:7e19bee6d6d56668dbde2d3189f82ada583b18a277715305eea8316309ec4704` |

Candidate freeze values were recorded on 2026-08-31 after the static checks below. Any change to
one of these bytes requires a new indexed successor; the r2 candidate is now immutable for review.

## Non-goals and protected inputs

- Do not modify, copy back into, execute, or repair `f3b2_transfer_diagnostic_norecord_r1/`, the
  immutable F3B1 helper, F3A lock, r4 runner/lock, r24 package, legacy F3B2 paths, observations,
  records, or accepted upstream inputs.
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

- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/README.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/TERMINAL_REASON_CONTRACT.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/NO_RECORD_DIAGNOSTIC_LOCK.md`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/verify_no_record_diagnostic_unit.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/tests/test_execute_no_record_diagnostic.py`
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r2/tests/test_verify_no_record_diagnostic_unit.py`

`NO_RECORD_TERMINAL_REASON.json` must be absent during review and is not a static allowlist path.
The r2 verifier must bind its own namespace and seven-file Digest map; r1 identity and Digests
must not be silently rebound.

## Staged gates and validation

1. Obtain an independent exact review of this plan at `0 blocker / 0 major / 0 minor`. A non-zero
   review stops this successor before candidate creation and requires another indexed successor.
2. Freeze the seven r2 files and add deterministic offline tests for every correction above,
   including mask ordering and duration, verifier Digest mismatch before helper load, descriptor
   close uncertainty, CLI `KeyboardInterrupt`, parent-fd creation/cleanup failure, and directory
   entry replacement. The inherited dispatch matrix is a hard acceptance condition and must be
   explicitly exercised: parser failure; signal installation/partial rollback and pre-handler
   SIGINT/SIGTERM boundary; every terminal region/code and `unknown`; recordable versus
   fail-closed outcomes; helper trace/no-trace acquisition; cleanup, deadline, emergency cleanup,
   descriptor closure, child reaping, parent ownership and residue; listener/global drift; atomic
   publication, ownership rollback, publication deadline, self-digest, missing/extra/duplicate/
   reordered fields; legacy-record isolation; raw exception/URL/header/body/secret/path/PID/socket
   redaction; all candidate/upstream/r24/F3A/r4 Digest mismatches; successful-run no-output; and
   current/no-Git exact-tree checks. Run the complete matrix offline, verifier CLI with
   `--envelope absent`, in-memory compilation, UTF-8/LF, secret/residue, path-allowlist,
   source-Digest, marker/legacy-record absence, and `git diff --check` checks. Record the exact
   final test count and all resulting Digests.
3. Obtain an independent exact review of the immutable r2 candidate at `0/0/0`. Any non-zero
   finding rejects it; do not repair it in place.
4. Static acceptance, if achieved, does not authorize acquisition or any candidate runtime. A
   future invocation would require a new indexed plan defining and reviewing an independent
   entrypoint trust root plus separate explicit owner authorization; the consumed r4 authorization
   remains exhausted and F3B2 remains blocked.

## Stop, rollback, and remaining risk

Stop on protected-input drift, extra paths, signal-mask uncertainty, deadline escape, descriptor
or parent ownership uncertainty, unsafe publication/rollback, failed verifier or Digest, residue,
network/process side effect, or any non-zero review. Preserve a reviewable diff. Before commit,
rollback is limited to the exact ProjectControl and r2 allowlists; after commit, corrections
require another indexed successor.

Even a successful r2 candidate can expose only a finite, candidate-private local terminal reason
for its own future invocation. It cannot identify the cause of the consumed no-record outcome;
unsafe branches remain `unobservable_fail_closed`.
