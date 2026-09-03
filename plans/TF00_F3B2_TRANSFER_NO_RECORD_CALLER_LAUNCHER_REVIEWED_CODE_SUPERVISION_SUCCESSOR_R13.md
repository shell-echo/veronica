# TF00 F3B2 transfer no-record caller launcher reviewed-code supervision successor r13

## Status

`in_progress` as an owner-authorized Repository ProjectControl candidate. The exact four-file
ProjectControl plan review is pending. This plan creates no r13 source, harness, bootstrap,
manifest, candidate, record or observation and authorizes no source/technical writer, Commit,
compile, import, invocation, runtime or external operation.

The r12 launcher and task-local harness are immutable rejected review inputs. Their independent
exact source+harness review returned `3 blocker / 4 major / 0 minor`; neither object was compiled,
imported or invoked. r13 is a distinct successor and may not repair either r12 object in place.

## Rejected input and exact findings

The rejected r12 launcher is
`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r12_launcher.py`, SHA-256
`05427351c7f7ce7191eb81e5b9242fd564da82ed815059de6d034c2357e57fe8`, `44975` bytes and `1367`
lines. The reviewed task-local harness is
`/private/tmp/veronica-r12-source-harness.3j5lkZ/caller_harness.py`, SHA-256
`ebd5d615b045df3a635e850c38806eddb409af0d82a6c97e6f3b81bb12b4af13`, `12899` bytes and `380`
lines. These identities are rejection provenance only, not runtime evidence, authority or an
accepted trust anchor.

The exact review established three blockers:

1. the Python-defined `request_member` callback exposes driver globals, audit state, full imported
   modules and raw pipe operations through Python introspection, so the claimed one-use compile/
   exec and ambient-access boundary can be rearmed or bypassed;
2. TERM/KILL is conditional on direct-child liveness, so a descendant process group or duplicate-
   pipe holder can survive after the session leader exits; and
3. both descriptor ledgers mark an fd closed before `os.close()` succeeds, exclude a failed close
   from residue proof, and allow some close failures to be followed by child creation or source
   compilation.

The four majors are: process creation and final cleanup are not covered by a no-late-success
deadline proof; the harness retains and prints raw formatted traceback; the first monotonic-clock
failure can escape the redaction boundary; and a cleanup-only failure is exposed as an internal
specific gate rather than the required public `cleanup-error` promotion.

## Premise correction and bounded objective

Python object introspection and same-UID ambient access make a pure-Python audit-hook construction
unsuitable as a hostile-code sandbox. r9 requires externally authenticated and independently
reviewed launcher/bootstrap/candidate bytes plus a descriptor-relative authority chain; it does
not authorize execution of arbitrary unreviewed Python. r13 therefore treats every executable
child byte object as reviewed code and treats audit hooks, isolated mode, empty cwd/environment and
fd filtering as compliance controls and defense in depth only.

r13 must not claim that a Python child confines hostile same-UID code. If a later requirement needs
unreviewed plugins, adversarial same-UID confinement or prevention of deliberate Python object-
graph escape, this slice stops and opens a separately indexed OS-isolation/dependency assessment.
That assessment must compare mature platform isolation with a custom boundary under license,
security, compatibility, operations, upgrade and exit criteria before any dependency is selected.

Within that honest boundary, r13's objective is to remove the direct Python callback/global leak,
close the exact lifecycle/deadline/redaction findings and preserve r9's external-Digest,
same-authenticated-bytes, pinned-descriptor and no-record semantics. It does not change r24
authority, the accepted publication order, the consumed r4 invocation, F3B2 blocked status or F3B3
authorization.

## Applicable authority and preserved inputs

Read-only authority is root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main
plan, accepted r9/r10/r11 and reviewed r12 ProjectControl plans, the accepted publication-order
dispatch, accepted r24 package/trusted tuple, accepted F3A/F3B1/r4 inputs, and the r12 exact
rejection review. Rejected source bytes, SHA values, Git objects and command output are preservation
or review evidence only and do not define Veronica domain facts.

