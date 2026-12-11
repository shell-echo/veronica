# CT602 AP00 方案 A 首个可运行业务闭环原型（`src/veronica/` 10 库骨架真实持久化与多进程重启恢复）

`in_progress`（阶段 AP00→首个可运行闭环原型，非正式 Application Gate 声明）。承接 [CT601 `dispatch_r36` 与 `provider_convergence_r36`](CT601_R36_C4_DISPATCH_AND_CONVERGENCE_STORES.md) 及仓库所有者已同意的 [AP00 规划方案 A](contract_foundation/AP00_APPLICATION_PLANNING.md)，在不引入任何未锁第三方依赖、不伪造 `ContractArtifactGate` 或 `ApplicationDependencyLockGate` 通过结果的前提下，基于标准库 CPython（兼容 3.9.6 与 3.13.16）与现有规范 `*_r36` 独立 SQLite 权威存储，建立 `src/veronica/` 原生工作区，交付可启动、可重启、带 CLI 与 HTTP JSON 入口的 **首个可运行业务闭环原型（10 个独立 SQLite 权威库骨架）**，端到端实证 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md#首个可运行闭环的固定功能靶子) 中 **Target 1 / 2 / 3 / 5 / 6 / 7 及 Target 8（Resource Handoff）** 与真实子进程 `SIGTERM` 中断重启恢复；Target 4（产物准入/技术计费结算）与 Target 8 未知清理阻复用显式留待后继切片 CT603 补齐，不超额宣称。

## 范围与权威

- **Scope**：
  1. 建立语言原生工作区 `src/veronica/`（零未锁第三方依赖，零裸写 SQLite `BEGIN`，所有领域持久化 100% 委托给对应原 owner 的规范 `*_r36` 独立 SQLite 存储，每 owner 独立 SQLite 文件，零跨 owner 联合事务）：
     - `src/veronica/__init__.py`：包入口与不可变诚实成熟度标志（`FORMAL_CONTRACT_GATE_PASSED = False`、`APPLICATION_DEPENDENCY_LOCK_PASSED = False`、`PRODUCTION_APPROVED = False`）；
     - `src/veronica/trust_runtime.py`：受控 HMAC-SHA256 验签与帧构造运行期适配器（严禁 stub `verify`，支持 `frame_scope()` 请求级连接/密钥回收）；
     - `src/veronica/first_loop_runtime.py`：`FirstLoopPlatformRuntime`，按原 owner 分库统筹 10 个独立 SQLite 权威库（Target 1/2/3/5/6/7 + Target 8 Resource Handoff）的真实独立持久化、跨主体隔离、取消/晚到成功收敛与 B18 只派生观察；
     - `src/veronica/http_server.py`：基于标准库 `ThreadingHTTPServer` 的轻量内部 HTTP JSON Adapter（`/health`、`/v1/first-loop/...`、`/v1/observations/...`，严格输入校验，支持 `SIGTERM` 优雅停止与重启恢复）；
     - `src/veronica/cli.py`：CLI 入口（`serve` 与 `demo-first-loop`）；
  2. 新建集成测试套件 `tests/integration/test_first_loop_8_targets.py`：
     - 完整实证本原型覆盖的 Target 1/2/3/5/6/7 + Target 8 Handoff（正常、跨主体拒绝、HMAC 篡改/错 key/错 scope fail-closed、`frame_scope` 零泄漏、晚到成功不恢复许可、HTTP 畸形输入 400 拒绝）；
     - 实证真实独立子进程 `veronica.cli serve` 启动 → HTTP 写入多 owner 独立 SQLite → `SIGTERM` 优雅退出（`returncode == 0`）→ 重启新子进程指向同一 `data_dir` → 校验持久化恢复、step1/2/3/6-7/8 幂等重试不双效、B18 只派生观察 byte-for-byte 一致。
- **Non-goals**：不覆盖 Target 4（`artifact_eligibility_r36` / `technical_accounting_r36`）与 Target 8 未知清理阻复用（`resource_cleanup_r36`，均留待后继切片 CT603）；不修改任何 `spec/contract/` 规范包；不引入未锁第三方包（如 `fastapi`/`uvicorn`，留待正式 `ApplicationDependencyLockGate`）；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate` 或 `PlatformIntegrationGate` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`a8c856da1cfb0234dd9afb37de7ce1d210e8576d`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT602_AP00_FIRST_RUNNABLE_LOOP_PROTOTYPE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/__init__.py`
  - `src/veronica/trust_runtime.py`
  - `src/veronica/first_loop_runtime.py`
  - `src/veronica/http_server.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_first_loop_8_targets.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `tests/integration/test_first_loop_8_targets.py`（含真实子进程 `SIGTERM` 重启恢复）及 `python3 -m veronica.cli demo-first-loop`；
  - `shared_store_r36.test_c4_selection_integrity` + `contract_closure_r36` 回归确认零影响；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、合并跨 owner 写库、stub 验签、越权成熟度声明、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
