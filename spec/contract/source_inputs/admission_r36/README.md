# `admission_r36` — r36 B02 BP03 `WorkOrderAdmissionStore`

本目录承载 CT581 实现的 accepted r36 B02 `WorkOrderAdmissionStore`（对应 `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md` WorkOrder admission 与 `ADR-BP00-009-R1`），作为旧 `spec/contract/candidates/admission_v1/` 的规范 r36 替代实现，与 `capability_grant_r36`（B03）及 `execution_lifecycle_r36`（B04）构成首个业务闭环的前置链。

## 权威边界与核心不变量

- **唯一 owner**：`BP03 Authorization Authority` 独占 `WorkOrderAdmissionDecision` 的评估、幂等去重、预期缺失检查、撤回与受保护当前/历史读取。
- **不越界写下游状态**：`WorkOrderAdmissionReceipt` 显式固化 `work_order_created=False`、`execution_grant_created=False`、`capacity_reservation_created=False`、`credential_grant_created=False`、`commercial_fact_mutated=False`；BP01 独立消费已准入决定以原子创建 `WorkOrder` 与 root `AgentRun`。
- **三值封闭结果**：仅当 `CommercialIntentSnapshot`、`CommercialGrantSnapshot`、`CommercialGrantStatusSnapshot` 与 `AdmissionPolicyRecord` 全部经受保护 `VerificationFrame` 验签、同 `lineage`、同 `commercial_issuer`、未过期且 `requested_bounds` 严格收缩于三方边界内时，发出 `admitted`；策略拒绝、商业状态非活跃或越界请求发出 `rejected`；商业状态 `unavailable` 发出 `unresolved`。
- **底层共享事务护栏**：100% 复用 `shared_store_r36.sqlite_tx`（经 `technical_accounting_r36.common.open_sqlite_tx`），兼容 CPython 3.9 与 3.13，零裸写 `BEGIN`。

## 边界说明

- 本模块属于受限 C4 规范 `*_r36` 存储实现，不替代真实外部商业系统、时钟服务或正式 `ContractArtifactGate` 结论。
