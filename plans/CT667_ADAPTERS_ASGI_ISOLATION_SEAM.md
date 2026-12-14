# CT667 `src/veronica/adapters/` 严格隔离层、签名端口抽象与原生 ASGI 3.0 协议桥接

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 隔离层落地（零第三方依赖、零私有框架对象泄漏至领域层，非正式 Gate 声明）
- **基线**：`8dbec7b4`（`main`，CT666 已合入，全仓零遗留 P3）
- **分支**：`codex/ct667-adapters-asgi-isolation-seam`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议：框架私有对象不得进入平台事实或公共契约，Adapter 严格边界）
  - `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`（D1 = 方案 A2，`src/veronica/adapters/` 隔离约定）
  - `src/veronica/tenant_runtime.py`（多租户运行时与路由契约）

## Scope（修改白名单）

1. `plans/CT667_ADAPTERS_ASGI_ISOLATION_SEAM.md`（本切片计划）
2. `plans/README.md`（索引 CT667）
3. `src/veronica/adapters/__init__.py`（Adapter 边界包导出）
4. `src/veronica/adapters/signature_boundary.py`（`SignatureVerifierPort` 抽象端口协议与 `HmacSignatureAdapter`，隔离具体验签算法与未来 `cryptography` Ed25519/mTLS 实现）
5. `src/veronica/adapters/http_boundary.py`（不可变归一化 DTO `HttpAdapterRequest`/`HttpAdapterResponse`、`MaxRequestBodyExceededError` `413` 防护、原生纯 stdlib ASGI 3.0 `MultiTenantAsgiAdapter` 含 `lifespan` 与完整多租户路由桥接）
6. `tests/integration/test_asgi_adapter.py`（双版 Python ASGI 3.0 全路由、HMAC/跨租户隔离、`413` 请求体上限、工单 `/audit` 与受治理模块生命周期及 `lifespan` 集成测试）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT667）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 暂不修改 `pyproject.toml`（保持 `dependencies = []`）与 `src/veronica/tenant_runtime.py`（不破坏既有 stdlib HTTP 路径，保持 100% 向后兼容）。
- 不引入任何第三方框架私有对象（`starlette`/`uvicorn` 对象不进入领域层）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_asgi_adapter.py` 全绿。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入与零未锁定第三方依赖。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任何 ASGI 路由与 `tenant_runtime.py` 存在状态码/鉴权/跨租户隔离语义漂移，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`，`src/veronica/tenant_runtime.py` 未触动。
- **验证与审查结论**：
  - Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_asgi_adapter.py` 均为 **2/2 OK**；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - 独立只读审查首审检出 1 P2 + 2 P3，于提交 `e2c926bc` 全部闭环后复审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 本切片仅落地纯 stdlib ASGI 3.0 隔离层与验签端口抽象，不改变正式 Gate（`ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate`、`ProductionApproval`）的 `not_executed` 状态。
