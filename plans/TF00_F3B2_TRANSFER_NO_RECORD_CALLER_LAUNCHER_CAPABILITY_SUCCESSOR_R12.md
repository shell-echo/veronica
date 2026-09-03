# TF00 F3B2 transfer no-record caller launcher capability successor r12

## Status

`ready` as a new, distinct ProjectControl successor for the rejected r11 source and task-local
caller harness. Its independent exact plan review returned `0 blocker / 0 major / 0 minor`. This
plan has no technical candidate, source-Commit, runtime or external-operation authorization; a
fresh repository-owner authorization is still required before any r12 source writer is authorized.

The r11 exact source+harness review returned `3 blocker / 8 major / 0 minor` (the two audit
self-blocking items may be counted as one blocker without changing the rejection). Both objects
remain immutable rejected review inputs. They may not be repaired in place, compiled, invoked,
staged as accepted source or used as a trust root.

## Rejection evidence and bounded objective

The rejected r11 launcher is
`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r11_launcher.py`, SHA-256
`fcb780d9c2eb22aa63e970fe6c3cc90e3243f802fd816b050487722316f7d463`, `38010` bytes and `1165`
lines. The task-local caller harness reviewed with it was
`/private/tmp/veronica-r11-source-harness.ZcmhyY/caller_harness.py`, SHA-256
`e70ee506f18e6bc0e4ea4300dd6009cdb47951b76be1c55db2015e7bce83f590`, `10849` bytes and `305`
lines. No invocation occurred, so neither SHA is runtime evidence or an accepted trust anchor.

The independent review established these blocking defects:

1. The child audit hook rejects `import` and `exec`, while the child imports `json` and executes
   the authenticated bootstrap after installing that hook. Normal invocation therefore fails
   before the bootstrap entry.
2. The harness creates `bootstrap.py` but only calls `rmdir` on its parent, so a complete call
   deterministically fails cleanup and would retain temporary residue.

It also established these major defects: child and parent framed reads lack fixed syscall/byte
budgets; child path components are encoded before a character bound; the declared broker-frame
limit is unused; `_open_root` can leak a descriptor on intermediate failure; cleanup does not
prove process-group or pipe EOF/residue and has an unguarded poll path; the bootstrap handshake
can consume the cleanup reserve; and harness close failures can overwrite the first gate or leak
an untracked descriptor.

r12's bounded objective is to define a new source and inert caller harness that correct these
findings without changing the r9 no-record meaning, r24 authority, F3B2 blocked status or any
runtime/acquisition decision. If a required guarantee needs hostile same-UID OS confinement,
this plan must stop and open a separate OS-isolation/dependency assessment; it must not silently
upgrade reviewed-code controls into a sandbox claim.

## Applicable authority and preserved inputs

Read-only authority is `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main plan,
accepted r9/r10/r11 ProjectControl plans, the accepted publication-order dispatch, accepted r24
package/trusted tuple, accepted F3A/F3B1/r4 inputs, and the r11 exact rejection review. Rejected
r10/r11 source, Git objects, current-tree hashes and command output are preservation evidence only,
never authority.

The r10 rejected preservation source remains
`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_launcher.py`, SHA-256
`0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`. It must remain byte-for-byte
unchanged. The r11 launcher path and task-local harness are also preserved as rejected evidence.

## Scope, ownership and successor path binding

The ProjectControl writer owns only this plan, `plans/README.md`, `STATUS.md` and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. Before plan review and a fresh owner
authorization, no technical path may be created.

After those gates, one r12 source writer may own exactly one new repository path:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r12_launcher.py`

The caller harness must remain task-local under a fresh `/private/tmp` directory and must not add
a repository path. The r11 launcher, r10 preservation source, r9 bootstrap/manifest/candidate
paths, accepted helpers/locks, r24 and all records/observations remain read-only. r12 is a new
namespace; no file may be copied from r11 and no r11 path may be edited.

If a later accepted r12 handoff is reached, it may supersede only the launcher member of the r9
active ten-path set, replacing r11 with r12. That rebind is not effective during this plan or the
source-writer step. The rejected r11 path remains a separately classified preservation input and
must retain its exact rejected SHA in every current/no-Git check.

## Non-goals and prohibitions

- Do not modify, compile, import, invoke or commit the r11/r10 source or the rejected harness.
- Do not create r9 bootstrap, manifest, candidate, tests, records, observations, dispositions,
  reports or any F3B3 input.
