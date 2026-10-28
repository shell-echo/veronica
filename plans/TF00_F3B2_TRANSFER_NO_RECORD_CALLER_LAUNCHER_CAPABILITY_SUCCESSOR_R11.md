# TF00 F3B2 transfer no-record caller launcher capability successor r11

## Status

`accepted` as a Repository ProjectControl plan. The first exact plan reviews returned
`2 blocker / 3 major / 1 minor` and `2 blocker / 4 major / 0 minor`; both corrected exact plan
re-reviews returned `0 blocker / 0 major / 0 minor`. Owner-authorized local plan Commit
`6867a99c5bd3a047f23f9561a29266c4e9723879` passed independent exact-Commit review=`0 blocker / 0 major / 0 minor`.
This acceptance covers ProjectControl planning and closeout only. It authorizes no source writer,
technical writer, source Commit, runtime, network, artifact acquisition, retry, observation,
disposition, report or F3B3.

The r10 ProjectControl plan remains accepted as the plan that authorized its bounded source-authoring
step. Its frozen source result did not pass review and is not an accepted r9 input. The r9 plan remains
the authority for the later bootstrap, manifest, candidate, r24 and publication boundaries; the exact
launcher-path and same-object handoff provisions are superseded only by the explicit r11 bindings below.

## Plan review status

The first frozen four-file reviews agreed that the source lifecycle ran its compiling matrix before
the external Digest freeze/owner acceptance, and that an ordinary same-user child did not create the
claimed exclusive filesystem capability. They also identified the unbound parent-to-child byte copy,
missing deadline cleanup reserve/process-tree rules, ambiguous replacement of the r9 launcher path,
incomplete pipe/output matrix, and an omitted r11 row in the `STATUS.md` current-slice table.

This correction moves source and harness freeze, independent Digest verification, caller-harness
review and owner acceptance before any r11 compilation; normatively replaces exactly one member of
the r9 active ten-path set; treats the child only as descriptor/lifecycle isolation over authenticated
and reviewed code; reauthenticates the exact child-received bootstrap object; reserves deadline cleanup
cutoffs and a process group; and expands the IPC/output matrix. It also corrects both current-state
tables. Both corrected exact re-reviews returned `0 blocker / 0 major / 0 minor`. The owner-authorized
local plan Commit above passed exact-Commit review=`0 blocker / 0 major / 0 minor`; this closeout records
that ProjectControl delivery. A separate repository-owner authorization is still required before any
source writer, source Commit, technical handoff or runtime action.

## Frozen rejection input

The only r10 source target is
`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_launcher.py`, SHA-256
`0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`, `18250` bytes and
`564` lines. Two independent exact-source reviews returned, respectively,
`1 blocker / 3 major / 0 minor` and `0 blocker / 4 major / 0 minor`. They established this union of
findings:

1. the task-local harness computed a Digest from the same mutable source bytes and compiled them
   before calling the source's own authentication function, so the claimed external pre-load trust
   root was circular;
2. failures raised inside active exception handlers retained raw exceptions in `__context__`, and
   the tests did not inspect `__context__`, `__cause__` or formatted traceback;
3. a legal huge integer could raise raw `OverflowError` before deadline conversion was guarded;
4. bootstrap execution or callback work could exceed the absolute deadline and still return success;
5. the bootstrap received the raw borrowed repository-root descriptor and could close, rebind or
   duplicate it, while final cleanup could overwrite the first rejecting gate; and
6. string encoding and path normalization occurred before size, deadline and redaction guards, so
   adversarial input could cause unbounded work or a raw failure.

The frozen no-Git snapshot contained `237` files and no Git or Python cache data. Its reported
aggregate Digest is not evidence: the original aggregate framing was not retained and neither
reviewer could independently reproduce it. Exact r10 source path, bytes and SHA-256 above are the
only source identity for this rejection.

The r10 source stays byte-for-byte frozen and reviewable. It must not be edited, copied into the r11
path, staged as an accepted source, executed or used as a trust root. Any later Repository retention
of that rejected file requires a separate indexed closeout and repository-owner Commit authorization.

## Scope and ownership

