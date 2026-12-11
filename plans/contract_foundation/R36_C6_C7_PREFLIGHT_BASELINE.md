# r36 C6 全 29 包实跑基线与 C7 `ContractArtifactGate` 预检仪表盘

本报告由 [CT595](../CT595_R36_C6_C7_29_PACKAGE_BASELINE_REFRESH.md) 实测刷新（承接 [CT585](../CT585_R36_C6_SHARDED_CONFORMANCE_AND_ZERO_FAIL.md) 与 CT586–CT594 全域 C4 迁移收口），基于 [closure_manifest.py](../../spec/contract/source_inputs/contract_closure_r36/closure_manifest.py)、[conformance_runner.py](../../spec/contract/source_inputs/contract_closure_r36/conformance_runner.py) 与 [gate_preflight.py](../../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py) 在本机 CPython `3.13.16`（Darwin，`max_workers=6`，单分片超时 `180s`，总耗时 `3m38s` / `217.6s`）下对全部 **29 个 `r36_canonical` 包** 的实跑结果。

> **成熟度声明**：本报告为阶段 D 预检基线，固定 `ready_for_formal_gate = false`、`formal_gate_passed = false`、`contract_issued = false`，不替代正式 C7 `ContractArtifactGate` 验收，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 1. 同版本绑定摘要（CPython 3.13.16 并发分片实跑）

| 指标 | 实测值 |
|---|---|
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036` |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` |
| `manifest_digest` | `sha256:1ef8c6b1c5739ff6365bab3189ea92bcb60b12ea3da775c6261aa26593b39ec6` |
| `conformance_bundle_digest` | `sha256:4b5f2a9db1d421a2919b0e93487dcf24dbc5d3aff1fb0b3a4aea85113a2eccfc` |
| `preflight_digest` | `sha256:2ec30b89b956113bdf19091c9416179bea400cbedeee50eafeddf8792d925b34` |
| 覆盖范围 | `full_closure = true`（29/29 `r36_canonical` 包） |
| 包级结论分布 | **27 `passed`** / **0 `failed`** / **2 `blocked_host_dependency`** |
| `conformance_overall_status` | `incomplete_host_environment`（0 失败，仅剩 2 个宿主第三方依赖包） |
| 本次已执行测试总数 | **1,153**（27 个通过包合计 **1,076** 项全绿；2 个宿主依赖阻塞包运行 77 项，0 断言失败） |
| `pending_c4_migrations` | **0**（110 项旧候选 `pending_c4_r36_migration` 已全部清零，较 CT585 的 44 项归零） |
| `ready_for_formal_gate` | `false`（C7 显式阻断由 5 项降至 **4 项**，`pending_c4_migrations` 已清零） |

## 2. 全 29 个 `r36_canonical` 包逐包实测明细

| # | 包名 | 布局 | 状态 | 运行数 | 失败/错误/跳过 | 说明 |
|---:|---|---|---|---:|---|---|
| 1 | `admission_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（含 3 存储端到端闭环） |
| 2 | `approval_use_r36` | `tests_subdir` | `passed` | 128 | 0 / 0 / 0 | 全绿 |
| 3 | `artifact_eligibility_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 4 | `assessment_environment_r36` | `top_level` | `passed` | 122 | 0 / 0 / 0 | 全绿 |
| 5 | `capability_governance_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿（CT590 B07 5 独立权威存储） |
| 6 | `capability_grant_r36` | `top_level` | `passed` | 4 | 0 / 0 / 0 | 全绿 |
| 7 | `capacity_r36` | `tests_subdir` | `passed` | 26 | 0 / 0 / 0 | 全绿 |
| 8 | `context_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿（CT589 B05 ContextHistoryStore） |
| 9 | `contract_closure_r36` | `top_level` | `passed` | 6 | 0 / 0 / 0 | 全绿（`test_closure_manifest` + `test_gate_preflight`） |
| 10 | `contract_subject_r36` | `top_level` | `passed` | 245 | 0 / 0 / 0 | 全绿（26 个测试模块按模块并发分片执行） |
| 11 | `credential_r36` | `tests_subdir` | `passed` | 20 | 0 / 0 / 0 | 全绿 |
| 12 | `data_handling_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿（CT587 B13 4 独立权威存储） |
| 13 | `dispatch_r36` | `tests_subdir` | `passed` | 23 | 0 / 0 / 0 | 全绿 |
| 14 | `evidence_trust_r36` | `top_level` | `passed` | 61 | 0 / 0 / 0 | 全绿 |
| 15 | `execution_lifecycle_r36` | `top_level` | `passed` | 8 | 0 / 0 / 0 | 全绿 |
| 16 | `foundation_r36` | `top_level` | `passed` | 6 | 0 / 0 / 0 | 全绿（CT588 B00 零 writer 基础原语） |
| 17 | `memory_r36` | `tests_subdir` | `blocked_host_dependency` | 70 | 0 / 1 / 0 | 缺本机第三方包 `rfc8785`（`test_memory_tx.py` 19/19 独立全绿） |
| 18 | `module_lifecycle_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT591 B08 3 独立权威存储） |
| 19 | `observation_r36` | `top_level` | `passed` | 4 | 0 / 0 / 0 | 全绿（CT586 B18 只派生观察与四阶段闭环） |
| 20 | `operability_reliability_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿（CT593 B15–B17 4 独立权威存储） |
| 21 | `post_freeze_governance_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT594 B20 3 独立权威存储） |
| 22 | `provider_convergence_r36` | `tests_subdir` | `passed` | 14 | 0 / 0 / 0 | 全绿 |
| 23 | `provider_r36` | `tests_subdir` | `passed` | 178 | 0 / 0 / 0 | 全绿 |
| 24 | `resource_cleanup_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 25 | `safety_guards_r36` | `top_level` | `passed` | 2 | 0 / 0 / 0 | 全绿（CT592 B14 2 独立权威存储） |
| 26 | `shared_store_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（事务护栏 + 110/38 C4 完整性 + 零裸 `BEGIN`） |
| 27 | `technical_accounting_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿 |
| 28 | `witness_scenario_r36` | `tests_subdir` | `blocked_host_dependency` | 7 | 0 / 7 / 0 | 缺本机第三方包 `cbor2`（及其后续 `jsonschema`/`referencing`/`rfc8785`） |
| 29 | `workspace_writer_r36` | `top_level` | `passed` | 182 | 0 / 0 / 0 | 全绿 |

## 3. 正式 C7 `ContractArtifactGate` 剩余 4 项阻断清零清单

1. `conformance_blocked_host_dependencies:2`：`memory_r36`（缺 `rfc8785`）与 `witness_scenario_r36`（缺 `cbor2` 等），需在锁定依赖环境（或解耦旧 `candidates/` 动态加载）下全绿；
2. `original_parents_open:8600`：8,600 个原父义务仍为 `open`、原案例 `not_executed`；
3. `r36_new_architecture_requirements_unexecuted:49`：CT312 路由的 49 项 r36 新增架构要求尚未执行；
4. `target_environment_evidence_missing`：真实目标环境运行证据与经正式授权的 `ContractArtifactGate` 执行尚未完成。

> **注**：除上述 4 项机器预检阻断外，[r36_c4_source_inputs_inventory.csv](traceability/r36_c4_source_inputs_inventory.csv) 中仍有 5 个 `r34_unique_pending_r36_upgrade` 目录（`commissioning_mandate`、`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`、`service_account_mapping`）以及 33 项 `migrated_r36_partial` 的特定跨 owner 边需在后续 C4/Application 阶段收口。