- Do not access network or artifacts, retry acquisition, bind sockets, start service/worker/
  workflow processes, run T2/T3, deploy, publish or perform external operations.
- Do not add dependencies, native adapters, proxy/interceptor tracing or self-Digest authority.
- Do not treat a static source review, SHA, synthetic fake bootstrap or process child as Darwin
  primitive conformance, filesystem sandboxing, historical attribution or maturity evidence.

## Required r12 source contract

The future r12 launcher remains standard-library-only and self-contained. It must not embed its
own source/bootstrap/manifest/r24/candidate Digest or discover authority through Git or mutable
defaults. Its top-level source code performs only fixed imports, immutable constants and
definitions. Its public entry captures one monotonic start and derives one absolute deadline as
its first executable operation. All validation, process creation, broker work and cleanup use that
single deadline; no helper may reset it.

The external caller is the trust boundary. Before the first compile, it receives an already frozen
owner-accepted `sha256:<64 lowercase hex>` input, reads the exact r12 source into one immutable
byte object through a pinned descriptor, checks regular/single-link identity, bounded size and
bounded reads plus one EOF probe, compares the unchanged external Digest, and compiles/invokes
only that object. The harness must never derive or refresh the expected source Digest from the
bytes under test.

All untrusted strings, paths, collections and integers require type-exact, fixed-cardinality and
allocation-safe bounds before encoding, normalization, hashing, conversion, formatting or process
creation. The source read retains the r11 ProjectControl limits: at most `262144` bytes, `65536`
bytes per request, at most eight data reads plus one-byte EOF probe, with pre/post fstat identity
and size checks.

The parent retains the pinned repository descriptor and owns every descriptor in a close ledger.
Traversal is descriptor-relative with `O_DIRECTORY | O_NOFOLLOW`; final member opens use
`O_RDONLY | O_NONBLOCK | O_NOFOLLOW` and immediate regular/single-link fstat. The child receives no
repository/root/source descriptor or absolute path. Relative broker components are allowlisted,
bounded and sequence-checked.

The child is process/lifecycle isolation over authenticated reviewed code, not an OS sandbox. It
uses a fresh task-local empty directory, minimal environment, `-I -S`, fixed stdin/stdout/stderr
and enumerated broker pipes. Audit controls must reject ambient file/directory/path enumeration,
socket, subprocess, fork/exec and cwd operations while explicitly permitting only the driver's
own pre-authenticated setup and the one authenticated bootstrap compile/exec transition. Any
internal import or `exec` needed by the driver must be completed before the deny hook or be admitted
only by a narrow, state-bound event predicate; a blanket rule that rejects the driver's own
required operations is forbidden. The matrix must prove that an untrusted bootstrap cannot use
those controls to obtain ambient access.

The child protocol must authenticate the exact received bootstrap bytes against the unchanged
external Digest before compile, send one pre-compile acknowledgement, accept one one-use compile
permit, and then compile/execute only that same byte object. Parent and child framed reads and
writes require fixed byte and syscall budgets, partial-frame/truncation/trailing-byte checks,
bounded drain and deadline cutoffs. Broker requests enforce `MAX_BROKER_FRAMES`, sequence,
component and response-size limits; path character limits precede UTF-8 encoding. Unknown,
duplicate, reordered, post-close or over-budget frames reject.

The deadline reserves are explicit and derived once: work and handshake stop at the work cutoff;
TERM is sent to the new-session process group before its reserve; KILL follows the TERM grace;
direct-child nonblocking reap, stdout/stderr EOF and process-group liveness proof finish before
the reap cutoff; final descriptor and temporary-directory proof uses the remaining final second.
No success is possible unless the child, descendants/process group, protocol pipes, descriptors and
task-local directory all reach a proven closed state. A child that ignores TERM, duplicates a pipe,
keeps a descendant alive, writes after the terminal frame or exits without EOF proof is residue,
never success.

The first rejecting gate is immutable. Cleanup attempts every owned close/TERM/KILL/reap/EOF and
directory-removal obligation, but cleanup cannot overwrite an earlier gate. Cleanup failure may
promote only an otherwise successful result to `cleanup-error`. Every cleanup and signal path,
including interruption and exceptions raised by poll/wait/close, must pass the single redaction
boundary: closed code, null `__context__`/`__cause__`, and no raw path, PID, fd, URL, credential,
body or exception text in formatted output.

