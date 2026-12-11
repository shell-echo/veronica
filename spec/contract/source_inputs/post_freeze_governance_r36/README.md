# `post_freeze_governance_r36`（CT594 — B20 兼容演进、场景评估与生产治理独立存储）

本包是 accepted r36 `BP05` / `B20` 的第 29 个 `r36_canonical` 包，迁移 `compatibility_v1`、`evaluation_v1`、`production_v1` 三项旧候选（清零全仓 `pending_c4_r36_migration`）。

## 三个严格独立的权威存储（各自独立 SQLite 文件）

1. **`CompatibilityEvolutionStore`**（`BP05 Compatibility Evolution Authority`，迁移 `compatibility_v1`）
   - 签发与撤销 `CompatibilityAssessmentRecord`，强制 C1 90 天最低弃用窗口与全 consumer 迁移双条件，禁止就地重绑同一不可变版本的摘要。
2. **`ScenarioEvaluationStore`**（`BP05 Scenario Evaluation Authority`，迁移 `evaluation_v1`）
   - 签发与撤销 `EvaluationDecisionRecord`，绑定独立的 `freeze_decision_ref`（`BP05 Kernel Freeze Authority`）与外部 `witness_evidence_ref`，`passed` 时要求 `executed_cases >= 1`、`failed_cases == 0`、`unresolved_cases == 0` 且 `blocking_findings == ()`。
3. **`ProductionGovernanceStore`**（`BP05 Production Governance Authority`，与 `BP05 Kernel Freeze Authority` 严格分离，迁移 `production_v1`）
   - 签发与撤销 `ProductionQualificationRecord`，在签发时自包含验真上游 `EvaluationDecisionRecord` 与 `CompatibilityAssessmentRecord`（含 digest、lineage、subject、freeze_decision、撤销与活动时间窗）。

## 严格成熟度边界（Non-goals）

- 所有收据与 outbox publication 固化不可变负向标志：`kernel_frozen=False`、`formal_gate_executed=False`、`deployment_executed=False`、`production_ready=False`、`production_approved=False`。
- 本包仅提供规范存储与边界规则，不代表正式 `ContractArtifactGate` / `KernelFreezeGate` 已执行、Kernel 已冻结、部署资格已获批或生产已批准。
