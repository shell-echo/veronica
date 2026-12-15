# CT723：真实 DeepSeek 经 OpenAI 兼容网关 + 真实 MCP 协议调用沙箱模块 + Go Witness 跨语言验真与 CT720–CT723 全仓总封板

## 1. Scope

- 实机运行 **3 项真实端到端实证**（零密钥入库，API Key 仅通过临时环境变量注入并在结束时立即清理）：
  1. **真实 DeepSeek 经 Veronica OpenAI 兼容代理网关实测（含预算熔断与 Go Witness 跨语言验真）**：
     - 启动 `veronica demo-workbench`（挂载真实 `VERONICA_LLM_BASE_URL=https://api.deepseek.com`、`VERONICA_LLM_API_KEY` 与安全沙箱），通过标准 OpenAI 协议调用 `GET /v1/tenants/<t>/openai/v1/models` 与 `POST /v1/tenants/<t>/openai/v1/chat/completions`（使用 `Authorization: Bearer <grant_id>`）完成真实 `deepseek-chat` 推理并实时扣减 BP03 预算；随后触发硬预算上限返回 HTTP `403 (agent-budget-exceeded)`，导出 `agent_audit.json` 经双版 Python 与零外部依赖 Go `1.26.10` Witness 离线跨语言验真 `verified: true`。
  2. **真实 MCP 协议（HTTP + stdio 双传输）调用 B08 沙箱模块与吊销即刻阻断实测**：
     - 通过 `POST /v1/tenants/<t>/mcp` 与 `veronica serve-mcp` stdio 子进程完成标准 MCP `2025-03-26` `initialize` → `notifications/initialized` → `tools/list` → `tools/call`（调用 `workspace_search_module` 读取安全沙箱并验证 `.env` 敏感文件拦截 `isError: true`，调用 `json_policy_eval_module` 计算规范摘要）→ 吊销 `workspace_search_module` 后验证 `tools/list` 即刻隐藏且 `tools/call` 严格返回 JSON-RPC `-32003` → 导出 `module_audit.json` 经 Go `1.26.10` Witness 离线验真 `verified: true`。
  3. **CT720–CT723 全仓双版总封板**：
     - 双版 Python（Apple `3.9.6` & `mise` `3.13.16`，`-B -W default`）全 5 套核心 **19/19 OK** + 全 25 套集成与 Go 跨语言测试全绿 + Go `1.26.10` Witness **8/8 PASS** + 隔离 Option A2（`uvicorn` + Ed25519 + Workbench + OpenAI Gateway + MCP）全绿 + 无 `.git` `verify-reproducible` 与 `verify-kernel-freeze-chain` 跨版本逐字节一致 + 全仓零密钥泄漏扫描。
- 同步更新 `docs/DEPLOYMENT_PROTOTYPE.md`（§7 CI 套件数 `23 -> 25`、§10 OpenAPI 路径数 `22 -> 25`，新增 §14 开放生态受治理网关：OpenAI 兼容代理、MCP JSON-RPC 2.0 宿主与 `veronica demo-workbench` 一键体验命令）。

## 2. Non-goals

- 严禁将任何 API Key、密码或私钥写入 tracked 文件或 Git 历史。
- 不修改 `spec/contract/source_inputs/`、不引入默认第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）、不变更 8 项诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT722 合入后的 `main` 基线（分支 `codex/ct723-live-openai-mcp-e2e-and-full-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`docs/DEPLOYMENT_PROTOTYPE.md`、`.github/workflows/veronica-ci.yml`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT723_LIVE_OPENAI_MCP_E2E_AND_FULL_SEAL.md`
  - `STATUS.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 开放生态受治理网关（CT720–CT723 第 4 片收官总封板，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、全仓零密钥泄漏扫描。
2. 3 项端到端实测与全仓双版总封板（真实 DeepSeek 经 OpenAI 网关 + 预算熔断 + Go Witness、真实 MCP 双传输 + 吊销阻断 + Go Witness、双版 5 核心 + 25 集成 + Go 跨语言 + Go 8/8 + 隔离 A2 + 无 `.git` `verify-reproducible`）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何密钥泄漏、任一实测或双版回归失败、Go Witness 验真不通过、文档链接断裂或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **3 项端到端实测与全仓总封板记录**：
  1. **真实 DeepSeek 经 Veronica OpenAI 兼容代理网关 + 硬预算熔断实测**：通过 `veronica demo-workbench`（`--budget 40 --max-tokens 30 --models deepseek-chat`）挂载真实 `https://api.deepseek.com`（由 `OpenAICompatibleHttpAdapter` 拼接 `/chat/completions`），第 1 轮经 `POST /v1/tenants/tenant-ct723/openai/v1/chat/completions`（`Authorization: Bearer grant-ct723-live`）返回 `200`（`VERONICA_OK`，`19` tokens，剩余 `21`）；第 2 轮请求 `max_tokens=30` 触发 BP03 硬预算熔断返回 `403 {'error': 'agent-budget-exceeded'}`；导出 `agent_audit.json`（`sha256:d2098add...`，1 轮完成、`19` tokens）经 Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness 离线验真全部 `verified: true`。
  2. **真实 MCP（HTTP + stdio 双传输）调用沙箱 B08 模块与吊销即刻阻断实测**：在 `POST /v1/tenants/tenant-ct723/mcp` 完成 `initialize`（`2025-03-26`）→ `notifications/initialized`（`202`）→ `tools/list`（3 个活跃 B08 模块）→ `tools/call` 命中安全沙箱并拦截 `.env`（`isError: True`，`workspace-search-sensitive-path-blocked`）及计算 `json_policy_eval_module` 规范摘要（`sha256:c8e85468...`）；吊销 `workspace_search_module` 后 HTTP `tools/list` 即刻隐藏且 `tools/call` 返回 JSON-RPC `-32003 formal-admission-revoked`，`veronica serve-mcp` stdio 冷启复验同样强制阻断 `-32003`；导出 `module_audit.json`（`sha256:20354af3...`，4 模块）经 Go `1.26.10` Witness 离线验真 `verified: true`；`demo-workbench` 收到 `SIGTERM` 优雅退出码 `0`。
  3. **CT720–CT723 全仓双版总封板**：双版 Python（Apple `3.9.6` & `mise` `3.13.16`，`-B -W default`）全 5 套核心 **19/19 OK** + 全 25 套集成与 Go 跨语言 **108/108 OK**（含 7 项按条件跳过的外部 PG/A2 专测）；Go `1.26.10` Witness **8/8 PASS**；隔离 A2 `uvicorn` + Ed25519 + Workbench + OpenAI Gateway + MCP **12/12 OK**；无 `.git` `verify-reproducible` 跨版本逐字节一致（`source_tree_digest = sha256:a86daeb2...`，`483` 文件）；`verify-kernel-freeze-chain` 跨版本输出 SHA-256 一致（`214e8c29...`）；全仓扫描零密钥泄漏、`git diff --check` 零告警；独立只读审查首审即 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - 8 项 subject 诚实成熟度标志严格保持未变更；正式生产发布仍需目标环境正式 Gate 验收与授权负责人生产批准。
