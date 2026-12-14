# r36 C6 全 31 包实跑基线与 C7 `ContractArtifactGate` 预检仪表盘

本报告由 [CT622](../CT622_GATE_PREFLIGHT_CLI_AND_C6_REFRESH.md) 经统一预检命令 `veronica verify-gate-preflight --max-workers 8` 实测刷新（承接 [CT614](../CT614_B04_EXECUTION_CONTINUATION_AND_WORKSPACE_BRIDGE_CORE.md) 零 `partial` 收口及 CT616/CT619 `workspace_writer_r36/context_source_store.py` 共享 SQLite 事务迁移），在仓库核准且全量 SHA256 锁定的本地工具链 `tools/contract/.venv`（Darwin arm64，CPython `3.13.16`，含 8 个核准 wheel，`max_workers=8`，单分片超时 `180s`，总耗时 `3m32s`）下基于 [closure_manifest.py](../../spec/contract/source_inputs/contract_closure_r36/closure_manifest.py)、[conformance_runner.py](../../spec/contract/source_inputs/contract_closure_r36/conformance_runner.py) 与 [gate_preflight.py](../../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py) 对全部 **31 个 `r36_canonical` 包** 的最新同版本实跑结果。

> **成熟度声明**：本报告为阶段 D 预检基线，固定 `ready_for_formal_gate = false`、`formal_gate_passed = false`、`contract_issued = false`，不替代正式 C7 `ContractArtifactGate` 验收，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 1. 同版本绑定摘要（核准工具链 CPython 3.13.16 全 31 包实跑）

| 指标 | 实测值 |
|---|---|
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036` |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` |
| `manifest_digest` | `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` |
| `conformance_bundle_digest` | `sha256:17dcc85dfe5c9890e8a2026cf6a63ab75b2001ae47c1b47c7acf4bf501d049c7` |
| `preflight_digest` | `sha256:1471ad1bfb7d10abb224a8e65b9d881ea500ea8871487a875bbb0fdf7e0a3a1b` |
| `report_digest`（`verify-gate-preflight`） | `sha256:19a19c239fa9e4fd8b3b15a1606c8f25b55acb894f0f5bdaabe5974c8503e8e1` |
| 覆盖范围 | `full_closure = true`（31/31 `r36_canonical` 包） |
| 包级结论分布 | **31 `passed`** / **0 `failed`** / **0 `blocked_host_dependency`** |
| `conformance_overall_status` | **`passed`**（0 失败，0 阻塞） |
| 本次已执行测试总数 | **1,355**（全部 31 个规范包合计 **1,355/1,355 全绿**，纳入 CT608–CT614 全部新增测试；0 失败，0 错误，0 跳过） |
| `pending_c4_migrations` | **0**（110 项旧候选 **`101 core / 0 partial / 0 pending / 7 reference_only / 2 excluded`**，全仓 C4 零 `partial`，且 40 目录 `r34_unique_pending_r36_upgrade = 0`） |
| `ready_for_formal_gate` | `false`（C7 显式阻断保持 **3 项**，本地代码与技术阻断 100% 清零） |

## 2. 全 31 个 `r36_canonical` 包逐包实测明细

