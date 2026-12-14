# CT648 CT647 P3-1 清零、全 11 套双版全量回归与一键移交链最终零 P3 封板

`in_progress`（阶段 D/AP00→低风险 P3 全量清零、双版全量回归与实机一键移交链最终封板，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`40830697`）的 [CT647](CT647_DOCKER_MULTITENANT_ROTATION_AND_P3_CLOSURE.md)，关闭 CT647 唯一 1 项低风险 P3-1，执行全部 **11 套 `tests/integration/test_*.py`** + **5 套 C4/C5/C6 核心零依赖单测** 双版全量回归以及本机 macOS + Docker `29.9.2` 一键 `veronica run-full-handoff` 最终实跑复验，达成全仓零遗留 P3 移交就绪封板。

## 范围与权威

- **Scope**：
  1. 关闭 CT647 P3-1（`src/veronica/container_verifier.py`）：将 `verify_multitenant_container` 中 `/metrics` 零 PII 校验扩展为遍历全部 `specs` 租户/主体/工单标识（`if any(tok in met_serialized for spec in specs for tok in spec):`），确保双租户对称覆盖。
  2. 执行 CPython `3.9.6` 与 `3.13.16` 双版全量回归（5 套 C4/C5/C6 核心 + 全部 11 套 `tests/integration/test_*.py`）。
  3. 本机真实 macOS + Docker `29.9.2` 一键实跑 `veronica run-full-handoff`（完整三报告采集 + 3 阶段容器密钥轮换 + `/audit` + `/metrics` + 移交包磁盘回读防篡改验真）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`40830697a120f9556af64c7bf33702314129527c`（从 `main` 切出的分支 `codex/ct648-p3-closure-and-final-zero-p3-seal`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT648_P3_CLOSURE_AND_FINAL_ZERO_P3_SEAL.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/container_verifier.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本全量实跑 5 套 C4/C5/C6 核心单测与全部 11 套 `tests/integration/test_*.py`；
  - 本机真实 macOS + Docker `29.9.2` 一键实跑 `veronica run-full-handoff`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、任一双版回归或实机一键移交链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片关闭 CT647 唯一遗留 P3 并完成双版全量回归与实机一键移交链最终复验，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
