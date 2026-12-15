# CT725：r36 `ReliabilityGate` 自动化可靠性、并发竞态与故障恢复候选证据验真器（`veronica verify-reliability-gate`）

## 1. Scope

- 扩展纯 stdlib 模块 `src/veronica/gate_evidence_verifiers.py`：
  - 新增 `run_reliability_gate_evidence(repo_root)`，复用 `veronica-r36-gate-evidence-v1` 防篡改信封（`gate_name = 'ReliabilityGate'`，绑定 `KernelBaselineRevision.kernel_baseline_digest`，`prototype_only: true`、`formal_gate_passed: false` 与 8 项诚实 `maturity`），在隔离环境变量与临时目录中实时执行 8 项可靠性/恢复检查：
    1. `REL-01`：多线程并发屏障（`threading.Barrier(2)`）BP03 硬预算竞态严格 `1x200 + 1x403 (agent-budget-exceeded)`，零超额扣费、零 `turn_id` 冲突。
    2. `REL-02`：多租户 3 租户并发屏障（`threading.Barrier(3)`）工单突发创建与隔离读取，零跨租户串扰。
    3. `REL-03`：全状态冷重启持久性（`MultiTenantPlatformRuntime.close()` + 全新重开，核验 Grant、预算账本、Agent 会话/消息、已准入 B08 模块与工单全部完整留存）。
    4. `REL-04`：真实独立进程 `veronica serve-multitenant` 遭遇 `SIGKILL`（`-9`）强制击杀后同 `data_dir` 冷重启恢复实证（持久化状态完整、`GET /ready` `200`、`SIGTERM` 退出码 `0`）。
    5. `REL-05`：单租户存储元数据篡改 fail-closed 拦截与爆炸半径隔离（受污染租户工单访问 fail-closed 拒绝，健康租户保持 `200` 不受影响）。
    6. `REL-06`：`GET /ready` 不可达依赖（不可达 PostgreSQL DSN）fail-closed `503` 降级保护且零密码/凭据泄漏。
    7. `REL-07`：`PostgresAgentStoreBundle` 断连自愈与分布式锁状态机验证（锁外 `depth == 0` 陈旧套接字自动重连恢复；锁内 `depth > 0` fail-closed `postgres-advisory-lock-connection-lost` 防丢锁；超时与非网络 `OSError` 不误判为陈旧连接；`repr` 脱敏）。
    8. `REL-08`：3 库 Agent 审计快照与 B08 模块审计快照重复导出确定性与离线验真（`verify_agent_audit_snapshot` / `verify_module_audit_snapshot` 均 `verified: true` 且重复导出 `snapshot_digest` 逐字节一致）。
- 在 `src/veronica/cli.py` 新增 `veronica verify-reliability-gate [--repo-root ...] [--output ...] [--verify-file ...]` 子命令（严格复用 RFC 8259 防重复键/非有限数加载器、防跨 Gate 替换 `expected_gate_name='ReliabilityGate'`、防符号链接/目录/FIFO）。
- 扩展 `tests/integration/test_gate_evidence_verifiers.py`，验证 `ReliabilityGate` 双版 Python 确定性、离线防篡改、环境变量隔离、跨 Gate 替换阻断与 CLI `--output` / `--verify-file` 全路径。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不将本地可靠性候选证据包等同于正式 `ReliabilityGate` 通过或生产批准（显式输出 `prototype_only: true`、`formal_gate_passed: false` 与 8 项诚实标志）。
- 不修改 `spec/contract/source_inputs/` 或既有审计快照格式。

## 3. 适用权威输入与所有权边界

- 执行基线：CT724 合入后的 `main` 基线（分支 `codex/ct725-reliability-gate-evidence-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/gate_evidence_verifiers.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/postgres_store_boundary.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT725_RELIABILITY_GATE_EVIDENCE_VERIFIER.md`
  - `STATUS.md`
  - `src/veronica/gate_evidence_verifiers.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_gate_evidence_verifiers.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 后置 Gate 自动化证据套件（CT724–CT727 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_gate_evidence_verifiers` 及 CLI `veronica verify-reliability-gate` 跨版本摘要逐字节一致（8/8 全绿，零残留子进程）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：并发竞态出现双花或偶发不稳定、`SIGKILL` 子进程遗留、跨版本摘要漂移、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 6 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod` 或 8 项诚实成熟度标志）。
- **验证与审查结论**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_gate_evidence_verifiers` 均 **3/3 OK** 零警告。
  - 双版 Python（含 `HTTP_PROXY` / `ALL_PROXY` / `VERONICA_*` 污染环境）实跑 `veronica verify-reliability-gate` 全部 `REL-01`..`REL-08`（8/8）全绿，跨版本产出逐字节一致 `evidence_digest`：`sha256:4616fe63bffe921ac098f9e5d959e8ec0fffd023a479c3fcdb6aefed3b1d2ac6`，零残留子进程。
  - 独立只读审查首轮提出 `P2=2, P3=3`（回环绕过代理与全量 `VERONICA_*` 隔离、未改写生产 `PostgresAgentStoreBundle` 实跑 `REL-07` 状态机、工作线程异常捕获、子进程管道安全关闭、`/ready` 严格检查与环境污染回归），全部关闭后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：本切片产出为非正式候选证据包（`prototype_only: true`, `formal_gate_passed: false`），不等同于正式 `ReliabilityGate` 签批或生产批准；`CompatibilityEvolutionGate`（CT726）与 Go Witness 跨语言验真（CT727）按既定路线顺次交付。
