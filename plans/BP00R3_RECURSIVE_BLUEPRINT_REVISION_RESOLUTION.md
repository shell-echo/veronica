# BP00R3 独立 Blueprint 快照重规划

## 状态与阶段

`in_progress`。

这是 Repository ProjectControl 重规划。它以未来独立快照取代未 accepted 的 r5
递归 `base_plus_delta` 方向。现有
`veronica-blueprint-kernel-v1-revision-0005` 文件保持 immutable historical
Candidate bytes：不构成当前 authority，不得进入 D1、D2、D3、D4、acceptance 或
BP01 recovery。

本重规划不撤销 BP01 已完成的 readiness 或 dispatch 历史。BP01 的停止条件仍然
成立：尚未写入任何 BP01 canonical content，旧 execution baseline 不再提供继续
writer 权限。

本重规划已形成 immutable Repository candidate，并由未参与写入的 independent reviewer
完成 exact-candidate read-only review，结论为 `0 blocker / 0 major / 0 minor`。该结论
只满足本 replan review gate，不构成 r6 B1、D1-D4、BP01 recovery 或任何 maturity
authorization。

## 问题与目标

旧方向为避免复制少量架构文本，要求 successor 同时解析 r2 dependency input 和
r4 historical-authority closure。这使普通 selected-revision consumption 依赖
recursive provenance、双角色 trust input、historical ADR target 验证和过大的
fail-closed resolver surface。

BP00R3 改为准备一份完整、显式 selected 的 standalone Blueprint snapshot。selected
package 自身包含完整 current canonical member set 和完整有序 effective ADR set。
旧 revision 继续是 immutable history，可用于 audit 或 explicit rollback selection，
但不再是新 snapshot 的 resolution、canonical Digest、verifier 或 acceptance input。

## Scope

本重规划只允许修改：

1. `STATUS.md`
2. `plans/README.md`
3. 本计划

它只建立 future B1 execution envelope，不创建 Blueprint canonical bytes、protocol
artifact、verifier、fixture、AcceptanceRecord 或 trusted tuple。

## 拟议快照 envelope

以下均为 future Candidate target，不是已发行 identity 或 architecture authority：

| 角色 | 拟议 target |
|---|---|
| BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0006` |
| Representation | `standalone_snapshot` |
| Metadata identity | `veronica-blueprint-snapshot-metadata-v1` |
| Canonicalization identity | `veronica-blueprint-snapshot-c14n-v1` |
| Snapshot Decision Revision | `ADR-BP00-007-R1` |
| Package directory | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/` |

future snapshot 是新的 selected revision，不替换任何 earlier package 的 bytes。除非
后续独立授权切片存在具体需求并定义该关系，它不得声称 earlier ADR 已被技术性
replacement、supersession、inheritance 或 validation。特别是
`ADR-BP00-006-R2` 保持 historical accepted content，而非 future snapshot verifier
input。

### Future B1 精确 writable path set

