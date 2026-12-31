<p align="right"><a href="QUICKSTART.md">English</a> · <a href="QUICKSTART.zh-CN.md"><strong>简体中文</strong></a></p>

# 快速入门

本指南介绍如何在本地运行 Veronica、启动内置 Web 工作台、使用常用 CLI 命令，以及接入 OpenAI 兼容网关和 MCP 工具宿主。

## 环境要求

- **核心运行时与单测**：Python 3.14 或更高版本（锁定 Python 3.14 / 兼容 3.15），**零外部依赖**。
- **可选生产运行栈（ASGI + Ed25519 + PostgreSQL）**：`uvicorn`、`cryptography`、`httpx`、`asyncpg` 隔离在独立虚拟环境 `tools/runtime/.venv`（默认不随仓库包含；在 **Linux `x86_64`/`arm64` + CPython 3.14** 环境下，可通过以下脚本联网从 `https://files.pythonhosted.org/` 下载锁定 wheel，完成 SHA-256 与字节长度验真后以 `--no-index` 安装）：`PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/install_a2_container_wheels.py --lock-file tools/runtime/requirements.a3.lock.json --venv-dir tools/runtime/.venv`。
- **离线跨语言校验器（可选）**：Go 1.26+（零外部依赖）。
- **Web Studio 与企业控制平面模板（可选）**：Node.js 26+（Active LTS）与 pnpm 12+（`apps/web/`）。

## 1. 运行内置 Web 工作台

使用零依赖命令一键启动本地演示环境，自动初始化示例租户、工作单与受治理模块：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

打开终端输出的地址（例如 `http://127.0.0.1:<port>/ui`）即可在浏览器中操作：

- 查看与触发受治理工作单（WorkOrder）
- 准入、调用、弃用与吊销受治理模块
- 创建模型预算授权（Grant）并执行受治理 Agent 多轮对话
- 导出防篡改审计快照并执行会话数据擦除

### 1b. 启动可定制 Web Studio 与企业控制平面（`apps/web/`）

在 Node.js 26+（Active LTS）与 pnpm 12+ 环境下：

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

打开 `http://127.0.0.1:3000` 即可体验与 **用户 -> 租户 -> 平台** 架构精准对齐的四 SPA 工作流：

- **用户工作区（`/chat`、`/workspace`、`/projects`、`/capabilities`、`/library`）**：面向终端用户的实时 SSE 对话、Markdown 与代码高亮、CSP 沙箱 Artifacts 预览、层级分支树图与服务端强制 HITL 工具审批门禁。
- **租户管理台（`/tenant`，含 `/tenant/grants`、`/tenant/modules`、`/tenant/capabilities`、`/tenant/sandboxes`、`/tenant/preview`、`/tenant/applications`、`/tenant/snapshots` 与 `/tenant/api-docs`）**：面向客户的独立租户自助治理与租户视角交互式 **开发文档**（默认展示定制开发指南，并提供后端 OpenAPI 参考与 BFF/SSE 协议；零平台运维代码，即使在 `BFF_ENABLE_PLATFORM_API=0` 的客户侧边缘仍可安全使用）。
- **平台控制平面（`/admin`，含 `/admin/tenants`、`/admin/capabilities`、`/admin/providers`、`/admin/rbac`、`/admin/budget`、`/admin/audit` 与 `/admin/api-docs`）**：纯粹跨租户平台运维与全量视角交互式 **开发文档**（可安全隔离在内网 VPN 后方；历史 `/admin/*` 租户书签链接自动重定向至 `/tenant/*`）。
- **公开免登录界面（`/share/:token`、`/p/:token`）**：轻量只读对外分享页与隔离移动端媒体交接页。

界面实机截图与零依赖可运行示例（`examples/governed_openai_sse_demo.py`、`examples/provider_routing_and_rbac_demo.py`）见 [实机演示与可运行示例](EXAMPLES.zh-CN.md)，分源部署与 API 发现见 [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md)，OIDC PKCE/JWKS 接入与插件定制详见 [apps/web/README.md](../apps/web/README.md)。

## 2. 启动多租户 HTTP 服务

### 标准库模式（零依赖，适合开发调试）

```bash
# 本地开发模式（校验租户/主体请求头，不强制 HMAC 签名）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080

# 启用 HMAC-SHA256 签名认证模式（推荐用于联调与准生产验证，密钥通过环境变量注入）
VERONICA_INTERSERVICE_SECRET='<strong-hmac-secret>' \
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080 \
  --require-hmac
```

### ASGI + Ed25519 模式（适合生产与容器化）

准备 Ed25519 公钥环文件 `pubkeys.json`（生产请使用真实生成的 64 位小写十六进制公钥，系统会自动拒绝全零占位密钥）：

```json
{
  "keys": {
    "k1": "<64-hex-lowercase-ed25519-public-key>"
  }
}
```

使用隔离环境启动 ASGI 服务：

```bash
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli serve-asgi \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --host 127.0.0.1 \
  --port 8080 \
  --ed25519-pubkeys-file /path/to/pubkeys.json
```

## 3. 常用 HTTP 接口概览与 OpenAPI 导出

完整机器可读的 OpenAPI 3.1.0 规范既可实时访问 `GET /openapi.json` 获取，也可在 Web 套件内置的零 CDN 交互式文档面板 `/tenant/api-docs`（租户视角）与 `/admin/api-docs`（全量平台视角，由带鉴权与视角收窄的 `GET /api/dev/openapi` 驱动）中直接检索与导出，或通过零依赖 CLI 离线导出：

