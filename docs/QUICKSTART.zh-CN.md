<p align="right"><a href="QUICKSTART.md">English</a> · <a href="QUICKSTART.zh-CN.md"><strong>简体中文</strong></a></p>

# 快速入门

几分钟内在本地跑起 Veronica——从零依赖内置工作台（`/ui`），到完整的四 SPA Web Studio、多租户 HTTP/ASGI 服务、OpenAI/MCP 网关与全套测试。

---

## 环境要求

| 组件 | 要求 | 说明 |
| :--- | :--- | :--- |
| **核心运行时与测试** | Python 3.14+（兼容 3.15） | 零强制第三方依赖 |
| **Web Studio 与控制台（可选）** | Node.js 26+（Active LTS）与 pnpm 12+ | 依赖严格隔离在 `apps/web/` 内 |
| **Go 离线校验器（可选）** | Go 1.26+ | 零外部模块依赖（`tools/witness_go/`） |
| **ASGI + Ed25519 + PostgreSQL（可选）** | 隔离环境 `tools/runtime/.venv` | Linux `x86_64`/`arm64`（CPython 3.14）通过 SHA-256 校验安装器创建，见 [tools/runtime/README.md](../tools/runtime/README.md) |

---

## 1. 本地体验 Veronica

### 方式一：零依赖内置 Web 工作台（`/ui`）

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

打开终端输出的地址（例如 `http://127.0.0.1:<port>/ui`），即可体验工作单触发、模块准入/调用/吊销、Agent 预算授权与多轮对话、审计快照导出与会话擦除。

### 方式二：四 SPA Web Studio 与企业控制台（`apps/web/`）

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

打开 `http://127.0.0.1:3000`，体验与 **用户 → 租户 → 平台** 一一对齐的四套独立 SPA：

- **用户工作区（`/chat`、`/workspace`、`/projects`、`/capabilities`、`/library`）**：实时 SSE 对话、Markdown/代码高亮、沙箱隔离 Artifacts 预览、分支树图与 HITL 工具审批门禁。
- **租户管理台（`/tenant/*`，含 `/tenant/api-docs`）**：面向客户的独立租户自助管理（授权、模块、能力、沙箱、预览策略、审计快照）与租户视角 **开发文档**——零平台运维代码，即使关闭平台 API（`BFF_ENABLE_PLATFORM_API=0`）仍可安全运行。
- **平台控制平面（`/admin/*`，含 `/admin/api-docs`）**：纯粹跨租户平台运维（租户、能力授权、模型与路由、动态 RBAC、预算、审计）与全量 **开发文档**（可隔离在内网 VPN 后方）。
- **公开免登录页面（`/share/:token`、`/p/:token`）**：轻量只读对外分享页与隔离移动端媒体交接页。

实机截图与零依赖示例脚本见 [实机演示与示例](EXAMPLES.zh-CN.md)，分源部署与二次开发见 [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md)。

---

## 2. 启动多租户 HTTP 服务

### 标准库模式（零依赖，适合开发调试）

```bash
# 本地开发模式（校验租户/主体头，不强制 HMAC）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080

# HMAC-SHA256 签名认证模式
VERONICA_INTERSERVICE_SECRET='<strong-hmac-secret>' \
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080 \
  --require-hmac
```

### ASGI + Ed25519 模式（适合生产与容器化）

准备 Ed25519 公钥环文件 `pubkeys.json`（使用真实 64 位小写十六进制公钥，系统自动拒绝全零占位键）：

```json
{
  "keys": {
    "k1": "<64-hex-lowercase-ed25519-public-key>"
  }
}
```

启动隔离 ASGI 服务：

```bash
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli serve-asgi \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --host 127.0.0.1 \
  --port 8080 \
  --ed25519-pubkeys-file /path/to/pubkeys.json
```

---

## 3. 核心 HTTP 接口与 OpenAPI 导出