本重规划经独立 review 达到 `0 blocker / 0 major / 0 minor`，且 owner 另行明确
授权 B1 后，B1 才可创建且只能创建以下五条路径：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/DECISIONS.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/README.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/verify_revision.py`

前四条是完整 canonical snapshot member set，承载完整 current architecture 和有序
effective Decision Revision set；不得从 prior revision 读取 canonical member。第五条
是 noncanonical、non-authoritative consistency verifier。B1 不得添加 registry、index、
`current`、`latest`、fixture directory、AcceptanceRecord 或任何其他路径。

### Snapshot resolution 与最小 Digest 策略

- consumer 显式提供一个 selected tuple：revision identity、expected Blueprint Digest 和
  package root。root 只是 transport locator，不是 identity。禁止 Git、directory scan、
  sibling discovery、mutable alias、registry lookup、fallback 和 automatic upgrade。
- snapshot metadata 只声明 version、revision identity、canonicalization identity、
  representation、digest algorithm、declared Blueprint Digest 和有序四项 canonical
  members；没有 direct base、dependency closure、inherited member、origin provenance、
  historical authority、member replacement 或 ADR replacement fields。
- canonical Digest 由 domain separator、有序 member identity/path 和 exact canonical
  bytes 计算。selected README 仅排除自身 declared-Digest value；每个 member 都是
  UTF-8 without BOM、LF-only、exactly one trailing LF。
- `DECISIONS.md` 一次性声明完整有序 effective ADR set 与每项 ADR 自身 canonical
  Digest。snapshot Digest 因而绑定 decision text 和 declared set；后续
  AcceptanceRecord 再一次绑定 exact snapshot Digest 与最终有序 ADR identity/Digest
  bindings，作为 external lifecycle record。
- same-package declared Digest 只证明 deterministic consistency，不是 trust、
  acceptance、release authority 或 package-external trusted tuple 的替代物。

因此持久化的 content-identity surface 仅为 selected snapshot Digest、实际 Decision
文本中的 ADR Digests，以及 acceptance 后的 revision-scoped record 与 external trusted
tuple。ProjectControl status/navigation 不得复制历史 Blueprint/ADR Digest sets。

### Verifier 与 fixture boundary

future verifier 只检查 selected snapshot 的 declared member set、canonical bytes、Digest、
decision declarations，以及可选的 later r6 AcceptanceRecord/trusted tuple。它不消费
r2、r3 或 r4 的 package bytes、record、tuple 或 Digest。

其 positive/negative fixture contract 仅覆盖 deterministic selected-snapshot verification
和 portable no-Git export；malformed metadata；wrong selected identity/Digest；missing、
duplicate、reordered、substituted 或 changed canonical members；invalid encoding；
malformed/incomplete ADR declarations；undeclared discovery；path escape；以及
accepted-consumption mode 下 wrong/cross-revision record/tuple。它不要求 recursive、
historical-authority 或 ADR-replacement fixtures。

## 既有 Candidate 与 acceptance boundary

既有 r5 recursive Candidate 原样保留，仅供 Repository history 和 comparison。其 identity、
declared Digest、verifier、review 或任何先前 prepared non-authoritative proposal 均不能
授权 r6 snapshot、作为 r6 acceptance input 或通过 amend 变成 r6。

future r6 B1 Candidate 没有 AcceptanceRecord，不得自行发行 trusted tuple、宣告
accepted，或把 Git history、review、Digest match 或 ProjectControl state 解释为 lifecycle
authority。任何 later acceptance 仍是 owner 单独授权的 D1-D4 sequence。

## Review 与阶段边界

本三路径重规划已 freeze 为 immutable Repository candidate。未参与写入的 independent
reviewer 已审查 exact candidate，而非 mutable worktree 或一般 state，verdict 为
`0 blocker / 0 major / 0 minor`。任何后续实质 replan 都须重新 freeze 并独立 review；
非零 verdict 一律 fail closed。

该 review gate 已满足后，owner 才可以单独授权 future r6 B1 five-path write。本重规划、
其 review、Repository commit 或 Digest match 仍不自行授权 B1、D1-D4、BP01
reconciliation、BP01 `ready`、new dispatch 或 writer baseline。

## Ownership 与 recovery

BP00R3 拥有 revision packaging、snapshot identity、canonicalization 和 acceptance
boundary；BP01 不得推断或扩展这些规则。

BP01 继续为 `blocked`，恢复顺序固定为：

```text
BP00R3 accepted
  -> BP01 reconciliation candidate
  -> independent read-only review of that exact candidate at 0/0/0
  -> owner-authorized blocked -> ready
  -> separate owner dispatch
  -> ready -> in_progress
  -> new clean/no-lock/no-drift writer baseline
  -> BP01 canonical writer
```

历史 readiness review 和旧 baseline 不满足上述新链；reconciliation candidate 不改变
readiness，且 writer 不得 self-review。

## 适用输入与保护

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、BP01 plan 和
  `spec/blueprint/AGENTS.md`。
- 当前 accepted revision-0004 package 仅作为 protected existing Repository content；
  本重规划只核对它未被修改，不重新执行其 accepted-consumption。它不是 r6
  composition、verifier、Digest、ADR、AcceptanceRecord 或 trust input。
- revision-0002 与 revision-0003 保持 immutable historical revisions，不是 future r6
  inputs。

## 验证、停止条件与 rollback

本重规划须验证 branch/worktree/index/untracked、single worktree、无 Git lock、无 second
writer、精确三路径 scope、Markdown relative links 与 `git diff --check`；确认
`spec/blueprint/**`、BP01 canonical content、BP02-BP05 plans 和其他保护面未变。

若三路径 scope 漂移；writer 试图修改 r5 Candidate 或任何 accepted revision；snapshot
model 需要 base、historical closure、implicit replacement、Git/discovery input 或 unlisted
path；accepted r4 bytes 被修改；或 BP01/BP02-BP05 被提前推进，必须立即停止。

提交前可丢弃本 plan-only 变更；提交后只能通过新的显式 plan revision 修正，不重写
history 或修改 accepted packages。

## 剩余风险

standalone snapshot 会复制 canonical text，并要求 explicit selected revision 才能 rollback。
在当前 Blueprint 体量下，这是以少量文本重复换取 direct portability、更小 verifier
surface 以及更简单 review/acceptance boundary 的有意取舍。
