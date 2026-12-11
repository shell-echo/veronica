# CT598 恢复核准本地工具链并达成全 31 个 `r36_canonical` 包 C6 零失败零阻塞基线

`accepted`（阶段 D / C6 全绿收口，清零 `conformance_blocked_host_dependencies:2`）。承接 [CT597 `oad_handling_binding_r36`](CT597_R36_C4_B03_B13_OAD_HANDLING_BINDING.md)（全仓达成 `pending_c4_r36_migration=0` 与 `r34_unique_pending_r36_upgrade=0` 双清零，共 31 个 `r36_canonical` 包），按 [tools/contract/README.md](../tools/contract/README.md) 与 [TOOLCHAIN_ADMISSION.md](contract_foundation/TOOLCHAIN_ADMISSION.md) 在本机 Darwin arm64 恢复仓库核准且全量 SHA256 锁定的 `tools/contract/.venv`（CPython `3.13.16`，含 `rfc8785`/`cbor2`/`jsonschema`/`referencing` 等 8 个核准 wheel，位于 `.gitignore` 不入库），使用该核准环境实跑全部 **31 个 `r36_canonical` 包** 同版本 C6 并发分片 Conformance 与 C7 `ContractArtifactGate` 预检，刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)，清零 `conformance_blocked_host_dependencies:2`，达成 **31/31 `passed`（0 `failed`、0 `blocked`）**，`conformance_overall_status = 'passed'`，C7 显式阻断由 4 项降至 **3 项**。

## 范围与权威

- **Scope**：
  1. 执行仓库核准的隔离恢复命令 `env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -B tools/contract/setup.py`，仅在已 `.gitignore` 的 `tools/contract/.venv` 与 `tools/contract/artifacts/` 下恢复锁定工具链；
  2. 使用 `tools/contract/.venv/bin/python -B` 实跑全部 31 个 `r36_canonical` 包的 `build_closure_manifest`、`run_conformance(max_workers=6, timeout_seconds=180)`、`verify_conformance_bundle`、`evaluate_gate_preflight` 与 `verify_preflight_report`；
  3. 刷新 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`、`plans/CT598_R36_C6_C7_31_PACKAGE_FULL_PASS_BASELINE.md`、`plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 与 `STATUS.md`。
- **Non-goals**：不提交任何 `.venv` 或下载产物；不修改 `tools/contract/requirements.lock` 或 `spec/contract/` 代码；不声明正式 `ContractArtifactGate` 已通过、`contract_issued=true` 或 Application 依赖锁已完成；不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`68f60e7b4bca90bdde48636361499695e67f4d39`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT598_R36_C6_C7_31_PACKAGE_FULL_PASS_BASELINE.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/README.md`
  - `STATUS.md`
- **验证**：
  - `tools/contract/.venv/bin/python -B` 实跑全 31 包 C6/C7：`31/31 passed`、`0 failed`、`0 blocked`、`conformance_overall_status == 'passed'`、`pending_c4_migrations == 0`、`blocker_count == 3`；
  - `git status --porcelain=v1` 确认无任何 untracked 工具链产物泄漏；`git diff --check` 通过。
- **停止条件**：`tools/contract/setup.py` 校验失败、网络不可达无法恢复核准环境、或任一包在 31 包全量实跑中出现 `failed`/`blocked` 时立即停止并如实报告。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（`tools/contract/.venv/bin/python -B`，Darwin arm64，CPython `3.13.16`，`max_workers=6`，单分片超时 `180s`，总耗时 `334.87s`）：
  - 核准工具链 9 个产物（standalone CPython + 8 个 wheel）SHA256 与 RECORD 全量校验通过；
  - `manifest_digest`：`sha256:eee8c7e847aece3c375304fd2a9edb7bb0f5889a398eee7268b6b1bc19450f8c`（`verify_closure_manifest` 通过）；
  - `conformance_bundle_digest`：`sha256:708b806c941dfe5c2f90917a3737a5a7e308109b1f96abafa6fee6d0f10dfc81`（`verify_conformance_bundle` 通过）；
  - `preflight_digest`：`sha256:e45c4d63331d5dffea1028f0e3e84017ed21be96d5d4fb78e99a2084c63b1626`（`verify_preflight_report` 通过）；
  - 包级结果：**31/31 `passed` / 0 `failed` / 0 `blocked_host_dependency`**，`conformance_overall_status = 'passed'`，总计执行 **1,325/1,325 项测试全绿**（其中 `memory_r36` 105/105 OK、`witness_scenario_r36` 140/140 OK）；
  - `pending_c4_migrations = 0`，C7 显式阻断由 4 项降至 **3 项**（`original_parents_open:8600`、`r36_new_architecture_requirements_unexecuted:49`、`target_environment_evidence_missing`），`ready_for_formal_gate = false`；
  - `git status --porcelain=v1` 确认 `.venv` 与下载产物完全被 `.gitignore` 隔离无泄漏，`git diff --check` 通过。
- **偏差与剩余风险**：无偏差。全部本地技术与代码阻断已清零；剩余 3 项阻断（8,600 原父 `open`、49 项 r36 新增架构要求未执行、目标环境运行证据与正式授权 `ContractArtifactGate`）仍待后续按阶段退出条件逐项关闭。
