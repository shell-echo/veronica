# CT645 5 进程拓扑各角色 `/metrics` 与 `gateway` 聚合降级观测（`GET /v1/topology/metrics`）

`accepted`（阶段 AP00→多进程拓扑可观测性与单角色故障降级透明暴露，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`233613b0`）的 [CT644](CT644_MULTITENANT_METRICS_ENDPOINT.md)，为 5 进程按 owner 物理分库拓扑（`bp03`/`bp02`/`bp01`/`bp04`/`gateway`）新增各角色 HMAC 保护只读 `GET /metrics` 端点与 `gateway` 聚合 `GET /v1/topology/metrics` 端点，实证全健康时返回 HTTP `200`（`status: ok`、4 后端各自计数与延迟），单角色被 `SIGKILL` 后返回 HTTP `503`（`status: degraded`、显式列出 `degraded_roles` 而不掩盖故障）。

## 范围与权威

- **Scope**：
  1. `src/veronica/multi_process_topology.py`：
     - 新增常量 `ROLE_METRICS_FORMAT = 'veronica-ap00-role-metrics-v1'` 与 `TOPOLOGY_METRICS_FORMAT = 'veronica-ap00-topology-metrics-v1'`；
     - 新增线程安全 `_RoleMetrics`（记录 `requests_total`、`requests_by_status`、`auth_rejections_401`、`errors_500`、`uptime_seconds`）；
     - 在 `_make_role_handler` 中：`_send_json` 统一记账，新增 HMAC 保护的 `GET /metrics`（所有 5 角色），在 `gateway` 新增 HMAC 保护的 `GET /v1/topology/metrics`（逐一签名拉取 4 后端 `/metrics` 并测算 `latency_ms`，全部健康返回 HTTP `200` / `status: ok`，任一后端不可达返回 HTTP `503` / `status: degraded` 及精确 `degraded_roles`/`healthy_roles`）；
     - 嵌入诚实负向 `maturity` 标志。
  2. `tests/integration/test_multiprocess_topology.py`：新增 `test_five_process_topology_metrics_and_sigkill_degraded_visibility`（实跑 5 个真实进程，覆盖未签名 `401`、签名全健康 `200`、精确 4 后端 `sqlite_store_count` 聚合、`bp01` `SIGKILL` 后 `gateway` 返回 `503` + `degraded_roles == ['bp01']` + `healthy_roles == ['bp03', 'bp02', 'bp04']`）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`233613b055cb3459db54f3a3ab5095ed71ef92d8`（从 `main` 切出的分支 `codex/ct645-multiprocess-topology-metrics-and-degraded-visibility`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT645_MULTIPROCESS_TOPOLOGY_METRICS.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `tests/integration/test_multiprocess_topology.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets` — **10/10 OK**（`37.827s`）；
  - `mise` CPython `3.13.16`：同套件 — **10/10 OK**（`40.750s`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT645 Independent Reviewer`，审查 `233613b0..afdf15eb`）**：**PASS（`P1=0 / P2=0 / P3=2`）**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`tests/integration/test_multiprocess_topology.py` 补齐后端单角色未签名 `/metrics` 返回 `401`、健康/降级 peer `latency_ms >= 0` 以及全部 5 项负向成熟度标志断言。
  - **P3-2**：`_RoleMetrics` `sqlite_store_count` 改为读取实时落盘数（对齐 `service.health()`）以支持运行时磁盘库数量漂移检测。
- **剩余风险**：本切片为 5 进程拓扑提供角色级与聚合级只读运维指标及 `SIGKILL` 降级透明暴露，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