The r11 launcher remains rejected at SHA-256
`fcb780d9c2eb22aa63e970fe6c3cc90e3243f802fd816b050487722316f7d463`. The r10 preservation
source remains rejected at SHA-256
`0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`. r12, r11 and r10 bytes
must remain unchanged throughout this slice.

## Scope, ownership and future namespace

The current ProjectControl writer owns exactly these four tracked paths:

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_REVIEWED_CODE_SUPERVISION_SUCCESSOR_R13.md`;
- `plans/README.md`;
- `STATUS.md`; and
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.

No technical writer exists in this plan. Only after the exact ProjectControl candidate receives an
independent `0 blocker / 0 major / 0 minor` review and the repository owner gives a fresh,
source-writer-specific authorization may one writer create exactly:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r13_launcher.py`

Its inert caller harness must live under a fresh task-local `/private/tmp` directory and must never
become a repository path. The r12/r11/r10 launchers, their harnesses, r9 bootstrap/manifest/
candidate paths, accepted helpers/locks, r24 and all records/observations remain read-only. A later
accepted r13 handoff may replace only the launcher member of the future r9 active path set; no such
rebind is effective in this ProjectControl or source-writer step.

## Non-goals and prohibitions

- Do not modify, compile, import, invoke, stage as accepted, or use r12/r11/r10 rejected source or
  harness bytes as a trust root.
- Do not create the r13 source or harness before exact plan review and separate owner authorization.
- Do not create r9 bootstrap, manifest, seven-file candidate, tests, records, observations,
  dispositions, reports or F3B3 inputs in this slice.
- Do not access network or artifacts, retry acquisition, bind sockets, start service/worker/
  workflow processes, run T2/T3, deploy, publish or perform external operations.
- Do not add dependencies, native adapters, proxy/interceptor tracing, self-Digest authority or a
  hostile-code sandbox claim.
- Do not treat static review, SHA, audit-hook behavior, a process child or a synthetic bootstrap as
  Darwin primitive conformance, historical attribution, Gate/Evidence or maturity.

## Required r13 source architecture

The future r13 launcher remains standard-library-only, deterministic and self-contained. It embeds
no source/bootstrap/manifest/r24/candidate Digest and discovers no authority through Git or mutable
defaults. Top-level execution performs only fixed imports, immutable constants and definitions.
The external caller authenticates the exact r13 source before its first compile using an already
frozen owner-accepted `sha256:<64 lowercase hex>` value, a pinned descriptor, a `262144`-byte total
limit, `65536`-byte maximum reads, at most eight data reads plus one EOF probe, regular/single-link
pre/post identity checks and exact-byte compilation. The expected Digest is never regenerated from
the bytes under test.

The public entry's first executable operation calls a closed `_clock_now()` boundary that either
returns the first monotonic value or a sanitized code after discarding the raw exception. It derives
one absolute deadline and the work, TERM, KILL, reap and final cutoffs once. Invalid integer/float
budgets reject before conversion or process creation. Every later phase receives those fixed
cutoffs; no helper resets or extends them.

Before child creation, the parent validates fixed-cardinality review gates, owner authorization,
r24/accepted bindings, root/member paths and external Digests under character-before-encoding,
byte, integer, collection and allocation bounds. It pins the repository root and reads bootstrap,
manifest and every externally role-bound member by component-wise `O_DIRECTORY | O_NOFOLLOW`
traversal and final `O_RDONLY | O_NONBLOCK | O_NOFOLLOW` opens. Each exact byte object is checked
against its unchanged external Digest before transport. No manifest-controlled path can add a role
or executable member.

The r13 child receives a finite, framed material bundle: exact bootstrap bytes plus immutable
ordered `(role, relative-parts, digest, bytes)` tuples for all externally declared members. It
authenticates the complete received objects, roles, order, sizes and Digests before any compile.
The fixed driver, not bootstrap code, compiles only the exact externally role-bound executable byte
objects before installing the audit hook. It retains a finite identity set of the resulting code
objects, installs the hook once, and then allows each exact code object one `exec` transition at
most once. There is no post-hook `compile` permit and no mutable compile-armed state.

