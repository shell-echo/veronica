# Veronica 项目状态

> 最后更新：2026-08-20

Veronica 仍处于 Blueprint architecture design。BP00、BP00R1、BP00R2、BP00R3 与 BP00R4 已
`accepted`；BP01 为 `in_progress`；BP02-BP05 为 `planned`。r5、r6、r8、r9 与 r10
standalone snapshot Candidates 均保持 unaccepted immutable history，不得进入 acceptance。
BP00R4 已以 r11 standalone snapshot 完成 B1、owner D1 package-external trusted tuple
issuance、D2 revision-scoped AcceptanceRecord、D3 exact-candidate independent `0 blocker /
0 major / 0 minor` review 与 D4 Repository closeout。r11 是当前 selected accepted
Blueprint input。BP01 post-BP00R4 reconciliation candidate 已完成 independent `0/0/0` review，
owner 已完成 separate dispatch，并已从 clean/no-lock/no-drift 现场在可见任务上下文建立
execution baseline。r12 B1 Candidate 已完成 independent `0/0/0` content review；当前正在为
其准备 D0 acceptance envelope，r12 仍是 unaccepted immutable Candidate，D1-D4 尚未开始。
BP01 canonical implementation 仍未开始，canonical writer 仍需独立授权与 writer-time 现场核验；
旧 readiness、baseline 和 writer boundary 不再提供继续执行权限。

## 当前切片

| 切片 | 状态 | 当前原因 |
|---|---|---|
| BP00 | `accepted` | accepted Blueprint baseline 与其 lifecycle record 已闭合。 |
| BP00R1 | `accepted` | historical packaging/evolution revision，不是当前 downstream input。 |
| BP00R2 | `accepted` | 历史 accepted Blueprint revision；保留其 revision-scoped record 与 owner-issued external tuple。 |
| BP00R3 | `accepted` | r7 的 B1、D1、D2、D3 与 D4 已闭合；r7 保持历史 accepted revision。 |
| BP00R4 | `accepted` | r11 standalone snapshot 已完成 B1、D1、D2、D3 与 D4 closeout；r11 为当前 selected accepted Blueprint input。r8、r9 与 r10/ADR-BP00-008-R1/R2/R3 保持 immutable、unaccepted historical Candidates。 |
| BP01 | `in_progress` | post-BP00R4 reconciliation、exact-candidate independent `0/0/0` review、readiness transition 与 separate owner dispatch 已闭合；r12 B1 Candidate 已通过 content review，D0 acceptance envelope 正在准备。r12 尚未 accepted，dispatch-time baseline 只属于任务上下文，canonical writer 仍需独立授权与新的 writer-time 核验。 |
| BP02-BP05 | `planned` | 等待各自声明的 accepted upstream Blueprint input。 |

## 当前 accepted upstream input

当前 selected accepted BlueprintRevision 为
`veronica-blueprint-kernel-v1-revision-0011`，canonical Digest 为
`sha256:665147226cc17a5da9baa6a679e3788d37938f7b716062936fe214582d69ffeb`。
其 package-external acceptance authority 是 `veronica-repository-owner`；
AcceptanceRecord/trusted record identity 为 `61e38343-a3fc-46ea-9d88-c6c9dc166405`，canonical
record Digest 为 `sha256:3f69e0caae878730a4164b5976d4483f73b182248e43e26ff83f6c5d09f135a0`。
D2 strict accepted-consumption 已验证该 binding，D3 对 exact immutable D2 candidate 的独立
只读 verdict 为 `0 blocker / 0 major / 0 minor`，完整有序 r11 effective ADR binding 也已
验证（ADR-BP00-001-R2 至 ADR-BP00-007-R2，随后 ADR-BP00-008-R4）。AcceptanceRecord 与 package-external tuple 承担 lifecycle authority；这些 Digest、
Repository review 与状态文档不构成 trust anchor 或 maturity conclusion。

accepted revision-0004 与 r7 仍是 immutable historical accepted revisions，但不再是当前
selected downstream input。r7 不作为 r11 的 base、dependency、canonical source、Digest
input、record input 或 trust authority。

## 未关闭风险

- r5、r6、r8、r9 与 r10 Candidate 均保持 immutable historical content。r6 review 的
  package-locator Major 由 r7 standalone snapshot 闭合；r7 现为历史 accepted input，r11
  为当前 selected accepted input。历史 Candidate 与 ADR-BP00-008-R1/R2/R3 均不得 rebind、
  repair in place、accept 或成为 r11 当前 authority。
- BP01 为 `in_progress`，successor proposal 正在准备，但 canonical implementation 尚未开始。
  本次 owner dispatch 已在 clean/no-lock/no-drift 现场建立 transient execution baseline；该事实不授权 canonical writer，
  也不豁免其后独立 writer authorization 与当时新的 clean/no-lock/no-drift writer-time baseline。
  r12 B1 Candidate 的 independent `0/0/0` content review 不发行 acceptance 或 trusted tuple；
  D0 acceptance envelope 必须先冻结并经 independent review，之后才可能由 owner separately
  issue D1 tuple。旧 readiness reviews、dispatch 和 baseline 均不授权 recovery、writer 或
  canonical content。
- BP00R4 的 r8 B1 review 发现一个 ProjectControl Major：已发行的 c14n-v1 同时要求 r7 R2
  ADR payload byte-for-byte copy 和 `## <identity>: ` heading，然而 r7 的 immutable payload
  headings 不含 Decision Revision suffix，二者不能同时满足。此前 r9/`ADR-BP00-008-R2`
  Candidate 的 B1 review 又发现其 canonical ADR payload 仍使用 “matching ADR heading” 的
  歧义，r10 Candidate 的 B1 review 进一步发现 verifier 未拒绝额外的 foreign identity field，
  故 r8、r9、r10 及其 R1/R2/R3 identities 均保持 immutable、unaccepted historical Candidate，
  不被修复/重绑，也不成为 current input、base、dependency、acceptance 或 trust authority。
  r11/ADR-BP00-008-R4 已按 c14n-v2 完成 exact issuance、B1 writer、D1-D3 review 与 D4
  closeout；该流程只修复 verifier 对 exactly-one identity field 的执行，不改变已接受的
  c14n-v2 语义。
- Contract、Application、Module、TF00、Gate/Evidence、Kernel Freeze、Evaluation 和
  所有后继 maturity conclusion 均未开始。
