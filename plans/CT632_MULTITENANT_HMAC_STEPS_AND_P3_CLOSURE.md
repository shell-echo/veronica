# CT632 多租户动态服务分步生命周期、HMAC-SHA256 强制验签模式与 CT631 P3 全量清零

`accepted`（阶段 AP00→多租户运行时安全鉴权、分步交错隔离与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`b8cbe07c`）的 [CT631](CT631_MULTITENANT_DYNAMIC_RUNTIME.md)，为多租户动态服务 `src/veronica/tenant_runtime.py` 新增分步工单生命周期接口（`POST /v1/tenants/<tenant_id>/workorders/<wo_id>/steps/<step>`）与可选强制 HMAC-SHA256 验签模式（`--require-hmac`，复用双密钥 `InterserviceAuthVerifier` 防未签名/篡改/重放 `401`），实证 Tenant A 取消/收敛与 Tenant B 活跃执行交错互不干扰，并一次性关闭 CT631 全部 3 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT631 全部 3 项 P3：
     - `src/veronica/tenant_runtime.py`：`_discover_existing()` 显式拒绝符号链接目录（`multitenant-symlink-forbidden`）；新增 `WorkOrderMetadataCorruptedError(RuntimeError)` 区分落盘元数据篡改（HTTP 映射 `500` 而非 `400`）；`verify_multitenant_isolation` 子进程清理改用 `except BaseException:`。
  2. 分步生命周期接口与可选强制 HMAC 验签：
     - `src/veronica/tenant_runtime.py`：`MultiTenantPlatformRuntime.execute_step(caller_tenant_id, caller_principal_id, target_tenant_id, work_order_id, step, *, cross_tenant=False, attempt_reuse_while_unknown=False)` 支持 `step1`/`step2`/`step3`/`step4`/`step6-7`/`step8` 分步推进，暴露 `POST /v1/tenants/<tenant_id>/workorders/<wo_id>/steps/<step>`；`serve_multitenant_http` 新增 `require_hmac=False` 参数，开启后复用 `InterserviceAuthVerifier`（含 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 双密钥轮换）对全部 `/v1/tenants/*` 请求强制验签（未签名/篡改/重放 `401`）。
     - `src/veronica/cli.py`：`serve-multitenant` 增加 `--require-hmac` 开关。
  3. 更新 `tests/integration/test_multitenant_runtime.py` 与 `docs/DEPLOYMENT_PROTOTYPE.md`：覆盖符号链接拒收、元数据损坏 `WorkOrderMetadataCorruptedError`、Tenant A 取消与 Tenant B 活跃执行交错互不干扰、以及 `--require-hmac` 模式未签名/重放 `401` 与签名 `200` 端到端测试。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`b8cbe07c9aae2616629887d23a69fd11db6f0faa`（从 `main` 切出的分支 `codex/ct632-multitenant-hmac-steps-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT632_MULTITENANT_HMAC_STEPS_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multitenant_runtime` + `tests.integration.test_first_loop_8_targets` **7/7 OK**（`3.08s`；含分步交错取消隔离、`--require-hmac` 未签名/重放 `401` 与签名 `200`、符号链接拒收与 `WorkOrderMetadataCorruptedError`），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **7/7 OK**（`2.52s`）。
- **独立只读审查**（精确候选提交 `9ed6304c33d1e8824e4c5975b42ecb9ee0df5b3c`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、独立复跑全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片为多租户动态服务补齐分步生命周期接口、强制 HMAC 验签模式并清零 CT631 全部 3 项 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`InterserviceAuthVerifier` 规范签名仅覆盖 `method/path/timestamp/nonce/body_hash`，若未来脱离可信 TLS/mTLS 边界直连暴露需将 `X-Veronica-Principal-Id` 纳入签名）；P3-2（`docs/DEPLOYMENT_PROTOTYPE.md` `--require-hmac` 示例补充先导出 `VERONICA_INTERSERVICE_SECRET` 提示，`steps` 路由调整为先校验调用方头再校验布尔参数）。
