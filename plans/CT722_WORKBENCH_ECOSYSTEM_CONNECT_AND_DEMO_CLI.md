# CT722：工作台 `/ui` 外部生态接入面板与一键体验启动命令（`veronica demo-workbench`）

## 1. Scope

- 升级零 CDN 内置工作台 `src/veronica/workbench_ui.py`：
  - 新增 Panel 6「External Ecosystem Connect（OpenAI SDK & MCP）」：
    - 基于当前页面 `window.location.origin` 与调用方 `Tenant ID`、`Principal ID`、`Grant ID` 动态生成只读 OpenAI 兼容网关调用片段（`/v1/tenants/<t>/openai/v1`）与标准 MCP stdio/HTTP 客户端 JSON 配置（`veronica serve-mcp` 与 `/v1/tenants/<t>/mcp`）。
    - 严守零明文密钥导出（绝不将 `#hmacInput` 内存密钥拼入配置片段）、零外部 `http://`/`https://` 字面量、零 `localStorage`/`sessionStorage`/`cookie`、全 DOM `textContent` 防 XSS。
    - 内置一键实测按钮：`Probe OpenAI /v1/models`（实调 CT720）与 `Probe MCP tools/list`（实调 CT721），实时展示结果 JSON。
- 在 `src/veronica/cli.py` 新增一键启动命令 `veronica demo-workbench`：
  - 参数：`--work-dir <path>`（必填，拒绝符号链接及 `/`、`$HOME` 等过宽目录）、`--host`（默认 `127.0.0.1`）、`--port`（默认 `8080`）、`--tenant-id`、`--principal-id`、`--grant-id`、`--budget`、`--max-tokens`、`--models`、`--print-config-only`。
  - 自动在 `<work-dir>/sandbox` 初始化安全只读沙箱样例文件（未预设 `VERONICA_WORKSPACE_SEARCH_ROOT` 时自动绑定该沙箱目录）、在 `<work-dir>/data` 幂等准入 `echo_governed_module` / `workspace_search_module` / `json_policy_eval_module` 并幂等签发初始 BP03 Grant，向 `stdout` 输出包含 `workbench_url`、`openai_base_url`、`mcp_http_url`、`mcp_stdio_command` 与诚实 `maturity` 的 JSON 启动摘要，并启动本地服务（`--print-config-only` 时仅完成初始化与配置输出后立即退出 `0`）。
- 扩展 `tests/integration/test_workbench_ui.py` 验证 Panel 6 安全不变量、`node --check` 语法与 `veronica demo-workbench`（含 `--print-config-only` 幂等冷启、符号链接/宽根拒绝与真实子进程启动 + `GET /ui` / `GET /openai/v1/models` / `POST /mcp` + `SIGTERM` 退出 `0`）。

## 2. Non-goals

- 不引入任何第三方依赖或前端构建链（保持 `pyproject.toml: dependencies = []`）。
- 不自动在宿主机打开外部浏览器进程、不写入用户 `$HOME` 全局配置、不暴露明文 API Key 或 HMAC 密钥。
- 不修改 OpenAPI 路径数（保持 `25` 路径）或 8 项诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT721 合入后的 `main` 基线（分支 `codex/ct722-workbench-ecosystem-connect-and-demo-cli`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/workbench_ui.py`、`src/veronica/cli.py`、`tests/integration/test_workbench_ui.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT722_WORKBENCH_ECOSYSTEM_CONNECT_AND_DEMO_CLI.md`
  - `STATUS.md`
  - `src/veronica/workbench_ui.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_workbench_ui.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 开放生态受治理网关（CT720–CT723 第 3 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对、`node --check` JS 语法验证。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_workbench_ui`、`test_openai_governed_gateway`、`test_mcp_governed_host`、`test_asgi_adapter` 全绿零警告。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何外链/CDN、密钥泄露、`innerHTML` XSS、非幂等冷启崩溃、`SIGTERM` 残留、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证记录**：
  - `node --check`（Node `22.23.3`）语法通过；双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_workbench_ui`、`test_openai_governed_gateway`、`test_mcp_governed_host`、`test_asgi_adapter` 全部 9/9 OK 零警告；`git diff --check` 与零测试导入检查全绿。
  - 独立只读安全审查首轮发现 `P1=0, P2=2, P3=3`（`README_SANDBOX.txt` 悬空符号链接原子 `O_EXCL|O_NOFOLLOW` 创建、`--host` 严格校验防空串绑 `0.0.0.0` 及畸形 IPv6 URL、初始模块与 Grant fail-closed 状态检查、Panel 6 片段同步刷新与空值归一化及完整负测），全部关闭后独立终审 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - `veronica demo-workbench` 默认绑定环回 `127.0.0.1` 用于本地原型体验，生产暴露前须启用 HMAC/Ed25519 与 RBAC（`veronica serve-asgi` / `deploy/k8s/`）；Panel 6 永不渲染或导出 HMAC/Ed25519 密钥；诚实成熟度标志保持未变更。
