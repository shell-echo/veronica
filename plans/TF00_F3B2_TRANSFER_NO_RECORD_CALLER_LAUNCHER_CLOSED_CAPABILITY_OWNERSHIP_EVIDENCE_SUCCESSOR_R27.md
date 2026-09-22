# TF00 F3B2 transfer no-record caller launcher closed capability, ownership and evidence successor r27

## Status

`in_progress` in the timeless `plan_review` phase defined below. The repository owner authorized
only static authoring of the four r27 ProjectControl paths and an independent exact plan review.
This authorization does not permit source/harness modification or creation, compilation, import,
execution, testing, staging, Commit, network access, acquisition, retry or F3B3.

The accepted r26 ProjectControl plan is the normative predecessor. Its later separately authorized
repository source and task-local harness were frozen and independently reviewed at exact identities;
that review returned `2 blocker / 4 major / 0 minor`. The frozen technical pair is immutable
rejected evidence. r27 neither repairs it in place nor derives authority from its bytes, harness,
implementation choices or review-time interpreter observations.

Any non-zero exact r27 plan verdict rejects this plan candidate and requires a distinct successor.
Only exact plan review=`0 blocker / 0 major / 0 minor` may close `plan_review`; it still grants no
later writer, test, Commit or runtime authority.

## Premise correction and bounded objective

The r26 source/harness review established six independent defects:

1. the in-process child exposed Python object-graph recovery and treated a CPython audit hook as a
   closed boundary even though descriptor, wait and signal capabilities lack complete audit events;
2. sentinel `waitpid()` failure or `ECHILD` left ownership true, permitting a later signal after PID
   ownership was no longer proved;
3. material roles were accepted as a superset, so unknown executable or data roles could cross the
   authenticated boundary;
4. a source-entry exception or invalid returned schema could exit bare `2` after source access
   without the required sanitized closed result and cleanup accounting;
5. TERM/KILL call counts described intended branches rather than actual syscall attempts, and one
   mandatory KILL cutoff state could not satisfy the outer validator; and
6. terminal publication absence consumed a boolean derived from an early inventory after the
   candidate directory capability had been closed, so later same-namespace change was unobserved.

r27 independently retains every non-conflicting accepted r26 requirement and replaces only the
child capability boundary, exact material closure, sentinel ownership-loss transition, post-source
result envelope, signal-call evidence and terminal inventory proof. Its objective is a future
distinct source/harness pair that fails closed without claiming hostile same-UID confinement:

- exact reviewed bytes, process separation and least descriptor inheritance are the authority and
  containment boundary;
- CPython audit events are supplemental detection only and never prove that an unaudited capability
  is absent;
- any capability not covered by a reliable event must be made harmless by process/descriptor
  topology or cause `preflight` / `preflight-error`, exit `2`, before supplied-code execution;
- ownership loss closes every mutation and wait right immediately;
- every evidence field describes an observed operation, not an intended operation; and
- success requires a fresh terminal proof over the still-pinned material/publication namespace.

r27 changes no accepted r24 tuple, F3A/F3B1/r4 input, terminal region/code set, atomic-last-commit
publication order, historical no-record meaning, F3B2 disposition or F3B3 authority.

## Frozen rejected review input

The rejected repository source remains exactly:

- path `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r26_launcher.py`;
- size `71537` bytes; and
- SHA-256 `ceb78718424a6d9664e3b4eb778dc2731214719fc26f9952c09221780c651619`.

The rejected task-local harness remains exactly:

- path `/private/tmp/veronica-r26-static.0OKrYi/r26_external_stdin_supervisor_harness.py`;
- size `52406` bytes; and
- SHA-256 `aa7a556b9e6b7bfd9fa8a82036245092e2a9fffa9bf1a3040d588ef247c3d4fe`.

The independently inspected executable tuple was CPython `3.14.7` at
`/Library/VeronicaRuntime/python-3.14.7-20260814/python/bin/python3.14`, device `16777232`, inode
`49696274`, mode `0100755`, owner `0`, size `18800624`, link count `1`, SHA-256
`c8a41706db062af069cf32b388a29eb2879b810d2d8dd4a5fd5bda3d163132ac`, Mach-O arm64, with
root-owned non-writable path ancestors. This tuple is review provenance for the rejected pair, not
a reusable trust root or a claim that its audit coverage is complete.

The formal findings were:

