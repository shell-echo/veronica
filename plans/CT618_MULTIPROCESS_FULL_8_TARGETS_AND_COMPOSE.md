# CT618 5 进程拓扑全 8 靶完整拉通、`compose.yaml` 5 服务编排与 CT617 P3 全量硬化

`accepted`（阶段 AP00→多进程全 8 靶闭环与容器编排准备，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`7826883d`）的 [CT617](CT617_MULTIPROCESS_OWNER_TOPOLOGY_AND_DOCKERFILE.md)，完成三项交付：① 关闭 CT617 全部 3 项 P3（显式断言 `SIGKILL` 期间其余 4 进程存活、nonce 缓存上界与空库观察显式 `404`、`Dockerfile` 中 `/app` 保持非 root 只读权限）；② 将 5 进程按 owner 边界隔离拓扑扩展至**全部 8 项固定功能靶子**（跨进程 HMAC-SHA256 签名 HTTP 贯通 Target 1–8，含 Target 2 跨租户拒绝 `400` 与 Target 8 未知清理阻复用 `400`）；③ 新增 5 服务容器编排 `compose.yaml` 并同步更新 `docs/DEPLOYMENT_PROTOTYPE.md` 与双版集成测试。

## 范围与权威

- **Scope**：
  1. 关闭 CT617 全部 3 项 P3：
     - `Dockerfile`：仅对 `/var/lib/veronica` 执行 `chown -R veronica:veronica`，保持 `/app` 源码目录对非 root 用户只读；
     - `src/veronica/multi_process_topology.py`：`InterserviceAuthVerifier` 增加 `MAX_NONCE_CACHE = 4096` 容量上界保护（满载先淘汰过期项，仍满载 fail-closed 拒收 `auth-nonce-cache-full`）；`bp01_observation` 空历史时抛出 `LookupError('bp01-no-execution-history')` 映射 HTTP `404`；`verify_multiprocess_topology` 在 `SIGKILL` `bp01` 后显式断言其余 4 个进程 `poll() is None`。
  2. 扩展 `src/veronica/multi_process_topology.py` 贯通全部 8 项固定功能靶子（严格保持物理分库 `{bp03: 8, bp01: 2, bp02: 1, bp04: 6, gateway: 0}`）：
     - Target 1：`bp03` `/v1/bp03/admit-and-grant` → `bp01` `/v1/bp01/create-work-order`；
     - Target 2：`bp03` `/v1/bp03/credential`（含 `cross_tenant=True` 负例 `400`）+ `bp04` `/v1/bp04/reserve-capacity`；
     - Target 3：`bp03` `/v1/bp03/data-handling` → `bp01` `/v1/bp01/context-revision`；
     - Target 4：`bp03` `/v1/bp03/scan-and-accounting`（`ArtifactScanStore` + `UsageLedgerStore` + `BudgetLedgerStore` + `SettlementStore`）→ `bp02` `/v1/bp02/evaluate`（`ArtifactEligibilityStore`）；
     - Target 5：`bp01` `/v1/bp01/observation`（B18 只派生投影 + 非结算 ack）；
     - Target 6 & 7：`bp04` `/v1/bp04/dispatch-and-converge`（`DispatchKnowledgeStore` + `ProviderConvergenceStore` 取消控制与迟到成功不恢复权限）；
     - Target 8：`bp04` `/v1/bp04/handoff-and-cleanup`（`ResourceHandoffStore` + `ResourceLifecycleCleanupStore` + `CleanupDispatchStore`，含 `attempt_reuse_while_unknown=True` 负例 `400` 触发 `cleanup-unknown-blocks-reuse` 与释放后放行）。
  3. 新增仓库根 `compose.yaml`（5 独立服务、4 个分 owner 独立数据卷、`gateway` 零卷、`VERONICA_INTERSERVICE_SECRET` 环境变量、`depends_on` 健康检查顺序）并更新 `docs/DEPLOYMENT_PROTOTYPE.md`。
  4. 扩展 `tests/integration/test_multiprocess_topology.py`：断言 5 进程全 8 靶闭环（`targets_verified == [1, 2, 3, 4, 5, 6, 7, 8]`）、空库观察 `404`、跨租户 `400`、未知清理阻复用 `400`、`SIGKILL` 独立恢复、`compose.yaml` 与 `Dockerfile` 只读 `/app` 结构守卫。
- **Non-goals**：不引入未锁第三方依赖；不执行真实容器部署或镜像推送；不声称正式 `ContractArtifactGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`7826883df4d68f1c2b1ad9165dbde0c38ce3df9d`（从 `main` 切出的分支 `codex/ct618-multiprocess-8-targets-and-compose`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT618_MULTIPROCESS_FULL_8_TARGETS_AND_COMPOSE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `Dockerfile`
  - `compose.yaml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `src/veronica/multi_process_topology.py`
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
  - 实证 5 进程物理分库 `{bp03: 8, bp01: 2, bp02: 1, bp04: 6, gateway: 0}`（合计 17 库）完整贯通全部 **8 项固定功能靶子**（`targets_verified == [1, 2, 3, 4, 5, 6, 7, 8]`）、空历史观察 `404`、Target 2 跨租户 `400`、Target 8 `cleanup-unknown-blocks-reuse` `400`、`bp01` 单进程 `SIGKILL` 期间其余 4 进程存活校验及独立重启后全 8 靶幂等重放（跨版本 `observation_digest` 一致）。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 审查精确候选提交 `78cc8da4` 结论：**`P1 = 0, P2 = 0, P3 = 3`**（一次通过；3 项 P3 均为低风险硬化建议，不阻断验收）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成 5 进程全 8 靶本地实证与容器编排模板，不构成正式 `PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
