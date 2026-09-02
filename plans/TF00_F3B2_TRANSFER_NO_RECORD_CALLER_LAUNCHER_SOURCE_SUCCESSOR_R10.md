# TF00 F3B2 transfer no-record caller launcher source successor r10

## Status

`accepted` as a Repository ProjectControl plan after correction. The first independent exact plan
review returned `0 blocker / 1 major / 0 minor`; the corrected plan exact re-review returned
`0 blocker / 0 major / 0 minor`; and owner-authorized local Commit
`3aa69326ef3fc6c65c9de32bcfe93d62e9ea33c5` passed independent exact-Commit review=`0 blocker / 0 major / 0 minor`.
This acceptance covers the plan correction only. It authorizes no source file, r9 candidate file,
real runtime, network, artifact acquisition, retry, observation, disposition, report or F3B3.

The accepted r9 plan and its correction/closeout Commits remain immutable ProjectControl inputs.
This plan does not weaken r9's external trust-root requirement, reclassify r8, or infer the
historical no-record invocation.

## Review status

The first independent exact plan review on 2026-09-02 returned `0 blocker / 1 major / 0 minor`.
The plan required proof that the authenticated launcher bytes were the bytes compiled and invoked,
but simultaneously prohibited executing the launcher and allowed only static checks. This made the
required same-byte/replacement evidence unattainable. The correction permits only a bounded offline
synthetic harness over authenticated source bytes and an inert fake bootstrap; it still forbids real
runtime, candidate loading, network, acquisition and persistent side effects. A fresh exact plan
review is required.

A subsequent independent audit also found that source oversized/read limits and the source-side safe
authentication protocol were unspecified: the matrix named those cases, but the plan did not define a
maximum, bounded read budget, or no-follow/fstat/nonblocking procedure before the external Digest.
This correction freezes those ProjectControl bounds and source descriptor procedure below. The plan
received an independent corrected exact re-review of `0 blocker / 0 major / 0 minor`; the owner-authorized
Commit above also received exact-Commit review=`0 blocker / 0 major / 0 minor`. Technical source creation,
r9 handoff and runtime action remain separately gated and unauthorized.

## Problem and bounded objective

The accepted r9 plan requires exact caller-owned launcher bytes and an external SHA-256 before its
pre-load chain can be used. No such source/Digest pair is currently present in the repository or
review context. Reusing rejected r8 bytes or silently treating an agent-generated file as an
external trust root would invalidate the authority boundary.

This plan defines one bounded way to author and freeze a new launcher source while preserving r9's
no-record diagnostic scope. It may produce exactly one source path only after this plan passes
independent review and the repository owner separately authorizes the source-writer step. It must
then freeze the exact bytes and SHA-256, obtain an independent exact source review, and stop before
any r9 bootstrap, manifest or seven candidate files are created.

## Scope and ownership

The ProjectControl writer owns only this plan, `STATUS.md`, `plans/README.md` and
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`. The future source writer owns exactly one path:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r9_launcher.py`

That path is outside the r9 candidate namespace but remains absent until the gates below are
closed. Source ownership transfers to the caller only after the owner accepts the frozen bytes and
external Digest in the review context. The source writer and any future r9 technical writer are
sequential owners; neither may write concurrently, and this plan does not authorize the latter.

## Applicable inputs and authority boundary

