# TF00 F3B2 transfer no-record caller launcher lifecycle, result and child-boundary successor r19

## Status

`in_progress` as an exact four-path Repository ProjectControl plan candidate. The repository owner
authorized only static authoring of this plan plus `plans/README.md`, `STATUS.md` and the accepted
TF00 main plan, followed by independent exact plan review. No local Commit, source/harness edit,
compile, import, invocation, runtime, acquisition or external operation is authorized.

The accepted r18 ProjectControl plan remains immutable. Its later source and task-local harness
were separately frozen and statically reviewed as one exact pair. That review returned `3 blocker /
4 major / 0 minor`; the pair is therefore immutable rejected technical input. r19 does not repair,
execute or derive authority from those bytes.

## Premise correction and objective

r18 closed its ProjectControl current-state and Commit-tree findings but its implementation did not
preserve child identity, first-failure/result integrity, descriptor ownership or the child security
boundary required by that accepted plan. Static fail-closed behavior on locked Darwin was not the
finding: unavailable native-thread inventory and unavailable atomic publication may still stop a
future invocation. The failure was that other errors and cleanup uncertainty could mutate unrelated
processes, leave an owned child, lose the first gate or be reported as successful capability
unavailability.

r19 is a distinct ProjectControl successor. Its bounded objective is to define a source/harness
correction that:

1. records direct-child ownership before every fallible parent-side operation and never signals an
   unowned or potentially reused PID/PGID;
2. preserves one immutable primary gate while attempting every still-safe cleanup obligation;
3. makes terminal/result credit depend on exact gate and zero-residue state;
4. applies one generation-bearing descriptor discipline inside both harness and launcher;
5. makes the child independently validate the complete schedule, manifest and object bundle; and
6. replaces a partial audit deny list with a closed, stateful execution-permit boundary.

This remains a bounded feasibility successor, not an assertion that the locked Darwin platform has
the missing native-thread or atomic no-replace publication primitive. It changes no accepted r24,
F3A/F3B1/r4, terminal/publication/no-record or F3B2/F3B3 semantic.

## Rejected r18 source and harness

The rejected repository source is exactly:

- path `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r18_launcher.py`;
- size `52479` bytes; and
- SHA-256 `0d0fe062e130fda2503e262544751858db77c5b6385c5f3ba483833f1eb46f86`.

The rejected task-local harness had size `33344` bytes and SHA-256
`a691f5f1f8a2fdb4d9e2748559e106bfc0723222930baf67adcb981b7d034660`. It has no repository
authority and need not be retained at a stable pathname. The r18 review used an independently
frozen CPython `3.14.7` interpreter tuple whose executable SHA-256 was
`c8a41706db062af069cf32b388a29eb2879b810d2d8dd4a5fd5bda3d163132ac`. That tuple is review
provenance, not a reusable r19 trust root; any future r19 source review must freeze a fresh tuple.

The formal exact source+harness review established these findings and did not claim exhaustion:

### Blockers

1. **Sentinel ownership loss followed by numeric-PID signal.** After `waitpid` reported `ECHILD`,
   r18 cleanup still attempted `SIGKILL` against the old numeric PID. Reap ownership was already
   unknown, so PID reuse could target an unrelated process.
2. **Unrecorded post-fork child.** The r18 parent performed descriptor closes and nonblocking setup
   after `fork()` but before returning and recording the PID in lifecycle state. Failure in that
   interval left a created child with no signal/reap owner in caller cleanup.
3. **Failure-to-success result collapse.** The r18 launcher represented material, descriptor,
   cleanup and unexpected failures with the same `capability-unavailable` terminal. Its harness
   accepted the broad shape, ignored the primary gate/residue fields and returned exit `0`.

### Majors

1. Signal restoration and sentinel cleanup could replace the immutable first gate; restoration did
   not attempt handler and mask obligations independently.
2. Harness descriptor handling had no generation ledger or `close-unknown` state. A close failure
   could cause numeric-fd retry, lose a newly opened descriptor or skip remaining cleanup.
