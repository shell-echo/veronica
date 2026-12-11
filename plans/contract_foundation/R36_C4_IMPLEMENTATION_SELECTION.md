# r36 C4 唯一现行实现选定与 110 候选归并收口报告

本报告由 [CT579](../CT579_R36_C4_CANDIDATE_CONSOLIDATION_AND_SELECTION.md) 生成，依据 [CONTRACT_DECLARATION.md](CONTRACT_DECLARATION.md)（`A01–A08` / `B00–B20`）、[CANDIDATE_DISPOSITION.md](CANDIDATE_DISPOSITION.md)（110 项 `55/46/7/2` 处置）与 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) C4 退出条件，将 `spec/contract/candidates/` 下全部 **110 个旧候选目录** 与 `spec/contract/source_inputs/` 下全部 **40 个实现目录** 固化为机器可核验的唯一现行实现选定关系，并由 [test_c4_selection_integrity.py](../../spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py) 在 CPython 3.9 与 3.13 下持续机器校验。

> **成熟度声明**：本报告属于阶段 C（C4 唯一现行实现选定与旧候选归并盘点），不声明 C4 或 C5 已退出，不删改 `spec/contract/candidates/` 原目录或锁文件，不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 尚未执行的事实。

## 1. 机器核验总览

### 1.1 `spec/contract/candidates/` 110 个旧候选状态分布
完整逐行总账见 [r36_c4_candidate_selection.csv](traceability/r36_c4_candidate_selection.csv)：

| C4 状态 | 数量 | 口径说明 |
|---|---:|---|
| `migrated_r36_core` | 101 | 全部 101 项应迁移/归并候选均已在 `spec/contract/source_inputs/*_r36` 中具备独立 r36 核心实现或本地 SQLite 权威存储 |
| `migrated_r36_partial` | 0 | **已清零**（全仓 B00–B20 无剩余 `partial` 候选） |
| `pending_c4_r36_migration` | 0 | 全部 101 项应迁移/归并候选均已映射到规范 `*_r36` 模块，且全仓旧 r34 待升级目录与 `partial` 候选均已清零（`0 r34_unique_pending_r36_upgrade` / `0 partial`） |
| `reference_only` | 7 | C1 核定为 `验证参考`，不作为规范 producer，`selected_r36_module` 强制为空 |
| `excluded` | 2 | C1 核定为 `排除`（`contract_composition_v1`、`proof_history_capacity_v1`），原目录保留只读，`selected_r36_module` 强制为空 |
| **合计** | **110** | 与 `CANDIDATE_DISPOSITION.md`（`选用改编 55 / 归并 46 / 验证参考 7 / 排除 2`）双向 100% 一致 |

### 1.2 `spec/contract/source_inputs/` 40 个目录分层清单
完整逐行清单见 [r36_c4_source_inputs_inventory.csv](traceability/r36_c4_source_inputs_inventory.csv)：

| 分层 (`tier`) | 数量 | 目录列表 |
|---|---:|---|
| `r36_canonical` | 31 | `admission_r36`, `approval_use_r36`, `artifact_eligibility_r36`, `assessment_environment_r36`, `capability_governance_r36`, `capability_grant_r36`, `capacity_r36`, `context_r36`, `contract_closure_r36`, `contract_subject_r36`, `credential_r36`, `data_handling_r36`, `dispatch_r36`, `evidence_trust_r36`, `execution_lifecycle_r36`, `foundation_r36`, `lineage_commissioning_r36`, `memory_r36`, `module_lifecycle_r36`, `oad_handling_binding_r36`, `observation_r36`, `operability_reliability_r36`, `post_freeze_governance_r36`, `provider_convergence_r36`, `provider_r36`, `resource_cleanup_r36`, `safety_guards_r36`, `shared_store_r36`, `technical_accounting_r36`, `witness_scenario_r36`, `workspace_writer_r36` |
| `r36_superseded_reference` | 1 | `scenario_exact_selection`（早期 CT317 r36 子集，已被 `witness_scenario_r36` 承接，只读保留） |
| `r34_superseded_reference` | 8 | `assessment_environment`、`capability_grant`、`commissioning_mandate`、`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`、`service_account_mapping`、`witness_branch_design`（均已被对应 `*_r36` 规范包取代，只读保留） |
| `r34_unique_pending_r36_upgrade` | 0 | **已清零**（全仓无未升级至 r36 的旧 r34 独有目录） |
| **合计** | **40** | AST 校验确认：全部 31 个 `r36_canonical` 包对旧目录零反向导入、零裸写 `BEGIN` 事务，全仓 `source_inputs/` 对 `candidates/` 零导入，且 31 个 `r36_canonical` 包零 Python 3.10+ 语法不兼容 |

