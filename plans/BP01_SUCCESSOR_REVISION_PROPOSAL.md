# BP01 Successor Revision Proposal Envelope

## 状态与性质

`in_progress`。这是 BP01 的 plan-only successor proposal preparation，不是
Blueprint issuance、canonical writer authorization 或 acceptance。Proposal、其
Repository candidate、review、owner issuance、B1 writer、D1-D4 与 BP01 lifecycle
state 分开治理。

本计划不创建或修改 `spec/blueprint/**`。它只为后续 B0 candidate 锁定一个有限的
非权威 proposal surface，并同步当前导航事实。Proposal 中的 identity、member、path、
ADR 和 protocol 选择均为待独立审查、待 owner issuance 的建议，不是当前 Blueprint
authority。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、[BP01 plan](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) 和 [BP00R4 protocol](BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md)。
- accepted BP00R4/r11 的 selected input、AcceptanceRecord、package-external trusted tuple 和完整 effective ADR set。
- `spec/blueprint/AGENTS.md` 的 canonical member、no-Git export 与 identity immutability boundary。

当前 accepted upstream 只作为 proposal 的语义输入，不作为未来 package 的 base、dependency
或 runtime discovery input。r11 的 package bytes 保持 immutable。

## Proposal identity

| Proposal item | Non-authoritative proposal |
|---|---|
| BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0012` |
| physical representation | `standalone_snapshot` |
| metadata protocol | `veronica-blueprint-standalone-successor-metadata-v1` |
| canonicalization | `veronica-blueprint-standalone-successor-c14n-v2` |
| canonical package path | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/` |

`revision-0012`、metadata/canonicalization reuse和所有 BP01 ADR identity 均只是 proposal。
Proposal 不发行 identity、不计算 declared Digest、不创建 AcceptanceRecord 或 trusted tuple。
任何 identity、protocol、member、ordering 或 path 变化都必须形成新的 ProjectControl
proposal candidate 并重新独立审查。

## Exact canonical member proposal