3. The child compared mutually supplied frames but did not independently closed-schema validate the
   complete manifest/object/material authority boundary.
4. The audit deny set omitted required enumeration, native-thread, signal and wait operation
   categories, so the promised post-compile capability boundary was not closed.

Any one finding rejects r18. No r18 source/harness line is a normative r19 input, and the finding
descriptions above exist only to define the correction obligations.

## Applicable authority and preserved inputs

Read-only Repository authority is root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted
TF00 main plan and the accepted r18 ProjectControl plan. The accepted r9/r10/r11 ProjectControl
plans, accepted publication-order dispatch, accepted r24 package/trusted tuple and accepted
F3A/F3B1/r4 inputs remain applicable exactly as selected by r18. Rejected r10-r12 source, r13-r17
plans, and r18 source/harness are preservation or review provenance only.

The accepted r24 tuple remains revision `veronica-blueprint-kernel-v1-revision-0024`, Blueprint
Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`, authority
`veronica-repository-owner`, record identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`, and record
Digest `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`.
The accepted verifier's `verify_candidate()` followed by exact `parse_record()` binding remains the
sole r24 acceptance authority.

Before any r19 source authoring, all applicable tracked inputs and the rejected r18 source identity
must be rechecked. Drift, replacement, deletion or mutation stops the successor. The task-local r18
harness is never copied into the repository or used to generate r19 expectations.

## Scope and ownership

The current ProjectControl writer owns exactly these four paths:

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_LIFECYCLE_RESULT_CHILD_BOUNDARY_SUCCESSOR_R19.md`;
- `plans/README.md`;
- `STATUS.md`; and
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.

The rejected r18 source is read-only outside the writer boundary. Its presence is required for the
current exact plan review, and a later owner-authorized ProjectControl candidate Commit must contain
exactly the four ProjectControl paths plus that byte-identical rejected source as a fifth
preservation path. Inclusion records rejection provenance only and grants no source authority or
execution permission. The r18 harness remains task-local and outside every repository allowlist.

No r19 source or harness writer exists. Only after accepted exact plan and exact-Commit reviews,
ProjectControl closeout and fresh owner authorization may one writer create exactly:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r19_launcher.py`

and one new regular harness file below a fresh task-local `/private/tmp` directory. The r18 source
and harness must never be edited, renamed, copied or used as code-generation input.

## Non-goals and prohibitions

- Do not edit, compile, import, invoke or delete the rejected r18 source or harness.
- Do not create r19 source/harness, r9 bootstrap/manifest/candidate files, tests, marker, record,
  observation, disposition, report or F3B3 input in this ProjectControl slice.
- Do not stage or commit without separate repository-owner authorization; Commit permission would
  not authorize push.
- Do not access network or artifacts, retry acquisition, bind sockets, start a service/worker/
  workflow, run T2/T3, deploy, publish or perform a production/external write.
- Do not weaken the accepted r18 prerequisite, authentication, material, deadline, publication or
  no-record rules to make the candidate executable.
- Do not treat static review, an interpreter SHA, a sentinel or process isolation as Darwin
  conformance, Gate/Evidence, F3B2 completion or higher maturity.

## Normative precedence

The accepted r18 ProjectControl plan remains normative except where this plan explicitly replaces
its sentinel/child ownership, descriptor lifecycle, result classification, child validation and
post-compile audit requirements. r19 does not inherit any requirement from rejected r18 bytes or
rejected r13-r17 plans.

The r18 absolute prerequisite order remains unchanged: one clock/cutoff derivation, context shape,
interpreter acknowledgement, four exact review gates, boolean owner authorization, accepted r24
tuple and schedules, exclusive-reaper/sentinel proof, source authentication/compile, complete
material authentication and only then supervised-child creation. No correction below may move
source access, compile, material access or child creation earlier.

## Sentinel ownership correction

The supervisor uses an explicit sentinel state with only `absent`, `pid_owned_signal_open`,
`pid_owned_signal_closed`, `reaped` and `ownership_unknown` values. In the parent branch, the exact
PID is assigned to `pid_owned_signal_open` immediately after `fork()` returns and before any clock,
descriptor, signal, wait or validation call.