## Required inert caller harness

The task-local harness must accept the external source Digest as a required, bounded caller input;
it may not calculate an expected source Digest from the source bytes. It must implement the pinned
source read and exact-byte compile boundary, then invoke the authenticated r12 `launch` against
only a synthetic bootstrap written below a task-local temporary root. The fake bootstrap may define
the required entry and use no repository, candidate, artifact, network, socket or persistent state.

The harness must unlink the fake bootstrap before removing its temporary root and must retain an
exact-once descriptor/temporary cleanup ledger. Cleanup errors must preserve the first gate and
must not leak descriptors created before a failed close. Invocation evidence is task-local only;
it cannot be a runtime record, observation, disposition or historical attribution.

## Required static matrix and verification

The source writer must provide a named first rejecting gate, bounded read/frame counts, descriptor
ownership, child state and cleanup ledger for each case. The matrix must independently cover:

- external source Digest missing/malformed/stale/substituted/mismatched and current-source mutation
  with expected Digest unchanged, with no harness-local Digest regeneration;
- source root/ancestor/component replacement, missing/non-regular/symlink/multi-link/FIFO,
  oversized/short-read/read-budget/EOF-growth, pre/post identity drift, invalid UTF-8/LF and
  compile failure while proving exact authenticated bytes are compiled;
- import/argument/gate ordering, source entry deadline/minimum budget and every work/TERM/KILL/
  reap cutoff with no deadline reset or late success;
- child late/non-returning/TERM-ignoring callbacks, descendant and duplicate-pipe holders,
  output before/during/after protocol, oversized/secret output, child exit at each frame boundary,
  handshake stalls, partial writes/reads, EPIPE/EINTR, saturation/backpressure, corrupt ack,
  payload bit flip, missing/duplicate/reordered permit and broker frame budget exhaustion;
- audit-approved driver setup versus rejected bootstrap ambient open/enumeration/import/socket/
  subprocess/fork/exec/cwd attempts, with the reviewed-code/non-sandbox boundary stated;
- path character bound before encoding, huge strings/collections/integers, non-finite floats,
  exception/interrupt/timeout/compile/decode cleanup redaction and null exception chains;
- root/member/pipe/child close failures, first-gate preservation, process-group liveness/EOF proof,
  task-local unlink/rmdir order, residue failure and success-to-cleanup-error promotion;
- exact r12 one-path allowlist, rejected r11/r10 identity preservation, no-Git projection,
  bytecode/cache/marker/output absence and no network/acquisition/service/worker/workflow/T2/T3/
  F3B3 side effect.

Before any source freeze, run only static checks allowed by the owner authorization: ASCII/UTF-8,
LF/final LF, exact path projection, source/harness size limits, `git diff --check`, no cache/
bytecode/marker/residue and no forbidden operation references. Use independent tools to compute
source and harness byte counts/Digests. A fresh independent source+harness review must return
`0 blocker / 0 major / 0 minor` before any compile or invocation. Only then may a separately
authorized bounded offline invocation be considered.

## Validation gates, stop and rollback

1. Reconfirm branch/HEAD, three trees, r11/r10 exact rejected identities, r11 path preservation,
   and the r12 one-path future allowlist.
2. Obtain independent exact plan review=`0/0/0`; any non-zero finding requires a distinct plan
   correction and re-review before source creation.
3. Obtain fresh repository-owner authorization for the r12 source-writer step. Create only the
   r12 launcher and a task-local harness; do not compile/import/invoke either object in that step.
4. Freeze source+harness bytes and externally supplied Digests, obtain independent exact
   source+harness review=`0/0/0`, and obtain separate owner acceptance of that exact pair.
5. Only after step 4 may a separately authorized bounded offline invocation compile the harness and
   authenticated r12 source against inert fake bootstrap behavior. A source Commit, r9 technical
   handoff, runtime, acquisition or external action each requires its own explicit authorization.

Stop on any scope/input/authority drift, non-zero review, blanket audit self-blocking, unbounded
work, source/harness Digest regeneration, descriptor/process/pipe residue, raw exception leakage,
path-set drift or external side effect. Preserve rejected objects and reviewable diffs; never repair
r11 in place. Before a shared Commit, rollback is limited to the explicitly authorized r12 path
and task-local harness. After a shared Commit, correction requires a new indexed successor and
never rewrites history. F3B2 remains blocked and F3B3 remains unauthorized.