The ProjectControl writer owns only this plan, `STATUS.md`, `plans/README.md` and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. The future r11 source writer, if separately
authorized after plan acceptance, owns exactly one new path:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r11_launcher.py`

That path must remain absent during this plan review. The r10 source and all r9 bootstrap, manifest
and seven candidate paths remain read-only or absent. ProjectControl, r11 source and future r9
technical writers are sequential ownership boundaries and may not write concurrently.

## Normative r9 path successor binding

For every future gate after r11 acceptance, this plan supersedes only the launcher member and related
absence wording in the accepted r9 plan. The active technical set remains exactly ten paths:

1. `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r11_launcher.py`;
2. `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_bootstrap.py`;
3. `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9.manifest.json`; and
4. the accepted r9 plan's same seven files below
   `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9/`.

The frozen rejected `...norecord_r9_launcher.py` is not an eleventh active technical member. It is a
separate preservation input whose exact SHA-256 must match in every current/full no-Git check and
which is omitted from the exact active-technical projection. Before an r11 source writer, the new
launcher and the other nine active paths must be absent while the rejected r10 identity remains
unchanged. Before a later r9 technical writer, the reviewed r11 launcher must be present and frozen,
the other nine active paths must be absent, and the rejected r10 identity must still match. After that
writer, exact-tree validation permits exactly the active ten plus the separately classified rejected
r10 preservation input. These successor rules replace r9 gate 1's now-stale requirement that all
paths bearing the r9 prefix be absent; every other r9 path, ownership and authority rule is unchanged.

## Applicable inputs and authority boundary

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main plan,
accepted r9 plan, accepted r10 plan, accepted publication-order successor, accepted r24 package and
trusted tuple, accepted F3A/F3B1/r4 inputs, and the r6-r10 rejected evidence and reviews. Rejected
source, Git objects, a candidate manifest, command output and a recomputed current-tree Digest are
never authority.

The external caller is the trust boundary. Before the first compile of r11 bytes, it must receive an
already frozen, owner-accepted `sha256:<64 lowercase hex>` value from the review context, safely read
the r11 source into one immutable byte object, compare that object with the unchanged expected Digest,
and compile/invoke only that authenticated object. The expected value may be computed and independently
verified by tools during the freeze step; the repository owner is not required to type or calculate a
SHA. The harness and source may not generate, replace or refresh the expected value from the bytes under
test. Source authentication cannot be delegated to code that has already been compiled from those bytes.

The accepted r9 semantics still require the later bootstrap and candidate chain to consume exact
externally frozen values and compile the exact object authenticated inside each execution boundary.
Cross-process transfer cannot preserve Python object identity, so r11 replaces only that mechanical
detail with child-side authentication of the complete received object against the same unchanged
external Digest before compiling that object. This plan neither creates that chain nor changes r24,
F3A/F3B1/r4, terminal, publication or no-record meaning.

## Candidate approach comparison

- A same-process raw root descriptor is excluded: a bootstrap defect or callback can close, rebind,
  duplicate or transfer it, and the launcher cannot preserve independent lifetime/error ownership.
- A same-process Python wrapper is excluded because it shares descriptor mutation, exception, signal
  and non-returning callback state with the launcher; it provides no enforceable child cutoff or
  independent kill/reap boundary. Neither a wrapper nor a child is treated as an OS filesystem sandbox.
- An authentication function inside the launcher is excluded as the initial trust root because it
  necessarily runs after the launcher's first compilation.
- The selected candidate direction uses standard-library process isolation only for descriptor and
  lifecycle ownership: the authenticated launcher remains in the parent, retains the pinned repository
  descriptor, and runs the authenticated bootstrap in a supervised new-session child with
  `close_fds=True` except for enumerated protocol pipes. The child receives no repository, source,
  bootstrap or candidate descriptor, root path or absolute path; only reviewed relative components may
  appear in broker frames. A minimal framed pipe broker exposes allowlisted descriptor-relative read
  operations; the parent validates requests and reads through its pinned namespace. No socket is bound
  and no package is added.

Process isolation adds protocol, child-lifecycle and cleanup complexity, but it is the smallest current
candidate that can preserve parent descriptor ownership and let the parent supervise a non-returning
bootstrap. It does not remove same-user ambient filesystem permission. The child therefore runs with an
empty task-local working directory, an explicit empty/minimal environment, isolated/no-site Python mode,
no repository value in arguments/environment/`sys.path`, and a pre-bootstrap audit hook that rejects file,
directory, import, socket, subprocess, fork/exec and cwd changes outside the enumerated pipe protocol.
Those controls detect defects in exact authenticated and independently reviewed code; they are not a
sandbox against malicious same-UID Python. If r9 review requires hostile-code filesystem confinement,
the standard-library candidate is infeasible and work stops for a separately indexed OS-isolation/
dependency assessment. It must not silently claim or implement stronger confinement.

## Required successor source contract

The future r11 launcher must be deterministic, standard-library-only and self-contained. It must not
embed its own Digest or discover authority through Git, r10 bytes, candidate files or a mutable default.
Top-level source execution is limited to fixed standard-library imports, immutable constants and type/
function definitions; it performs no filesystem, process, signal, network, environment or runtime access.
Its public entry captures one monotonic start and derives one absolute deadline as its first executable
operation. It derives all cutoffs from that deadline once: child work stops and TERM is sent to the
new-session process group at `deadline - 3 seconds`; TERM grace ends and KILL is sent if needed at
`deadline - 2 seconds`; direct-child nonblocking reap and process-group/pipe EOF proof finish by
`deadline - 1 second`; and final descriptor closure/residue proof uses the final second. A total budget
of `3` seconds or less rejects before child creation. No phase or cleanup receives a new deadline.
Success requires the child and process group to finish, all pipes/descriptors to close, and residue proof
to pass before the work cutoff. A non-returning or late child is rejected, the entire new-session process
group is escalated TERM then KILL, and direct-child reap uses bounded `waitpid(WNOHANG)` polling through
the absolute deadline. Failure to prove reap/group/pipe closure by the deadline is a stop-condition
residue, never success or accepted evidence.

Untrusted values are checked with type-exact, constant-cardinality and allocation-safe gates before any
encoding, normalization, hashing, conversion, formatting or process creation. String character counts
are bounded before UTF-8 encoding, exact encoded sizes are then bounded, and raw paths are bounded and
grammatically rejected before normalization. Integers are range/bit-length checked before float
conversion; floats are checked for finiteness. The source freezes explicit limits for every string,
collection, read, frame, child message, descriptor and process operation.

The entire bounded entry has one redaction boundary. An underlying exception is caught only long enough
to select a closed sanitized code; the exception object is discarded before `LauncherError` is raised
outside the active handler. Published errors must have `__context__ is None`, `__cause__ is None`, a
closed code and a formatted traceback containing no raw exception, URL, query, credential, body, path,
PID, fd or private object. `KeyboardInterrupt`, `SystemExit`, timeout, decode, compile, child protocol,
broker and cleanup failures receive explicit closed mappings rather than escaping generically.

The parent owns and closes the root and every repository/member descriptor used by the reviewed
workflow. Neither child arguments, environment, working directory, inherited descriptors nor pipe
messages expose a repository fd, root path or absolute path. The only child fds are fixed stdin/stdout/
stderr sinks or capture pipes and enumerated broker pipe ends; all are included in the close ledger.
Broker requests use a fixed schema, exact operation enum, allowlisted bounded relative components,
monotonic request sequence and fixed byte limits. Unknown, repeated, reordered, oversized or post-close
requests reject. Child duplication
of a pipe does not duplicate repository capability; a duplicate holder is detected by EOF/process-group
proof and prevents acceptance. Ambient-path compliance remains an authenticated-code/audit invariant,
not a claim that `close_fds=True` revokes same-user filesystem permissions.

The child driver is a fixed literal within the externally authenticated r11 source and is included in
exact source review. Before bootstrap compile, the parent reads one bootstrap object descriptor-relatively
and compares it with the unchanged external bootstrap Digest. The child receives that expected Digest as
a bounded startup control value separate from the payload frame. The parent then sends only declared
length and exact bytes. The trusted child driver reads the complete frame into one immutable byte object
under fixed call/byte budgets, rejects trailing or incomplete data, computes SHA-256 over that exact
object, and compares it with the startup expected Digest. It sends a pre-compile ack binding protocol
version, length and computed Digest but does not compile. The parent compares the ack with its unchanged
external values and only then sends one bounded, one-use compile permit. Only after that permit may the
child compile the same received object without normalization, decode/re-encode or pathname reopen and
start member-broker requests. Missing, duplicate, early or reordered permit/compile behavior rejects.
Parent object identity is not claimed to survive IPC; this two-sided pre-compile authentication of the
exact child-received object is the normative r11 successor binding.

Every later broker response uses the same boundary: the child receives one bounded immutable response
object, verifies its exact length and SHA-256 against the already authenticated manifest plus unchanged
external freeze context, and parses/compiles only that verified object. The broker never asks the child
to trust a parent-side Python object identity. Manifest parsing uses the exact child-authenticated
manifest object; executable member compilation uses the exact corresponding child-authenticated member
object. Response truncation, substitution, replay, wrong request sequence or Digest disagreement rejects
before parse/compile and closes the broker.

The first rejecting gate is immutable once set. Cleanup attempts all owned closes and child termination/
reap obligations, but a cleanup error never overwrites an earlier gate. Cleanup failure may replace only
an otherwise successful outcome with the closed `cleanup-error` result. Descriptor and process ledgers
record exactly-once ownership without publishing raw identifiers.

The external caller's source read retains the r10 256 KiB total limit, 64 KiB maximum request, at most
eight data reads plus one-byte EOF probe, descriptor-relative `O_NOFOLLOW | O_NONBLOCK` final open,
pre/post `fstat` regular/single-link/identity checks and exact-byte compilation. These are bounded source
authentication rules, not a self-authentication method.

## Required offline matrix

The future source-authoring matrix must name the first rejecting gate, source read count, broker frame
count, parent/child descriptor ownership, child state and cleanup ledger for every case. Generic
exception-code assertions do not earn credit. It must independently cover:

- externally frozen source Digest missing, malformed, stale, substituted and mismatched; current-source
  mutation with the expected Digest unchanged must reject before compile, and mutation plus harness-local
  Digest regeneration must be structurally impossible;
- source root/component/ancestor replacement, missing/non-regular/symlink/multi-link/FIFO/oversized,
  short read, read-budget exhaustion, non-EOF probe, pre/post identity drift, invalid UTF-8/LF, compile
  failure and post-auth pathname replacement while proving the invoked bytes remain the authenticated object;
- entry/deadline first-operation order, minimum-budget rejection, exact work/TERM/KILL/reap cutoffs,
  child late/non-returning callback, ignored TERM, delayed exit/reap, direct-child and descendant process
  groups, descendant/duplicate pipe holder, parent broker stall, no deadline reset, no late success and
  explicit residue failure when final proof cannot close;
- raw callback/compile/decode/OSError/timeout/interrupt/exit/cleanup exceptions with secret tokens,
  asserting closed code, null cause/context and sanitized formatted traceback/stderr;
- huge positive/negative integers, non-finite floats, huge strings/paths/collections and hostile
  encoding/normalization inputs, proving rejection before unbounded conversion or allocation;
- child fd inheritance absence, empty/minimal environment, empty cwd, isolated/no-site mode, repository
  path absence, audit rejection of pathname open/enumeration/import/socket/process/cwd attempts, raw-fd
  argument/environment/message absence, callback close/rebind/dup attempts, pipe duplication, root
  identity drift, root close failure and broker use after close; these are reviewed-code compliance tests,
  not evidence of a hostile-code OS sandbox;
- primary error plus root/pipe/child cleanup failures, every owned resource close attempt, first-gate
  preservation and success-to-cleanup-error promotion only;
- exact bootstrap frame and broker schema/order/limits; partial header/body read and write, zero/negative/
  overflowing length, truncation, trailing bytes, premature EOF, half-close, `EPIPE`, `EINTR`, pipe
  saturation/backpressure, child exit before/mid/after frame, spawn/exec-before-protocol failure, corrupt
  ack, payload bit flip, expected-Digest/data disagreement, missing/duplicate/reordered compile permit,
  compile-before-parent-ack, unknown/traversal/duplicate/reordered/oversized/post-close requests,
  ancestor/member replacement, and child reauthentication/compilation of the exact received bootstrap/
  member object;
- child writes before/during/after protocol on stdout/stderr, oversized or secret-bearing output, inherited
  fd 0/1/2 absence, bounded concurrent drain/discard, no terminal publication and sanitized first gate; and
- exact active ten-path projection with r11 replacing only r9 launcher, separately classified exact r10
  preservation identity, absence of the other nine r9 paths before their writer, full no-Git projection,
  bytecode/cache/residue absence, no output, and no network/acquisition/socket/service/worker/workflow/
  T2/T3/F3B3 side effect.

## Validation and staged gates

1. Reconfirm branch/HEAD, three trees, exact r10 source identity and reviews, accepted inputs, the active
   ten-path successor binding, r11 path absence, and other nine r9 active-path absence.
2. **Closed:** both corrected independent exact plan re-reviews returned
   `0 blocker / 0 major / 0 minor`. Any future drift or finding reopens this gate before new work.
3. **Closed:** separate repository-owner authorization was obtained for, and only four ProjectControl
   paths were included in, local plan Commit `6867a99c5bd3a047f23f9561a29266c4e9723879`; its exact-
   Commit review returned `0 blocker / 0 major / 0 minor`. That authorization does not extend to any
   later Commit or source/technical path.
4. Obtain a fresh, separate repository-owner authorization for the r11 source writer. Create only the
   new r11 launcher and a task-local external caller harness. Source authoring may use text/static checks
   but must not compile or invoke either artifact and must not create any other Repository path.
5. Read and hash the exact r11 source and caller-harness bytes with independent tools, freeze both paths/
   byte counts/Digests in the review context, and obtain an independent pre-execution source-and-harness
   review. It must confirm that source top-level code is side-effect-free, the harness is bounded to inert
   synthetic inputs, the frozen expected source Digest is a fixed caller input, and r11 is authenticated
   before its first compile. The repository owner then explicitly accepts the exact source/harness pair;
   the owner need not calculate or type either SHA. Any drift restarts this freeze/review/acceptance step.
6. Only after step 5 may a separately owner-authorized bounded offline invocation compile the frozen
   harness and let it authenticate, compile and invoke the same frozen r11 source object against inert
   synthetic bootstrap behavior. Run the complete matrix and retain exact source/harness identity and
   read/compile/invocation/child/descriptor evidence. No harness-local expected-Digest generation is allowed.
7. Obtain independent exact source-and-harness review=`0 blocker / 0 major / 0 minor`; any finding freezes
   and rejects both targets and requires another distinct indexed successor.
8. A reviewed source still requires separate owner authorization for a source Commit and later r9
   technical handoff. Bootstrap, manifest, candidate, runtime and external action remain unauthorized.

## Stop conditions, rollback and remaining risk

Stop on r10 drift, pre-compile authority ambiguity, source/harness drift or harness-local expected-Digest
generation, raw root-fd exposure, ambient repository access, unbounded validation, missed cleanup cutoff,
deadline reset or late success, exception-chain disclosure, first-gate overwrite, child/descendant/pipe
residue, broker escape, output, path-set drift, non-zero review, unauthorized writer or any runtime/external
side effect. Preserve reviewable diffs and do not repair a rejected source in place. A requirement for
hostile same-user code confinement is a scope-changing stop condition, not evidence that the standard-
library child is a sandbox.

Before a ProjectControl Commit, rollback is limited to this plan and its three index/status updates.
Before a source Commit, rollback is limited to the separately authorized new r11 path; the r10 source is
not a rollback target. After a shared Commit, correction uses a new explicit Commit or indexed successor
and never rewrites history. Even `0/0/0` source review would prove only a static caller boundary, not Darwin
primitive conformance, r9 candidate acceptance, runtime safety, historical attribution, F3B2 completion or
any higher maturity. Audit hooks and an empty child context detect reviewed-code violations but do not
remove host filesystem permission. Process kill/reap bounds remain OS capability claims that must be
proved on the locked platform before any runtime plan. F3B2 remains blocked.
