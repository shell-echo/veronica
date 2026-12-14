# CT646 端到端移交包一键采集 CLI（`veronica run-full-handoff`）、实机跨 OS 全链验证与 CT645 P3 清零

`accepted`（阶段 D/AP00→正式 Gate 移交证据一键流水线化与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`5f051c17`）的 [CT645](CT645_MULTIPROCESS_TOPOLOGY_METRICS.md)，一次性关闭 CT645 全部 2 项 P3，并交付单命令端到端移交包采集与验真流水线 `run_full_handoff_pipeline` 及 `veronica run-full-handoff` CLI，供独立 Gate 执行者零手工拼接直接一键复跑全部实证并落盘防篡改移交包。

## 范围与权威

- **Scope**：
  1. 关闭 CT645 全部 2 项 P3：
     - `src/veronica/multi_process_topology.py`：`_RoleMetrics` 改为通过实时回调读取当前角色落盘 `.sqlite` 数量（对齐 `service.health()`）；
     - `tests/integration/test_multiprocess_topology.py`：补齐后端单角色（`bp03`）未签名 `/metrics` 返回 `401`、健康/降级 peer `latency_ms >= 0` 以及全部 5 项负向成熟度标志断言。
  2. `src/veronica/handoff_packet.py`：新增 `FULL_HANDOFF_RUN_FORMAT = 'veronica-full-handoff-run-v1'` 与 `run_full_handoff_pipeline(repo_root, work_dir, *, python_executable=None, skip_docker=False)`：
     - 严格校验 `work_dir` 位于仓库外、非悬空符号链接且为空目录（fail-closed）；
     - 自动依次执行 `collect_target_env_acceptance_bundle`、可选实时 Docker `verify_container_stack` + `verify_multitenant_container`、`build_handoff_packet`（三报告或宿主单报告绑定）与 `verify_handoff_packet`；
     - 将全部中间报告与最终 `handoff_packet.json` 落盘至 `work_dir`，返回带 `handoff_packet_digest` 与诚实负向成熟度标志的汇总 JSON。
  3. `src/veronica/cli.py`：新增 `veronica run-full-handoff --work-dir <dir> [--repo-root ...] [--python ...] [--skip-docker] [--output ...]`。
  4. `tests/integration/test_handoff_packet.py` 与 `docs/DEPLOYMENT_PROTOTYPE.md`：新增 `--skip-docker` 双版 CLI 单测及 `work_dir` 非空/仓库内 fail-closed 单测，并更新部署手册。
  5. 本机真实 macOS + Docker `29.9.2` 一键实跑完整 `veronica run-full-handoff`（不跳过 Docker）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`5f051c17a77df863306f092936b13d3b8e0a9f3c`（从 `main` 切出的分支 `codex/ct646-run-full-handoff-cli-and-ct645-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT646_RUN_FULL_HANDOFF_CLI_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `tests/integration/test_handoff_packet.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`；
  - 本机真实 macOS + Docker `29.9.2` 一键实跑 `veronica run-full-handoff`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机一键移交链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_handoff_packet`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets` — **14/14 OK**；
  - `mise` CPython `3.13.16`：同套件 — **14/14 OK**。
- **本机真实 macOS + Docker `29.9.2` 一键实跑 `veronica run-full-handoff`**：
  - `mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`；
  - 4 份报告（`target_env_report.json`、`container_stack_report.json`、`multitenant_container_report.json`、`handoff_packet.json`）全部落盘验真；
  - `handoff_packet_digest = sha256:9c942a41b6b32ffba7637ea374941cdf3fa3146d234d5a8647686afeac75aabd`。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT646 Independent Reviewer`，审查 `5f051c17..6528b066`）**：**PASS（`P1=0 / P2=0 / P3=2`）**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`run_full_handoff_pipeline` 改为回读磁盘 `packet_path` 再调用 `verify_handoff_packet`，顺带验证落盘序列化往返一致性。
  - **P3-2**：`tests/integration/test_handoff_packet.py` 补齐 `full-handoff-work-dir-broken-symlink` 与 `full-handoff-work-dir-not-directory` 单测。
- **剩余风险**：本切片交付一键移交包采集流水线并关闭 CT645 全部 2 项 P3，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