- **Blocker:** `safe_builtins` exposed `object`; already loaded `warnings` permitted recovery of
  `warnings.catch_warnings()._module.sys.modules['__main__']`, including `os`, `signal` and the
  result descriptor. The exact interpreter exposed audit events for selected open/kill/fork/exec
  operations but not a complete set for `os.read/write/close/dup/waitpid` or signal operations.
- **Blocker:** sentinel wait failure/`ECHILD` retained `owned=True`; final cleanup could signal a
  reused numeric PID after reap ownership became uncertain.
- **Major:** required material roles were checked by subset rather than exact equality, and added
  Python/data roles could be compiled or delivered.
- **Major:** source-entry exception or invalid schema returned bare exit `2` after source access,
  omitting the closed sanitized result.
- **Major:** TERM count advanced before the syscall while KILL cutoff omitted its count; the outer
  schema required a contradictory `(term_calls, kill_calls) == (1, 1)` state.
- **Major:** `publication_absent=True` was retained from early inventory and not re-proved at the
  terminal boundary through a live pinned namespace.

Prior reviews did not claim exhaustion. These findings are correction and preservation evidence
only; they do not make rejected bytes normative.

## Applicable authority and dependency classification

Read-only Repository authority is root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted
TF00 main plan, the accepted r26 ProjectControl plan, the accepted publication-order successor and
the accepted no-record technical dispatch. Accepted r9/r10/r11 ProjectControl plans, the accepted
r24 package/trusted tuple and accepted F3A/F3B1/r4 inputs remain applicable exactly as selected by
r26. The accepted r18 plan is an immutable normative ancestor only through the complete restatement
in r26; r27 does not import any rejected r19-r25 requirement.

The dependency classes are exact:

- r9, r10 and r11 are accepted historical ProjectControl plans;
- r18 and r26 are accepted ProjectControl predecessors, with r26 the current normative predecessor;
- r13-r17 and r19-r25 are immutable rejected ProjectControl plans;
- r10/r11 technical sources, r12 source/harness, r18 source/harness and r26 source/harness are
  immutable rejected technical artifacts; and
- no accepted ProjectControl plan implies that a corresponding source exists, is accepted or may
  execute.

The accepted r24 tuple remains revision `veronica-blueprint-kernel-v1-revision-0024`, Blueprint
Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`, authority
`veronica-repository-owner`, record identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`, and record
Digest `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`.
The accepted verifier's `verify_candidate()` followed by exact `parse_record()` binding remains the
sole r24 acceptance authority.

The accepted technical bindings remain the F3A artifact-lock Digest
`sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`, F3B1 r4 helper,
contract, runtime-lock and verifier Digests
`sha256:727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf`,
`sha256:5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88`,
`sha256:3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db` and
`sha256:cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760`, and transfer r4
runner/lock Digests `sha256:df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa` and
`sha256:597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5` with outer deadline
`1560`. The r24 verifier Digest remains
`sha256:04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d`.

Before any later source authoring, all applicable tracked inputs and the rejected r26 source/harness
identities must be rechecked. Drift, replacement, deletion or mutation stops the successor. The
task-local harness need not be retained after review; its identity is provenance only.

## Scope, ownership and timeless Repository phases

The current ProjectControl writer owns exactly:

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_CAPABILITY_OWNERSHIP_EVIDENCE_SUCCESSOR_R27.md`;
- `plans/README.md`;
- `STATUS.md`; and
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.

All source/harness paths, accepted inputs and prior plans are read-only. The Repository phase table
is exact and contains no relative future/already-created ambiguity:

| Phase | Exact writable delta | Complete-tree and external preservation | Required current status |
|---|---|---|---|
| `plan_review` | the four r27 ProjectControl paths only | tracked inputs and plans unchanged; rejected untracked r26 source and task-local harness match the frozen review identities while present | r26 accepted ProjectControl predecessor; r26 technical pair rejected; r27 `in_progress` |
| `candidate_commit` | the same four r27 ProjectControl paths only | identical tracked preservation; rejected technical evidence remains outside the Commit delta | r27 `in_progress` frozen ProjectControl candidate after exact plan review=`0/0/0` and separate owner Commit authorization |
| `accepted_closeout` | the same four r27 ProjectControl paths only | identical tracked preservation | r27 `accepted` only after candidate exact-Commit review=`0/0/0`, separate closeout authorization and closeout exact-Commit review=`0/0/0` |

An omitted, modified, renamed or extra writable path rejects the applicable phase. An untracked
rejected source is never silently added to a candidate Commit. Git history is temporary review
provenance only; current status, authority, findings and successor requirements remain complete in a
no-Git tree.

No r27 source or harness writer exists. Only after r27 ProjectControl acceptance and a fresh
source-writer authorization may one writer create exactly:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r27_launcher.py`

