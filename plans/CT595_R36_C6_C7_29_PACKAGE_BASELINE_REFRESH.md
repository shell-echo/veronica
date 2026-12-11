# CT595 全 29 个 `r36_canonical` 包同版本 C6 并发分片实跑与 C7 预检基线刷新

`accepted`（阶段 D / C6–C7 基线刷新）。承接 [CT594 B20 `post_freeze_governance_r36`](CT594_R36_C4_B20_POST_FREEZE_GOVERNANCE.md)（全仓 110 项旧候选 `pending_c4_r36_migration` 清零至 0，29 个 `r36_canonical` 包），在 CPython `3.13.16` 下基于 [closure_manifest.py](../spec/contract/source_inputs/contract_closure_r36/closure_manifest.py)、[conformance_runner.py](../spec/contract/source_inputs/contract_closure_r36/conformance_runner.py) 与 [gate_preflight.py](../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py) 实跑全部 **29 个 `r36_canonical` 包** 同版本 Conformance 与 C7 `ContractArtifactGate` 预检，刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)，并核实 `pending_c4_migrations` 阻断归零（C7 显式阻断由 5 项降至 4 项）。

## 范围与权威

- **Scope**：
  1. 在本机 CPython `3.13.16` 下以 `max_workers=6`、单分片超时 `180s` 实跑全 29 个 `r36_canonical` 包的 `build_closure_manifest`、`run_conformance`、`verify_conformance_bundle`、`evaluate_gate_preflight` 与 `verify_preflight_report`；
  2. 将实测结果（`manifest_digest`、`conformance_bundle_digest`、`preflight_digest`、29 包逐包实测明细、剩余 4 项显式 C7 阻断）同步刷新至 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`；
  3. 同步更新 `STATUS.md`、`plans/README.md` 与 `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。
- **Non-goals**：不修改任何 `spec/contract/` 生产代码或测试代码；不声明正式 `ContractArtifactGate` 已通过、`contract_issued=true` 或 C4/C5/C6/C7 已退出；不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求未执行状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`9d31d6e2fcfc3c100c9eb3faab1f5434fdddd3f3`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT595_R36_C6_C7_29_PACKAGE_BASELINE_REFRESH.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/README.md`
  - `STATUS.md`
- **验证**：
  - CPython `3.13.16` 实跑全 29 包 `run_conformance` + `verify_conformance_bundle` + `evaluate_gate_preflight` + `verify_preflight_report`，0 `failed`、27 `passed` / 2 `blocked_host_dependency`，`pending_c4_migrations == 0`、`blocker_count == 4`；
  - `git diff --check` 与白名单核对；
  - 纯基线实测与文档刷新，提交者自检并逐项核对实测输出摘要与表格一致。
- **停止条件**：任一 `r36_canonical` 包在全量 C6 实跑中出现 `failed`、`manifest_digest`/`conformance_bundle_digest`/`preflight_digest` 校验失败或出现非白名单修改时立即停止，先排查修复再刷新基线。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（CPython `3.13.16`，`max_workers=6`，单分片超时 `180s`，总耗时 `217.6s`）：
  - `manifest_digest`：`sha256:1ef8c6b1c5739ff6365bab3189ea92bcb60b12ea3da775c6261aa26593b39ec6`（`verify_closure_manifest` 通过）；
  - `conformance_bundle_digest`：`sha256:4b5f2a9db1d421a2919b0e93487dcf24dbc5d3aff1fb0b3a4aea85113a2eccfc`（`verify_conformance_bundle` 通过）；
  - `preflight_digest`：`sha256:2ec30b89b956113bdf19091c9416179bea400cbedeee50eafeddf8792d925b34`（`verify_preflight_report` 通过）；
  - 包级结果：**27 `passed` / 0 `failed` / 2 `blocked_host_dependency`**，总计执行 **1,153** 项测试（27 个通过包合计 1,076 项全绿；2 个宿主依赖阻塞包运行 77 项，0 断言失败）；
  - `pending_c4_migrations = 0`，C7 显式阻断由 5 项降至 **4 项**（`conformance_blocked_host_dependencies:2`、`original_parents_open:8600`、`r36_new_architecture_requirements_unexecuted:49`、`target_environment_evidence_missing`），`ready_for_formal_gate = false`；
  - `git diff --check` 通过，全部修改严格落入白名单（纯基线实测与文档刷新，提交者逐项自检核对一致）。
- **偏差与剩余风险**：无偏差。剩余 4 项 C7 阻断与 5 个 `r34_unique_pending_r36_upgrade` 目录仍待后续切片逐项收口；正式 `ContractArtifactGate` 尚未执行，8,600 原父仍为 `open`，原案例为 `not_executed`。
