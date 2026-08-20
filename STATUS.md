# Veronica 项目状态

> 最后更新：2026-08-19

Veronica 仍处于 Blueprint architecture design。BP00、BP00R1、BP00R2 与 BP00R3 已
`accepted`；BP00R4 为 `in_progress`；BP01 为 `blocked`；BP02-BP05 为 `planned`。r5 recursive Candidate 与 r6
standalone snapshot Candidate 均保持 unaccepted immutable history，不得进入 acceptance。
BP00R3 已以 r7 standalone snapshot 完成 B1、owner D1 package-external trusted tuple
issuance、D2 revision-scoped AcceptanceRecord、D3 exact-candidate independent `0 blocker /
0 major / 0 minor` review 与 D4 Repository closeout。r7 是当前 selected accepted
Blueprint input。BP00R4 只计划补足 future standalone successor snapshot 的发行和验证
authority；尚未写入 BP01 canonical content 或 implementation，旧 execution baseline 不再提供
继续 writer 权限。

## 当前切片

| 切片 | 状态 | 当前原因 |
|---|---|---|
| BP00 | `accepted` | accepted Blueprint baseline 与其 lifecycle record 已闭合。 |
| BP00R1 | `accepted` | historical packaging/evolution revision，不是当前 downstream input。 |
| BP00R2 | `accepted` | 历史 accepted Blueprint revision；保留其 revision-scoped record 与 owner-issued external tuple。 |
| BP00R3 | `accepted` | r7 的 B1、D1、D2、D3 与 D4 已闭合；当前 selected accepted Blueprint input 为 r7。 |
| BP00R4 | `in_progress` | r8、r9 与 r10/ADR-BP00-008-R1/R2/R3 均保持 immutable、unaccepted historical Candidates；r10 B1 review 为 `0 blocker / 1 major / 0 minor`。新的 r11/ADR-BP00-008-R4 path-boundary correction proposal 继续使用 c14n-v2，B1 仅规划四个 Markdown canonical members，verifier implementation deferred；该 ProjectControl correction 需重新冻结并独立审查，B1 和任何 Blueprint 写入仍未授权。 |
| BP01 | `blocked` | 等待 BP00R4 accepted，以及独立的 post-BP00R4 reconciliation、review、readiness transition、dispatch 与新 baseline chain。 |
| BP02-BP05 | `planned` | 等待各自声明的 accepted upstream Blueprint input。 |

## 当前 accepted upstream input

当前 selected accepted BlueprintRevision 为
`veronica-blueprint-kernel-v1-revision-0007`，canonical Digest 为
`sha256:b9ced7debc0b6e9350e0215f0f54827405d8a84a3bbc7314d1452b363c814fd2`。
其 package-external acceptance authority 是 `veronica-repository-owner`；
AcceptanceRecord/trusted record identity 为 `9f02210e-3a17-45ce-a542-21fc30eed1f5`，canonical
record Digest 为 `sha256:308e823b9066ffbb0fb3bd21d2973113ce32cc3fa9a7145e47586021565499a9`。
D2 strict accepted-consumption 已验证该 binding，D3 对 exact immutable D2 candidate 的独立
只读 verdict 为 `0 blocker / 0 major / 0 minor`，完整有序 r7 effective ADR binding 也已
验证。AcceptanceRecord 与 package-external tuple 承担 lifecycle authority；这些 Digest、
Repository review 与状态文档不构成 trust anchor 或 maturity conclusion。

accepted revision-0004 仍是 immutable historical accepted revision，但不再是当前 selected
downstream input，也不是 r7 的 base、dependency、effective member、ADR、Digest、record、tuple
或 verifier input。

## 未关闭风险

- r5 与 r6 Candidate 均保持 immutable historical content。r6 review 的 package-locator
  Major 仅由新的 r7 standalone snapshot 闭合；r6 与 ADR-BP00-007-R1 仍不得 rebind、repair
  in place、accept 或成为 r7 input。
- BP01 继续 `blocked`。恢复只能依次经过新的 reconciliation candidate、对该 exact candidate
  的 independent `0/0/0` readiness review、owner-authorized `blocked -> ready`、separate
  dispatch、`ready -> in_progress` 与新的 clean/no-lock/no-drift writer baseline。旧
  readiness reviews、dispatch 和 baseline 均不授权 recovery、writer 或 canonical content。
- BP00R4 的 r8 B1 review 发现一个 ProjectControl Major：已发行的 c14n-v1 同时要求 r7 R2
  ADR payload byte-for-byte copy 和 `## <identity>: ` heading，然而 r7 的 immutable payload
  headings 不含 Decision Revision suffix，二者不能同时满足。此前 r9/`ADR-BP00-008-R2`
  Candidate 的 B1 review 又发现其 canonical ADR payload 仍使用 “matching ADR heading” 的
  歧义，r10 Candidate 的 B1 review 进一步发现 verifier 未拒绝额外的 foreign identity field，
  故 r8、r9、r10 及其 R1/R2/R3 identities 均保持 immutable、unaccepted historical Candidate，
  不被修复/重绑，也不成为 current input、base、dependency、acceptance 或 trust authority。
  新的 finding-resolution proposal 改用 `veronica-blueprint-kernel-v1-revision-0011`、
  `ADR-BP00-008-R4`，继续使用 c14n-v2；只修复 verifier 对 exactly-one identity field 的执行，
  不改变 c14n-v2 语义。r11/R4/c14n-v2 的 exact issuance 与 writer activation 仍须在新的
  exact candidate 独立 `0/0/0` review 后由 owner 明确完成。
- Contract、Application、Module、TF00、Gate/Evidence、Kernel Freeze、Evaluation 和
  所有后继 maturity conclusion 均未开始。
