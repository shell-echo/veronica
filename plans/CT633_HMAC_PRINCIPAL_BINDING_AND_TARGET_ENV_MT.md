# CT633 多租户 HMAC 主体头防篡改绑定、一体化目标环境多租户接入与 CT632 P3 清零

`accepted`（阶段 AP00→多租户 HMAC 主体绑定防篡改硬化、目标环境证据采集器集成多租户层与 CT632 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`eb7ec3f4`）的 [CT632](CT632_MULTITENANT_HMAC_STEPS_AND_P3_CLOSURE.md)，将 `X-Veronica-Tenant-Id` 与 `X-Veronica-Principal-Id` 纳入多租户 `--require-hmac` 规范签名覆盖（防止篡改主体头冒用），将 `verify_multitenant_isolation` 集成进一体化 `veronica verify-target-env` 确定性证据包（形成四层合一验收报告），并一次性关闭 CT632 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT632 P3-1（HMAC 主体头密码学绑定）：
     - `src/veronica/multi_process_topology.py`：为 `_canonical_sig_input`、`sign_interservice_headers` 与 `InterserviceAuthVerifier.verify` 增加向后兼容的可选参数 `extra_signed_headers=()`（默认空元组，既有 5 进程拓扑签名 100% 不变）；当指定额外头时将其规范化值纳入 HMAC-SHA256 签名计算；
     - `src/veronica/tenant_runtime.py`：在 `--require-hmac` 模式下将 `('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id')` 纳入 HMAC 签名校验，篡改 `X-Veronica-Principal-Id` 立即 fail-closed 返回 `401`。
  2. 关闭 CT632 P3-2：
     - `src/veronica/tenant_runtime.py`：`steps` 路由先调用 `_require_caller_headers()` 再校验布尔参数（缺头优先返回 `401` 而非 `400`）；
     - `docs/DEPLOYMENT_PROTOTYPE.md`：`serve-multitenant --require-hmac` 示例显式前置 `VERONICA_INTERSERVICE_SECRET` 导出说明。
  3. 一体化目标环境证据采集器接入多租户隔离层：
     - `src/veronica/target_env_runner.py`：`collect_target_env_acceptance_bundle` 在隔离子目录 `work / 'multitenant'` 执行 `verify_multitenant_isolation`，将其纳入 `all_checks_passed` 与确定性 `deterministic_evidence_digest`。
  4. 更新 `tests/integration/test_multitenant_runtime.py`（补齐篡改 `X-Veronica-Principal-Id` 触发 `401` 单测与缺头优先 `401` 单测）与 `tests/integration/test_target_env_runner.py`（断言 `multitenant_isolation` 68 库与跨目录 `deterministic_evidence_digest` 逐字节一致）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`eb7ec3f451a838479eee1d1eb75bf1c8a9f9800d`（从 `main` 切出的分支 `codex/ct633-hmac-principal-binding-and-target-env-mt`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT633_HMAC_PRINCIPAL_BINDING_AND_TARGET_ENV_MT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/target_env_runner.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `tests/integration/test_target_env_runner.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_target_env_runner`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multitenant_runtime` + `tests.integration.test_target_env_runner` + `tests.integration.test_multiprocess_topology` + `tests.integration.test_first_loop_8_targets` **14/14 OK**（`26.69s`；含 `X-Veronica-Principal-Id` 篡改 `401` 防伪、四层合一 `verify-target-env` 跨目录确定性摘要一致与 68 库多租户隔离），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **14/14 OK**（`24.01s`）。
- **独立只读审查**（精确候选提交 `aafdf0b6927d0dc28dcb5f72c15189689ae25dca`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、独立复跑 10/10 全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片将多租户主体头纳入 HMAC 防篡改签名、集成多租户层至 `verify-target-env` 并清零 CT632 全部 2 项 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`test_multitenant_runtime.py` 补齐 `steps` 路由缺头带非法布尔参数优先返回 `401` 的回归单测）；P3-2（`target_env_runner.py` 顶部 docstring 同步更新为 4 层说明）。