Bootstrap code receives only immutable built-in tuples, bytes, strings, integers and the finite
precompiled role/code tuple. It receives no Python-defined driver or broker callable, module,
descriptor, fd number, absolute path, environment object, process handle or audit-state object.
The r9 bootstrap reader-callback mechanism is superseded only in transport form: the launcher owns
the descriptor reads and provides the same exact authenticated material objects; the reviewed
bootstrap must consume the manifest byte object once, verify its closed schema against the external
role set and use only the precompiled objects derived from those same authenticated bytes.

The child remains reviewed-code lifecycle isolation, not a sandbox. `-I -S`, fresh empty task-local
cwd, minimal environment, `close_fds=True`, fixed stdio and audit denial of ambient open,
enumeration, import, socket, subprocess, fork/exec and cwd changes are required defense-in-depth
controls. Tests may prove those ordinary operations reject and that no direct callback/global
capability is exposed; they must not claim resistance to deliberate Python introspection by hostile
same-UID code.

## Lifecycle, ledger and deadline rules

Descriptor ownership uses generation-bearing ledger entries rather than fd numbers alone. A close
entry becomes closed only after `os.close()` succeeds. A failed close remains outstanding, sets an
immutable operational first gate and a `close-unknown` ledger state, and stops all later non-cleanup
work and descriptor acquisition. Because POSIX close-error state can be ambiguous, the same numeric
fd is not blindly retried and can never receive closed-state credit. Fd-number reuse before an error
creates a new generation and cannot inherit an earlier closed state. Popen stream wrappers,
duplicated descriptors and partially opened root/member paths enter the ledger immediately when
ownership is acquired.

The parent records the process-group identity as soon as child creation succeeds. It checks the
work cutoff immediately before and immediately after process creation; a late return is
`deadline-work`, never success. Cleanup governs the process group independently of direct-child
liveness: it closes child stdin, probes the group, sends TERM by the TERM cutoff whenever the group
exists, probes until the KILL cutoff, sends KILL if it still exists, and proves group absence by the
reap cutoff. The direct child is not reaped and no `Popen.poll()`/`wait()` call is allowed until
group absence is proved; the unreaped child or zombie anchors its PID and prevents the tracked PGID
from being reused for an unrelated process group. Only then does bounded nonblocking direct-child
reap run, followed by bounded stdout/stderr drain to EOF. A leader exit never suppresses descendant-
group termination.

Cleanup always attempts every owned close, process-group signal, reap, EOF and task-local unlink/
rmdir obligation even after a primary failure. Each cutoff is checked before and after its phase.
Work or cleanup that completes after its cutoff cannot produce success. The final phase verifies no
live group, unreaped direct child, open ledger generation, pipe without EOF, child directory or
harness temporary entry and performs a final monotonic check no later than the absolute deadline.
Late or incomplete proof is failure even if the child returned a terminal frame.

The state keeps `primary_gate` separate from `cleanup_failed`. Operational validation, read,
protocol, child and deadline rejection fixes `primary_gate` once. Cleanup never overwrites it. If
no primary gate exists but any cleanup obligation fails, the only public result is
`cleanup-error`; internal cleanup detail is not published. No work continues after either an
operational close failure or any other primary gate.

All public failures cross one redaction boundary. Raw exceptions are caught only to select a closed
code, discarded, and never retained in evidence. `LauncherError` is raised outside the active
handler with null `__context__` and `__cause__`. The harness records only allowlisted codes and
boolean chain checks; it never calls or prints `traceback.format_*`, exception text, repr, paths,
PIDs, fds, URLs, credentials, bodies or private objects. A non-null chain is itself a closed
`redaction-error`, not successful evidence.

## Required inert harness and static matrix