```bash
# 导出确定性 OpenAPI 3.1.0 JSON 到标准输出或原子写出到文件
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json
# 紧凑单行 JSON（适合 CI 校验或代码生成）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
```

| 接口 | 说明 |
|---|---|
| `GET /health` | 进程存活探针（支持查询参数如 `/health?probe=1`） |
| `GET /ready` | 存储与数据库连接就绪探针（异常时返回 `503`） |
| `GET /ui` | 零外部 CDN 内置管理工作台 |
| `GET /metrics?format=prometheus` | 零 PII Prometheus 指标导出（启用认证模式需验签） |
| `POST /v1/tenants/{tenant}/workorders/{id}/run` | 执行受治理工作单 |
| `POST /v1/tenants/{tenant}/modules/{name}/admit` | 准入受治理模块 |
| `POST /v1/tenants/{tenant}/modules/{name}/invoke` | 调用已准入模块 |
| `POST /v1/tenants/{tenant}/modules/{name}/revoke` | 即时吊销模块（fail-closed） |
| `POST /v1/tenants/{tenant}/agent/grants` | 为主体签发模型白名单与令牌预算授权 |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns` | 执行受治理 Agent 会话轮次（传入 `"stream": true` SSE 时强制 `X-Veronica-Sig-Version: 2`） |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns/stream` | 执行受治理 SSE 会话轮次（强制 `X-Veronica-Sig-Version: 2`） |
| `GET /v1/tenants/{tenant}/agent/sessions/{id}/tree` | 查询分叉树形会话节点与 `active_leaf_id`（强制 `X-Veronica-Sig-Version: 2`） |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/branch` | 基于版本 CAS 切换会话分支活跃叶节点（强制 `X-Veronica-Sig-Version: 2`） |
| `POST /v1/tenants/{tenant}/agent/runs/{run_id}/cancel` | 协作式取消在途 Agent 运行与流（强制 `X-Veronica-Sig-Version: 2`） |
| `DELETE /v1/tenants/{tenant}/agent/sessions/{id}` | 擦除整棵会话树并生成 v2 证明版本墓碑 |
| `POST /v1/tenants/{tenant}/openai/v1/chat/completions` | OpenAI 兼容聊天补全网关（支持同步与 SSE `"stream": true`，流式请求强制 `X-Veronica-Sig-Version: 2`；SDK `base_url` 指向 `/v1/tenants/{tenant}/openai/v1`） |
| `POST /v1/tenants/{tenant}/openai/v1/responses` | OpenAI Responses API 网关（同步/SSE，`X-Veronica-Sig-Version: 2`；同路径支持 ASGI WebSocket） |
| `GET /v1/tenants/{tenant}/agent/ws` | 纯标准库 ASGI WebSocket 端点（`turn.create`/`response.create`/`run.cancel`，握手前校验 `Origin` 与 v2 签名；生产网络传输需配外部支持 WS 的 ASGI 服务） |
| `POST /v1/tenants/{tenant}/mcp` | MCP JSON-RPC HTTP 工具入口（兼容 `2025-11-25`..`2024-11-05` 并回显 `MCP-Protocol-Version`） |
| `GET /v1/platform/overview` 与 `/v1/platform/tenants*` | 默认拒绝的平台控制平面租户注册与生命周期管理（冻结 `423` / 恢复 / 归档 `410`，强制 `X-Veronica-Sig-Version: 2`） |
| `GET/PUT /v1/platform/rbac/policy` 与 `/v1/platform/tenants/{tenant}/rbac/policy` | 平台与租户动态 RBAC 策略（版本 CAS 与防锁死，强制 `X-Veronica-Sig-Version: 2`） |
| `GET/POST/PATCH/DELETE /v1/platform/providers*` 与 `POST .../health` | 租户感知多模型 Provider 注册中心与路由（仅存环境变量名与 `/models` 实时探测，强制 `X-Veronica-Sig-Version: 2`） |
| `GET/POST /v1/platform/tenants/{tenant}/budget/*` 与 `GET /v1/platform/audit` | 令牌预算诊断/恢复/冻结与哈希链平台审计账本（强制 `X-Veronica-Sig-Version: 2`） |

> 所有 `/v1/tenants/{tenant}/...` 接口均校验租户/主体头（`X-Veronica-Tenant-Id`、`X-Veronica-Principal-Id`）；在 HMAC-SHA256（`--require-hmac` + `VERONICA_INTERSERVICE_SECRET`）或 Ed25519（`--ed25519-pubkeys-file`）认证模式下同时强制验签与防重放 Nonce；新增流式、Responses、树分支、取消与 WebSocket 路由强制使用 `X-Veronica-Sig-Version: 2`（配 `X-Veronica-Signed-Headers`）。

## 4. 启动 MCP `stdio` 工具宿主

如需通过标准输入输出对接本地 MCP 客户端，可直接运行：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-mcp \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --tenant-id tenant-demo \
  --principal-id principal-demo
```

仅当模块在当前租户下完成显式准入后，`tools/list` 与 `tools/call` 才允许可见与调用；一旦吊销，调用立即返回权限拒绝错误。

## 5. 运行测试套件

在尚未缓存 `tools/contract/artifacts/` 的干净检出目录中，请先还原 9 个 SHA-256 锁定的契约制品，再运行包含 `verify-production-readiness` 在内的全量集成测试：

```bash
# 还原 SHA-256 锁定的契约制品（干净检出前置步骤）
python3 -B tools/contract/setup.py --download-artifacts-only

# 运行核心单元测试与全量集成测试套件（零第三方依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 运行独立 Go Witness 离线校验器测试
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 运行 Web Studio 模板测试与构建（Node.js 26 Active LTS + pnpm 12）
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```
