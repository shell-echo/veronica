# CT624 移交证据包实跑证据链绑定（`--target-env-report`/`--container-stack-report` 跨 OS 摘要防伪对账）与 CT623 P3 全量清零

`accepted`（阶段 D/AP00→正式 Gate 移交证据包实跑证据密码学链式绑定与 CT623 P3 全量清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`34fcdb45`）的 [CT623](CT623_HANDOFF_PACKET_AND_P3_CLOSURE.md)，为 `src/veronica/handoff_packet.py` 与 `veronica build-handoff-packet` 增加可选实跑证据挂载与防伪复算（`--target-env-report`、`--container-stack-report`）：复算被挂载报告的规范 SHA256 摘要、校验容器报告 `contract_digests` 与当前仓库零漂移、在两份报告同时挂载时强校验跨 OS `observation_digest` 逐字节一致，并一次性关闭 CT623 全部 3 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT623 全部 3 项 P3：
     - `src/veronica/handoff_packet.py`：`_audit_pyproject_zero_runtime_deps` 改为限定 `[project]` 节解析（Python `>=3.11` 使用标准库 `tomllib`，`3.9` 使用按节解析的最小 TOML 校验，禁止注释或其他节绕过），并校验 `runtime.name`/`runtime.version` 非空字符串；
     - `src/veronica/cli.py`：`build-handoff-packet` 当 `--verify-file` 与 `--output`（或 `--target-env-report`/`--container-stack-report`）同时传入时 fail-closed 报错；
     - `tests/integration/test_handoff_packet.py`：显式补齐 `handoff-baseline-manifest-digest-drift` 漂移触发单测与 `[project]` 节绕过负向单测。
  2. 新增实跑证据密码学链式绑定（`src/veronica/handoff_packet.py` + `src/veronica/cli.py`）：
     - `build_handoff_packet(repo_root, *, target_env_report=None, container_stack_report=None)`：
       - 若提供 `target_env_report`：校验格式 `veronica-ap00-target-env-acceptance-v1`、`all_checks_passed is True`、复算 `deterministic_evidence_digest` 与 `target_evidence_bundle_digest`、校验 5 项负向成熟度标志，绑定至 `attached_runtime_evidence.target_env`；
       - 若提供 `container_stack_report`：校验格式 `veronica-ap00-container-stack-v1`、`mode == 'live_5_containers'`、`verified is True`、`stateful_containers_sigkill_recovery_verified == ['bp01', 'bp03', 'bp02', 'bp04']`、`gateway_read_only_rootfs_verified is True`、复算 `container_stack_digest`、比对 `contract_digests` 与当前仓库完全一致，绑定至 `attached_runtime_evidence.container_stack`；
       - 若同时提供两份报告：强校验 `target_env` 与 `container_stack` 的 `observation_digest` 逐字节一致（不一致立即抛 `ValueError('handoff-cross-report-observation-digest-mismatch')`）。
  3. 更新 `tests/integration/test_handoff_packet.py` 与 `docs/DEPLOYMENT_PROTOTYPE.md`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`34fcdb45b33a263cace408af6d4c45fdc73dbc72`（从 `main` 切出的分支 `codex/ct624-handoff-evidence-binding-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT624_HANDOFF_EVIDENCE_BINDING_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_handoff_packet.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_handoff_packet` + `tests.integration.test_first_loop_8_targets` **7/7 OK**，`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **7/7 OK**。
- **独立只读审查**（精确候选提交 `4c7be71c98fc935eb64577453b8792c3c532e59b`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片将实跑目标环境证据与 5 容器证据密码学绑定至移交包并清零 CT623 全部 3 项 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（Python 3.9/3.10 TOML 兜底表头正则放宽以匹配 `[[...]]` 数组表头）；P3-2（挂载报告 `observation_digest` 复用 `_HEX64_RE` 校验 64 位小写 hex 并同步断言 `original_parents_open == 8600`、`r36_49_formal_status == 'not_executed'`）。