and one new regular harness below a fresh task-local `/private/tmp` directory. No rejected source or
harness is edited, renamed, imported, executed or copied into the r27 namespace.

## Non-goals and prohibitions

- Do not modify, relabel, compile, import, invoke or delete any rejected plan, source or harness.
- Do not create r27 source/harness, r9 bootstrap/manifest/candidate files, tests, marker, record,
  observation, disposition, report or F3B3 input in this ProjectControl slice.
- Do not stage or Commit without separate repository-owner authorization; Commit permission never
  authorizes push.
- Do not access network/artifacts, retry acquisition, bind sockets, start a service/worker/workflow,
  run T2/T3, deploy, publish or perform an external write.
- Do not claim that restricted builtins, an audit hook, exact Digests, a process group, a sentinel or
  reviewed Python code is a hostile-code sandbox.
- Do not accept unknown roles, infer syscall attempts from intended control flow, retain mutation
  authority after ownership loss, or consume stale namespace/publication evidence.
- Do not redefine Blueprint, Contract, platform Gate/Evidence, compatibility or maturity semantics.

## Normative precedence and prerequisite order

The accepted r26 ProjectControl plan remains normative except where r27 explicitly replaces child
capability containment, material-role equality, sentinel ownership loss, post-source result
closure, signal evidence and terminal inventory requirements. r27 fully states those replacements.

The future external caller retains r26's protected interpreter and exact external stdin-only
harness authentication. The harness retains gates-before-source, exact owner authorization,
accepted r24 verification, complete material authentication, exclusive reaper proof, one absolute
deadline, bounded attempt-all cleanup, exact first-gate preservation and atomic-last-commit
publication. Failure before source access emits no public result; failure after source access must
emit exactly one sanitized closed result unless the already-accounted output descriptor itself is
unavailable, in which case that descriptor contradiction is retained in the caller-side terminal
ledger and exit is `2`.

The absolute order is:

1. capture one monotonic boundary and derive all cutoffs once;
2. validate launch context, interpreter/harness binding, four exact `0/0/0` review gates and one
   exact owner authorization;
3. validate r24 and external material schedule identities without reading source/candidate bytes;
4. prove sole-thread SIGCHLD/exclusive-reaper prerequisites and fully close the sentinel lifecycle;
5. authenticate and retain exact r27 source bytes, validate encoding and compile only after a future
   compile-specific authorization;
6. authenticate the exact material role set and every byte/Digest binding before any supplied-code
   execution;
7. establish the parent/broker/executor descriptor and process topology below, then release supplied
   reviewed code only if every effect is either reliably audited or capability-contained;
8. derive terminal evidence from observed transitions and actual syscall attempts;
9. finish signal/child/descriptor cleanup, exact reap and post-reap probe in accepted order; and
10. re-prove the pinned namespace/final-name state at the terminal boundary before success or
    precommit publication work.

## Exact material authority

The accepted external schedule, authenticated manifest and received material must each contain the
same exact ordered role/path/media/Digest set. Set inclusion is insufficient. Before any compile or
delivery, the fixed harness and fixed child broker independently reject:

- any unknown, duplicate, missing, reordered or extra role;
- any role/path/media/Digest cross-binding or mutually wrong schedule/manifest pair;
- any executable bytes labeled as data or data labeled as executable; and
- any material tuple not present exactly once in all three authorities.

No unrecognized material is compiled, decoded beyond bounded structural validation or delivered to
the executor. The expected set is closed by fixed harness constants plus the authenticated external
schedule; candidate-controlled fields cannot extend it.

## Closed child capability boundary

Python object-graph restriction and audit coverage are not a sandbox. The future r27 harness must
use a fixed supervisor/broker boundary in which supplied reviewed code never owns an
authority-bearing parent descriptor or a trusted result channel:

- the supervisor authenticates all fixed and supplied bytes before process creation;
- a fixed broker, not supplied code, owns the sole write end of the trusted result pipe;
- before supplied-code release, the disposable executor closes that trusted write end and every
  supervisor/broker control, repository-root, publication, wait or signal-capability descriptor;