While either `pid_owned` state applies, the unreaped direct-child relationship prevents PID reuse.
A bounded exact-PID termination attempt is permitted once only in `pid_owned_signal_open` and closes
the signal latch regardless of its outcome. Exact-PID wait/reap remains permitted in either owned
state. Successful exact-PID `waitpid` moves directly to `reaped` and permanently forbids later
signal/wait. `ECHILD`, foreign PID or evidence that the direct-child relationship was lost moves to
`ownership_unknown`; that state forbids every signal and wait against the numeric PID and permits no
cleanup-success credit. Cleanup may continue only obligations that cannot target a process identity.

The sentinel primary gate is immutable. Timeout, wait, kill, reap and cleanup results occupy
separate fixed fields. A cleanup failure never replaces the primary gate. Before r19 source open,
the only acceptable terminal sentinel state is `reaped` with no residue.

## Supervised-child lifecycle correction

The parent owns one lifecycle capsule passed into the child-creation primitive. Its states are:

1. `absent`;
2. `pid_owned_unanchored_signal_open`;
3. `pid_owned_unanchored_signal_closed`;
4. `group_anchored_reaper_owned`;
5. `anchor_unknown`;
6. `reaped`; and
7. `post_reap_residue`.

On the parent return from `fork()`, a non-raising assignment records the exact PID and changes the
capsule to `pid_owned_unanchored_signal_open` before any descriptor close, nonblocking operation,
deadline check, frame write or wrapper construction. Therefore every later failure reaches cleanup
with an owned direct child. While unanchored, cleanup may attempt exact-PID termination once, close
the signal latch regardless of outcome and boundedly wait/reap the exact PID. It never targets a
PGID.

The child performs `setsid()` and sends one bounded readiness frame through a pre-created private
pipe. Only after the parent authenticates that frame while still owning the unreaped PID may it
verify `getpgid(pid) == pid` and transition to `group_anchored_reaper_owned`. Missing, malformed,
duplicate or late readiness, child exit, `getpgid` mismatch/error or deadline expiry leaves the
capsule unanchored and invokes exact-PID cleanup. No group signal is permitted before the anchored
transition.

While group-anchored, accepted r18 TERM/KILL/drain/reap order applies. Unexpected `ECHILD`, foreign
PID, competing-reap evidence or changed SIGCHLD/thread state transitions once to `anchor_unknown`
and permanently forbids PID and PGID signals or waits. Exact-PID reap transitions to `reaped`; after
that only the accepted non-mutating group-existence probe is allowed. A present, reused,
permission-uncertain or otherwise non-absent group becomes `post_reap_residue`, never a signal target.

## Primary, cleanup and terminal integrity

Harness, launcher and child each maintain separate immutable fields:

- `primary_gate`: first non-cleanup failure, assigned once;
- `cleanup_gates`: bounded ordered outcomes for every attempted safe cleanup obligation;
- `residue`: closed process/descriptor/pipe/temp/publication state; and
- `terminal`: derived only after cleanup from the preceding fields.

Cleanup attempts every still-safe obligation independently. Restoring the original SIGCHLD handler
and restoring its mask are separate attempts, so failure of one does not skip the other. No
`finally`, close, restoration or redaction exception may replace `primary_gate`. Cleanup-only
failure uses exact public terminal `cleanup-error`; a primary failure remains the first public gate
while cleanup uncertainty is separately retained as residue.

`capability-unavailable` receives credit only when `primary_gate` is exactly one plan-allowlisted
platform capability gate, every cleanup outcome is clean, descriptor/process/pipe/temp residue is
zero, no marker/legacy record was published and the result schema is exact. Native-thread proof
failure before source access remains a sanitized non-zero supervisor failure. If the launcher
reaches the accepted publication capability check and that primitive is unavailable, it may return
`capability-unavailable` only after clean closure of all borrowed resources.

