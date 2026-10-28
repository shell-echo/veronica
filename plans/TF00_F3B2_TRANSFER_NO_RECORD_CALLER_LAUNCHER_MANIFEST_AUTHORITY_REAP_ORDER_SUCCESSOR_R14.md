# TF00 F3B2 transfer no-record caller launcher manifest authority and reap-order successor r14

## Status

`in_progress` as a distinct, owner-authorized Repository ProjectControl candidate. The exact
four-file plan review is pending. This plan creates no r14 source, harness, bootstrap, manifest,
candidate, record or observation and authorizes no source/technical writer, Commit, compile,
import, invocation, runtime, acquisition or external operation.

The r13 ProjectControl candidate is immutable rejected review input. Its independent exact
four-file review returned `2 blocker / 3 major / 1 minor`. r14 does not repair r13 in place and
does not inherit any authorization previously given to r13.

## Rejected r13 findings

The r13 exact review established two blockers:

1. r13 required process-group absence before reaping the direct child, but an unreaped exited
   session leader remains a process-group member. The resulting group-absence-before-reap loop
   cannot be satisfied.
2. r13 changed the accepted r9 manifest authority and load/compile order while describing the
   change as transport-only. It also allowed manifest-named members to be compiled before the
   complete manifest binding had been authenticated and closed-schema validated.

The three majors were: the static matrix omitted missing, malformed, duplicate and failing review
gate/owner-authorization cases and their absolute prerequisite order; `STATUS.md` and
`plans/README.md` still claimed that r11 was currently rebinding an active launcher even though
r10-r12 source and r13 plan are rejected; and the plan had no explicit `Deviation` or
`Remaining risks` sections. The minor was the stale `2026-09-02` status date.

These findings are rejection provenance, not runtime evidence or Veronica domain authority. No
r13 source or harness exists, and no r13 compile, import or invocation occurred.

## Premise correction and bounded objective

r14 explicitly makes the authority change that r13 left implicit. It normatively supersedes the
accepted r9 manifest reader-callback and member load/compile ordering for a future launcher
handoff. The future launcher, not bootstrap code, must authenticate and closed-schema parse the
exact external-Digest-bound manifest before reading any manifest-named member. Every named member
must then be read and authenticated before any such member is compiled. The child independently
repeats the complete binding before compilation.

r14 also replaces the impossible group-absence-before-reap sequence. While the direct-child PID
still anchors the PGID, cleanup may signal the group and drain pipes but may not claim group
absence. It then reaps the direct child once; after reap, it never signals that PGID again and uses
only a non-mutating group probe. Any remaining or uncertain group is residue and fail closed.

The objective remains an externally authenticated, independently reviewed-code compliance and
lifecycle boundary. Python audit hooks, isolated mode, empty cwd/environment and descriptor
filtering are defense in depth, not hostile same-UID confinement. r14 does not change r24
authority, the accepted publication order, the consumed r4 invocation, F3B2 blocked status or
F3B3 authorization.

## Applicable authority and preserved inputs

Read-only authority is root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main
plan, accepted r9/r10/r11 and reviewed r12 plans, the accepted publication-order dispatch,
accepted r24 package/trusted tuple, accepted F3A/F3B1/r4 inputs, and the exact r12 source+harness
and r13 plan rejection reviews. The rejected r13 plan and rejected source bytes are preservation
inputs only; they do not define accepted behavior.

The preserved rejected sources remain:

- r10/r9-path launcher SHA-256
  `0cb5a97b69e1019f775d90912891abde206353694f8a93102edc6702e1d9ce7c`;
- r11 launcher SHA-256
  `fcb780d9c2eb22aa63e970fe6c3cc90e3243f802fd816b050487722316f7d463`; and
- r12 launcher SHA-256
  `05427351c7f7ce7191eb81e5b9242fd564da82ed815059de6d034c2357e57fe8`.

The reviewed r12 task-local harness remains identified by SHA-256
`ebd5d615b045df3a635e850c38806eddb409af0d82a6c97e6f3b81bb12b4af13`. It is immutable rejected
evidence and is not an executable or authority input. All four preserved identities must remain
unchanged throughout this slice.

The accepted r24 tuple remains revision
`veronica-blueprint-kernel-v1-revision-0024`, Blueprint Digest
`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`, authority
`veronica-repository-owner`, record identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`, and record
Digest `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`.
The accepted r24 verifier and `parse_record()` binding remain the sole acceptance authority.

## Scope, ownership and future namespace

The current ProjectControl writer owns exactly these four paths:

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_MANIFEST_AUTHORITY_REAP_ORDER_SUCCESSOR_R14.md`;
- `plans/README.md`;
- `STATUS.md`; and
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.

