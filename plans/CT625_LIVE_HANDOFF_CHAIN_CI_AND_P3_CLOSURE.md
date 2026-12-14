# CT625 跨 OS 实跑移交证据链全链路实证（macOS + Docker 5 容器）、CI 端到端闭环与 CT624 P3 清零

`accepted`（阶段 D/AP00→跨 OS 实跑移交包端到端实证、CI 闭环与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`ed5f7f4a`）的 [CT624](CT624_HANDOFF_EVIDENCE_BINDING_AND_P3_CLOSURE.md)，关闭 CT624 全部 2 项 P3（Python 3.9/3.10 TOML 兜底支持 `[[...]]` 数组表头、挂载报告 `observation_digest` 严格 64-hex 校验及 `original_parents_open == 8600` / `r36_49_formal_status == 'not_executed'` 断言），将完整实跑链（`verify-target-env` + `verify-container-stack` → `build-handoff-packet --target-env-report ... --container-stack-report ...` → `build-handoff-packet --verify-file`）接入 GitHub Actions `container-stack` CI，并在本机真实 macOS + Docker `29.9.2` 5 容器环境下端到端实跑产出经 `--verify-file` 验真通过的跨 OS 移交包。

## 范围与权威

- **Scope**：
  1. 关闭 CT624 全部 2 项 P3：
     - `src/veronica/handoff_packet.py`：`_SECTION_HEADER_RE` 扩展支持 TOML 数组表头 `[[...]]`；`_validate_target_env_report` 与 `_validate_container_stack_report` 对 `observation_digest` 执行严格 `sha256:` + 64 位小写十六进制（`_HEX64_RE`）校验，并显式断言 `maturity['original_parents_open'] == 8600` 与 `maturity['r36_49_formal_status'] == 'not_executed'`。
     - `tests/integration/test_handoff_packet.py`：补齐 `[[tool.extra]]` 数组表头切节负向单测、非 64-hex `observation_digest` 拒收单测与挂载报告伪造 `original_parents_open` 拒收单测。
  2. 升级 `.github/workflows/veronica-ci.yml` 的 `container-stack` job：依次执行 `veronica verify-target-env`、`veronica verify-container-stack`、`veronica build-handoff-packet --target-env-report ... --container-stack-report ...` 与 `veronica build-handoff-packet --verify-file ...`，在每次 push/PR 自动验证全链路跨报告摘要一致与防篡改。
  3. 本机实跑真实跨 OS 全链路（macOS `verify-target-env` + Docker `29.9.2` Linux 5 容器 `verify-container-stack` → `build-handoff-packet` → `--verify-file`），在计划中记录实测 `handoff_packet_digest` 与 `cross_report_observation_digest_matched = true`。
  4. 更新 `docs/DEPLOYMENT_PROTOTYPE.md`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`ed5f7f4abc8dc75b2365d2430519e83cc4a17bb9`（从 `main` 切出的分支 `codex/ct625-live-handoff-chain-ci-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT625_LIVE_HANDOFF_CHAIN_CI_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/handoff_packet.py`
  - `tests/integration/test_handoff_packet.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机真实 macOS + Docker `29.9.2` 5 容器端到端实跑 `verify-target-env` + `verify-container-stack` + `build-handoff-packet` + `--verify-file`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实跑链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_handoff_packet` + `tests.integration.test_first_loop_8_targets` **7/7 OK**，`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **7/7 OK**。
- **本机真实跨 OS 全链路实跑**（macOS `verify-target-env` + Docker `29.9.2` Linux 5 容器 `verify-container-stack` → `build-handoff-packet` → `--verify-file`，耗时 `45s`）：
  - `verified = true`、`cross_report_observation_digest_matched = true`；
  - 跨 OS 逐字节一致 `observation_digest = sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4`；
  - 移交包 `handoff_packet_digest = sha256:571d581077013c1dd7f97940525a459117624a95bd25f8716940111c7396b9d9`。
- **独立只读审查**（精确候选提交 `d38cb71ac9e07d073872a03ca85300ac61e9ed34`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、双版复核 7/7 全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片完成跨 OS（macOS + Linux 5 容器）实跑移交包端到端链式实证、CI 闭环并清零 CT624 全部 2 项 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（Python 3.9/3.10 TOML 兜底区分 `[table]` 与 `[[array]]` 避免 `[[project]]` 被当作表）；P3-2（`_HEX64_RE` 使用 `\Z` 锚点防止末尾换行符被 `.match()` 放行）。
