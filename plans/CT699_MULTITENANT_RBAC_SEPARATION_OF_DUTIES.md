# CT699 多租户细粒度 RBAC 职责分离策略层（`tenant_admin` / `module_operator` / `agent_operator` / `workorder_operator` / `auditor`）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 多租户安全治理（在 `src/veronica/adapters/rbac_boundary.py` 新增纯 stdlib 框架无关 `RbacPolicyPort`、`StaticTenantRbacPolicy` 与防符号链接 `load_rbac_policy_file`，接入 `MultiTenantPlatformRuntime`、HTTP/ASGI 与 `serve-asgi`/`serve-multitenant` CLI，默认未配置时 100% 向后兼容，配置后按最小权限 fail-closed 返回 `403`，接入双版 CI 第 21 套集成测试；非正式 Gate 声明）
- **基线**：`cdd82e39`（`main`，CT698 已合入，全仓零遗留 P3）
- **分支**：`codex/ct699-multitenant-rbac-separation-of-duties`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/__init__.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`、`src/veronica/cli.py`

## Scope（修改白名单）

1. `plans/CT699_MULTITENANT_RBAC_SEPARATION_OF_DUTIES.md`（本切片计划）
2. `plans/README.md`（索引 CT699）
3. `src/veronica/adapters/rbac_boundary.py`（新增纯 stdlib `RbacPolicyPort`、`RBAC_ROLES`、`StaticTenantRbacPolicy`、`load_rbac_policy_file` 与 `RBAC_POLICY_ENV_VAR = 'VERONICA_RBAC_POLICY_FILE'`）
4. `src/veronica/adapters/__init__.py`（PEP 562 惰性导出 RBAC 符号）
5. `src/veronica/adapters/http_boundary.py`（`serve_multitenant_asgi` 支持可选 `rbac_policy_file` 透传）
6. `src/veronica/tenant_runtime.py`（`MultiTenantPlatformRuntime` 支持可选 `rbac_policy` 参数与 `VERONICA_RBAC_POLICY_FILE` 环境变量，在所有租户作用域操作入口强校验最小权限；`serve_multitenant_http` 支持可选 `rbac_policy_file`）
7. `src/veronica/cli.py`（为 `serve-asgi` 与 `serve-multitenant` 新增可选 `--rbac-policy-file` 参数）
8. `tests/integration/test_rbac_policy.py`（新增双版零依赖 RBAC 职责分离集成测试，覆盖策略文件防符号链接/非法角色拦截、五角色最小权限矩阵、ASGI `403` 越权拦截与未配置时向后兼容）
9. `.github/workflows/veronica-ci.yml`（纳入 `tests.integration.test_rbac_policy` 为第 21 套集成测试）
10. `docs/DEPLOYMENT_PROTOTYPE.md`（新增第 12 节记录可选 RBAC 职责分离配置）
11. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT699）
12. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不改变未配置 RBAC 策略时的任何既有行为或响应格式。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_rbac_policy`、`test_multitenant_runtime`、`test_asgi_adapter`、`test_governed_agent_runner` 全绿。
- 隔离 A2 环境 `tools/runtime/.venv/bin/python` `test_a2_live_uvicorn_ed25519` + `test_rbac_policy` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现未授权角色绕过、符号链接未拦截、未配置时破坏既有测试或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：`test_rbac_policy` + `test_multitenant_runtime` + `test_asgi_adapter` + `test_governed_agent_runner` 均 **25 项 OK**（1 项可选依赖跳过）。
  - 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`test_a2_live_uvicorn_ed25519` + `test_rbac_policy` **7/7 OK（`0.836s`）**。
  - 双序导入零循环导入，全部 17 个租户作用域方法均接入 `self._authorize(...)`，未配置 RBAC 时 100% 保持既有兼容行为。
- 剩余风险：
  - 本切片为多租户可选 RBAC 职责分离原型能力，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
