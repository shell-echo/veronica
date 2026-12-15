# CT718：零 CDN 内置受治理 Agent & 运维工作台 UI（`GET /ui`）

## 1. Scope

- 新增纯 stdlib 模块 `src/veronica/workbench_ui.py`：
  - 提供确定性自包含单页受治理工作台渲染函数 `render_workbench_html() -> str`、内容类型 `WORKBENCH_CONTENT_TYPE = 'text/html; charset=utf-8'` 与严格安全响应头 `WORKBENCH_SECURITY_HEADERS`：
    - `Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`
    - `X-Content-Type-Options: nosniff`
    - `X-Frame-Options: DENY`
    - `Referrer-Policy: no-referrer`
    - `Cache-Control: no-store`
  - **零外部 CDN / 零外链**（HTML/CSS/JS 不含任何外部 `http://`/`https://` 脚本、样式、字体或资源引用）。
  - **零明文密钥持久化**（不使用 `localStorage`、`sessionStorage` 或 `document.cookie`；可选的 HMAC-SHA256 密钥仅在页面内存通过浏览器标准 `crypto.subtle` 即时签名，刷新即清空）。
  - **零 `innerHTML` 数据插值**（所有服务端返回字段均通过 DOM `textContent` 安全渲染，杜绝 XSS）。
  - **完整受治理闭环面板**：
    1. 顶部 `/health` 与 `/ready` 实时探活状态条 + 诚实展示 r36 8 项成熟度标志（如实显示 `formal_contract_gate_passed: false`、`original_parents_open: 8600`、`r36_49_formal_status: not_executed` 等）。
    2. 调用方上下文（`Tenant ID`、`Principal ID`、可选内存 HMAC 密钥）与 RBAC 有效权限面板（`GET /v1/tenants/<t>/rbac/whoami`）。
    3. B08 受治理模块清单与准入/弃用/吊销控制（`GET /v1/tenants/<t>/modules` + `POST .../admit|deprecate|revoke`）。
    4. BP03 Grant 签发、实时剩余预算条与一键应急吊销（`GET/POST /v1/tenants/<t>/agent/grants` + `POST .../revoke`）。
    5. CT716 + CT717 持久化多轮 Agent 会话工作台（创建/切换会话、勾选 B08 沙箱工具发送多轮对话、实时查看 `tool_invocations` 与 Token 账务、一键 BP03R2 物理擦除并展示不可变删除墓碑）。
    6. 防篡改审计快照导出与离线核验面板（`/agent/audit` 与 `/modules/audit` JSON 下载 + Python / Go `1.26.10` Witness 离线核验命令）。
- 将 `GET /ui`（及 `GET /ui/`）同时接入 stdlib HTTP（`src/veronica/tenant_runtime.py`）、ASGI 3.0（`src/veronica/adapters/http_boundary.py`）与 OpenAPI 3.1.0 契约（路径数 `21 -> 22`）。
- 新增集成测试 `tests/integration/test_workbench_ui.py`，更新 `tests/integration/test_asgi_adapter.py` OpenAPI 路径数断言，并接入 `.github/workflows/veronica-ci.yml`（第 23 套集成测试）。

## 2. Non-goals

- 不引入任何前端构建工具、Node/npm 依赖或第三方 Python 依赖（保持 `pyproject.toml: dependencies = []`）。
- 不允许 `/ui` 绕过任何租户隔离、HMAC/Ed25519 鉴权或 RBAC 边界（`/ui` 仅返回零 PII 静态壳页面，所有业务接口仍严格由 `/v1/tenants/...` 鉴权与授权）。
- 不修改 `spec/contract/source_inputs/` 或任何 8 项诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT717 合入后的 `main` 基线（分支 `codex/ct718-zero-cdn-governed-workbench-ui`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`、`src/veronica/multi_process_topology.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT718_ZERO_CDN_GOVERNED_WORKBENCH_UI.md`
  - `STATUS.md`
  - `src/veronica/workbench_ui.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`
  - `tests/integration/test_workbench_ui.py`
  - `tests/integration/test_asgi_adapter.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 受治理 Agent 产品闭环（CT716–CT719 第 3 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`）执行 `test_workbench_ui`、`test_asgi_adapter`、`test_multitenant_runtime`、`test_deployment_bundle`、`test_reproducible_no_git` 全绿零警告。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何外链/CDN 泄露、CSP 违规、`localStorage`/`sessionStorage`/`cookie` 使用、`innerHTML` XSS 隐患、鉴权绕过、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证记录**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default` / `-W error`）执行 `test_workbench_ui`、`test_asgi_adapter`、`test_multitenant_runtime`、`test_deployment_bundle`、`test_reproducible_no_git` 全绿零警告；`node --check`（Node `22.23.3`）语法通过；提取 JS WebCrypto HMAC-SHA256 签名经 Node 与 Python `InterserviceAuthVerifier` 逐字节比对通过；`git diff --check` 与零测试导入检查全绿。
  - 独立只读安全审查首轮发现 `P1=0, P2=4, P3=3`（非安全上下文下 WebCrypto HMAC 静默跳过、`/ready` 字段名、多轮 Token 字段名、Go Witness 位置参数、`parsePositiveInt` 与 `tool_call_id` 渲染），全部关闭后独立终审 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - 浏览器中仅支持内存态 HMAC-SHA256 签名（需 HTTPS 或 `localhost` 安全上下文，否则 fail-closed 拒发未签名请求）；Ed25519 私钥签名仍保留在服务端/CLI 侧执行，不暴露于浏览器端。
  - 页面顶部与 `/openapi.json` 如实披露 `formal_contract_gate_passed: false` 等 8 项诚实标志，不构成正式 Gate 声明。
