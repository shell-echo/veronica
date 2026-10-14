# CT56 Contract composition and gap convergence

## Status and delivery boundary

`accepted / composition-assembly-and-gap-analysis-closed`. This independent plan is
indexed before any Contract writes. It advances full Contract verification through
a finite assembly/coverage audit; it does not presuppose that the 55 accepted
repository slices constitute an issued complete Contract.

Delivery phases: (A) reconcile current r27 authority, actual candidate files and
composition gaps; (B) assemble and resolve the complete declared CT01–CT55 artifact
corpus with exact bounded encoding and explicit completeness limitations;
(C) current/no-Git adversarial validation and independent nonwriter reviews.
Full semantic conformance and a real ContractArtifactGate remain blocked by the
concrete gaps found here and require separately indexed implementation slices.

## Applicable authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Member00 identity/stability and one-way authority; member01 owners;
member11 ContractRevision, ContractArtifactGate, exact evidence and completeness;
member12 maturity dependencies. The whole accepted member/ADR set is selected,
not inferred from earlier planning inventories. Relevant domain sections remain
with their original owners when identifying missing joins.

CT00's r26 inventory/encoding design is a historical planning aid. CT01–CT05
remain explicitly r26-bound finite artifacts. CT06–CT55 and CT49's existing typed
resolver are reuse inputs, not architecture authority. This slice must expose
mixed-revision assumptions and cannot silently retarget old artifacts to r27.

## Scope and ownership

* Declare the exact 55-candidate corpus and all its runtime/schema/fixture/test/
  encoding documentation files, preserving original paths and bytes. Validate
  identity, length, Digest, role, ordering, uniqueness and complete physical set.
* Encode bounded JCS groups with deterministic gzip compression of those files into CT49 schema/fixture/conformance members
  and resolve an explicitly synthetic unissued ContractRevision through the actual
  CT49 resolver. Its 64-member resource bound must not be bypassed or relaxed in
  pinned upstream code. Bound compressed and expanded sizes and verify subordinate
  files, not only aggregate Digests. The measured raw corpus is 7,988,598 bytes;
  plain JSON framing exceeds CT49's 8 MiB total bound once paths/metadata are added.
* Audit schema dialect/reference closure offline using the admitted validator;
  retain source authority and distinguish packaging/shape checks from semantic
  tests and actual cross-owner compositions.
* Publish a current, no-Git-readable gap register covering all F00–F11 groups,
  concrete blocking joins, original owners, ordering and verification obligations.
  Separate Contract work from Application/runtime premises and platform maturity.
* Successful assembly must never issue Contract/Gate/permission/freeze flags or
  claim exhaustive predicate coverage. No caller-controlled completeness Boolean
  may turn corpus integrity into semantic conformance.

Contract revision authority retains content ownership; BP05 owns actual Gate
definitions/results and evidence. The new finite adapter owns only its encoding
and artifact checks. Original BP01–BP04 owners retain all facts and decisions.

## Alternatives and non-goals

Reuse CT49 typed resolution, the admitted JSON Schema Draft202012/JCS libraries,
and standard-library bounded I/O/unittest. Directly listing every source file
exceeds CT49's 64-member bound; changing it would invalidate pinned downstream
consumers. Deterministic JCS groups retain every byte/path within existing limits.
Fixed-parameter standard-library gzip supplies lossless compression; canonical
recompression rejects alternate/trailing/concatenated streams. General tar/zip
extraction and a new package manager add unnecessary extraction or dependency
mechanisms. Custom work is only the finite Contract member adapter,
not a serializer/schema engine or mandatory Repository ProjectControl manifest.

No new dependencies, Blueprint changes, retargeting r26 candidates, upstream
edits, rerunning feasibility, actual owner services, Application implementation,
real Gate issuance, deployment, production use, push or public compatibility
promise. Do not rerun expensive unchanged CT55 evidence merely to add test counts.

## Write whitelist and responsibility

Main owns plan/index/status, encoding/core/tests and integration. One implementation
agent may own only `plans/contract_foundation/CT56_COMPOSITION_GAPS.md`; it must
state evidence and unknowns and may not delegate. Independent reviewers inspect
the final exact candidate commit without writing. Whitelist: this plan,
`plans/README.md`, `STATUS.md`, `plans/contract_foundation/CT56_REVIEW.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`spec/contract/candidates/contract_composition_v1/`, and exclusively owned
`plans/contract_foundation/.checks/ct56-*` scratch. All upstream bytes stay unchanged.

## Validation

Validate every declared file and actual directory set; detect omission, insertion,
duplicate paths/identities, wrong roles, incorrect lengths/Digests, noncanonical
ordering, malformed/duplicate-key JSON, links/nonregular paths, escape, resource
overflow and rehashed incomplete groups. Test real CT49 resolution, wrong accepted
ADR bindings, stale protected current inputs, packaging determinism/relocation,
offline schema closure and non-grant results. Run this new suite in the current
tree and a relocated no-Git export with the admitted tool root. Compare relevant
input/output bytes before/after; run `git diff --check`, actual path/whitelist and
document-link checks. Inspect the gap register against source and implementation;
two nonwriter exact-commit reviews are required. All manual Python starts use
`-I -S -B`; no tool install or mixed environment is permitted.

## Stops, rollback, deviations and remaining risks

Stop affected writing on authority/lock/platform drift, a missing sole owner,
unclosed material finding or scope change; update the plan before continuing.
Preserve reviewable changes. Rollback uses a new explicit commit, never reset or
history rewrite. Full original-owner consumption, exhaustive field/predicate/
fixture trace, surface compatibility and complete conformance are not established
by assembly. Existing test results are reused only for unchanged inputs and are
not reported as newly run. No fixed count of later Contract/Application steps is
promised; prioritize successors from the verified gap register.

## Accepted result and continuation

Phases A–C are complete; this finite assembly/audit slice has **zero remaining
items**. All 457 original files and three metadata documents compose through the
unchanged CT49 resolver; all 64 schemas have an offline resolvable reference closure.
Current/no-Git each passed **34 tests and 5 selected fixture scenarios**; fixtures
repeat the test subset. All four exits were zero. The **501** runtime files and
complete **1,469**-file export matched before/after; all **495** upstream runtime
files are unchanged. Two independent nonwriter reviews each returned
**0 Critical / 0 Major / 0 Minor**. See [review](contract_foundation/CT56_REVIEW.md).

The [gap register](contract_foundation/CT56_COMPOSITION_GAPS.md) is the current
F00–F11 continuation map, not a completed per-predicate trace. The next independently
indexed work should establish the r26→r27 foundation compatibility bridge and
bidirectional accepted-obligation/surface/check trace, then close required owner
consumption edges in dependency order. Formal positive reachability must respect
r27's zero-public-target baseline; missing architecture permission returns to its
Blueprint owner. Full Contract semantic conformance, ContractArtifactGate,
Application and platform maturity remain incomplete. Local delivery only; no push.