Read-only inputs are root `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted TF00 main plan,
accepted r9 plan, accepted publication-order dispatch successor, accepted r24 package/verifier and
trusted tuple, accepted F3A/F3B1/r4 inputs, and the r6-r8 rejected evidence and closeout records.
These are preservation and ProjectControl inputs only. Rejected code, Git objects and current-tree
regeneration are never a trust root.

The source must be compatible with the exact r9 contract: external review gates and owner
authorization precede protected loading; one pinned repository descriptor is retained; bootstrap
bytes are read descriptor-relatively and authenticated before compilation; and the same
authenticated byte object is compiled and invoked. The accepted r9 plan remains the sole authority
for all later bootstrap, manifest, descriptor, r24, candidate and publication semantics.

## Non-goals and prohibitions

- Do not modify r9, r8, r7, r6, accepted r24/F3A/F3B1/r4 inputs, locks, records or observations.
- Do not create the r9 bootstrap, manifest, candidate namespace, tests, marker or record under this
  plan; those require the accepted r9 gates and a separate technical-writer authorization.
- Do not access network or artifacts, retry acquisition, start a service/worker/workflow, bind a
  socket, run T2/T3, execute the launcher against a real bootstrap/candidate/runtime, consume the
  historical r4 invocation, publish output, create a disposition/report, dispatch F3B3 or form
  Blueprint/Contract/Application/Module/Gate/Evidence/BP05 input. Only the explicitly bounded
  offline synthetic harness below may invoke authenticated source bytes.
- Do not use r8 bytes, Git history, a mutable default, a candidate argument, a self-embedded Digest,
  a generated manifest or a recomputed current-tree value as the external source authority.
- Do not add dependencies, native adapters, tracing, proxy/interceptor logic, `sys.settrace`, raw
  exception publication or any attribution mechanism.

## Source contract

The future launcher source must be deterministic, standard-library-only and self-contained. It may
receive only the exact externally frozen review-gate values, owner authorization, expected
bootstrap/manifest Digests, accepted tuple and source paths declared by the reviewed freeze context;
it must reject missing, extra, reordered or substituted gate data. It must not discover authority
through Git or candidate files.

The launcher source boundary is explicit and is frozen by this plan: the source byte object must be
no larger than `262144` bytes (256 KiB), each bounded read request is at most `65536` bytes (64 KiB),
and source authentication permits at most `8` data-read calls plus one `1`-byte growth/EOF probe. The
aggregate returned source bytes may not exceed the declared `st_size` or `262144` bytes; an incomplete
read, non-EOF probe result, post-read size/inode/link drift or any exhausted call budget rejects before
compile. These limits are ProjectControl safety bounds for this source-authoring slice, must be copied
unchanged into the later freeze context, and are not inherited from r9, the candidate manifest or a
current-tree measurement.

Before any bootstrap/candidate load, it must capture one monotonic start and derive one absolute
deadline as the first executable operation in the owner-authorized entry. It must validate all review
gates and explicit owner authorization before helper load, network, scratch or artifact access.
Module imports and CLI argument parsing remain outside that bounded entry and are classified by the
reviewed `cli-argument` boundary.

The source-authentication step for its own file must pin the repository root and traverse every source
path component with `O_DIRECTORY | O_NOFOLLOW`; the final source open must use
`O_RDONLY | O_NONBLOCK | O_NOFOLLOW` (or a reviewed, demonstrably bounded nonblocking equivalent),
followed immediately by `fstat` regular/single-link checks and the frozen size bound above. It must
read that descriptor once under the bounded call budget, hash exactly the returned byte object, and
re-check descriptor identity/size/link count before releasing it; it must never authenticate one source
pathname and reopen that pathname for compilation or invocation.

The source must read the bootstrap from a pinned repository descriptor using component-by-component
`O_DIRECTORY | O_NOFOLLOW` traversal and a final `O_RDONLY | O_NONBLOCK | O_NOFOLLOW` (or reviewed,
demonstrably bounded nonblocking equivalent) open followed immediately by `fstat` regular/single-link checks.
It must read the exact bootstrap bytes once, compare them to the external bootstrap Digest, compile
and invoke those same bytes, and retain/close the pinned root exactly once. It must not authenticate
one pathname and reopen or execute that pathname later. Any post-auth source or bootstrap replacement
must either leave the pinned bytes unchanged or fail at a named identity gate before compile.

The source must not embed its own expected Digest, bootstrap Digest, manifest Digest, r24 tuple or
candidate values. Its exact source bytes and external SHA-256 are maintained in a separate freeze
context and are not generated from the candidate manifest. Source construction, static compilation
and hashing are offline checks. After source creation, a bounded synthetic harness may invoke only
the authenticated source byte object against an inert, in-memory or task-local fake bootstrap; it
must not load a real candidate, access network/artifacts, start a service or create persistent
runtime state. This harness is the only launcher execution permitted by this plan and its fixtures
are not persisted as repository paths.

## Required source-authoring matrix

The source-writer validation must name the first rejecting gate, read count, source/descriptor
ownership and close ledger for each case:

- source root/component/ancestor replacement; source path missing, non-regular, symlinked, multi-link,
  oversized beyond the frozen 256 KiB bound,
  short-read/call-budget exhaustion, non-EOF growth probe, invalid UTF-8/LF, malformed,
  alternate or duplicate source; source Digest missing, malformed, stale, substituted or mismatched;
- source authentication followed by source pathname replacement, proving the compiled/invoked bytes
  are the same immutable byte object and that no pathname reopen can redirect execution;
- the bounded synthetic harness compiles and invokes that same authenticated source byte object with
  a fake bootstrap, records source read/compile/invocation identity and close ledger, and proves a
  post-auth pathname replacement cannot change the invoked bytes;
- import-before-entry, argument parsing before deadline capture, missing/extra/reordered review gates,
  missing owner authorization, helper/network/scratch access before gate validation and Git discovery;
- root pinning, component traversal, ancestor replacement, bootstrap missing/drift/type/size/Digest
  failure, FIFO/special replacement, `O_NONBLOCK` prompt return, pre-read `fstat`, bounded read/EOF,
  borrowed-root lifetime and exactly-once descriptor close;
- compile failure, bootstrap return failure, source exception redaction, deadline/resource overflow,
  bytecode/cache/residue absence and no network/acquisition/service/worker/workflow side effect;
- no-Git projection, exact one-path allowlist, source byte/Digest freeze, independent source review
  target identity and rejection of any r9 technical-path creation or technical-writer handoff.

Generic exception assertions do not earn matrix credit. Every negative case must identify whether
the source-authentication, gate, descriptor, byte-identity, compile, or redaction check rejected it.

## Validation and staged gates

1. Reconfirm branch/HEAD, clean three trees, accepted r9 inputs, exact one-path future allowlist and
   absence of the launcher path and all ten r9 technical paths.
2. **Closed for this plan:** corrected independent exact plan review=`0 blocker / 0 major / 0 minor`
   and exact-Commit review of `3aa69326ef3fc6c65c9de32bcfe93d62e9ea33c5`=`0 blocker / 0 major / 0 minor`.
   Any future non-zero finding permits only a distinct ProjectControl correction and re-review; this
   closeout does not authorize source or technical files.
3. Obtain separate repository-owner authorization for the source-writer step. Create exactly the one
   launcher path, run the offline source matrix and a bounded synthetic harness using only
   in-memory/task-local fake bootstrap bytes, and preserve no real runtime or persistent residue.
4. Freeze the exact launcher bytes and externally supplied `sha256:<64 lowercase hex>` in the review
   context. Verify the source digest independently, record source identity/read/close evidence, and
   obtain independent exact source review=`0 blocker / 0 major / 0 minor`.
5. Only after source review passes may a separate owner authorization and accepted r9 handoff permit
   creation of the bootstrap, manifest and seven candidate files. This plan itself never grants that
   handoff; no r9 technical path is created here.

The source path and any future source Commit require their own explicit repository-owner authorization.
No local Commit, push or external operation is authorized by this plan.

## Stop, rollback and remaining risk

Stop on missing source authority, Digest drift, source/path replacement ambiguity, any r9 path
creation, unauthorized writer, non-zero review, network/runtime side effect, unbounded open/read,
incomplete descriptor ledger or any scope change. Preserve the reviewable diff.

Before a source Commit, rollback is limited to this plan's ProjectControl paths and the explicitly
authorized one-path source creation. After a shared source Commit, correct errors only with a new
indexed successor; never amend or rewrite shared history. Even a reviewed source does not prove
Darwin primitive conformance, runtime safety, historical attribution, F3B2 completion or any higher
maturity. r9 remains the downstream authority and F3B2 remains blocked.