- the executor receives only its exact bounded input and one explicitly untrusted output channel;
- the broker treats every executor byte, EOF, close, duplicate frame and exit status as untrusted,
  applies bounded schema/size/order validation, and creates the trusted result only from its own
  independently observed lifecycle and validation ledger;
- no success field is accepted solely because the executor stated it; each success-bearing field
  must be independently bound to authenticated bytes or broker/supervisor observations; and
- the executor is reaped before the broker can finalize its trusted frame.

An audit hook may deny reliably covered open/import/socket/subprocess/fork/exec/kill events as
defense in depth. It cannot support a claim about `read`, `write`, `close`, `dup`, `wait`, signal or
any other operation without a verified event on the exact interpreter. Every unaudited operation
must be confined to executor-owned descriptors/process state so it can only self-sabotage or produce
untrusted bytes. If the fixed topology cannot make a reachable unaudited capability non-authoritative,
the boundary is unavailable and maps to `preflight` / `preflight-error`, exit `2`, before supplied
execution.

Exact reviewed-byte governance remains mandatory: alternate code, post-auth replacement or mutable
Digest input fails before compile. This is process-separated reviewed-code governance, not hostile
same-UID confinement.

## Sentinel and supervised ownership

Sentinel and supervised-child ownership use the same monotonic rule. Immediately after a successful
fork return, exact PID ownership is recorded before any fallible work. Any `waitpid()` result other
than the exact owned PID, including `ECHILD`, foreign PID, timeout after ownership contradiction or
unexpected wait error, atomically changes ownership to `ownership_unknown`, closes PID/group signal
latches and closes all later wait authority.

Once ownership is `ownership_unknown`, no signal, wait, poll-as-ownership-proof or cleanup mutation
may target that numeric PID/PGID. In particular, a `finally` block cannot retain a stale `owned`
boolean or signal the former PID. The result is hard cleanup residue, exit `2`, even if a later
non-mutating observation suggests absence. All independent safe descriptor/restoration obligations
are still attempted.

For a proved owned supervised child, r26's two-way anchor, PID-before-fallible-work, group-anchor,
mandatory TERM/KILL, exact reap and post-reap probe order remains in force. Group uncertainty never
removes a still-proved exact-PID reap right; reap uncertainty immediately removes every remaining
mutation/wait right.

## Post-source closed result envelope

After the harness first opens or reads r27 source, every terminal path passes through one bounded
top-level result finalizer. Source decode/compile/entry exceptions, `BaseException`, invalid return
type, missing/extra/reordered/wrong-type field and result-validation failure become the exact
sanitized `unknown` / `unknown` failure with exit `2`, while preserving any earlier primary and all
cleanup/descriptor/process contradictions.

A bare `return 2`, raw traceback, exception chain or unsanitized stderr after source access is
forbidden. The finalizer attempts every safe cleanup obligation before encoding exactly one closed
result. If result-pipe publication itself fails, the caller uses its independently maintained
source-access and cleanup ledger to classify failure; missing source result cannot become success or
erase a prior gate.

## Signal attempt evidence

Signal evidence distinguishes `not_due`, `cutoff_before_call`, `attempted_success`,
`attempted_esrch`, `attempted_eperm` and `attempted_other_error`. Call counts are observational:

- the count remains `0` if the cutoff expires before entry to the syscall;
- immediately before the actual `killpg` syscall, and only then, the matching count changes from
  `0` to `1` in one non-raising transition;
- no return outcome can be recorded unless its call count is `1`; and
- no latch permits a second call.

TERM success still requires one KILL attempt while anchor and exact-child ownership remain proved.
A KILL cutoff before syscall records `kill_calls=0`, `kill_outcome=cutoff_before_call`, hard
`signal_cleanup=kill_deadline_expired`, one matching cleanup gate and exit `2`. It is not a KILL
attempt or an anchor contradiction. TERM cutoff analogously records zero TERM calls, a distinct hard
deadline cleanup state, zero KILL calls and exit `2`. TERM/KILL syscall non-success retains the
accepted anchor-contradiction behavior. The outer schema validates every state/count/outcome tuple;
no required deadline branch is unrepresentable.

## Terminal namespace and publication proof

