# r36 C6 全 20 包实跑基线与 C7 `ContractArtifactGate` 预检仪表盘

本报告由 [CT584](../CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md) 实测生成，基于 [closure_manifest.py](../../spec/contract/source_inputs/contract_closure_r36/closure_manifest.py)、[conformance_runner.py](../../spec/contract/source_inputs/contract_closure_r36/conformance_runner.py) 与 [gate_preflight.py](../../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py) 在本机 CPython `3.13.16`（Darwin，单包超时 `180s`）下对全部 **20 个 `r36_canonical` 包** 的实跑结果。

> **成熟度声明**：本报告为阶段 D 预检基线，固定 `ready_for_formal_gate = false`、`formal_gate_passed = false`、`contract_issued = false`，不替代正式 C7 `ContractArtifactGate` 验收，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 1. 同版本绑定摘要（CPython 3.13.16 实跑）

| 指标 | 实测值 |
|---|---|
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036` |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` |
| `manifest_digest` | `sha256:52f5a3a574029ac33a64c642ca74eb36d985dab2d8ba0dc51228e4fa3dcdf329` |
| `conformance_bundle_digest` | `sha256:93b8dc052025b84a4c848f1bc9ef10455f8814f191e2566504f2ec44807417b9` |
| `preflight_digest` | `sha256:e22ccf1f27cfbcebde149776f4ea2f3869743466cf4b58ced971f46fc0379394` |
| 覆盖范围 | `full_closure = true`（20/20 `r36_canonical` 包） |
| 包级结论分布 | **17 `passed`** / **2 `blocked_host_dependency`** / **1 `failed`（超时）** |
| 本次已执行测试总数 | **878**（其中 17 个通过包合计 801 项全绿；2 个宿主依赖阻塞包运行 77 项，0 断言失败） |
| `ready_for_formal_gate` | `false`（存在 6 项显式阻断） |

## 2. 全 20 个 `r36_canonical` 包逐包实测明细

| # | 包名 | 布局 | 状态 | 运行数 | 失败/错误/跳过 | 说明 |
|---:|---|---|---|---:|---|---|
| 1 | `admission_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（含 3 存储端到端闭环） |
| 2 | `approval_use_r36` | `tests_subdir` | `passed` | 128 | 0 / 0 / 0 | 全绿 |
| 3 | `artifact_eligibility_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 4 | `assessment_environment_r36` | `top_level` | `passed` | 122 | 0 / 0 / 0 | 全绿 |
| 5 | `capability_grant_r36` | `top_level` | `passed` | 4 | 0 / 0 / 0 | 全绿 |
| 6 | `capacity_r36` | `tests_subdir` | `passed` | 26 | 0 / 0 / 0 | 全绿 |
| 7 | `contract_closure_r36` | `top_level` | `passed` | 6 | 0 / 0 / 0 | 全绿（`test_closure_manifest` + `test_gate_preflight`） |
| 8 | `contract_subject_r36` | `top_level` | `failed` | 0 | 0 / 0 / 0 | 单进程串行跑 26 个测试模块触及超时（180s 及 360s 均超时，`returncode=-1`），后续需按模块并发或缓存 Blueprint 校验优化 |
| 9 | `credential_r36` | `tests_subdir` | `passed` | 20 | 0 / 0 / 0 | 全绿 |
| 10 | `dispatch_r36` | `tests_subdir` | `passed` | 23 | 0 / 0 / 0 | 全绿 |
| 11 | `evidence_trust_r36` | `top_level` | `passed` | 61 | 0 / 0 / 0 | 全绿 |
| 12 | `execution_lifecycle_r36` | `top_level` | `passed` | 8 | 0 / 0 / 0 | 全绿 |
| 13 | `memory_r36` | `tests_subdir` | `blocked_host_dependency` | 70 | 0 / 1 / 0 | 缺本机第三方包 `rfc8785`（`test_memory_tx.py` 19/19 独立全绿） |
| 14 | `provider_convergence_r36` | `tests_subdir` | `passed` | 14 | 0 / 0 / 0 | 全绿 |
| 15 | `provider_r36` | `tests_subdir` | `passed` | 178 | 0 / 0 / 0 | 全绿 |
| 16 | `resource_cleanup_r36` | `top_level` | `passed` | 3 | 0 / 0 / 0 | 全绿 |
| 17 | `shared_store_r36` | `top_level` | `passed` | 9 | 0 / 0 / 0 | 全绿（事务护栏 + 110/29 C4 完整性 + 零裸 `BEGIN`） |
| 18 | `technical_accounting_r36` | `top_level` | `passed` | 5 | 0 / 0 / 0 | 全绿 |
| 19 | `witness_scenario_r36` | `tests_subdir` | `blocked_host_dependency` | 7 | 0 / 7 / 0 | 缺本机第三方包 `cbor2`（及其后续 `jsonschema`/`referencing`/`rfc8785`） |
| 20 | `workspace_writer_r36` | `top_level` | `passed` | 182 | 0 / 0 / 0 | 全绿 |

## 3. 正式 C7 `ContractArtifactGate` 剩余 6 项阻断清零清单

1. `conformance_failed_packages:1`：`contract_subject_r36`（26 个测试模块）单进程串行超时，需在后续切片支持按模块分片/并发执行或优化 Blueprint 重复验签；
2. `conformance_blocked_host_dependencies:2`：`memory_r36`（缺 `rfc8785`）与 `witness_scenario_r36`（缺 `cbor2` 等），需在锁定依赖环境（或解耦旧 `candidates/identity_v1` 动态加载）下全绿；
3. `pending_c4_migrations:44`：[r36_c4_candidate_selection.csv](traceability/r36_c4_candidate_selection.csv) 中剩余 44 项 `pending_c4_r36_migration` 与 5 个 `r34_unique_pending_r36_upgrade` 目录；
4. `original_parents_open:8600`：8,600 个原父义务仍为 `open`、原案例 `not_executed`；
5. `r36_new_architecture_requirements_unexecuted:49`：CT312 路由的 49 项 r36 新增架构要求尚未执行；
6. `target_environment_evidence_missing`：真实目标环境运行证据与经正式授权的 `ContractArtifactGate` 执行尚未完成。
