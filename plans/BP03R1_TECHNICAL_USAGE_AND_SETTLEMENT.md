# BP03R1 Technical usage 与 settlement boundary

## 状态

`planned`。等待 BP03/r17 accepted 后重新执行 readiness reconciliation；当前无 writer。

## 目标

定义 vendor-neutral PlatformTechnicalOperation、TechnicalUsage source/entry/adjustment、Budget 授权引用、
SettlementScope closure/reopen、UsageFinalization 与 NoUsageAttestation 的 BP03-owned semantic authority，
并把可靠 ledger persistence、late observation reconciliation 和 capacity 留给 BP04。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划及未来 accepted BP03 successor。
- r16 的 business/platform separation、Accounting Authority seam、authoritative/audit/recording/telemetry
  separation 和 unresolved usage fail-closed。
- [BP04 计划](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)只作为 downstream reliability consumer。

## Scope

- 区分商业 Entitlement/结算、平台 Budget、capacity 与 TechnicalUsage；Provider observation 不是账本权威。
- 定义 immutable occurrence/source/entry、original/correction/reversal、same-scope/unit、strict backward
  acyclic linkage、idempotency 和 current watermarks。
- 定义 closure、等待窗口、late usage、reopen、finalization、settlement evidence/no-usage 的唯一 semantic
  decision；pending/unknown/possibly-dispatched 禁止假零用量。
- 向 BP04 提供 adjustment/closure directed inputs，不拥有持久化重试、dispatch reconciliation 或 capacity。

## Non-goals

- 不定义 BP03 authorization/Credential、BP03R2 data、BP03R3 content security 或 BP04 ledger reliability。
- 不选择计费系统、数据库或 telemetry backend，不创建 Contract、Application、Gate/Evidence 或实现。

## 所有权边界

本计划与 `plans/README.md`、`STATUS.md` 是未来 readiness ProjectControl 范围；Blueprint exact paths 必须在
BP03 accepted 后另行冻结并授权。其他路径只读。

## 验证与审查

- 覆盖 duplicate/conflicting source、late/unknown usage、cross-scope/unit、cycle、over-reversal、closure/
  reopen/finalization/no-usage、stable ordering/sum 和 Provider/telemetry non-authority。
- exact ProjectControl 与未来 Blueprint candidates 均需未参与修改者安全/可靠性审查；非零 finding fail closed。

## 停止条件

- BP03 未 accepted/漂移，或 semantic Accounting Authority 与 BP04 ledger reliability 无法分离。
- TechnicalUsage 必须 token-only、Provider/telemetry observation 必须成为账本权威，或 unknown dispatch 可形成零用量。

## Rollback

提交前只撤销获准 allowlist；提交后使用新 Commit，已被下游消费时先索引 rollback/successor。

## 偏差

- 从原 BP03 拆出，以隔离 authorization 与 accounting transaction/closure authority。

## 剩余风险

- Provider late usage、单位差异和不可验证 no-usage 可能要求永久 unresolved 或拒绝 settlement。
- BP04 的真实存储/对账限制可能要求新 Blueprint successor，但不能反向修改 accepted accounting semantics。