The r13 plan is immutable and outside this writer boundary. No technical writer exists in this
plan. Only after exact r14 plan review=`0 blocker / 0 major / 0 minor` and a fresh, source-specific
repository-owner authorization may one writer create exactly:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r14_launcher.py`

Its inert caller harness must live in a fresh task-local `/private/tmp` directory and never become
a repository path. r10-r12 source, r9 bootstrap/manifest/candidate paths, accepted helpers/locks,
r24 and all records/observations remain read-only.

There is currently no accepted active launcher member. Only a later exact r14 source+harness
review=`0/0/0`, separate owner acceptance of that pair and separately authorized handoff may make
the active future ten-path set consist of the r14 launcher, the r9 bootstrap, the r9 manifest and
the same seven r9 candidate files. Until that handoff, r9's later technical set remains
undispatched and no rejected launcher is an active member.

## Non-goals and prohibitions

- Do not modify, compile, import, invoke, copy, commit as accepted or use r13/r12/r11/r10 rejected
  objects as a trust root.
- Do not create r14 source/harness before exact plan review and fresh owner authorization.
- Do not create the r9 bootstrap, manifest, seven-file candidate, tests, marker, record,
  observation, disposition, report or F3B3 input in this slice.
- Do not access network or artifacts, retry acquisition, bind sockets, start service/worker/
  workflow processes, run T2/T3, deploy, publish or perform external operations.
- Do not add dependencies, a native adapter, proxy/interceptor tracing, mutable self-Digest
  authority or a hostile-code sandbox claim.
- Do not treat static review, SHA, audit behavior, a child process or synthetic harness as Darwin
  primitive conformance, historical attribution, Gate/Evidence or maturity.

## Normative successor and precedence

For a future accepted r14 handoff, this section supersedes the accepted r9 `External launcher and
authority order` text only where r9 assigns manifest reading and manifest-named member loading to
the bootstrap callback chain. It also supersedes accepted r11 launcher-member and transport-order
wording to the minimum extent needed to bind r14 and this ordering. r10 remains historical source-
authoring ProjectControl; r12 and r13 are rejected and supply no normative behavior.

The accepted r9 descriptor-relative traversal, external Digest, exact inventory, r24 authority,
terminal/no-record and validation requirements remain in force unless this plan explicitly gives
a replacement order. The accepted publication-order successor is unchanged: complete precommit
byte verification and identity proof precede one atomic no-replace last commit, with no
postcommit obligation.

No plan text alone activates the r14 launcher or later nine paths. Activation requires the staged
review, owner acceptance and handoff gates in this plan.

## Absolute review-gate and authorization order

The future source receives one closed, immutable launch context. It does not accept caller-supplied
`actual` and `expected` copies of the same mutable value. The four review gates are exactly and in
this order: `project_control`, `previous_candidate`, `dispatch`, `technical_candidate`; each value
must be exact `0/0/0`. Owner authorization is one distinct field whose type is exactly boolean and
whose value must be `True`. Context keys, cardinality and order are fixed; duplicate, extra,
missing, reordered, empty, malformed or non-string review entries reject.

After the external caller authenticates r14 source bytes before their first compile, the bounded
entry performs this absolute order:

1. call the closed monotonic boundary, validate the total budget and derive every cutoff once;
2. boundedly validate the launch-context outer shape and unique ordered keys;
3. validate all four review-gate names and exact `0/0/0` values;
4. validate explicit owner authorization;
5. validate the accepted tuple and all externally frozen role/path/Digest bindings; and only then
6. encode paths, open/pin the repository root, acquire any new descriptor, read bootstrap or
   manifest, create a child/temp object, compile any later object or perform any other work.

A failure or exception at steps 1-5 fixes a sanitized first gate, creates no child or temporary
object, opens no repository/member descriptor in the bounded entry, reads no bootstrap/manifest/
member, compiles no later object and produces no output. The static matrix must separately cover
every missing, duplicate, extra, reordered, empty, wrong-value, wrong-type and validation-exception
case for review gates and owner authorization and prove zero counts for every later operation.

## Manifest authority and complete authentication order

The r14 source remains deterministic, standard-library-only and self-contained. It embeds no
source/bootstrap/manifest/r24/candidate Digest and discovers no authority through Git or mutable
defaults. The caller authenticates its exact source under the inherited 256 KiB total, 64 KiB read,
eight-data-read plus EOF-probe, regular/single-link and pre/post identity limits before compile.

After the absolute gates above, the parent pins one repository root. Bootstrap and manifest paths
are fixed by the external freeze context, not selected by manifest content. The parent must:

1. descriptor-relatively read exact bootstrap bytes and authenticate the unchanged external
   bootstrap Digest without compiling them;
2. descriptor-relatively read exact manifest bytes once and authenticate the unchanged external
   manifest Digest before decoding or parsing;
3. closed-schema parse those same bytes with exact UTF-8/LF/final-LF, object type, key set, seven-
   member cardinality, role order, relative path grammar, unique role/path and lowercase SHA-256
   rules;
4. compare the complete parsed manifest to the externally frozen ordered
   `(role, relative-parts, media-kind, digest)` schedule. The externally frozen schedule fixes
   which roles are executable; manifest data cannot add a role, change executability, redirect a
   path or supply an authority Digest;
5. only after steps 1-4, inventory and read every manifest-named member through the same pinned
   descriptor namespace, checking regular/single-link pre/post identity and both manifest and
   unchanged external Digests; and
6. authenticate the complete externally declared r24/F3A/F3B1/r4 material set and prove every
   required object present exactly once before compiling any bootstrap or manifest-named member.

Manifest authentication failure must occur before any manifest-named member open/read. A member
failure must occur before any candidate-member compile. All seven members and all declared
authority material must be authenticated as a complete bundle; successful early members earn no
compile credit.

The child receives finite framed startup controls, exact bootstrap bytes, the exact manifest byte
object and immutable ordered role/path/media-kind/Digest/byte tuples. Before any candidate-member
compile it reauthenticates every complete frame, authenticates and closed-schema parses the exact
manifest object, compares it to the unchanged external schedule, and matches every received member
to that manifest and its external Digest. Only then may the fixed reviewed driver compile the
externally designated executable roles from their exact received bytes. Non-executable roles
remain bytes. There is no post-hook compile permit or mutable compile-armed state.

The accepted r24 verifier role must successfully perform `verify_candidate()` followed by
`parse_record()` and exact tuple comparison before bootstrap, candidate helper or runner entry is
executed. The bootstrap receives only immutable built-in data and the finite precompiled role/code
tuple. It receives no Python callback, driver/broker callable, module, descriptor/fd, path,
environment, process handle or audit state. It neither reads nor parses the manifest and cannot
request an additional member. Each admitted code object has at most one fixed exec transition.

## Descriptor, lifecycle and deadline rules

Descriptor ownership uses generation-bearing entries. An entry becomes closed only after
`os.close()` succeeds. A failed close remains `close-unknown`, fixes the operational first gate,
stops non-cleanup work and later descriptor acquisition, receives no unsafe numeric-fd retry and
cannot earn closure credit. Popen wrappers, duplicated descriptors and partial traversal are
entered immediately when acquired.

The process-group identity is recorded immediately after successful new-session child creation.
Cleanup is not conditioned on `Popen.poll()` or apparent direct-child liveness. The only allowed
ordering is:

1. while the direct child remains unreaped and therefore anchors the PGID, close parent write
   ends, perform bounded nonblocking pipe drain, send group TERM by the TERM cutoff and then group
   KILL by the KILL cutoff after every successful child-group creation. Neither signal is
   conditional on direct-child liveness, terminal data, pipe EOF or a pre-reap existence probe;
2. continue bounded stdout/stderr drain toward EOF and record any missing EOF as residue;
3. perform exactly one bounded direct-child reap phase using explicit nonblocking wait operations;
4. after successful reap, never call TERM, KILL or any other mutating operation on that PGID;
5. perform only a non-mutating post-reap group-existence probe. Absent is the sole clean result;
   present, permission-denied or otherwise uncertain is residue and fail closed.

The pre-reap group probe may guide observations but cannot prove absence because a zombie leader
still anchors membership. TERM/KILL must never be suppressed merely because the leader exited.
Reap cannot be delayed until group absence, and post-reap signaling is forbidden because the PGID
may be reused. Failure to prove group absence after reap is not repaired in place and cannot become
success.

One entry clock derives work, TERM, KILL, reap and final cutoffs. Every phase checks its cutoff
before and after work. Late spawn, late terminal data, late reap, missing EOF, remaining group,
open/unknown ledger generation or temp residue is failure. Cleanup attempts all still-safe
obligations. `primary_gate` remains immutable; cleanup-only failure is publicly only
`cleanup-error`. Raw exceptions are discarded inside the redaction boundary and public failures
have null `__context__` and `__cause__` and no traceback/path/PID/fd/URL/body/credential output.

## Required inert harness and static matrix

The task-local harness accepts the frozen r14 source Digest as mandatory caller input, pins and
authenticates exact source bytes before compile, and uses only synthetic bootstrap/manifest/member
material below one fresh temporary root. It cannot derive the expected source Digest, use a real
candidate/artifact, access network or leave persistent state. Its own descriptor/temp ledger uses
close-success-only and unlink-before-rmdir rules.

Before any invocation, static review must name the first gate, operation counts, read/frame counts,
material roles, descriptor generations, child/reap/group state, pipe EOF state and cleanup state.
In addition to the inherited r13 matrix, it must independently cover:

- all review-gate and owner-authorization missing/duplicate/extra/reordered/type/value/exception
  cases, proving their strict order and zero later opens, reads, compiles, child/temp creation or
  output;
- unauthenticated/malformed/stale/substituted manifest, decode before Digest, open member before
  full manifest binding, duplicate/extra/reordered/unknown role/path, media-kind or executability
  selection by manifest, partial bundle authentication and compile before every declared object is
  authenticated in both parent and child;
- bootstrap attempts to read/parse manifest, request a member, recover callback/global/module/fd/
  path/process/audit capability, perform duplicate/unknown exec or trigger post-hook compile;
- leader running, leader exited-unreaped/zombie, descendant and duplicate-pipe holder survival,
  TERM ignored, KILL required, pre-reap false absence, forbidden wait/poll before the reap phase,
  delayed/failed reap, missing EOF, post-reap group absent/present/permission-uncertain, forbidden
  post-reap signal and PGID reuse;
- every work/TERM/KILL/reap/final cutoff, spawn return after cutoff, no reset and no late success;
- close failure before traversal/spawn/compile, fd-generation reuse, partial Popen acquisition,
  first-gate immutability, cleanup-only promotion, raw exception redaction and null chains; and
- exact future r14 one-path allowlist, immutable r13/r12/r11/r10 preservation, no-Git projection,
  UTF-8/LF, bytecode/cache/marker/output absence and no network/acquisition/service/worker/workflow/
  T2/T3/F3B3 side effect.

Generic exception or final-state assertions do not earn matrix credit. Each case must prove which
gate rejected first and that an earlier failure did not receive later-stage credit.

## Validation and staged gates

1. Freeze and independently review the exact four r14 ProjectControl paths. Any non-zero finding
   rejects r14 and requires a distinct ProjectControl successor; reviewed bytes are not changed.
2. Only after exact plan review=`0/0/0` and fresh source-writer-specific owner authorization may
   the one r14 source path and a fresh task-local inert harness be authored. That step is static
   text only: no compile, import or invocation.
3. Freeze exact source+harness bytes and caller-supplied Digests; run only ASCII/UTF-8, LF/final-LF,
   size, exact-path, `git diff --check`, no-cache/bytecode/marker/residue and forbidden-side-effect
   static checks; then obtain independent exact source+harness review=`0/0/0`.
4. Obtain separate owner acceptance of the exact source+harness pair. Only then may a separately
   authorized bounded offline invocation be considered.
5. A source Commit, r9 technical handoff, compile/invoke, runtime, acquisition or external action
   each requires its own explicit authorization. Plan acceptance grants none of them.

## Stop conditions

Stop on input/scope/authority drift, r13 mutation, non-zero review, both-sides caller-controlled
expected values, review/authorization work after any protected open/read, manifest parse before
Digest, member read before complete manifest binding, member compile before complete material
authentication, callback/global/module/fd exposure, compile after hook, group-absence-before-reap,
post-reap signal, unbounded work, late success, process/pipe/descriptor/temp residue, raw exception
leakage, output or any external side effect. Preserve the reviewable diff and fail closed.

## Rollback

Before a shared Commit, rollback is limited to the four r14 ProjectControl paths and requires
explicit owner direction; r13 and rejected sources are not rollback targets. After a shared Commit,
correction uses a new indexed successor and explicit Commit, never amend or history rewrite.

## Deviation

r14 deliberately deviates from accepted r9's bootstrap-owned manifest reader/callback and from
r11's incremental broker-member compile order. The reason is authority completeness: code cannot
select or compile manifest members before the exact external-Digest-bound manifest and complete
role set are authenticated. The adapter boundary is now a launcher-owned finite material bundle;
bootstrap becomes a pure consumer of already authenticated data/code and has no reader capability.
No terminal, publication, r24, F3A/F3B1/r4 or F3B2/F3B3 semantic is changed.

## Remaining risks

- Pure Python reviewed-code controls do not confine malicious same-UID code. A requirement for
  unreviewed or adversarial code requires a separately indexed OS-isolation/dependency assessment.
- POSIX close errors can leave descriptor state unknowable; `close-unknown` therefore remains a
  hard residue even when later probes look clean.
- After direct-child reap, a remaining group cannot be safely signaled because PGID reuse is
  possible. r14 fails closed and may leave externally recoverable residue rather than claiming
  cleanup success.
- The finite bundle and two-sided authentication add framing, memory and deadline pressure. The
  future source must prove all byte/call/allocation caps and cleanup reserves without relaxing TF00
  resource limits.
- Static `0/0/0` review would prove only the frozen reviewed-code design. It would not prove Darwin
  primitive conformance, safe runtime, historical attribution, F3B2 completion, TF00 acceptance or
  any higher maturity.