The outer harness closed-schema parses the complete result. It verifies version, terminal,
`primary_gate`, cleanup tuple, descriptor generations, close-unknown state, process lifecycle,
pipe EOF, temp absence and publication absence. Missing/extra/reordered/wrong-type fields, unknown
gate, any residue or disagreement is a non-zero sanitized failure. It must never infer success from
the terminal string alone. Unexpected source return and cleanup failure also exit non-zero.

## Descriptor generation and attempt-all cleanup

Every harness and launcher descriptor, including traversal components, interpreter/source files,
sentinel/readiness pipes and supervised-child pipes, is registered immediately as
`(generation, numeric_fd, role, state=open)`. A close earns `closed` only after `os.close()` returns
successfully. Close error changes that generation once to `close_unknown`, forbids numeric-fd retry
and all later acquisition, and can never be hidden by reuse.

After `close_unknown`, cleanup still attempts each already registered, distinct generation whose
numeric descriptor was not the uncertain target. Failure of one close does not skip later safe
descriptor, signal-restoration, process-reap or temp-removal obligations. The ledger never closes an
unregistered descriptor, never guesses whether an uncertain numeric fd remains open and never
reports zero residue while a generation is `open` or `close_unknown`.

Traversal helpers transfer ownership explicitly or close all retained generations in reverse
order. An exception after opening a new descriptor but before closing its predecessor leaves both
generations registered for attempt-all cleanup. There is no raw numeric-fd fallback outside the
ledger.

## Independent child validation

Before any child compile, the fixed child driver independently closed-schema validates:

- exact protocol and frame sequence/count/size;
- exact bootstrap and manifest roles, fixed paths and media kinds;
- exact seven-member candidate namespace, cardinality, order and layout;
- unique non-empty role/path pairs with complete relative path grammar;
- lowercase `sha256:<64 hex>` Digests and valid media kinds;
- the complete required r24/F3A/F3B1/r4 role set exactly once;
- exact r24 verifier/record paths and executable/data classifications; and
- a one-to-one match between the independently validated external schedule, authenticated manifest
  and every supplied object role/path/media/Digest/byte tuple.

The parent schedule cannot validate itself merely by appearing twice in one frame. The child parses
the manifest from authenticated manifest bytes, validates fixed structural constants embedded in
reviewed r19 code, validates the external schedule separately, then compares both and hashes every
object. Unknown, duplicate, missing, reordered or mismatched fields fail before all compile.

Only after complete child authentication may exact externally designated Python objects compile.
The accepted r24 verifier must run `verify_candidate()` and then `parse_record()` with exact tuple
comparison before bootstrap/helper/runner entry. Data media never compile.

## Closed post-compile audit boundary

All required source objects compile before the audit boundary. The driver then installs a
default-deny audit state machine rather than a partial prefix deny list. It admits only explicit,
single-use `exec` permits for the already authenticated code objects in fixed order and the minimal
non-capability events proven necessary for deterministic built-in computation. Every unlisted audit
event rejects.

The future source review must map each prohibited operation to the exact locked CPython audit event
and to capability removal from the child namespace. If any operation can perform the prohibited
effect without a reliable event and cannot be removed from reachable reviewed-code capability, the
child boundary is unavailable and stops before bootstrap/candidate execution; an incomplete hook
must never receive credit as confinement.

The boundary explicitly denies compile, import, open/path enumeration (`listdir`, `scandir` and
equivalents), socket, subprocess, fork, execve, cwd, environment, descriptor, native/Python thread,
signal, kill and wait/poll operations. It exposes no callable, module, global, frame, traceback,
driver object or mutable permit state through which bootstrap/candidate code can rearm a denied
operation. Each exact code object consumes one permit and cannot execute twice or after terminal.

## Required static matrix

The accepted r18 matrix remains required. r19 adds exact branch/state/call-count cases for every
new correction; generic exception or final-state assertions earn no credit.

### Sentinel and child identity

- sentinel `fork` failure; parent PID assignment; wait returns zero/exact/foreign/`ECHILD`; status
  mismatch; timeout before/after kill; reap failure; proof that `ECHILD`/foreign/unknown states make
  the signal count exactly zero;
