# CT617 多进程按 Owner 拆分服务拓扑（BP01/BP02/BP03/BP04 + B18 只读 Gateway）、跨进程 HMAC 鉴权与 `Dockerfile`

`accepted`（阶段 AP00→多进程按 owner 边界隔离拓扑与容器化部署准备，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`8d4339cf`）的 [CT616](CT616_HTTP_CONCURRENCY_AND_SHARED_SQLITE_MIGRATION.md)，将原型从单进程 HTTP 服务演进为 5 个可独立启停的 OS 进程角色（`bp03` 8 库、`bp01` 2 库、`bp02` 1 库、`bp04` 6 库、`gateway` 0 库），实现物理级分目录 SQLite 隔离、跨进程 HTTP HMAC-SHA256 签名/防重放鉴权、单进程 `SIGKILL` 独立崩溃重启恢复、零外部依赖 `Dockerfile` 及双版 Python 集成验证。

## 范围与权威

- **Scope**：
  1. 新增 `src/veronica/multi_process_topology.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - 跨进程 HMAC-SHA256 请求签名与验签器（`VERONICA_INTERSERVICE_SECRET` 最小 16 字节强校验、请求头 `X-Veronica-Timestamp`/`X-Veronica-Nonce`/`X-Veronica-Signature`、时间窗 `±60s` 与内存 nonce 防重放，非法/缺失/篡改/重放统一 fail-closed 返回 HTTP `401`）；
     - 4 个独立 owner 服务角色（`bp03`/`bp01`/`bp02`/`bp04`）：每个进程仅挂载并操作各自目录 `<data_dir>/<role>/` 下归属的真实 r36 SQLite 存储（合计 `8 + 2 + 1 + 6 = 17` 库，零跨目录访问、零跨 owner 联合事务）；
     - 1 个无状态零库只读网关角色（`gateway`）：不创建任何 SQLite 文件，仅通过签名 HTTP 编排 `bp03 → bp02 → bp01 → bp04` 并拉取 `bp01` B18 观察摘要；
     - `verify_multiprocess_topology(data_dir, ...)`：拉起全部 5 个真实 OS 子进程，校验未签名/篡改/重放请求被 `401` 拦截、执行完整跨进程业务流、在其余 4 进程保持运行下向 `bp01` 发送 `SIGKILL`（`-9`）、独立重启 `bp01` 并校验跨重启幂等与 `observation_digest` 一致、核验各角色物理目录 SQLite 库数精确为 `{bp03: 8, bp01: 2, bp02: 1, bp04: 6, gateway: 0}`，最后优雅 `SIGTERM` 停止全部进程并回收管道。
  2. 更新 `src/veronica/cli.py`：新增 `veronica serve-role` 与 `veronica verify-multiprocess` 子命令。
  3. 新增仓库根 `Dockerfile`：基于 `python:3.13-slim`，零 `pip install`，非 root 用户运行，配置 `HEALTHCHECK` 与 `veronica.cli` 入口。
  4. 新增 `tests/integration/test_multiprocess_topology.py` 并纳入 `.github/workflows/veronica-ci.yml`：在 CPython `3.9.6` 与 `3.13.16` 双版本实证 5 进程拓扑、HMAC `401` 防篡改/防重放、单进程 `SIGKILL` 独立恢复、物理分库隔离与 `Dockerfile` 结构守卫。
- **Non-goals**：不引入未锁第三方依赖；不执行真实容器镜像推送或生产部署；不声称正式 `ContractArtifactGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`8d4339cf0e8cb6fe848ec0f228f2a24b1401ebcd`（从 `main` 切出的分支 `codex/ct617-multiprocess-owner-topology`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT617_MULTIPROCESS_OWNER_TOPOLOGY_AND_DOCKERFILE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/cli.py`
  - `Dockerfile`
  - `.github/workflows/veronica-ci.yml`
  - `tests/integration/test_multiprocess_topology.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）、`tests.integration.test_deployment_bundle`、`tests.integration.test_concurrency_and_fault_injection`、`shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - 全套集成与 C4 完整性回归（`test_multiprocess_topology`、`test_first_loop_8_targets` 含 AST 零测试导入守卫、`test_deployment_bundle`、`test_concurrency_and_fault_injection`、`shared_store_r36.test_c4_selection_integrity`）：CPython `3.9.6`（16/16 OK）与 `3.13.16`（16/16 OK）双绿，`git diff --check` 零告警；
  - 实证 5 进程物理分库精确为 `{bp03: 8, bp01: 2, bp02: 1, bp04: 6, gateway: 0}`（合计 17 库，`gateway` 零目录）、未签名/篡改/nonce 重放全部 HTTP `401` 拦截、`bp01` 单进程 `SIGKILL` 独立重启后 `historical=True` 且跨版本 `observation_digest` 一致（`sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4`）。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 审查精确候选提交 `620466d3` 结论：**`P1 = 0, P2 = 0, P3 = 3`**（一次通过；3 项 P3 为非阻断硬化建议：显式断言其余 4 进程存活、nonce 缓存容量上限与空库观察状态码、`/app` 只读权限，均留作后续可选硬化项）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成多进程按 owner 边界拆分拓扑与本地 `SIGKILL` 独立重启实证，不构成正式 `PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
