# TF00 F3B2 transfer no-record caller launcher exclusive reaper and complete-matrix successor r15

## Status

`in_progress` as a distinct, owner-authorized Repository ProjectControl candidate. Its exact
four-file plan review is pending. This plan creates no r15 source, harness, bootstrap, manifest,
candidate, record or observation and authorizes no source/technical writer, Commit, compile,
import, invocation, runtime, acquisition or external operation.

The r14 ProjectControl candidate is immutable rejected review input. Its independent exact
four-file review returned `2 blocker / 0 major / 0 minor`. r15 does not edit r14 and does not
extend any authorization previously given to r14.

## Rejected r14 findings

The r14 review established two blockers:

1. r14 assumed that an unreaped direct child necessarily anchors its PID/PGID. An inherited
   `SIGCHLD` auto-reap disposition, a handler or a competing same-process `waitpid()` could instead
   reap the child before the planned TERM/KILL calls. A reused PGID could then receive a mutating
   signal intended for the old group.
2. r14 correctly said rejected r13 supplied no normative behavior, but then incorporated the r13
   matrix by reference. That matrix still required group absence before reap and therefore
   reintroduced the exact zombie/reap contradiction r14 intended to remove.

The reviewer otherwise found the r13 `2/3/1` accounting, manifest external-Digest/schema/role
binding order, review-gate/authorization order, r24/publication/no-record boundaries, required
plan sections, four-path ownership, index states and no-active-launcher statement consistent.
These are review facts, not acceptance of r14 or runtime evidence.

## Premise correction and bounded objective

An unreaped-child PGID anchor is safe only if the process that sends group signals has exclusive
reaping ownership and controls `SIGCHLD`. r15 therefore requires the task-local caller harness
itself to start as a fresh-exec dedicated supervisor before any worker spawn. The supervisor is
single-threaded, resets `SIGCHLD` to a
waitable default disposition, blocks asynchronous `SIGCHLD` delivery, proves explicit waitability
with a bounded sentinel child and is the sole parent/reaper of the later worker. The worker cannot
be waited for by the outer harness or another process. No supervisor code may poll or wait for the
worker before the fixed post-signal reap phase.

r15 also restates its complete static matrix in this document. Rejected r13/r14 matrix text is not
incorporated, inherited or required. r15 independently preserves the valid external source,
manifest, r24, reviewed-code, deadline, descriptor, redaction, publication and no-record controls.

The bounded objective remains a standard-library-only, externally authenticated reviewed-code
compliance and lifecycle boundary. It is not hostile same-UID confinement. r15 changes no r24,
F3A/F3B1/r4, terminal/publication/no-record or F3B2/F3B3 semantic.

## Applicable authority and preserved inputs

Read-only authority is root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main
plan, accepted r9/r10/r11 and reviewed r12 ProjectControl plans, the accepted publication-order
dispatch, accepted r24 package/trusted tuple, accepted F3A/F3B1/r4 inputs, and the exact r12
source+harness, r13-plan and r14-plan rejection reviews. Rejected plan/source bytes are
preservation and review inputs only and define no accepted behavior.

The immutable rejected source identities remain:

- r10/r9-path launcher SHA-256
  `0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`;
- r11 launcher SHA-256
  `fcb780d9c2eb22aa63e970fe6c3cc90e3243f802fd816b050487722316f7d463`; and
- r12 launcher SHA-256
  `05427351c7f7ce7191eb81e5b9242fd564da82ed815059de6d034c2357e57fe8`.

The rejected r12 task-local harness remains identified by SHA-256
`ebd5d615b045df3a635e850c38806eddb409af0d82a6c97e6f3b81bb12b4af13`. No rejected object may
be compiled, imported, invoked, copied or used as authority.

The accepted r24 tuple remains revision
`veronica-blueprint-kernel-v1-revision-0024`, Blueprint Digest
`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`, authority
`veronica-repository-owner`, record identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`, and record
Digest `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`.
The accepted verifier's `verify_candidate()` result followed by exact `parse_record()` binding is
the sole r24 acceptance authority.

## Scope, ownership and future namespace

The current ProjectControl writer owns exactly these four paths:

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_EXCLUSIVE_REAPER_COMPLETE_MATRIX_SUCCESSOR_R15.md`;
- `plans/README.md`;
- `STATUS.md`; and
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.

