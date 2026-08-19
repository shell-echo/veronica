# BP00R3 独立 Blueprint 快照重规划

## 状态与阶段

`in_progress`。

这是 Repository ProjectControl 重规划与 acceptance closeout preparation。r5 recursive
Candidate 与 r6 standalone snapshot Candidate 均保持 immutable historical Candidate bytes：
不构成当前 authority，不得进入 D1、D2、D3、D4、acceptance 或 BP01 recovery。

本重规划不撤销 BP01 已完成的 readiness 或 dispatch 历史。BP01 的停止条件仍然
成立：尚未写入任何 BP01 canonical content，旧 execution baseline 不再提供继续
writer 权限。

r6 B1 Candidate 已被 independent read-only review；其 verdict 为 `0 blocker / 1 major /
0 minor`。Major 是 selected package locator、canonical repository-relative member key 与
physical member resolution 没有唯一协议。该 review gate 不满足，r6 不得被修正、amend、
rebind、接受或进入 D1-D4。r7 replan candidate 已独立 review 为 `0/0/0`，其五路径 B1
Candidate 也已独立 review 为 `0/0/0`；owner D1 package-external trusted tuple issuance、
D2 revision-scoped AcceptanceRecord candidate 和 D3 对 exact D2 candidate 的 independent
`0/0/0` review 均已完成。它们不替代下述 D0R1 review 或 D4 owner authorization。

## 问题与目标

旧方向为避免复制少量架构文本，要求 successor 同时解析 r2 dependency input 和
r4 historical-authority closure。这使普通 selected-revision consumption 依赖
recursive provenance、双角色 trust input、historical ADR target 验证和过大的
fail-closed resolver surface。

BP00R3 准备一份完整、显式 selected 的 standalone Blueprint snapshot。selected package
自身包含完整 current canonical member set 和完整有序 effective ADR set。旧 revision
继续是 immutable history，可用于 audit 或 explicit rollback selection，但不再是新
snapshot 的 resolution、canonical Digest、verifier 或 acceptance input。

## Scope

本重规划只允许修改：

1. `STATUS.md`
2. `plans/README.md`
3. 本计划

本次 D0R1 plan-only 修订只锁定 D4 execution envelope；不得创建或修改 Blueprint
canonical bytes、protocol artifact、verifier、fixture、AcceptanceRecord 或 trusted tuple。

## r7 snapshot binding

以下 r7 target 已作为 B1 Candidate materialize；其 canonical content 继续
lifecycle-neutral，D1-D4 的 lifecycle authority 仍独立于 Blueprint bytes：

| 角色 | r7 binding |
|---|---|
| BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0007` |
| Representation | `standalone_snapshot` |
| Metadata identity | `veronica-blueprint-snapshot-metadata-v1` |
| Canonicalization identity | `veronica-blueprint-snapshot-c14n-v1` |
| Snapshot Decision Revision | `ADR-BP00-007-R2` |
| Canonical package path | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/` |

r7 snapshot 是新的 selected revision，不替换任何 earlier package 的 bytes。r6
与 ADR-BP00-007-R1 保持 immutable historical Candidate content，不能成为 r7 的 base、
dependency、effective ADR、Digest、verifier、record 或 tuple input。r7 的 complete
effective ADR set 必须有序包含 ADR-BP00-001-R2 至 ADR-BP00-006-R2，随后为
ADR-BP00-007-R2；R2 payload 必须明确 R1 只保留 historical, non-binding context。

### B1 已锁定 writable path set

r7 replan candidate 经 freeze 与 independent review 达到 `0 blocker / 0 major / 0 minor`，
owner 随后单独授权的 B1 已只创建以下五条路径：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/DECISIONS.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/README.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/verify_revision.py`

前四条是完整 canonical snapshot member set，承载完整 current architecture 和有序
effective Decision Revision set；不得从 prior revision 读取 canonical member。第五条
是 noncanonical、non-authoritative consistency verifier。B1 没有修改 r5、r6、accepted
r2-r4 或 ProjectControl；其五路径边界不授权 registry、index、`current`、`latest`、fixture
directory、AcceptanceRecord 或任何其他路径。

### Snapshot resolution 与最小 Digest 策略

- consumer 显式提供一个 selected tuple：revision identity、expected Blueprint Digest 和
  export root。export root 只是 transport locator，不是 identity；它可以整体迁移。禁止
  Git、directory scan、sibling discovery、mutable alias、registry lookup、fallback 和
  automatic upgrade。
- r7 canonical package path 固定为
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/`，即 exact
  `export_root / canonical_package_path`。canonical member key 是该固定 package path
  加 member filename；physical resolution 只能是 `export_root / canonical_member_key`。
  package path 不随 export root 的迁移而改变。
- r7 verifier 只接收 explicit export root、expected revision identity 与 expected
  Blueprint Digest，并从 exact revision identity 导出固定 canonical package path。它不得
  接收独立、可变或未绑定的 candidate/package locator，也不得由 verifier 自行选择 mapping。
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

r7 verifier 只检查 selected snapshot 的 declared member set、canonical bytes、
Digest、decision declarations，以及可选的 later r7 AcceptanceRecord/trusted tuple。它不
消费 r2-r6 的 package bytes、record、tuple 或 Digest。