The material/candidate directory descriptor used for authenticated inventory remains pinned until
the terminal proof is complete. The early inventory is authorization to continue, not terminal
publication evidence. After child cleanup, exact reap, post-reap probe, descriptor cleanup outside
the retained proof capability and signal restoration, the supervisor performs one bounded final
descriptor-relative inventory and final-name check through the same pinned namespace.

Success requires that terminal proof to establish the exact expected material set, absence of
`NO_RECORD_TERMINAL_REASON.json`, `TRANSFER_FAILURE_RECORD.json`, bytecode/cache and all unknown
entries, plus unchanged directory identity. Any mismatch, replacement, inability to read, deadline
expiry or close uncertainty maps to
`record-construction-publication-rollback` / `publication-or-rollback-error`, exit `2`. Only after
the final check may a recordable failure enter the already accepted precommit byte-verification and
atomic no-replace publication sequence. The final move remains the last operation; there is no
postcommit recheck.

`publication_absent` is derived only from this terminal proof. It is never hardcoded or carried
forward from early inventory.

## Closed terminal and current-state matrix

The accepted nine region/code pairs, nullable first primary, ordered cleanup gates and empty
exit-zero primary allowlist remain unchanged. Only ordinary success with no primary, exact accepted
reviewed-code result, clean TERM plus exactly one KILL attempt, exact reap, absent post-reap group,
closed descriptors and fresh terminal namespace proof may exit `0`. Every uncertainty exits `2`.

Every current reader in `plan_review` must agree:

1. r9/r10/r11 are accepted historical ProjectControl plans;
2. r18 and r26 are accepted ProjectControl predecessors, with r26 normative for r27;
3. r13-r17 and r19-r25 are immutable rejected ProjectControl plans;
4. r10/r11/r12/r18/r26 technical sources or harnesses are rejected and none is active;
5. r27 is `in_progress` in `plan_review`, owns only four ProjectControl paths and has no source,
   harness, technical writer, test, Commit or runtime authorization; and
6. TF00 remains `in_progress`, F3B2 remains `blocked`, and retry/acquisition/F3B3 remain forbidden.

No-Git review must reproduce these facts from current tracked content without Commit history. The
untracked r26 source and task-local harness identities are review provenance, not required no-Git
tree members.

## Required future static matrix

All non-conflicting accepted r26 matrix obligations remain required. A future separately authorized
r27 source/harness review must additionally cover at least:

- every known Python object-graph recovery path, absence of the trusted result fd and all
  supervisor/broker authority fds in the executor, forged/partial/duplicate/oversized untrusted
  frames, executor self-close/dup/write/wait/signal behavior, audit-event presence/absence and
  fail-before-exec when an unaudited capability remains authoritative;
- exact material-set equality against every single/multiple extra role, extra data/executable role,
  missing/reordered/duplicate role, mutually wrong schedule/manifest and compile/delivery absence;
- sentinel and supervised `ECHILD`, foreign PID, wait error, double wait and PID reuse simulation,
  proving immediate `ownership_unknown` and zero later signal/wait calls;
- source decode/compile/entry `Exception`/`BaseException`, invalid schema and result-pipe failure,
  proving sanitized closed result or caller-side missing-result accounting after source access;
- TERM and KILL cutoff-before-call, actual success/`ESRCH`/`EPERM`/other error, exact call counts,
  latch closure, mandatory-KILL ordering and outer-schema acceptance/rejection of every tuple;
- early-clean/final-dirty and early-dirty/final-clean inventories, same-namespace marker/legacy/
  cache/extra creation or replacement, directory identity drift, terminal read failure and deadline;
- all nine region/code pairs, cross-pairs, nullable primary, cleanup-only and primary-plus-cleanup,
  exact exit mapping, first-gate retention and zero-output ordinary success; and
- exact Repository phase tuple, four-path ProjectControl delta, input/rejected-artifact identities,
  current/no-Git links, UTF-8/LF/final-LF, whitespace checks and total absence of runtime/network/
  acquisition/service/worker/workflow/T2/T3/F3B3 side effects.

Generic exception assertions or an earlier Digest failure earn no deeper boundary credit. Tests may
not regenerate expected frozen Digests from the mutable candidate under test.

## Validation and staged gates

1. **Closed:** branch `main`, HEAD `46145c338773e90beefc2e0444cd59a25475ccf4`, empty index and
   tracked working tree, the single untracked r26 source, current plans/status, accepted inputs and
   rejected exact identities were checked before writing. The execution baseline is task-local
   ProjectControl context only and is not a tracked authority input.