Future B1 may write exactly these five canonical members, and no other path, only after
the proposal is frozen and independently reviewed at `0 blocker / 0 major / 0 minor`,
and the repository owner separately issues the exact reviewed identities and allowlist:

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/DECISIONS.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/README.md`

The package is standalone and self-contained. r11 is the accepted semantic upstream for
proposal preparation, but no earlier package is a physical base, inherited-member source,
recursive dependency, Git input or Digest input for the future package. B1 must materialize
all effective content locally and preserve the accepted r11 lifecycle-neutral boundaries.

`ACCEPTANCE_RECORD` is reserved for a later D2 boundary and is not a B1 writable member.
No verifier, fixture, helper, `.py` file, or other implementation path is part of this
canonical-member or B1 allowlist.

## Proposed ADR decomposition

The proposal appends these new, independently reviewable BP01 Decision Revision identities
after the complete inherited r11 effective sequence. They are proposal identities only:

1. `ADR-BP01-001-R1`: WorkflowRun disposition and execution authority.
2. `ADR-BP01-002-R1`: WorkOrder and AgentRun execution semantics, transitions and CAS.
3. `ADR-BP01-003-R1`: multi-agent topology, Spawn, Handoff and control responsibility.
4. `ADR-BP01-004-R1`: Conversation, Context and Memory governance within Platform Governance.
5. `ADR-BP01-005-R1`: Context Engineering source cuts, projection, allocation and quality.
6. `ADR-BP01-006-R1`: Workspace source cuts, fork, merge and conflict ownership.
7. `ADR-BP01-007-R1`: Recovery, resume, checkpoint and unresolved-side-effect boundary.
8. `ADR-BP01-008-R1`: client observation, disconnect, reconnect and reliability handoff.

This decomposition follows independent authority and change reasons. It does not force
one ADR per noun, and it must be reconsidered if a proposed decision cannot stay within
BP01 ownership or requires a new BP00 revision.

## Effective ADR proposal

The inherited sequence is exactly:

`ADR-BP00-001-R2`, `ADR-BP00-002-R2`, `ADR-BP00-003-R2`, `ADR-BP00-004-R2`,
`ADR-BP00-005-R2`, `ADR-BP00-006-R2`, `ADR-BP00-007-R2`, `ADR-BP00-008-R4`.

The eight proposed BP01 identities above append in the listed order. No R1 BP00 ADR,
historical r7/r8/r9/r10 ADR, implicit family inference, replacement, reordering, omission,
duplication or substitution is permitted. Payload bytes and declared Digests are B1/D1
responsibilities after owner issuance; this plan does not invent them.

## Verification boundary

The future verifier boundary is protocol-only at this stage. It must accept an explicit
`(revision_id, expected_blueprint_digest, export_root)` tuple and, for accepted consumption,
the complete package-external trusted tuple and exact record path. It must reject Git,
discovery, sibling packages, independent package locators, `latest`, `current`, fallback,
implicit protocol selection and lifecycle inference. A verifier implementation path is not
part of this proposal, so no `.py` path is created or pre-authorized.

## B0, review and B1 boundary

### B0 proposal candidate

B0 freezes this exact proposal as one immutable Repository candidate. The independent
reviewer must not have written or frozen it and must review only that exact candidate,
not a mutable worktree or general BP01 state. Any verdict other than `0 blocker / 0 major /
0 minor` fails closed.

### Owner issuance

After the exact B0 candidate review reaches `0/0/0`, the repository owner may separately
issue the reviewed BlueprintRevision, BP01 Decision Revision identities and reused protocol
selection, and activate exactly the five reviewed canonical paths. Proposal review is not
issuance, acceptance, trusted tuple, lifecycle authority or downstream readiness.

### B1 writer

Only after that separate issuance may a separately authorized B1 writer create the five
canonical members. B1 cannot choose, renumber, substitute, repair, add or remove any identity,
protocol, member or path. B1 does not create `ACCEPTANCE_RECORD`, verifier code or fixtures.

## BP01 lifecycle boundary

BP01 remains `in_progress` while this proposal is prepared. Canonical implementation has not
started. The sequence after proposal preparation is:

```text
proposal candidate
  -> exact-candidate independent review 0/0/0
  -> owner issuance and exact B1 authorization
  -> B1 candidate freeze
  -> independent B1 review
  -> D1-D4 acceptance/closeout
```

None of these steps changes BP02-BP05, starts Contract/Application/Module/TF00/Gate/Evidence,
or creates a maturity conclusion. The current dispatch baseline is transient provenance and
cannot substitute for a new B1 writer-time clean/no-lock/no-drift baseline.

## Scope and non-goals

This slice only prepares the non-authoritative successor envelope and synchronizes navigation
facts. It does not:

- create or modify any Blueprint canonical member, verifier, fixture or AcceptanceRecord;
- issue any BlueprintRevision, ADR, protocol identity, Digest or trusted tuple;
- change accepted r11 bytes or any historical r2-r10 package;
- restore or advance BP01 beyond `in_progress`;
- start B1, D1-D4, BP02-BP05, Contract, Application, Module, TF00 or Gate/Evidence;
- write Git SHA, parent, HEAD or ancestry into long-lived ProjectControl facts.

## Validation and stop conditions

Before and after this plan-only candidate, verify the exact changed paths, clean index/worktree,
single worktree, no lock, no second writer, r11 strict accepted-consumption, Markdown links,
`git diff --check`, and unchanged `spec/blueprint/**`. Stop if r11 identity/Digest/trusted tuple,
BP01 ownership, protocol applicability, member set, ADR order, path boundary or workspace state
drifts; do not repair accepted input or widen the allowlist.

## Rollback, deviations and risks

Before freeze, discard only this uncommitted proposal diff. After freeze, use a new explicit
ProjectControl correction or superseding proposal; never rewrite the candidate or accepted
Blueprint history. The proposal intentionally leaves verifier implementation, payload Digests,
AcceptanceRecord and trusted tuple for later authorized stages. The main remaining risk is that
the B0 reviewer may reject the proposed decomposition or the five-member package; that rejection
must remain immutable history and cannot be repaired in place.
