# BP01 Successor Revision Proposal Envelope

## 状态与性质

`accepted`。这是 r12 的历史 ProjectControl proposal and acceptance envelope；其 proposal、
Repository candidate、review、owner issuance、B1、D0、D1、D2、D3 与 D4 均已闭合。r12 是
当前 selected accepted Blueprint input，BP01 为 `accepted`。本计划记录的 review、Git provenance、
ProjectControl 状态和 verifier output 不构成 lifecycle authority；该 authority 只由 r12
AcceptanceRecord 与 package-external trusted tuple 承担。

本计划在 preparation 时未创建或修改 `spec/blueprint/**`。其 identity、member、path、ADR
和 protocol proposal 已由独立审查与 owner issuance 后的 r12 package 承担；本计划不重新发行、
定义或修改这些 Blueprint facts，也不授权任何后继实现。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、[BP01 plan](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) 和 [BP00R4 protocol](BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md)。
- 当前 accepted BP01/r12 的 selected input、AcceptanceRecord、package-external trusted tuple 和完整 effective ADR set；r11 只保留为本 proposal preparation 的 historical ProjectControl context，不是 r12 的 architecture applicability、base、dependency、canonical source、Digest、record、trust、verifier 或任何其他 input。
- `spec/blueprint/AGENTS.md` 的 canonical member、no-Git export 与 identity immutability boundary。

准备时的 r11 ProjectControl context 不作为 r12 package 的任何 input。r11 package bytes 保持
immutable historical accepted history；r12 的 selected binding 由其自身 package、
AcceptanceRecord 与 external trusted tuple 独立验证。

## Historical proposal and accepted outcome

| Proposal item | Historical proposal; later separately issued for r12 |
|---|---|
| BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0012` |
| physical representation | `standalone_snapshot` |
| metadata protocol | `veronica-blueprint-standalone-successor-metadata-v1` |
| canonicalization | `veronica-blueprint-standalone-successor-c14n-v2` |
| canonical package path | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/` |

`revision-0012`、metadata/canonicalization reuse 和 BP01 ADR identities 在此计划阶段均只是
proposal；后续已按独立 review 和 owner issuance 形成 r12。r12 的 identity、protocol、member、
ordering、Digest、AcceptanceRecord 和 trusted tuple 只能从 r12 package 与 external tuple 消费，
不得由本历史计划重新绑定。

## Historical canonical-member boundary