r13 and r14 plans are immutable and outside this writer boundary. No technical writer exists.
Only after exact r15 plan review=`0 blocker / 0 major / 0 minor` and a fresh, source-specific
repository-owner authorization may one writer create exactly:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r15_launcher.py`

The external caller/supervisor harness must remain under a fresh task-local `/private/tmp`
directory and never become a repository path. r10-r12 source, r9 bootstrap/manifest/candidate
paths, accepted helpers/locks, r24 and every record/observation remain read-only.

There is no accepted active launcher. Only a later exact r15 source+harness review=`0/0/0`,
separate owner acceptance of that pair and separately authorized handoff may make a future active
ten-path set consisting of the r15 launcher, r9 bootstrap, r9 manifest and the same seven r9
candidate files. Until that handoff, no rejected launcher or plan is active and the later nine r9
paths remain undispatched.

## Non-goals and prohibitions

- Do not modify or execute r14/r13/r12/r11/r10 rejected objects.
- Do not create r15 source/harness before exact plan review and fresh owner authorization.
- Do not create r9 bootstrap, manifest, seven-file candidate, tests, marker, record, observation,
  disposition, report or F3B3 input in this slice.
- Do not access network or artifacts, retry acquisition, bind sockets, start service/worker/
  workflow processes, run T2/T3, deploy, publish or perform external operations.
- Do not add a dependency, native adapter, proxy/interceptor, mutable self-Digest authority or
  hostile-code sandbox claim.
- Do not treat static review, SHA, a sentinel child, audit hook or process isolation as Darwin
  primitive conformance, historical attribution, Gate/Evidence or maturity.

## Normative successor and precedence

For a future accepted r15 handoff, this plan supersedes accepted r11 only for the launcher member,
dedicated-supervisor transport and worker reaping order. It supersedes accepted r9 only where r9
assigns manifest reading/member loading to a bootstrap reader callback. r10 remains historical
source-authoring ProjectControl. Rejected r12-r14 supply no normative requirement.

The accepted r9 external Digest, descriptor-relative traversal, exact inventory, r24 authority,
terminal/no-record and validation rules remain in force except for the explicit replacement order
below. The accepted publication-order successor remains unchanged: complete byte and source-
identity verification precedes one atomic no-replace last commit, with no postcommit obligation.

This document contains every r15 requirement needed for source review. A reviewer or writer must
not import a requirement or test obligation from any rejected plan to fill a gap.

## External caller and dedicated supervisor boundary

The task-local harness is fixed reviewed code launched as a fresh `-I -S` interpreter exec, not a
fork-only continuation of a possibly multithreaded process. That harness process is the dedicated
supervisor. Its external invoker supplies the already frozen r15 source Digest as a mandatory
input. The supervisor reads exact source bytes under the inherited
256 KiB total, 64 KiB maximum request, eight data reads plus one EOF probe, descriptor-relative
`O_NOFOLLOW | O_NONBLOCK`, regular/single-link and pre/post identity limits. It does not derive,
refresh or pair that expected Digest from source bytes under test.

Source authentication is the only pre-entry repository read. The supervisor retains one immutable
authenticated source byte object and does not compile it yet. It then starts the one bounded entry,
captures the clock, validates review gates/owner authorization and completes the SIGCHLD/sentinel
preflight. Only after those steps may it compile exactly the retained r15 bytes and invoke the
source entry with the already fixed cutoffs and closed launch context. The source revalidates that
context before bootstrap/manifest/member access and may not derive a new deadline. The external
invoker never compiles r15 and, under ordinary POSIX parentage, is not the worker's parent and
cannot wait for it.

The supervisor contains a fixed, independently reviewed driver and, after fresh exec, begins with
one thread. Before sentinel or worker spawn, it must:

1. prove the fixed exec path created no additional thread and prohibit later thread creation;
2. reset `SIGCHLD` to `SIG_DFL`, clearing inherited ignore/auto-reap behavior and any inherited
   handler flags, then block `SIGCHLD` in the sole thread;
3. install no `SIGCHLD` handler and expose no wait/poll callable to r15/bootstrap/candidate code;
4. spawn one bounded sentinel child without a new shared worker PGID, let it exit, and explicitly
   reap its exact PID with `waitpid`; and
5. prove the sentinel was waitable exactly once, no `ECHILD`/foreign PID occurred, no child or
   descriptor remains and no other wait operation ran.

Any unsupported disposition reset, signal-mask operation, thread enumeration, sentinel result or
exclusive-ownership proof fails before worker spawn. The sentinel is capability preflight only;
it is not runtime, Darwin conformance or accepted evidence. Its process/descriptor/time use is
included in the single outer deadline and fixed resource budgets.

Only the supervisor may spawn the worker. POSIX parentage prevents the outer caller or an unrelated
process from reaping that worker; the single-thread/no-handler/no-exposed-wait rules prevent a
same-process competitor. The supervisor retains an immutable `reaper_owned` state from successful
worker creation until its one explicit reap phase. Any unexpected `ECHILD`, foreign PID, changed
`SIGCHLD` state, unblocked mask, added thread or earlier wait/poll operation changes the state to
`anchor-unknown`, forbids every later mutating PGID operation and fails closed.

Source compilation, entry validation and material authentication must not receive stale sentinel
credit. Immediately before worker spawn, the supervisor re-proves the single-thread state,
`SIGCHLD` disposition and blocked mask, absence of any handler/wait/poll call, and intact sentinel
ledger. Any drift stops before spawn.

## Absolute review-gate and authorization order

The bounded r15 entry accepts one closed immutable launch context, never mutable `actual` and
`expected` copies controlled by the same caller. Review gates are exactly, in order,
`project_control`, `previous_candidate`, `dispatch`, `technical_candidate`, each exact `0/0/0`.
Owner authorization is one separate exact-boolean field and must be `True`. Context keys and
cardinality are fixed.

After source authentication and before any supervisor-created process, the absolute order is:

1. call the closed monotonic boundary, validate total budget and derive every cutoff once;
2. boundedly validate context shape, unique keys and scalar limits;
3. validate all four ordered review gate names/values;
4. validate owner authorization;
5. validate accepted tuple and external role/path/media-kind/Digest schedule;
6. validate dedicated-supervisor/SIGCHLD preconditions and run the sentinel proof;
7. compile exactly the retained authenticated r15 source bytes, invoke its bounded entry and have
   that entry revalidate the unchanged cutoffs/context; and only then
8. encode bootstrap/manifest/member paths, open/pin their repository descriptors, read and
   authenticate the complete material set; only after that complete parent binding may it create
   the worker, which independently reauthenticates the bundle before any later compile or work.

Missing, duplicate, extra, reordered, empty, wrong-type, wrong-value or validation-exception cases
at steps 1-6 fix a sanitized first gate. Other than the already authenticated r15 source
descriptor/bytes, they create no worker or repository/temp object, read no bootstrap/manifest/
member, compile no object and produce no output. Sentinel-local cleanup must finish before r15
compile or any bootstrap/manifest/member repository access.

## Manifest authority and complete authentication order

The r15 source is deterministic, standard-library-only and self-contained. It embeds no source,
bootstrap, manifest, r24 or candidate Digest and discovers no authority through Git, rejected
bytes or mutable defaults. Top-level execution is limited to fixed imports, immutable constants
and definitions.

After gates and reaper preflight, the supervisor pins one repository root. Bootstrap and manifest
paths come from the external freeze context and cannot be selected by manifest data. The
supervisor must perform this order:

1. read exact bootstrap bytes descriptor-relatively and authenticate the unchanged external
   bootstrap Digest without compiling them;
2. read exact manifest bytes once and authenticate the unchanged external manifest Digest before
   decoding or parsing;
3. closed-schema parse those same bytes with exact UTF-8/LF/final-LF, object/key set, seven-member
   cardinality/order, unique role/path, relative path grammar, media-kind and lowercase SHA-256;
4. compare the entire parsed object with the externally frozen ordered
   `(role, relative-parts, media-kind, digest)` schedule. That external schedule alone fixes roles,
   paths and executable media; the manifest supplies no new authority;
5. only after complete manifest binding, inventory and read every named member through the same
   pinned descriptor namespace, checking pre/post regular/single-link identity plus manifest and
   unchanged external Digests; and
6. authenticate every externally declared r24/F3A/F3B1/r4 object and prove the complete material
   set is present exactly once before creating the worker or compiling bootstrap or any manifest-
   named member.

Manifest failure occurs before every named-member open/read. Member/material failure occurs before
every bootstrap/candidate-member compile. Early valid members earn no compile credit.

Only after the complete parent bundle passes may the supervisor create the worker. The worker
receives finite framed controls, exact bootstrap and manifest byte objects and immutable
ordered role/path/media-kind/Digest/byte tuples. Before any later compile, its fixed driver
authenticates every complete frame, authenticates and closed-schema parses the exact manifest,
matches the unchanged external schedule and verifies every byte object. Only after the entire
bundle passes may it compile externally designated executable roles from exact bytes. Data roles
remain bytes. There is no post-hook compile permit or mutable compile state.

The accepted r24 verifier role must run `verify_candidate()` followed by `parse_record()` and exact
tuple comparison before bootstrap, helper or runner entry. Bootstrap receives only immutable
built-in data plus a finite precompiled role/code tuple. It receives no Python callback, broker,
driver/module, descriptor/fd, path, environment, process, audit or wait/reap capability. It neither
reads/parses manifest nor requests material. Each admitted code object has one fixed exec
transition at most. Audit controls are installed only after all required compile operations and
deny later compile/import/open/enumeration/socket/subprocess/fork/exec/cwd/thread/signal/wait calls.

## Descriptor, deadline and worker-group lifecycle

Every descriptor has a generation-bearing ledger entry. Closure credit is recorded only after
`os.close()` succeeds. Close error becomes immutable `close-unknown`, stops all non-cleanup work
and later descriptor acquisition, receives no numeric-fd retry and cannot be hidden by reuse.
Popen wrappers, pipe ends and partial traversal are recorded immediately on acquisition.

One entry clock derives all source-transfer, gate, sentinel, work, TERM, KILL, reap and final
cutoffs. Every phase checks before and after work. No helper resets or extends a cutoff. Late
spawn/return/data/reap or cleanup cannot become success.

The worker is created as a new-session leader only after `reaper_owned` preflight. Its PID equals
its PGID and remains allocated until the supervisor's explicit wait. The sole allowed sequence is:

1. record worker PID immediately after spawn, use only the still-owned parent/child relationship to
   verify `getpgid(pid) == pid`, record that PGID and check the post-spawn cutoff without poll/wait.
   A missing/mismatched/uncertain PGID sets `anchor-unknown` and forbids a group signal;
2. while `reaper_owned` is true, close parent write ends and nonblockingly drain bounded output;
3. without any earlier poll/wait, send group TERM once by the TERM cutoff. If the call returns
   `ESRCH`, `EPERM` or uncertainty contrary to the anchor invariant, set `anchor-unknown`, suppress
   all later group signals and fail closed;
4. if TERM succeeded and the anchor invariant remains intact, send group KILL once by the KILL
   cutoff regardless of apparent worker liveness, terminal data or pipe EOF. Any KILL error or
   uncertainty sets `anchor-unknown`; no further group signal is allowed;
5. continue bounded drain, record missing EOF as residue, then enter the sole explicit worker-reap
   phase and use bounded nonblocking `waitpid` calls for that exact PID;
6. after successful exact-PID reap, clear `reaper_owned` and permanently forbid mutating PGID
   operations; and
7. run only a non-mutating post-reap group-existence probe. Only absent is clean. Present,
   permission-denied, reused or uncertain is residue and fail closed without signaling it.

The supervisor never claims pre-reap group absence: an exited zombie leader still anchors the
PGID. It never conditions TERM/KILL on `Popen.poll()`, direct-child liveness or EOF. An unexpected
pre-reap loss of wait ownership forbids signaling instead of guessing. A post-reap group may be a
surviving descendant or reused unrelated group; either way it is observed only and never mutated.

Cleanup attempts all still-safe descriptor, pipe, reap and temporary-object obligations.
`primary_gate` is immutable. Cleanup-only failure is publicly only `cleanup-error`. Raw exceptions
are discarded inside one redaction boundary; public failures have null `__context__`/`__cause__`
and no traceback, path, PID, PGID, fd, URL, query, body, credential or private-object output.

## Complete r15 static matrix

This matrix is complete for r15 and incorporates no rejected matrix by reference. Before any
invocation, every case must name the first gate, exact operation/read/frame counts, supervisor/
worker/reaper state, descriptor generations, pipe EOF and cleanup state. Generic exception or
final-state assertions earn no coverage credit.

### Source and supervisor authentication

- missing/malformed/stale/substituted source Digest; current-source mutation without expected-
  Digest change; attempted expected-Digest regeneration; source root/component replacement;
  missing/non-regular/symlink/multi-link/FIFO; oversized, short, growing or over-budget reads;
  pre/post identity drift; invalid UTF-8/LF; compile failure; and post-auth pathname replacement,
  proving only the exact authenticated received source object is compiled;
- supervisor startup partial header/body, truncation, trailing bytes, oversized frame, source byte
  flip, wrong Digest/length, early compile, output, timeout, exit and cleanup failure;
- source top-level side-effect absence, exact future r15 one-path allowlist and task-local-only
  harness identity.

### Gate and authorization prerequisites

- first-clock and budget failure; each review gate missing, duplicated, extra, reordered, empty,
  wrong type, wrong value or validation exception; owner authorization missing, duplicate, false,
  wrong type or validation exception; accepted tuple and role schedule missing/malformed/mismatch;
- every pairwise earlier/later case proving no sentinel, repository/temp open, material read,
  compile, worker spawn or output occurs before all prior gates succeed.

### Exclusive reaper and SIGCHLD

- inherited `SIG_IGN`, `SA_NOCLDWAIT`/auto-reap behavior, inherited handler, reset failure, mask
  failure, SIGCHLD unblocked, handler installed after reset, pre-existing/additional thread,
  competing wait/poll, sentinel `ECHILD`, foreign PID, double wait, sentinel timeout/cleanup
  failure, worker spawn attempted before sentinel proof, and signal/thread/wait-state drift after
  source compile or material authentication but before worker spawn;
- worker exits running, before TERM, after TERM, after KILL and as an unreaped zombie; descendant
  and duplicate-pipe holder survival; TERM ignored; TERM/KILL `ESRCH`/`EPERM`; forbidden
  poll/wait before signals; missing/mismatched/failed initial `getpgid(pid) == pid`; unexpected
  reaping/anchor loss; exact-PID mismatch; delayed/failed/duplicate reap; missing EOF; post-reap
  group absent, descendant-present, reused-present and permission-uncertain; and any attempted
  post-reap signal;
- proof that the external invoker cannot wait for the worker, worker/bootstrap receives no wait/signal/
  thread capability and supervisor performs the sole worker wait phase.

### Manifest, inventory and material bundle

- bootstrap/manifest missing, stale, substituted, wrong type/size/Digest, ancestor replacement,
  decode/parse before manifest Digest, malformed/duplicate/extra keys, role/path/order/media-kind/
  executability mismatch and external schedule mismatch;
- any manifest-named member open/read before complete manifest binding; exact five root plus two
  test-file inventory; extra/missing/symlink/special/cache/bytecode member; regular-to-FIFO or
  replacement race; nonblocking final open; pre/post fstat; read/EOF budgets; every intermediate
  and final close;
- partial/duplicate/reordered/unknown material roles, path or Digest substitution, partial bundle,
  compile before all material authentication in parent or worker, post-hook compile, duplicate/
  unknown code exec, bootstrap manifest read/parse/member request and callback/global/module/fd/
  path/process/audit/reaper recovery attempts.

### IPC, output and deadlines

- fixed parent/worker read/write budgets; partial header/body; zero/negative/overflow length;
  truncation/trailing bytes; early EOF/half-close; EPIPE/EINTR; saturation/backpressure; corrupt
  ack; payload bit flip; missing/duplicate/reordered permit; unknown/duplicate/post-close frame;
  worker exit before/during/after each frame;
- output before/during/after terminal, oversized or secret output, duplicate pipe holder, bounded
  concurrent drain and exact EOF proof;
- every source/gate/sentinel/work/TERM/KILL/reap/final cutoff, clock failure, huge integer/string/
  collection, non-finite float, checks immediately before/after spawn, no reset, no late success
  and cleanup after each expired cutoff.

### Authority, descriptors, redaction and final state

- exact r24 `verify_candidate()` three-value contract, declared Digest, ADR order and computed
  Blueprint Digest followed only then by `parse_record()` authority/record binding; missing/late/
  substituted verifier call or accepted tuple; exact F3A/F3B1/r4/helper/contract/lock bindings;
- root/member/source/pipe close error, fd-number reuse with new generation, partial Popen wrapper,
  close-unknown without retry/acquisition, first-gate preservation, cleanup-only promotion,
  unlink-before-rmdir and complete temp proof;
- clock/encode/decode/compile/interrupt/timeout/signal/wait/close failures containing secrets,
  asserting allowlisted code, null chains and no traceback/path/PID/PGID/fd/body output;
- accepted precommit exact-byte verifier twice, self-Digest, source descriptor/inode/byte binding,
  atomic no-replace last commit and no postcommit obligation; all uncertainty leaves marker and
  legacy record absent;
- immutable r14/r13/r12/r11/r10 identities, exact no-Git projection, UTF-8/LF/final-LF,
  bytecode/cache/marker/output absence and no network/acquisition/service/worker/workflow/T2/T3/
  F3B3 side effect.

Each negative case must prove an earlier failure receives no later gate credit. Matrix evidence is
task-local static/offline evidence and cannot become a runtime record or maturity claim.

## Validation and staged gates

1. Freeze and independently review the exact four r15 ProjectControl paths. Any non-zero finding
   rejects r15 and requires a distinct ProjectControl successor; reviewed bytes remain unchanged.
2. Only after exact plan review=`0/0/0` and fresh source-writer-specific owner authorization may
   the one r15 source and fresh task-local supervisor harness be authored. That step is static text
   only: no compile, import or invocation.
3. Freeze exact source+harness bytes and caller-supplied Digests; run only ASCII/UTF-8,
   LF/final-LF, size, exact-path, `git diff --check`, no-cache/bytecode/marker/residue and
   forbidden-side-effect static checks; obtain independent exact source+harness review=`0/0/0`.
4. Obtain separate owner acceptance of the exact pair. Only then may a separately authorized,
   bounded offline invocation run the supervisor, sentinel and synthetic worker/material matrix.
5. A source Commit, r9 technical handoff, compile/invoke, runtime, acquisition or external action
   each requires its own explicit authorization. Plan acceptance grants none.

## Stop conditions

Stop on input/scope/authority drift, r13/r14 mutation, non-zero review, caller-generated expected
Digest, gate/authorization ordering drift, inability to clear auto-reap or prove single-thread
exclusive reaping, sentinel uncertainty, wait/poll before group signals, signal after anchor loss
or reap, manifest parse before Digest, member read before complete manifest binding, compile before
complete material authentication, callback/global/module/fd/reaper exposure, unbounded work, late
success, process/pipe/descriptor/temp residue, raw exception leakage, output or external side
effect. Preserve the reviewable diff and fail closed.

## Rollback

Before a shared Commit, rollback is limited to the four r15 ProjectControl paths and requires
explicit owner direction; r13/r14 and rejected sources are not rollback targets. After a shared
Commit, correction uses a new indexed successor and separately authorized Commit, never amend or
history rewrite.

## Deviation

r15 deliberately replaces r9's bootstrap-owned manifest reader/callback and r11's incremental
broker-member compile order with a supervisor-owned finite authenticated material bundle. It also
adds a dedicated single-threaded supervisor, explicit `SIGCHLD` disposition/mask governance and
sentinel waitability proof before worker creation. These deviations are required to make manifest
authority complete before code loading and to prevent mutating a reused PGID. They do not change
r24, publication, no-record, F3A/F3B1/r4 or F3B2/F3B3 semantics.

## Remaining risks

- A standard-library Python supervisor does not confine malicious same-UID code. Unreviewed or
  adversarial plugins require a separate OS-isolation/dependency assessment.
- Clearing inherited `SIGCHLD` flags and proving single-thread state may be unavailable or
  insufficient on the locked platform. The future source must stop before worker spawn rather
  than weaken the proof or signal an uncertain PGID.
- If reaping ownership becomes uncertain after worker creation, r15 forbids further signals and
  may leave externally recoverable residue. This is safer than signaling a potentially reused
  group but cannot count as cleanup success.
- POSIX close errors leave descriptor state unknowable; `close-unknown` remains hard residue even
  if later probes look clean.
- Finite source transfer, sentinel, full material bundle and two-sided authentication add framing,
  memory, process and deadline pressure. All limits and cleanup reserves must be proved without
  expanding TF00 resource caps.
- Static `0/0/0` review would prove only this frozen reviewed-code plan. It would not prove Darwin
  conformance, runtime safety, historical attribution, F3B2 completion, TF00 acceptance or any
  higher maturity.