2. **In progress:** one writer changes exactly the four `plan_review` paths. Check exact names,
   links, state, UTF-8/LF/final-LF, whitespace, no-Git readability, rejected-byte preservation and
   forbidden source/output/side-effect absence without compiling or executing Python.
3. Freeze the exact four-path plan candidate and obtain independent exact plan review. Only
   `0 blocker / 0 major / 0 minor` closes this gate; any non-zero verdict rejects r27 and requires a
   distinct successor.
4. A later `candidate_commit` requires fresh repository-owner authorization. Recheck the same four
   staged paths, exact bytes, complete tree, links and no-Git state; do not add the rejected untracked
   r26 source and do not push.
5. The exact candidate Commit then requires independent exact-Commit review=`0/0/0`. Any finding
   rejects r27 and forbids closeout.
6. A later `accepted_closeout` edit and local Commit each require separate owner authorization and
   independent exact-Commit review=`0/0/0` before `accepted` is effective.
7. Only after accepted ProjectControl closeout and a fresh source-writer authorization may r27
   source and a fresh task-local harness be authored and statically frozen. Compilation, execution,
   tests, runtime, acquisition and external operations remain separate later authorizations.

## Stop conditions

Stop on authority/scope/input drift; a fifth writer path; r26 byte mutation; mixed phase/current
status; unresolved no-Git link; inferred Commit/runtime authority; non-zero review; material-set
extension; supplied code owning a trusted result or authority descriptor; reliance on audit for an
operation without a verified exact-interpreter event; mutation/wait after ownership loss; bare exit
after source access; result field not backed by observation; signal count without syscall entry;
unrepresentable cutoff state; stale publication absence; terminal inventory after publication;
unsafe or unbounded work; raw leakage; cache/bytecode/marker/record/observation/process/group/fd/temp
residue; or network/acquisition/service/worker/workflow/T2/T3/F3B3 side effect. Preserve the
reviewable four-path diff and fail closed.

## Rollback

Before a Commit, rollback is limited to removing the four uncommitted r27 ProjectControl changes
under explicit owner direction; rejected technical evidence is never a rollback target. Any later
authorized Commit remains local and is never amended or history-rewritten. A non-zero plan or
Commit review requires a separately indexed successor, not an in-place technical repair. No push is
authorized.

## Deviation

r27 preserves r26's exact external harness/source authentication, gates-before-source, complete
material binding, two-way anchor, orthogonal reap/signal rights, first-gate result model, mandatory
KILL, exact reap, terminal mapping and atomic-last-commit publication.

The intentional change is narrower and more conservative than r26's child claim. Audit hooks and
restricted builtins are no longer treated as a complete capability boundary. Exact reviewed code
runs, if ever authorized, only as a disposable executor whose unaudited operations have no trusted
descriptor or evidence authority; the fixed broker and supervisor own trusted lifecycle/result
evidence. If that topology cannot be proved on the locked interpreter, execution is unavailable and
fails preflight. r27 also makes role equality, ownership loss, post-source envelopes, syscall
evidence and terminal inventory explicit rather than inferred.

## Remaining risks

- r27 is ProjectControl text only. It proves no source, broker topology, Darwin behavior, executable
  caller, audit coverage, runtime safety, F3B2 attribution or maturity.
- Python process separation is not hostile same-UID confinement. Filesystem/network/process effects
  still require exact event review or stronger separately reviewed OS containment.
- A broker can validate schema and lifecycle observations but cannot infer semantic truth from an
  executor assertion; every success-bearing semantic therefore needs exact reviewed-byte authority
  and an independent verifier/observation binding.
- Ownership loss may leave an unsignalable live process. Avoiding PID-reuse mutation is safer but
  preserves hard residue and can never earn success.
- Retaining a pinned directory through terminal proof lengthens descriptor lifetime and expands the
  close/deadline matrix.
- TERM/KILL cutoff evidence may show no syscall attempt; it is an honest failure, not cleanup credit.
- Prior reviews did not claim exhaustion. Future reviewers must inspect the complete accepted r26
  requirement set plus every r27 replacement, not only the six known findings.
- The rejected task-local harness may disappear; its hash and verdict remain provenance, while the
  tracked r27 plan remains sufficient to understand current status and successor requirements.
