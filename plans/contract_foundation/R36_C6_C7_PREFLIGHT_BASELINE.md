# r36 C6 全 20 包实跑基线与 C7 `ContractArtifactGate` 预检仪表盘

本报告由 [CT585](../CT585_R36_C6_SHARDED_CONFORMANCE_AND_ZERO_FAIL.md) 实测刷新（承接 [CT584](../CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md)），基于 [closure_manifest.py](../../spec/contract/source_inputs/contract_closure_r36/closure_manifest.py)、[conformance_runner.py](../../spec/contract/source_inputs/contract_closure_r36/conformance_runner.py) 与 [gate_preflight.py](../../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py) 在本机 CPython `3.13.16`（Darwin，`max_workers=6`，单分片超时 `180s`，总耗时 `2m46s`）下对全部 **20 个 `r36_canonical` 包** 的实跑结果。

> **成熟度声明**：本报告为阶段 D 预检基线，固定 `ready_for_formal_gate = false`、`formal_gate_passed = false`、`contract_issued = false`，不替代正式 C7 `ContractArtifactGate` 验收，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 1. 同版本绑定摘要（CPython 3.13.16 并发分片实跑）

| 指标 | 实测值 |
|---|---|
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036` |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` |
| `manifest_digest` | `sha256:5178b5efe431179b14291a43f5cb6fd22a9f34f54709f44298d428fc190b089b` |
| `conformance_bundle_digest` | `sha256:a8679d94edb05cd7cc4551ad7b5212a20a0b8f53a278db0539981e50fe967a5e` |
| `preflight_digest` | `sha256:cf587806237cf46155683f5c728531a59881dc953905fc4dd1e7033f7293dd65` |
| 覆盖范围 | `full_closure = true`（20/20 `r36_canonical` 包） |
| 包级结论分布 | **18 `passed`** / **0 `failed`** / **2 `blocked_host_dependency`** |
| `conformance_overall_status` | `incomplete_host_environment`（0 失败，仅剩 2 个宿主第三方依赖包） |
| 本次已执行测试总数 | **1,123**（18 个通过包合计 **1,046** 项全绿；2 个宿主依赖阻塞包运行 77 项，0 断言失败） |
| `ready_for_formal_gate` | `false`（C7 显式阻断由 6 项降至 **5 项**，`conformance_failed_packages:1` 已清零） |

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
| 8 | `contract_subject_r36` | `top_level` | `passed` | 245 | 0 / 0 / 0 | 全绿（26 个测试模块按模块并发分片执行，彻底消除超时） |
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

## 3. 正式 C7 `ContractArtifactGate` 剩余 5 项阻断清零清单

1. `conformance_blocked_host_dependencies:2`：`memory_r36`（缺 `rfc8785`）与 `witness_scenario_r36`（缺 `cbor2` 等），需在锁定依赖环境（或解耦旧 `candidates/identity_v1` 动态加载）下全绿；
2. `pending_c4_migrations:44`：[r36_c4_candidate_selection.csv](traceability/r36_c4_candidate_selection.csv) 中剩余 44 项 `pending_c4_r36_migration` 与 5 个 `r34_unique_pending_r36_upgrade` 目录；
3. `original_parents_open:8600`：8,600 个原父义务仍为 `open`、原案例 `not_executed`；
4. `r36_new_architecture_requirements_unexecuted:49`：CT312 路由的 49 项 r36 新增架构要求尚未执行；
5. `target_environment_evidence_missing`：真实目标环境运行证据与经正式授权的 `ContractArtifactGate` 执行尚未完成。
