# CT602 AP00 方案 A 首个可运行业务闭环原型（`src/veronica/` 10 库骨架真实持久化与多进程重启恢复）

`accepted`（阶段 AP00→首个可运行闭环原型，非正式 Application Gate 声明）。承接 [CT601 `dispatch_r36` 与 `provider_convergence_r36`](CT601_R36_C4_DISPATCH_AND_CONVERGENCE_STORES.md) 及仓库所有者已同意的 [AP00 规划方案 A](contract_foundation/AP00_APPLICATION_PLANNING.md)，在不引入任何未锁第三方依赖、不伪造 `ContractArtifactGate` 或 `ApplicationDependencyLockGate` 通过结果的前提下，基于标准库 CPython（兼容 3.9.6 与 3.13.16）与现有规范 `*_r36` 独立 SQLite 权威存储，建立 `src/veronica/` 原生工作区，交付可启动、可重启、带 CLI 与 HTTP JSON 入口的 **首个可运行业务闭环原型（10 个独立 SQLite 权威库骨架）**，端到端实证 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md#首个可运行闭环的固定功能靶子) 中 **Target 1 / 2 / 3 / 5 / 6 / 7 及 Target 8（Resource Handoff）** 与真实子进程 `SIGTERM` 中断重启恢复；Target 4（产物准入/技术计费结算）与 Target 8 未知清理阻复用显式留待后继切片 CT603 补齐，不超额宣称。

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

## 验证结果与独立审查

- **双版本 Python 集成测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest -v tests/integration/test_first_loop_8_targets.py`）：
  - Apple CPython `3.9.6`：`Ran 3 tests in 0.543s — OK`；
  - `mise exec python@3.13.16`：`Ran 3 tests in 0.565s — OK`；
  - 覆盖 10 个独立 SQLite 权威库创建、跨租户拒绝、真实 HMAC 篡改/错 key/错 scope fail-closed（`evidence-proof-unverified`）、`frame_scope()` 零 `:memory:` 连接与密钥泄漏、HTTP 畸形输入 400 拒绝、以及真实子进程 `veronica.cli serve` `SIGTERM` 优雅退出（`returncode == 0`）+ 重启后 B18 派生观察 byte-for-byte 摘要一致 + `step1`/`step2`/`step3`/`step6-7`/`step8` 幂等回放（`historical=True`）。
- **CLI 端到端演练**（`python3 -B -m veronica.cli demo-first-loop --data-dir ...`）：CPython 3.13.16 输出全部 10 库就绪、4 项正式 Gate/生产标志全部 `false`、各步结果与预期一致。
- **核心回归测试**：双版本 Python 下 `shared_store_r36` + `contract_closure_r36` 19/19 全绿；`git diff --check` 零告警。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `296833d5` 发现 `1 P1 / 3 P2 / 1 P3`（范围声明对齐、`:memory:` 连接/密钥回收、HTTP 输入校验与 startup teardown、篡改验签与重启全步骤幂等/退出码断言）；
  - 全部修复提交至精确候选 `81787595` 后复审结论：**`P1 = 0, P2 = 0, P3 = 2`**（通过验收门控）。

## 偏差与剩余风险

- **偏差**：初版计划与命名曾笼统提及“8 项固定功能靶子”，经独立审查 P1-1 纠偏后，已在计划、源码注释、索引与测试中诚实收窄对齐为 **10 库骨架（Target 1/2/3/5/6/7 + Target 8 Handoff）**，避免超额宣称。
- **剩余风险与后继**：
  1. Target 4（`artifact_eligibility_r36` + `technical_accounting_r36`）与 Target 8 未知清理阻复用（`resource_cleanup_r36`）尚未接入 `FirstLoopPlatformRuntime`，留待后继切片 **CT603** 补齐；
  2. 独立复审 P3-2：`trust_runtime.py` 与 `first_loop_runtime.py` 仍复用少量 `r36_canonical` 内部测试辅助模块与 store 私有属性（`_authority`/`_scope`/`_history`），留待 CT603+ 抽离为非测试公共运行时 helper；
  3. 本原型不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
