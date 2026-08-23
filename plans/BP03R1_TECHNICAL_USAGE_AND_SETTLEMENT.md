# BP03R1 Technical usage 与 settlement boundary

## 状态

`planned`。等待 BP03/r17 accepted 后重新执行 readiness reconciliation；当前无 writer。

## 目标

定义 vendor-neutral PlatformTechnicalOperation、TechnicalUsage source/entry/adjustment、Budget authorization/
ledger/adjustment、SettlementScope closure/reopen、UsageFinalization 与 NoUsageAttestation 的 BP03-owned
semantic authority，并把可靠 ledger persistence、late observation reconciliation 和 capacity 留给 BP04。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划及未来 accepted BP03 successor。
- r16 的 business/platform separation、Accounting Authority seam、authoritative/audit/recording/telemetry
  separation 和 unresolved usage fail-closed。
- [BP04 计划](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)只作为 downstream reliability consumer。

## Scope

- 区分商业 Entitlement/结算、平台 Budget、capacity 与 TechnicalUsage；Provider observation 不是账本权威，
  capacity admission/reservation 也不能创建或修改 Budget ledger。
- 定义 immutable PlatformTechnicalOperation occurrence/source、TechnicalUsageEntry、BudgetLedgerEntry、
  original/correction/reversal、same-scope/dimension/unit、strict backward acyclic linkage、idempotency 和
  semantic current watermark。TechnicalUsage 与 Budget entries 是不同 ledger facts，不能相互替代。
- BP03R1 Accounting Authority 是 `TechnicalUsageAdjustmentDecision` 与 `BudgetLedgerAdjustmentDecision` 的
  唯一 semantic producer；每项 decision 绑定 exact source/entry、scope/lineage、dimension/unit、reason、
  idempotency、expected-current 与 authorization。denied/unresolved 不授权 Entry 或 watermark 推进；
  over-reversal、cycle、cross-scope/unit 或不同 payload 重用 idempotency fail closed。
- 定义 closure、等待窗口、late usage、reopen、finalization、settlement evidence/no-usage 的唯一 semantic
  decision；pending/unknown/possibly-dispatched 禁止假零用量。
- 向 BP04 提供 exact usage/budget adjustment 与 closure directed inputs；BP04 只拥有 Entry/账本水位的可靠
  持久化事务、dispatch/late-observation reconciliation、retry 和 capacity，不得反向定义 adjustment 语义。

## Non-goals

- 不定义 BP03 authorization/Credential、BP03R2 data、BP03R3 content security 或 BP04 ledger reliability。
- 不选择计费系统、数据库或 telemetry backend，不创建 Contract、Application、Gate/Evidence 或实现。

## 所有权边界

本计划与 `plans/README.md`、`STATUS.md` 是未来 readiness ProjectControl 范围；Blueprint exact paths 必须在
BP03 accepted 后另行冻结并授权。其他路径只读。

## 验证与审查

- 覆盖 TechnicalUsageAdjustmentDecision 与 BudgetLedgerAdjustmentDecision 的 allowed/denied/unresolved
  producer、expected-current、Decision/Entry/watermark boundary、duplicate/conflicting source、late/unknown
  usage、cross-scope/dimension/unit、cycle、over-reversal、denied-no-entry、closure/reopen/finalization/no-usage、
  stable ordering/sum，以及 Provider/telemetry/capacity non-authority。
- exact ProjectControl 与未来 Blueprint candidates 均需未参与修改者安全/可靠性审查；非零 finding fail closed。

## 停止条件

- BP03 未 accepted/漂移，或 TechnicalUsage/Budget semantic Accounting Authority 与 BP04 ledger persistence/
  reconciliation 无法分离，或 `BudgetLedgerAdjustmentDecision` 没有唯一 BP03R1 producer。
- TechnicalUsage 必须 token-only、Provider/telemetry observation 必须成为账本权威，或 unknown dispatch 可形成零用量。

## Rollback

提交前只撤销获准 allowlist；提交后使用新 Commit，已被下游消费时先索引 rollback/successor。

## 偏差

- 从原 BP03 拆出，以隔离 authorization 与 accounting transaction/closure authority。

## 剩余风险

- Provider late usage、Budget/usage 单位差异和不可验证 no-usage 可能要求永久 unresolved 或拒绝 settlement。
- BP04 的真实存储/对账限制可能要求新 Blueprint successor，但不能反向修改 accepted accounting semantics。