## 2. `B00–B20` 唯一现行实现覆盖矩阵与剩余 C4 缺口

| 路由桶 | 旧候选数 | 现行规范 `*_r36` 选定 | 覆盖态势与进入 C5 前的精确剩余 C4 缺口 |
|---|---:|---|---|
| `B00` | 6（5 选 + 1 验） | `foundation_r36`, `shared_store_r36` | B00 全部 5 项零 writer 规范原语（identity/lineage/surface/applicability/composition）已覆盖（CT588）；1 项验证参考保留 |
| `B01` | 0 | `lineage_commissioning_r36` | 有限首次安装委任（Lineage/BP03 分库子步）与 Owner-Local 服务账号映射已升级至 r36 规范包（CT596，B01 零旧 r34 待升级） |
| `B02` | 1（1 选） | `admission_r36` | BP03 `WorkOrderAdmissionStore` 已覆盖（CT581），并已与 `capability_grant_r36` / `execution_lifecycle_r36` 端到端贯通 |
| `B03` | 3（3 选） | `capability_grant_r36`, `approval_use_r36`, `credential_r36`, `oad_handling_binding_r36` | 核心、OAD 本地处置/payload 绑定与 Credential SQLite 存储已全覆盖（CT597/CT600，B03 零 `partial`/旧 r34） |
| `B04` | 15（1 选 + 12 归 + 2 验） | `execution_lifecycle_r36`, `workspace_writer_r36` | 核心生命周期/取消/终态、父子结果消费与继续矩阵、撤销/暂停、B15 资源围栏、检查点回放与 BP01↔Workspace 桥接已全覆盖（CT614，B04 零 `partial`） |
| `B05` | 10（1 选 + 9 归） | `context_r36`, `workspace_writer_r36` | Workspace 3 项 + Context/HistoryCut/ParentJointBinding 7 项已全部覆盖（CT589，B05 零 `pending`） |
| `B06` | 2（1 选 + 1 归） | `memory_r36` | Memory 原事实/source-cut、BP01 ConversationStore 独立 SQLite 存储与 B13 PrivacyAccessDecision 消费已全覆盖（CT608，B06 零 `partial`） |
| `B07` | 7（6 选 + 1 归） | `capability_governance_r36`, `provider_r36` | `provider_v1` + 5 独立权威存储覆盖 Capability/Offering/Selection/Skill/Transformation/Completion 全部 6 项（CT590，B07 零 `pending`） |
| `B08` | 9（5 选 + 3 归 + 1 验） | `module_lifecycle_r36`, `provider_r36`, `contract_subject_r36` | Provider/Module/Skill 生命周期、受限测试准入与 BP02 FormalAdmissionStore/三消费校验器已全覆盖（CT591/CT611，B08 零 `partial`） |
| `B09` | 3（1 选 + 2 归） | `resource_cleanup_r36`, `dispatch_r36` | Cleanup 派发/端点与 DispatchKnowledgeStore SQLite 存储已全覆盖（CT601，B09 零 `partial`） |
| `B10` | 1（1 选） | `artifact_eligibility_r36` | BP02 Artifact 资格消费门控已覆盖 |
| `B11` | 5（4 选 + 1 归） | `technical_accounting_r36` | BP03R1 Usage/Adjustment/Budget/Settlement 全 5 项已覆盖 |
| `B12` | 2（2 选） | `technical_accounting_r36`, `capacity_r36` | 账本应用边界与 Capacity SQLite 存储已全覆盖（CT600，B12 零 `partial`） |
| `B13` | 4（4 选） | `data_handling_r36`, `oad_handling_binding_r36` | DataHandling/Privacy/Lifecycle/Export 4 独立 SQLite 存储与 OAD/DHD/DCD 绑定已全覆盖（CT587/CT597，B13 零旧 r34 待升级） |
| `B14` | 4（4 选） | `artifact_eligibility_r36`, `safety_guards_r36`, `workspace_writer_r36` | Artifact 扫描、Content Safety、Interpretation Safety 与 Skill Safety 全 4 项已覆盖（CT592，B14 零 `pending`） |
| `B15` | 8（2 选 + 6 归） | `operability_reliability_r36`, `resource_cleanup_r36`, `provider_convergence_r36`, `workspace_writer_r36` | 资源清理/释放、ResourceHandoff、ProviderConvergenceStore、BP01↔BP04 恢复桥接与 WorkspaceLeaseStore 分配/作用域/单次使用已全覆盖（CT593/CT601/CT613，B15 零 `partial`） |
| `B16` | 3（2 选 + 1 归） | `contract_subject_r36`, `operability_reliability_r36`, `workspace_writer_r36` | 冻结发布流、Workspace outbox、ReliabilityProfile 与 BP04 PublicationStore 通用/完成发布已全覆盖（CT593/CT609，B16 零 `partial`） |
| `B17` | 2（2 选） | `operability_reliability_r36` | ObservabilityPolicy 与 PlatformOperability 2 项已全部覆盖（CT593，B17 零 `pending`） |
| `B18` | 10（10 归） | `observation_r36` | 只派生客户端执行/整树/保护性意图观察、跨 owner 结果脱敏投影与按 cut 增量重连已全覆盖（CT586/CT612，B18 零 `partial`） |
| `B19` | 9（6 选 + 1 验 + 2 排） | `assessment_environment_r36`, `evidence_trust_r36`, `contract_subject_r36`, `contract_closure_r36`, `witness_scenario_r36` | 核心 6 项已全覆盖（含 CT582 C5 无 Git 闭包引擎 `contract_closure_r36` 与 CT610 BP05 `WitnessExecutionStore`，B19 零 `partial`）；2 项排除、1 项参考已严格隔离 |
| `B20` | 6（4 选 + 2 验） | `contract_subject_r36`, `post_freeze_governance_r36` | `freeze_v1` 与 `compatibility_v1`/`evaluation_v1`/`production_v1` 全 4 项已覆盖（CT594，B20 零 `pending`，不代表正式冻结/批准） |

## 3. 进入 C5 之前的后继收口路径

1. **阶段 C 剩余结构收债（可选并行）**：将其余 6 个仍含独立 SQLite 事务的旧 r36 模块迁移至 `shared_store_r36.sqlite_tx`，并拆分 `approval_use_r36/reservation_store.py` 单体（收尾 F-12）。
2. **阶段 C→D 桥接（首个业务闭环优先 C4 补齐）**：针对首个可运行闭环直接依赖的未迁移域（优先 `B00`/`B01`/`B02`/`B13` 及 `B18` 派生观察），按唯一 owner 补齐规范 `*_r36` 模块并同步更新本总账。
3. **阶段 D（C5 → C6 → C7）**：基于本总账的唯一现行 `*_r36` 成员集合构建 C5 自包含内容闭包与 `ContractManifest`（含无 Git 独立解析），随后在 C6 运行同版本 Conformance，最后按授权执行 C7 正式 `ContractArtifactGate`。