其 positive/negative fixture contract 仅覆盖 deterministic selected-snapshot verification
和 repository-shaped portable no-Git export；wrong export-root path mapping、malformed
metadata、wrong selected identity/Digest、missing、duplicate、reordered、substituted 或
changed canonical members、invalid encoding、malformed/incomplete ADR declarations、path
escape，以及 accepted-consumption mode 下 wrong/cross-revision record/tuple。它不要求
recursive、historical-authority 或 ADR-replacement fixtures。

## 既有 Candidate 与 acceptance boundary

r5 recursive Candidate 与 r6 standalone snapshot Candidate 均原样保留，仅供 Repository
history、audit 和 comparison。r6 的 independent review 有未关闭 Major；其 identity、
declared Digest、verifier、review 或任何 prepared non-authoritative proposal 均不能授权
r7 snapshot、作为 r7 acceptance input，或通过 amend、rebind 或 identity reuse 变成 r7。

r7 B1 Candidate 形成时没有 AcceptanceRecord，且 B1 没有自行发行 trusted tuple、宣告
accepted，或把 Git history、review、Digest match 或 ProjectControl state 解释为 lifecycle
authority。owner 随后独立完成 D1；D2 只 materialize exact owner-bound record，D3 只 review
exact D2 candidate。任何 Repository closeout 仍须经过本 D0R1 candidate 的 independent
review，并由 owner 单独授权 D4。

## Review 与阶段边界

历史 r7 replan review gate 已满足并已单独授权 B1；B1/D1/D2/D3 的独立阶段也已分别
闭合。D0R1 形成后仍必须 freeze 为新的 immutable Repository candidate。未参与 D0R1
写入的 independent reviewer 只能审查该 exact D0R1 candidate，不得审查 mutable worktree
或一般 state；只有 `0 blocker / 0 major / 0 minor` 才满足 D0R1 review gate。非零 verdict
一律 fail closed，任何历史 review 均不替代本次 review。即使 D0R1 review 通过，D4 仍需
owner 单独明确授权；D0R1 review、Repository commit 或 Digest match 不自行授权 D4、E、BP01
reconciliation、BP01 `ready`、new dispatch 或 writer baseline。

## D0R1 与 D4 closeout boundary

D0R1 只修订 `STATUS.md`、`plans/README.md` 与本计划，以建立以下 D4 边界；它不执行
D4。D4 只能在 D0R1 exact-candidate independent review 达到 `0 blocker / 0 major / 0 minor`
后，由 owner 另行授权，并且只能修改以下七条路径：

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP00R3_RECURSIVE_BLUEPRINT_REVISION_RESOLUTION.md`
4. `README.md`
5. `docs/README.md`
6. `docs/ROADMAP.md`
7. `docs/TERMINOLOGY.md`

D4 只同步已证明的 Repository lifecycle/navigation facts：r7 selected accepted
BlueprintRevision、其 Blueprint Digest、owner-issued package-external trusted tuple 与
AcceptanceRecord identity/Digest、D2 strict accepted-consumption verification、D3 对 exact
immutable D2 candidate 的 `0 blocker / 0 major / 0 minor` verdict，以及 BP00R3 closeout。
AcceptanceRecord 与 external tuple 独立承担 lifecycle authority；D4 的 Repository review、
Git provenance、status 或 navigation text 不构成 lifecycle authority。D4 不得重复完整
ADR Digest set；只可说明 r7 complete ordered effective ADR bindings 已验证。

D4 不得修改 `spec/blueprint/**`、r7 AcceptanceRecord、r7 canonical members、r7 verifier、
r2-r6、BP01 plan、BP02-BP05 plans、Contract、Application、Module、TF00、Gate/Evidence 或
任何 implementation path。它不执行 E、不将 BP01 变为 `ready`、不 dispatch BP01、不锁定
execution baseline、不开始 BP01 implementation，也不形成 Contract、Application、Module、
TF00、Gate/Evidence、Kernel Freeze、Evaluation 或任何后继 maturity conclusion。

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
- accepted revision-0004 package 与 r7 package 均作为 protected existing Repository
  content。D0R1 不修改 `spec/blueprint/**`；它须保护性验证 r4 与 r7 strict
  accepted-consumption，且 r4 不是 r7 composition、verifier、Digest、ADR、AcceptanceRecord
  或 trust input。
- revision-0002、revision-0003、revision-0005 与 revision-0006 均保持 immutable
  historical revisions，不是 r7 inputs。

## 验证、停止条件与 rollback

本 D0R1 修订须验证 branch/worktree/index/untracked、single worktree、无 Git lock、无
second writer、精确三路径 scope、Markdown relative links、`git diff --check`、r7 strict
accepted-consumption 与 r4 strict accepted-consumption regression；确认 `spec/blueprint/**`、
BP01 canonical content、BP02-BP05 plans 和其他保护面未变。

若三路径 scope 漂移；writer 试图修改 r5/r6 Candidate、r7、任何 accepted revision 或
unlisted path；r4/r7 strict accepted-consumption、tuple、record、r7 D3 verdict 或 protected
inputs 漂移；或 BP01/BP02-BP05 被提前推进，必须立即停止。

提交前可丢弃本 plan-only 变更；提交后只能通过新的显式 plan revision 修正，不重写
history 或修改 accepted packages。

## 剩余风险

standalone snapshot 会复制 canonical text，并要求 explicit selected revision 才能 rollback。
repository-shaped export 允许 export root 整体迁移，但不允许在 export 内任意 relocation
canonical package path。当前 Blueprint 体量下，这是以少量文本重复换取直接 portability、
更小 verifier surface 以及更简单 review/acceptance boundary 的有意取舍。