The task-local harness accepts the expected r13 source Digest as mandatory caller input. It pins and
authenticates exact source bytes before compile, creates only a synthetic bootstrap/material bundle
under one fresh temporary root, and invokes no repository candidate, artifact, network or persistent
state. Its generation ledger follows the same close-success-only rule, stops before compile on any
setup/close gate, unlinks every created file before rmdir, and completes cleanup before returning
evidence. The external expected Digest can never be refreshed from current source bytes.

Before any invocation, static review must name the first gate, read/frame counts, material roles,
descriptor generations, direct-child/group state, pipe EOF state and cleanup state for every case.
The matrix independently covers:

- missing/malformed/stale/substituted external source Digest, source mutation without expected-
  Digest change, pinned ancestor/member replacement, symlink/multi-link/FIFO, oversized/short/
  over-budget/growing reads, pre/post identity drift, invalid UTF-8/LF and exact-byte compile proof;
- direct callback/module/fd/path/process/audit-state absence; extra/duplicate/reordered/unknown
  material roles; manifest-selected executable rejection; byte/Digest/role substitution; compile
  before full authentication; post-hook compile; duplicate/unknown code exec; and ordinary audited
  ambient open/enumeration/import/socket/subprocess/fork/exec/cwd attempts, explicitly without a
  hostile-code sandbox claim;
- fixed parent/child read and write call budgets, partial header/body, truncation/trailing bytes,
  oversized frames, backpressure, EPIPE/EINTR, corrupt ack, output before/during/after terminal,
  secret/oversized output and exit at every frame boundary;
- entry clock failure, huge integers/strings/collections, non-finite floats, checks immediately
  before/after spawn, every work/TERM/KILL/reap/final cutoff, no reset, no late success and cleanup
  after each expired cutoff;
- direct child exits while descendants or duplicate-pipe holders survive, TERM ignored, KILL
  required, no reap before group absence, PGID anchor/probe failure, delayed reap, missing EOF and
  terminal frame followed by residue;
- fd-number reuse with new generations, close failure before traversal/spawn/compile, close-unknown
  without unsafe retry or later fd acquisition, partial Popen wrapper acquisition, root/member/pipe
  close failure, immutable primary gate, cleanup-only `cleanup-error`, task-local unlink-before-
  rmdir and complete residue proof;
- clock/compile/decode/interrupt/timeout/poll/wait/close failures containing secret text, asserting
  allowlisted public code, null exception chains and absence of traceback/path/PID/fd/body output;
- exact future r13 one-path allowlist, immutable r12/r11/r10 identities, no-Git projection,
  bytecode/cache/marker/output absence and no network/acquisition/service/worker/workflow/T2/T3/
  F3B3 side effect.

## Validation, stop conditions and rollback

1. Freeze and independently review the exact four ProjectControl paths. Any non-zero finding stops
   this candidate; correction requires a distinct ProjectControl successor rather than silently
   changing reviewed bytes.
2. Only after exact plan review=`0/0/0` and fresh repository-owner authorization may the one-path
   r13 source writer and a fresh task-local inert harness be created. That step is static text only:
   no compile, import or invocation.
3. Freeze source+harness bytes and externally supplied Digests, run ASCII/UTF-8, LF/final-LF, size,
   exact-path, `git diff --check`, no-cache/bytecode/marker/residue and forbidden-side-effect static
   checks, then obtain independent exact source+harness review=`0/0/0`.
4. Obtain separate owner acceptance of that exact pair. Only then may a separately authorized
   bounded offline invocation be considered. A source Commit, r9 technical handoff, runtime,
   acquisition or external action each requires its own explicit authorization.

Stop on input/scope/authority drift, non-zero review, an attempted hostile-code sandbox claim,
external-Digest regeneration, callback/global/module/fd exposure, compile before full material
authentication, unbounded work, late success, process/pipe/descriptor/temp residue, raw exception
leakage or any external side effect. Before a shared Commit rollback is limited to these four
ProjectControl paths; after a shared Commit use a new explicit successor and never rewrite shared
history. F3B2 remains blocked and F3B3 remains unauthorized.