- supervised fork at every boundary from parent return through PID record, pipe close,
  nonblocking setup, readiness frame, deadline and `getpgid`; every case proves the PID is already
  owned or no child exists;
- readiness missing/partial/duplicate/malformed/late; child exits before/after `setsid`; unanchored
  cleanup uses exact PID only; group signal count is zero until anchored;
- every lifecycle/signal-latch transition, forbidden transition/signal/wait attempt, and numeric
  PID/PGID reuse case after ownership loss or reap.

### Result and cleanup

- every primary gate crossed with clean cleanup, each individual cleanup failure and multiple
  cleanup failures, proving the first primary never changes and every safe obligation is attempted;
- handler-restore failure with mask restore attempted, mask failure with handler attempted,
  source/sentinel failure plus restoration failure and redaction/write failure;
- exact allowlisted capability gate plus clean zero-residue state as the only
  `capability-unavailable`/exit-zero case; material, schema, descriptor, child, deadline, unexpected
  return and cleanup errors all produce non-zero sanitized failure;
- malformed/missing/extra/reordered result fields; false zero residue; open/close-unknown descriptor;
  live/unknown child; missing EOF; temp/marker/legacy residue; terminal/primary disagreement.

### Descriptor lifecycle

- every harness/launcher open and close boundary, including failure after new acquisition but before
  predecessor close; exact generation list and reverse cleanup order;
- close success/error, fd reuse attempt, acquisition after close-unknown, repeated close and raw-fd
  fallback; no retry of the uncertain numeric fd and attempt-all for every other safe generation;
- partial traversal, interpreter/source read, pipe setup and wrapper construction with exact owned,
  closed and close-unknown states.

### Child schema and audit

- malformed frame/protocol; manifest namespace/cardinality/order/role/path/media/Digest errors;
  duplicate/missing/extra/reordered schedule or object; missing required material role; r24 path or
  media mismatch; comparison of two mutually wrong frames must reject against fixed constants;
- compile before complete child authentication; data-role compile; unknown/duplicate/post-terminal
  exec permit; r24 verifier/record order drift;
- every denied audit category, including `os.listdir`, `os.scandir`, `_thread`/threading, signal,
  kill, `waitpid`, poll, import/open/socket/subprocess/fork/exec/cwd/environment/fd access; callback,
  global, module, frame, traceback and mutable-permit recovery attempts;
- absent/mismatched locked-runtime audit event or reachable unaudited capability, proving rejection
  before bootstrap/candidate execution rather than a weakened deny claim.

### Repository and absence

- exact four-path ProjectControl diff plus byte-identical rejected r18 source preservation; omitted,
  modified, renamed or extra path rejection; no-Git links and current-successor assertions;
- immutable r18 source identity and rejected label; r18 harness Digest/size review provenance without
  repository copy or normative use; no r19 source/harness;
- UTF-8/LF/final-LF, `git diff --check`, cache/bytecode/marker/record/observation/output absence and no
  network/acquisition/service/worker/workflow/T2/T3/F3B3 side effect.

## Validation and staged gates

1. **Closed for authoring start:** current branch/HEAD, empty index, tracked tree, actual paths,
   accepted r18 plan, rejected exact r18 source/harness identities and `3/4/0` review were checked.
   The only pre-existing repository change was the byte-identical untracked rejected r18 source.
2. **In progress:** one writer authors exactly the four ProjectControl paths. Checks are limited to
   exact names/diff, links, current-state assertions, UTF-8/LF/final-LF, `git diff --check`, no-Git
   readability and forbidden-output/side-effect absence. No Python or technical object executes.
3. Freeze the exact four-path plan candidate and obtain an independent exact plan review. Any
   blocker, major or minor rejects r19 and requires a distinct successor; do not repair r19 in place.
4. Only after plan review=`0/0/0` may the owner separately authorize one exact five-path local
   ProjectControl candidate Commit: four ProjectControl paths plus the byte-identical rejected r18
   source. Recheck staged names, bytes, hashes, links, no-Git tree and rejected labels. Do not push.