在 proposal 冻结、independent `0 blocker / 0 major / 0 minor` review 与 owner issuance 后，B1
仅写入以下五个 canonical members；它们现已作为 r12 immutable accepted content 保留：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/DECISIONS.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/README.md`

The package is standalone and self-contained. r11 was historical ProjectControl context during
proposal preparation, but no earlier package is an r12 architecture applicability input, physical
base, inherited-member source, recursive dependency, Git input or Digest input. B1 materialized
all effective content locally; r11 remains lifecycle-neutral historical accepted content.

`ACCEPTANCE_RECORD` was reserved for and later materialized only by D2; it was not a B1 canonical
member. No verifier, fixture, helper, `.py` file, or other implementation path was part of the
B1 allowlist.

## Historical ADR decomposition

The proposal appended these independently reviewable BP01 Decision Revision identities after the
complete r11 effective sequence. They are now part of r12's accepted local effective sequence:

1. `ADR-BP01-001-R1`: WorkflowRun disposition and execution authority.
2. `ADR-BP01-002-R1`: WorkOrder and AgentRun execution semantics, transitions and CAS.
3. `ADR-BP01-003-R1`: multi-agent topology, Spawn, Handoff and control responsibility.
4. `ADR-BP01-004-R1`: Conversation, Context and Memory governance within Platform Governance.
5. `ADR-BP01-005-R1`: Context Engineering source cuts, projection, allocation and quality.
6. `ADR-BP01-006-R1`: Workspace source cuts, fork, merge and conflict ownership.
7. `ADR-BP01-007-R1`: Recovery, resume, checkpoint and unresolved-side-effect boundary.
8. `ADR-BP01-008-R1`: client observation, disconnect, reconnect and reliability handoff.

This decomposition follows independent authority and change reasons. It did not force one ADR per
noun; any later scope change that cannot stay within BP01 ownership requires a new indexed revision.

## r12 effective ADR binding

The historical r11 comparison sequence was exactly:

`ADR-BP00-001-R2`, `ADR-BP00-002-R2`, `ADR-BP00-003-R2`, `ADR-BP00-004-R2`,
`ADR-BP00-005-R2`, `ADR-BP00-006-R2`, `ADR-BP00-007-R2`, `ADR-BP00-008-R4`.

The eight BP01 identities above append in the listed order in r12. No R1 BP00 ADR, historical
r7/r8/r9/r10 ADR, implicit family inference, replacement, reordering, omission, duplication or
substitution is permitted. Payload bytes and declared Digests are verified from r12; this plan
does not invent or restate them.

## Historical verification boundary

The r12 verifier boundary uses an explicit
`(revision_id, expected_blueprint_digest, export_root)` tuple and, for accepted consumption,
the complete package-external trusted tuple and exact record path. It must reject Git,
discovery, sibling packages, independent package locators, `latest`, `current`, fallback,
implicit protocol selection and lifecycle inference. A verifier implementation path is not
part of this plan or the B1 allowlist.

## Completed B0, review and B1 boundary

### B0 proposal candidate

B0 froze this proposal as an immutable Repository candidate. An independent reviewer who did not
write or freeze it reviewed only that exact candidate, not a mutable worktree or general BP01 state;
non-`0/0/0` verdicts failed closed.

### Owner issuance

After the B0 candidate review reached `0/0/0`, the repository owner separately issued the reviewed
BlueprintRevision, BP01 Decision Revision identities and protocol selection, and activated exactly
the five reviewed canonical paths. Proposal review was not issuance, acceptance, trusted tuple,
lifecycle authority or downstream readiness.

### B1 writer

Only after that separate issuance did a separately authorized B1 writer create the five canonical
members. B1 did not choose, renumber, substitute, repair, add or remove any identity, protocol,
member or path, and did not create `ACCEPTANCE_RECORD`, verifier code or fixtures.

## BP01 lifecycle boundary

BP01 is `accepted`; Blueprint architecture content has been accepted in r12, while Application
implementation has not started. The completed sequence was:

```text
proposal candidate
  -> exact-candidate independent review 0/0/0
  -> owner issuance and exact B1 authorization
  -> B1 candidate freeze
  -> independent B1 review
  -> D0 acceptance-envelope candidate and independent review
  -> separately authorized D1-D4 acceptance/closeout
