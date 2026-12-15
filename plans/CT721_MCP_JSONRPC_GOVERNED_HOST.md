# CT721：纯 stdlib MCP（Model Context Protocol）JSON-RPC 2.0 受治理工具宿主（`veronica serve-mcp` & `POST /v1/tenants/<t>/mcp`）

## 1. Scope

- 新增纯 stdlib MCP 协议适配边界 `src/veronica/adapters/mcp_server_boundary.py`（锁定协议修订 `2025-03-26`，兼容 `2024-11-05`）：
  - 完整实现严格 JSON-RPC 2.0 帧校验与分发器 `dispatch_mcp_jsonrpc(...)`：
    - 强制校验 `"jsonrpc": "2.0"`、字符串 `method`、可选 dict `params`、合法请求 `id`（`str | int | None`，拒绝 `bool`）；规范化处理无 `id` 的通知（`notifications/initialized`、`notifications/cancelled`，stdio 静默不输出、HTTP/ASGI 返回 `202 Accepted` 空体）。
    - 支持标准 MCP 方法：
      1. `initialize`：返回协议版本、服务元信息（含诚实 r36 `maturity` 说明）与 `capabilities: {"tools": {"listChanged": false}}`。
      2. `ping`：返回 `{}`。
      3. `tools/list`：仅暴露调用租户当前处于 `active` 状态的 B08 受治理模块（未准入/已弃用/已吊销模块绝不暴露），并附带精确 JSON Schema `inputSchema`。
      4. `tools/call`：经由 `MultiTenantPlatformRuntime.invoke_module(...)` 强制执行租户/主体隔离、RBAC（`module:invoke`）、B08 准入/吊销门控、依赖闭包与不可变模块审计落盘；对租户/RBAC 拒绝与未准入/已吊销模块 fail-closed 返回 JSON-RPC `-32003` 错误（HTTP/ASGI 侧越权按外层鉴权返回 `403`）；对已准入活跃模块的沙箱/参数错误返回标准 MCP `isError: true` 且不泄漏宿主机堆栈；成功返回标准 MCP `content` + `structuredContent` + `_meta`（含 `admission_record_digest`、`response_digest` 与诚实 `maturity`）。
  - 提供受限帧长（`<= MAX_BODY_BYTES`）的纯 stdlib stdio 传输循环 `serve_mcp_stdio(...)`，严禁向 `stdout` 输出任何日志，EOF 或 `SIGTERM`/`SIGINT` 优雅退出并释放运行时资源。
- 将 `POST /v1/tenants/<tenant_id>/mcp` 接入 `MultiTenantPlatformRuntime`、stdlib HTTP（`src/veronica/tenant_runtime.py`）、ASGI 3.0（`src/veronica/adapters/http_boundary.py`）与 OpenAPI 3.1.0 契约（路径数 `24 -> 25`），完整继承 HMAC/Ed25519 验签与 RBAC 隔离。
- 在 `src/veronica/cli.py` 新增 `veronica serve-mcp --data-dir ... --tenant-id ... --principal-id ... [--rbac-policy-file ...]` 子命令。
- 新增集成测试 `tests/integration/test_mcp_governed_host.py`，更新 `tests/integration/test_asgi_adapter.py` OpenAPI 路径数断言，并接入 `.github/workflows/veronica-ci.yml`（第 25 套集成测试）。

## 2. Non-goals

- 不引入任何第三方 MCP SDK 或外部依赖（保持 `pyproject.toml: dependencies = []`）。
- 不允许 MCP 客户端绕过任何 B08 模块准入/吊销、租户/主体隔离、HMAC/Ed25519 验签或 RBAC 权限检查。
- 不修改既有模块审计快照格式、Go Witness 或诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT720 合入后的 `main` 基线（分支 `codex/ct721-mcp-jsonrpc-governed-host`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/module_host.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT721_MCP_JSONRPC_GOVERNED_HOST.md`
  - `STATUS.md`
  - `src/veronica/adapters/mcp_server_boundary.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_mcp_governed_host.py`
  - `tests/integration/test_asgi_adapter.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 开放生态受治理网关（CT720–CT723 第 2 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_mcp_governed_host`、`test_asgi_adapter`、`test_module_host`、`test_rbac_policy`、`test_workbench_ui` 全绿零警告。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何 B08 准入/吊销绕过、RBAC/租户越权、stdio `stdout` 污染、超长行 DoS、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证记录**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_mcp_governed_host`、`test_asgi_adapter`、`test_module_host`、`test_rbac_policy`、`test_workbench_ui` 全部 14/14 OK 零警告；`git diff --check` 与零测试导入检查全绿。
  - 独立只读安全审查首轮发现 `P1=1, P2=2, P3=3`（`authorize_read()` 需置于所有帧校验之前防越权返回 200/202、`serve-mcp --admit` 冷启幂等与吊销阻断、精确 B08 治理错误前缀区分活跃模块入参错误、stdio 严格 JSON `parse_constant` 与信号恢复、`MAX_MCP_LINE_BYTES = MAX_BODY_BYTES` 统一与完整边界测试），全部关闭后独立终审 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - 本切片仅支持单帧 JSON-RPC 2.0（不含 JSON-RPC 批量数组请求）与同步响应（不含 SSE 长连接推送）；所有暴露工具严格受限于当前已准入且活跃的 B08 模块，不构成正式 `ModuleAdmissionGate` 或生产批准声明。