完整 OpenAPI 3.1.0 规范可实时访问 `GET /openapi.json`、在 Web 套件内置文档（`/tenant/api-docs`、`/admin/api-docs`）中交互浏览，或零依赖离线导出：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
```

### 健康检查与诊断

| 接口 | 说明 |
| :--- | :--- |
| `GET /health` | 存活探针（支持 `/health?probe=1` 等查询参数） |
| `GET /ready` | 存储与数据库就绪探针（依赖异常返回 `503`） |
| `GET /ui` | 零外部 CDN 内置管理工作台 |
| `GET /metrics?format=prometheus` | 零 PII Prometheus 指标（认证模式下需验签） |

### 租户核心与 Agent 运行时

| 接口 | 说明 |
| :--- | :--- |
| `POST /v1/tenants/{tenant}/workorders/{id}/run` | 执行受治理工作单 |
| `POST /v1/tenants/{tenant}/modules/{name}/{admit\|invoke\|revoke}` | 准入、调用或即时吊销（`403`）受治理模块 |
| `POST /v1/tenants/{tenant}/agent/grants` | 签发模型白名单与硬令牌预算授权 |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns`（`/turns/stream`） | 执行受治理 Agent 会话轮次（同步或 SSE；流式强制 Sig v2） |
| `GET .../sessions/{id}/tree` 与 `POST .../sessions/{id}/branch` | 查询树形会话并基于乐观锁 CAS 切换活跃分支（Sig v2） |
| `POST /v1/tenants/{tenant}/agent/runs/{run_id}/cancel` | 协作式取消在途运行与流（Sig v2） |
| `DELETE /v1/tenants/{tenant}/agent/sessions/{id}` | 彻底擦除整棵会话树并签发防篡改墓碑 |

### OpenAI 兼容与 MCP 网关

| 接口 | 说明 |
| :--- | :--- |
| `POST /v1/tenants/{tenant}/openai/v1/chat/completions` | 受治理 OpenAI Chat Completions（同步/SSE；SDK `base_url` 指向 `/v1/tenants/{tenant}/openai/v1`） |
| `POST /v1/tenants/{tenant}/openai/v1/responses` | 受治理 OpenAI Responses API（同步/SSE/ASGI WebSocket；Sig v2） |
| `GET /v1/tenants/{tenant}/agent/ws` | 纯标准库 ASGI WebSocket（`turn.create`、`response.create`、`run.cancel`；Sig v2） |
| `POST /v1/tenants/{tenant}/mcp` | 受治理 MCP JSON-RPC HTTP 入口（`2025-11-25`..`2024-11-05`） |

### 平台控制平面（全部强制 Sig v2）

| 接口 | 说明 |
| :--- | :--- |
| `GET /v1/platform/overview` 与 `/v1/platform/tenants*` | 租户注册与生命周期（冻结 `423` / 恢复 / 归档 `410`） |
| `GET\|PUT /v1/platform/rbac/policy` 与 `/v1/platform/tenants/{tenant}/rbac/policy` | 动态平台/租户 RBAC 策略（版本 CAS + 防锁死） |
| `GET\|POST\|PATCH\|DELETE /v1/platform/providers*` 与 `POST .../health` | 多模型 Provider 注册中心与路由（仅存环境变量名与 `/models` 探测） |
| `GET\|POST /v1/platform/tenants/{tenant}/budget/*` 与 `GET /v1/platform/audit` | 预算诊断/恢复/冻结与哈希链平台审计账本 |

> 所有 `/v1/tenants/{tenant}/...` 路由均校验 `X-Veronica-Tenant-Id` 与 `X-Veronica-Principal-Id`。启用 HMAC 或 Ed25519 认证时强制验签与防重放 Nonce（不匹配返回 `401`/`403`），流式/树分支/取消/WebSocket/平台控制面接口强制使用 `X-Veronica-Sig-Version: 2`。

---

## 4. 启动 MCP `stdio` 工具宿主

通过标准输入输出对接本地 MCP 客户端：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-mcp \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --tenant-id tenant-demo \
  --principal-id principal-demo
```

仅对 `tenant-demo` 显式准入的模块可见且可调用；吊销后立即拒绝。

---

## 5. 运行测试套件

在全新的 `git clone` 检出目录中，先还原 9 个 SHA-256 锁定契约制品：

```bash
# 1. 还原锁定契约制品（干净检出前置步骤）
python3 -B tools/contract/setup.py --download-artifacts-only

# 2. 核心单元与全量集成测试（零第三方依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 3. 零依赖 Go Witness 校验测试
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 4. 四 SPA Web Studio 测试、类型检查与构建（Node 26 + pnpm 12）
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```