```

None of these steps changes BP02-BP05, starts Contract/Application/Module/TF00/Gate/Evidence,
or creates a maturity conclusion. Historical dispatch baselines are transient provenance and
cannot substitute for future execution authority.

## Completed D0-D4 acceptance lifecycle

### D0 candidate and scope

D0 was a plan-only acceptance-envelope preparation for the frozen r12 B1 Candidate. It changed
only Repository ProjectControl and froze before D1; an independent reviewer reviewed that exact
candidate at `0 blocker / 0 major / 0 minor`. D0 did not alter r12 canonical bytes, issue an
identity or trusted tuple, create an AcceptanceRecord or verifier, or itself claim acceptance.

D0's exact writable path set was limited to:

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
4. `plans/BP01_SUCCESSOR_REVISION_PROPOSAL.md`

Any other tracked, staged, or untracked mutation was a stop condition. This D0 path set did not
authorize D1-D4 paths.

The reviewed r12 content binding is
`veronica-blueprint-kernel-v1-revision-0012` /
`sha256:19696c1c2d914c88e59623abd67e92fd4715398713700fac22f112820c9396dc`.
It uses `standalone_snapshot`,
`veronica-blueprint-standalone-successor-metadata-v1`, and
`veronica-blueprint-standalone-successor-c14n-v2`. These facts identify the D0 review
subject; neither a D0 verdict, Git provenance, ProjectControl state, nor a content Digest
is acceptance or trust authority.

### D1 owner-issued trusted tuple

After D0 passed its independent review, `veronica-repository-owner` separately issued D1's complete
package-external trusted tuple for r12. D1 wrote no Repository file. The tuple cannot be inferred
from a commit, review, ProjectControl text, record path, canonical Digest or prior tuple.

### D2 record materialization

After D1, a separately authorized D2 writer created exactly one noncanonical file and no other
Repository path:

`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0012/ACCEPTANCE_RECORD`

The record must use `veronica-blueprint-acceptance-v1` and
`veronica-blueprint-acceptance-c14n-v1`; bind the exact r12 revision identity and Blueprint
Digest above; and bind the final complete ordered 16-entry effective ADR identity/Digest sequence
declared in r12 `DECISIONS.md`. It must match D1's newly issued package-external tuple exactly.
D2 only materialized and froze that record. It did not change r12 canonical members, synchronize
ProjectControl status or create acceptance authority by itself.

### D3 independent acceptance review

D3 independently and read-only reviewed the exact immutable D2 candidate, including the one-path
change set, record bytes and canonical record Digest, r12's selected tuple and no-Git integrity,
strict accepted-consumption against D1, the complete ordered 16-entry ADR binding and unchanged
canonical members. Its verdict was `0 blocker / 0 major / 0 minor`; that review verdict is not
lifecycle authority.

### D4 closeout boundary

D4 was separately owner-authorized after D3 `0/0/0`. Its exact writable path set was:

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
4. `plans/BP01_SUCCESSOR_REVISION_PROPOSAL.md`
5. `README.md`
6. `docs/README.md`
7. `docs/ROADMAP.md`
8. `docs/TERMINOLOGY.md`

D4 only synchronized proven lifecycle and navigation facts: r12 is the selected accepted Blueprint
input, BP01 is `accepted`, r11 remains an immutable historical accepted standalone snapshot and is
not an r12 base, dependency, canonical source, Digest input, record input or trust authority, and
BP02-BP05 remain `planned`. It did not modify a Blueprint member, AcceptanceRecord, trusted tuple,
verifier, BP00R4 plan, BP02-BP05 plan or implementation path, and did not elevate D3, Git
provenance, ProjectControl or a verifier into lifecycle authority.

### Required checks and stop conditions

D0 and every completed later stage used explicit selected tuples and did not use Git, discovery, sibling
packages, `latest`, `current`, a base chain, or historical records/tuples as r12 verification
inputs, and must preserve r11 strict accepted-consumption as a regression. D0's review and every
later write fail closed on a changed r12 identity/Digest, member set, ordered ADR set, record/tuple
binding, path boundary, clean/no-lock/single-writer environment, or protected r2-r11 content.

Each stage must check actual changed paths, staged and unstaged whitespace, Markdown relative
links where applicable, a clean single-worktree environment without a Git lock or second writer,
and protected `spec/blueprint/**` bytes. Any transient validator used for r12's explicit
no-Git integrity or accepted-consumption check is outside the Repository, noncanonical, and
non-authoritative; it cannot expand a stage's writable path set or become a trust input.

## Scope and non-goals

This historical slice prepared the non-authoritative successor envelope and synchronized navigation
facts. It did not:

- create or modify any Blueprint canonical member, verifier, fixture or AcceptanceRecord;
- issue any BlueprintRevision, ADR, protocol identity, Digest or trusted tuple;
- change accepted r11 bytes or any historical r2-r10 package;
- restore or advance BP01 outside its separately authorized lifecycle;
- start BP02-BP05, Contract, Application, Module, TF00 or Gate/Evidence;
- write Git SHA, parent, HEAD or ancestry into long-lived ProjectControl facts.

## D0 candidate validation

D0 verified the exact four changed paths, clean
index/worktree, single worktree, no lock, no second writer, r11 strict accepted-consumption,
Markdown links, `git diff --check`, and unchanged `spec/blueprint/**`. Stop if r11
identity/Digest/trusted tuple, r12 content binding, BP01 ownership, protocol applicability,
member set, ADR order, path boundary, or workspace state drifts; do not repair an accepted or
immutable Candidate input or widen the allowlist.

## Rollback, deviations and risks

Before freeze, the proposal diff was separately reviewable. After freeze, corrections require a new
explicit ProjectControl slice; immutable Candidate and accepted Blueprint history are never rewritten.
This plan intentionally did not itself issue verifier implementation, payload Digests, AcceptanceRecord
or trusted tuple. Future work remains subject to its own owner authorization and accepted inputs.