| # | 包名 | 布局 | 状态 | 运行数 | 失败/错误/跳过 | 说明 |
|---:|---|---|---|---:|---|---|
| 1 | `admission_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（含 3 存储端到端闭环） |
| 2 | `approval_use_r36` | `tests_subdir` | `passed` | 128 | 0 / 0 / 0 | 全绿 |
| 3 | `artifact_eligibility_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 4 | `assessment_environment_r36` | `top_level` | `passed` | 122 | 0 / 0 / 0 | 全绿 |
| 5 | `capability_governance_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿（CT590 B07 5 独立权威存储） |
| 6 | `capability_grant_r36` | `top_level` | `passed` | 4 | 0 / 0 / 0 | 全绿 |
| 7 | `capacity_r36` | `tests_subdir` | `passed` | 28 | 0 / 0 / 0 | 全绿（含 CT600 `CapacityReservationStore` 独立 SQLite 存储测试） |
| 8 | `context_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿（CT589 B05 ContextHistoryStore） |
| 9 | `contract_closure_r36` | `top_level` | `passed` | 6 | 0 / 0 / 0 | 全绿（`test_closure_manifest` + `test_gate_preflight`） |
| 10 | `contract_subject_r36` | `top_level` | `passed` | 245 | 0 / 0 / 0 | 全绿（26 个测试模块并发分片执行） |
| 11 | `credential_r36` | `tests_subdir` | `passed` | 22 | 0 / 0 / 0 | 全绿（含 CT600 `CredentialGrantStore` 独立 SQLite 存储测试） |
| 12 | `data_handling_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿（CT587 B13 4 独立权威存储） |
| 13 | `dispatch_r36` | `tests_subdir` | `passed` | 25 | 0 / 0 / 0 | 全绿（含 CT601 `DispatchKnowledgeStore` 独立 SQLite 存储测试） |
| 14 | `evidence_trust_r36` | `top_level` | `passed` | 61 | 0 / 0 / 0 | 全绿 |
| 15 | `execution_lifecycle_r36` | `top_level` | `passed` | 11 | 0 / 0 / 0 | 全绿（含 CT614 B04 8 项 continuation/fencing/recovery 桥接测试） |
| 16 | `foundation_r36` | `top_level` | `passed` | 6 | 0 / 0 / 0 | 全绿（CT588 B00 零 writer 基础原语） |
| 17 | `lineage_commissioning_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT596 B01 有限首次安装与服务账号映射） |
| 18 | `memory_r36` | `tests_subdir` | `passed` | 107 | 0 / 0 / 0 | **全绿**（含 CT608 BP01 `ConversationStore` 独立 SQLite 存储测试） |
| 19 | `module_lifecycle_r36` | `top_level` | `passed` | 4 | 0 / 0 / 0 | 全绿（CT591 + CT611 BP02 `FormalAdmissionStore` 与三消费校验器） |
| 20 | `oad_handling_binding_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT597 B03/B13 OAD 处置与 payload/DHD/DCD 绑定） |
| 21 | `observation_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（CT586 + CT612 B18 跨 owner 结果脱敏投影与按 cut 重连） |
| 22 | `operability_reliability_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿（CT593 + CT609 BP04 `PublicationStore` 独立 SQLite 存储） |
| 23 | `post_freeze_governance_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT594 B20 3 独立权威存储） |
| 24 | `provider_convergence_r36` | `tests_subdir` | `passed` | 19 | 0 / 0 / 0 | 全绿（CT601 `ProviderConvergenceStore` + CT613 BP01↔BP04 `recovery_bridge`） |
| 25 | `provider_r36` | `tests_subdir` | `passed` | 178 | 0 / 0 / 0 | 全绿 |
| 26 | `resource_cleanup_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 27 | `safety_guards_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT592 B14 2 独立权威存储） |
| 28 | `shared_store_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（事务护栏 + 110/40 C4 完整性 + 零裸 `BEGIN`） |
| 29 | `technical_accounting_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿 |
| 30 | `witness_scenario_r36` | `tests_subdir` | `passed` | 142 | 0 / 0 / 0 | **全绿**（含 CT610 BP05 `WitnessExecutionStore` 独立 SQLite 存储） |
| 31 | `workspace_writer_r36` | `top_level` | `passed` | 185 | 0 / 0 / 0 | 全绿（含 CT613 `WorkspaceLeaseStore`、CT614 `execution_bridge` 与 CT616/CT619 `context_source_store` 共享事务迁移） |

## 3. 正式 C7 `ContractArtifactGate` 剩余 3 项阻断清零清单

至此全部本地技术与代码阻断（`conformance_failed_packages`、`pending_c4_migrations`、`conformance_blocked_host_dependencies` 以及 5 个 `r34_unique_pending_r36_upgrade`）均已 100% 清零；剩余 3 项为正式验收与目标环境级阻断：

1. `original_parents_open:8600`：8,600 个原父义务仍为 `open`、原案例 `not_executed`；
2. `r36_new_architecture_requirements_unexecuted:49`：CT312 路由的 49 项 r36 新增架构要求尚未执行；
3. `target_environment_evidence_missing`：真实目标环境运行证据与经正式授权的 `ContractArtifactGate` 执行尚未完成。