5. Obtain independent exact-Commit review=`0/0/0`. Non-zero review rejects the candidate and requires
   a distinct successor. ProjectControl acceptance/closeout and any later local Commit each require
   separate owner authorization.
6. Only after accepted ProjectControl closeout and fresh source-authoring authorization may a new
   r19 source and task-local harness be authored. Freeze fresh interpreter/source/harness identities,
   run only authorized static checks and obtain independent exact source+harness review=`0/0/0`.
7. Compile/import/invocation, offline matrix execution, r9 handoff, runtime, acquisition, retry and
   external action each require a later explicit authorization. No earlier gate grants one.

## Stop conditions

Stop on input/scope/authority drift; modification, deletion, rename, compile, import or execution of
r18 source/harness; rejected-source Digest/size mismatch; r18 harness use as normative input;
missing/extra writer path; inconsistent current-successor statement; unresolved no-Git link;
non-zero plan or later review; inferred Commit/runtime authorization; child ownership not recorded
before fallible work; signal after PID/PGID ownership uncertainty; group signal before readiness and
anchor proof; cleanup replacing primary gate; skipped safe cleanup; terminal credit from string
alone; capability-unavailable with non-capability primary or any residue; descriptor acquisition or
numeric retry after close-unknown; child self-consistency accepted without fixed-schema validation;
partial audit deny boundary; unbounded work; raw error leakage; cache/bytecode/marker/record/
observation/process/pipe/temp residue; or any network/acquisition/service/worker/workflow/T2/T3/F3B3
side effect. Preserve the reviewable diff and fail closed.

## Rollback

No Commit is authorized in this slice. If the exact plan review is non-zero, preserve the four-path
diff as immutable rejected review input and create only a separately indexed successor after fresh
authorization. Once a future Commit exists, correction uses a new explicit Commit and never amend or
history rewrite. The rejected r18 source/harness are not rollback targets.

## Deviation

r19 does not change r18's externally authenticated stdin-only harness, gate-before-source,
exclusive-reaper, complete-material, deadline or atomic publication objectives. It replaces only
the unsafe implementation freedoms exposed by the r18 review: implicit sentinel ownership,
post-fork PID return as ownership transfer, terminal-string credit, exception-driven cleanup
precedence, untracked harness descriptors, mutually self-consistent child frames and an open-ended
audit deny list.

The replacement is stricter: explicit lifecycle capsules precede fallible work, ownership loss
forbids signals, primary and cleanup facts cannot overwrite each other, all descriptor generations
remain visible, the child validates fixed structure independently and post-compile audit authority is
closed by default. These are ProjectControl requirements only, not implemented facts.

## Remaining risks

- r19 currently exists only as ProjectControl text. It proves no source correctness, Darwin
  primitive, executable caller, runtime safety, F3B2 attribution or maturity.
- The exact r18 review did not claim exhaustion. A future r19 source review must evaluate the entire
  accepted r18+r19 requirement set, not only the seven known findings.
- Exact-PID cleanup is safe only while the direct child is unreaped and ownership is proven. Any
  `ECHILD` or competing-reap evidence intentionally trades cleanup ability for no unrelated-process
  mutation and remains hard residue.
- The readiness handshake adds a pipe, frames, deadlines and partial-setup cleanup cases. It cannot
  itself prove later group identity after reap.
- POSIX close error remains unknowable. Attempt-all cleanup improves attribution but cannot convert
  `close_unknown` into clean state.
- A default-deny Python audit hook is reviewed-code governance, not hostile same-UID confinement.
  Missing audit events or exposed mutable state must fail review rather than weaken the boundary.
- Locked Darwin may still lack acceptable native-thread inventory and atomic no-replace publication.
  Correct behavior may therefore remain bounded capability unavailability with no child or marker.
- Retaining rejected r18 source in a future ProjectControl Commit risks mistaken execution. Every
  index must keep its rejection label and no active launcher claim explicit.
- The r18 task-local harness is not retained in the repository. Its Digest and findings preserve
  review provenance, but no future task may treat an object at the old path as the reviewed bytes.
