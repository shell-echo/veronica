<p align="center">
  <img src="docs/assets/logo.png" alt="Veronica — 受治理的 AI Agent 执行平台" width="116" />
</p>

<h1 align="center">Veronica</h1>

<p align="center">
  <strong>受治理的 AI Agent 执行平台 —— 面向企业级与多租户场景的强隔离运行时、硬预算熔断与跨语言离线防篡改审计体系。</strong><br/>
  Python 3.14+ 零强制依赖内核 · 独立零依赖 Go Witness 校验器 · 非 root 只读容器与 PostgreSQL 18 多副本高可用
</p>

<p align="center">
  <a href="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml"><img src="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
  <img src="https://img.shields.io/badge/Go-1.26%2B-00ADD8?logo=go&logoColor=white" alt="Go 1.26+" />
  <img src="https://img.shields.io/badge/Runtime-Docker%20%7C%20Kubernetes%20%7C%20PostgreSQL%2018-2496ED" alt="Runtime" />
  <img src="https://img.shields.io/badge/MCP-HTTP%20%26%20stdio-7C3AED" alt="MCP Native" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="docs/EXAMPLES.zh-CN.md">实机演示</a> &nbsp;·&nbsp;
  <a href="docs/QUICKSTART.zh-CN.md">快速上手</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.zh-CN.md">架构设计</a> &nbsp;·&nbsp;
  <a href="docs/DEPLOYMENT.zh-CN.md">部署运维</a> &nbsp;·&nbsp;
  <a href="docs/VERIFICATION.zh-CN.md">离线验证</a> &nbsp;·&nbsp;
  <a href="STATUS.zh-CN.md">当前状态</a> &nbsp;·&nbsp;
  <a href="SECURITY.zh-CN.md">安全策略</a> &nbsp;·&nbsp;
  <a href="docs/README.zh-CN.md">文档目录</a>
</p>

---

`veronica` 是一个面向企业与多租户生产架构设计的**受治理 AI Agent 执行平台（Governed Agent Platform）**，将工作单调度、Agent 会话、模型网关、工具模块准入与跨语言离线防篡改审计统一在同一套强隔离、可验证的运行时内核之上：

- **三级多租户隔离与企业控制平面（用户 -- 租户（业务层） -- 平台核心层）**：清晰划分终端用户（Principal）、租户业务层（Tenant）与平台核心层（Platform Core）三层职责与隔离边界，支持租户 RBAC（`tenant_admin`、`agent_operator`、`workorder_operator`、`module_operator`、`auditor`）、默认拒绝的平台核心控制平面 API（`/v1/platform/*`，覆盖租户生命周期 `active`/`suspended`/`archived`、带版本 CAS 与防锁死的动态 RBAC、租户感知**多模型 Provider 注册中心与路由**——仅存环境变量名与实时 `/models` 健康探测、预算冻结与恢复及哈希链审计账本）以及请求级加密验签（HMAC-SHA256 / 三阶段零停机 Ed25519 密钥轮换）。
- **受治理 Agent、开放协议与开箱即用 Web Studio**：内置模型白名单、调用前原子预算预留与租约/纪元防脑裂、调用后硬熔断、跨独立权威存储崩溃对账、分叉树形会话与全树加密擦除墓碑、OpenAI Chat Completions（同步与 SSE 流式）及 Responses API（`/openai/v1/responses`）、纯标准库 ASGI WebSocket（`scope['type'] == 'websocket'`）、多版本 MCP 宿主（HTTP / `stdio`）、零外部 CDN 诊断工作台（`GET /ui`）以及完全解耦、基于 **Node.js 26 Active LTS + Vite 8 四 SPA + 独立 Node 26 BFF + TypeScript 7** 的 Web Studio、租户管理台与平台控制平面套件（`apps/web/`：隔离的 `spa/studio`、`spa/tenant-console`、`spa/control-plane`、`spa/public-surfaces`，内置零 CDN **开发文档** `/tenant/api-docs` & `/admin/api-docs`、零依赖 CLI OpenAPI 3.1.0 导出及可复制 `templates/minimal-app/`，具备 OIDC PKCE + 纯 Node 原生 JWKS 验签、RBAC 变更实时会话驱逐、4 层目录多语言、全站中性单色图标体系、跨 SPA 零闪烁切换、Markdown/Artifacts/分支树可视化与服务端 HITL 工具审批门禁）。
- **Python + Go 跨语言离线审计**：核心运行时与独立 Go Witness 校验器均零强制第三方依赖，共享严格规范 JSON 校验规则，可在完全离线环境下交叉复核所有审计快照、依赖锁基线、内核冻结链与外部签名包。

---

## 实机运行效果（四 SPA 工作区、租户管理台、平台控制平面与开发文档）

<table>
  <tr>
    <td width="50%">
      <strong>用户工作区（<code>/chat</code>）</strong><br/>
      <img src="docs/assets/studio-workspace.png" alt="Veronica 用户工作区实机截图" />
    </td>
    <td width="50%">
      <strong>租户管理台（<code>/tenant/preview</code>）</strong><br/>
      <img src="docs/assets/studio-tenant-console.png" alt="Veronica 租户管理台实机截图" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>平台控制平面（<code>/admin/capabilities</code>）</strong><br/>
      <img src="docs/assets/studio-control-plane.png" alt="Veronica 平台控制平面实机截图" />
    </td>
    <td width="50%">
      <strong>内置开发文档（<code>/tenant/api-docs</code>）</strong><br/>
      <img src="docs/assets/studio-developer-docs.png" alt="Veronica 内置开发文档实机截图" />
    </td>
  </tr>
</table>

更多界面说明、可直接运行的零依赖 Python 示例脚本（`governed_openai_sse_demo.py`、`provider_routing_and_rbac_demo.py`、`office_and_preview_studio_demo.py`、`governed_otlp_langfuse_demo.py`）、`export-openapi` CLI 用法与 `apps/web/extensions/` 二次定制示例，请参阅 [实机演示与可运行示例](docs/EXAMPLES.zh-CN.md) 与 [examples/](examples/README.md)。

---

## 系统架构总览

![Veronica 系统架构总览](docs/assets/architecture.zh-CN.svg)

完整的分层职责、受治理执行与崩溃对账流程、RBAC 权限矩阵及持久化边界请参阅 [架构设计](docs/ARCHITECTURE.zh-CN.md)。

---

## 核心能力

- **双栈零强制第三方依赖**：核心 Python 运行时（`pyproject.toml` 核心依赖为空）与 Go Witness 校验器（`tools/witness_go/go.mod` 无外部 `require`）均仅基于标准库运行；`uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 等可选组件严格收敛在适配器边界之后。
- **受治理 Agent 运行时**：
  - 调用前对消息、推理内容、工具定义、`tool_call_id` 与 `max_tokens` 执行原子预算预留，配合单调序列 `turn_id` 与租约/纪元防护（lease/epoch fencing）及可选 `prompt_token_estimator` 回调保守取最大值；
  - 调用后依据实际消耗执行硬熔断并如实记录超额计数，支持用量账本与待决轮次记录的崩溃自动对账、工具调用幂等声明（`AgentToolCallClaimPort`）与协作式运行取消（`POST .../agent/runs/{run_id}/cancel`）；
  - 支持可分叉树形会话（`agent_session_entries`、`version` CAS、`active_leaf_id` 与 `POST .../branch`）与证明版本 v2 全树加密擦除墓碑（SQLite `secure_delete` + WAL 校验 + `erasure_proof_version` / PostgreSQL 逻辑删除）及 `reasoning_content` 三重物理与序列化隔离。
- **OpenAI、实时流式与 MCP 原生接入**：支持带租户前缀的 `/v1/tenants/{tenant}/openai/v1/chat/completions`（同步与 SSE 流式）、Responses API（`/v1/tenants/{tenant}/openai/v1/responses`，同步、SSE 与 ASGI WebSocket）、`/v1/tenants/{tenant}/agent/ws` ASGI WebSocket，以及支持 `2025-11-25` 至 `2024-11-05` 协议协商矩阵的 MCP HTTP JSON-RPC 和 `stdio` 双传输工具宿主。
- **零依赖 OTLP 链路追踪与可选 Langfuse v4 集成（可观测性遥测底座，`partial`）**：纯标准库内部 Trace 管线（`src/veronica/telemetry/`），具备每流隔离 ContextVar、闭集 `prod_zero_pii` 与脱敏 `dev_whitebox` 模式、fail-closed 外部导出授权边界、显式 `standard` / `langfuse_v3` / `langfuse_v4` OTLP/HTTP JSON 投影器，以及可选本地自建（`deploy/compose/observability.langfuse.yaml`）与外部 Langfuse Cloud / 远程 OTLP 无后端覆盖层（`deploy/compose/observability.otlp.yaml`）——详见 [OTLP 遥测与 Langfuse 集成指南](docs/OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)。
- **生产容器与多副本高可用**：提供生产级 PostgreSQL + Ed25519 非 root 只读容器基线（`Dockerfile` 的 `a3` target、`compose.yaml`）、PostgreSQL 18 共享 CAS 状态与 `pg_advisory_lock` 分布式互斥、默认 WAL 持久 Nonce 防重放（签名模式启动及 `/ready` 主动校验存量表持久性）、流式/树/取消/WebSocket 接口强制 `X-Veronica-Sig-Version: 2` 规范签名、有界背压限流（`429`）与 `RUNNING -> DRAINING -> CLOSED` 优雅停机排水、Kubernetes 部署清单（`deploy/k8s/`）以及零 PII Prometheus 指标导出。

> **支持范围与诚实边界**<br/>
> 本项目内置模块均为经过仓库审计的可信模块（默认通过 `subprocess` 子进程启用环境剥离、超时与进程组清理，亦可设置 `VERONICA_MODULE_EXECUTION_ISOLATION=in_process` 显式进程内执行）；引入第三方不可信代码前应在外部配置独立容器或微虚拟机隔离。`MultiTenantAsgiAdapter` 实现了纯标准库 ASGI WebSocket 应用支持，但可选 ASGI/PostgreSQL 锁定依赖清单（`tools/runtime/requirements.*.lock.json`）当前未包含 `websockets` 或 `wsproto` 协议依赖，生产挂载网络 WebSocket 传输需外部接入支持 WebSocket 的 ASGI 服务器；纯标准库 HTTP 服务仅支持 HTTP 与 SSE。代码内建验证器仅输出客观工程证据，正式治理标志（`prototype_only=true`、`production_approved=false`）严格保持诚实边界（归档见 [plans/README.zh-CN.md](plans/README.zh-CN.md)）。

---

## 3 分钟快速体验

### 1. 本地零依赖 Web 工作台

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

打开终端输出的地址（默认 `/ui`），即可直接在浏览器体验受治理工作单、模块准入/吊销、Agent 预算授权与多轮对话、审计快照导出及会话擦除。

### 2. 开箱即用的 Web Studio 与企业多租户管理控制台模板（`apps/web/`）

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

单命令自动启动带临时 HMAC 密钥与演示 RBAC 的 Veronica 运行时，初始化 `acme` 租户与 4 个受治理扩展模块，并打开基于 **Node.js 26 Active LTS + Vite 8 四 SPA + 独立 Node 26 BFF** 的 `http://127.0.0.1:3000`，以四套隔离 SPA 精准匹配 **用户 -> 租户 -> 平台** 三级身份架构：`/chat` 与 `/workspace`（`spa/studio`：面向终端用户的实时 SSE 对话、Markdown 与代码高亮、CSP 沙箱隔离 HTML/SVG Artifacts 面板、层级分支树图、服务端强制 HITL 工具审批门禁、按权限露出的「开发文档」快捷入口与插件化工具渲染）、`/tenant`（`spa/tenant-console`：独立的客户侧租户自助管理台与租户视角开发文档，零平台运维代码，经纯 JSON `ui-capabilities.manifest.json` 解耦）、`/admin`（`spa/control-plane`：纯粹跨租户平台运维与全量开发文档）以及 `/share/:token`、`/p/:token`（`spa/public-surfaces`）。下游业务定制与垂直插件开发请优先复用平台扩展底座并在 `apps/web/extensions/`、`VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR` 升级安全区落地（或直接复制 [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.zh-CN.md) 起步模板，详见 [Web 应用模板开发指南](docs/WEB_DEVELOPER_GUIDE.zh-CN.md)、[平台扩展底座能力台账](docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)、[扩展开发 SDK 指南](docs/EXTENSION_SDK_GUIDE.zh-CN.md)、[业务二次开发与升级规范](docs/BUSINESS_DEVELOPMENT_GUIDE.md) 与 [apps/web/README.md](apps/web/README.md)），容器环境可通过 `docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build` 叠加启动。

### 3. Docker Compose 多副本容器栈（ASGI + Ed25519 + PostgreSQL 18）

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

启动后可直接访问：

- 存活与就绪探针：`GET /health`、`GET /ready`
- OpenAPI 3.1 规范：`GET /openapi.json`
- 零外部 CDN 工作台：`GET /ui`
- 零 PII Prometheus 指标：`GET /metrics?format=prometheus`（启用认证模式下需验签）

更多 CLI 参数、OpenAI SDK 配置、MCP `stdio` 与 Kubernetes 运维细节请参阅 [快速入门](docs/QUICKSTART.zh-CN.md) 与 [部署与运维指南](docs/DEPLOYMENT.zh-CN.md)。

---

## 核心 CLI 命令

| 子命令 | 用途 |
|---|---|
| `demo-workbench` | 一键启动零依赖本地 Web 演示工作台（`/ui`） |
| `serve-multitenant` | 启动纯标准库多租户 HTTP 服务（可选 `--require-hmac`） |
| `serve-asgi` | 启动可选 Uvicorn ASGI 服务（支持 SQLite 或 PostgreSQL 及 Ed25519 / HMAC 认证） |
| `serve-mcp` | 启动绑定单一租户/主体的 MCP `stdio` JSON-RPC 工具宿主 |
| `export-openapi` | 零外部依赖确定性导出 OpenAPI 3.1.0 JSON 规范（支持 `--out`、`--compact`） |
| `verify-audit-snapshot` | 离线防篡改校验工作单审计快照 |
| `verify-module-audit-snapshot` | 离线防篡改校验受治理模块审计快照 |
| `verify-agent-audit-snapshot` | 离线防篡改校验 Agent 会话与擦除审计快照 |
| `verify-production-readiness` | 执行 8 项生产就绪综合自检（支持 `--verify-archived-crypto`） |
| `verify-signed-gate-bundle` | Ed25519 公钥环验签与职责分离（SoD）校验 |
| `verify-k8s-contracts` | 静态核验 Kubernetes 生产基线清单安全契约 |

完整 Python 命令与 Go Witness 13 项独立校验子命令列表请参阅 [离线验证与审计指南](docs/VERIFICATION.zh-CN.md) 与 [Go Witness 工具手册](tools/witness_go/README.zh-CN.md)。

---

## 仓库目录结构

| 路径 | 职责说明 |
|---|---|
| `src/veronica/` | 平台核心运行时、企业控制平面、CLI、多租户 HTTP/ASGI 适配器、Ed25519/HMAC 验签、Agent 网关、MCP 宿主与离线验证器 |
| `apps/web/` | 与内核完全解耦、面向开发者二次定制的四 SPA Web Studio、租户管理台与平台控制平面套件（Node.js 26 Active LTS、Vite 8、React 19、React Router 8、TypeScript 7、**shadcn/ui** + Radix UI 单色浅/深色主题、零外部运行时依赖独立 Node 26 BFF、OIDC PKCE + 原生 JWKS、隔离的 `spa/studio` / `spa/tenant-console` / `spa/control-plane` / `spa/public-surfaces`、内置零 CDN 开发文档、4 层目录多语言、`sdk/index.ts`、`templates/minimal-app/`、插件与 HITL 策略） |
| `examples/` | 零外部依赖的可运行端到端示例脚本（Sig v2 + OpenAI SSE + 硬预算熔断 + 会话擦除、多模型动态路由 + 租户冻结 + 哈希链审计、Office 套件主题契约 + 按需 `office` 能力插件 + 受控只读分享，以及 OTLP/Langfuse v4 链路树 + 脱敏与 fail-closed 授权边界） |
| `modules/` | 内置受治理模块（只读工作区检索、JSON 策略检查、审计摘要与确定性回显） |
| `extensions/` | 内置声明式技能目录（`extensions/skills/`）及面向下游零冲突升级的扩展区（`extensions/modules/` 经 `VERONICA_EXTRA_MODULES_DIR` 加载，外部受治理技能经 `VERONICA_EXTRA_SKILLS_DIR` 加载，详见 [extensions/README.md](extensions/README.md)） |
| `deploy/` | 部署清单：根目录默认 `compose.yaml`（生产级 PostgreSQL + Ed25519 形态）、专用 Compose 编排（`deploy/compose/`）、Collabora 极简 Zinc 主题包（`deploy/office/`）、按需沙箱能力插件（`deploy/sandbox/plugins/office/`）及 Kubernetes 最小权限基线（`deploy/k8s/`） |
| `tools/witness_go/` | 零外部依赖的 Go 离线校验器（13 个独立校验子命令） |
| `tools/runtime/` | 可选 ASGI/Ed25519/PostgreSQL 容器依赖锁清单与 SHA-256 校验安装器 |
| `tools/contract/` | 契约基线制品还原工具（支持 `--download-artifacts-only` 干净检出还原） |
| `spec/` | 单向架构蓝图（`spec/blueprint/`）与机器可执行契约定义（`spec/contract/`） |
| `tests/` | 核心契约测试、多场景集成测试与 Python/Go 跨语言一致性测试套件 |
| `docs/` | 中英文双语架构图、快速入门、部署运维、离线验证、术语表、路线图与参考协议 |
| `plans/` | 治理归档与正式签批记录索引 |

---

## 验证基线

在全新的 `git clone` 检出目录下，请先还原 9 个 SHA-256 锁定的契约制品（`tools/contract/artifacts/` 已被 `.gitignore` 忽略），再运行生产就绪及完整集成测试：

```bash
# 还原 SHA-256 锁定的契约制品（干净检出前置步骤）
python3 -B tools/contract/setup.py --download-artifacts-only

# 运行单元与全量集成测试（零第三方强制依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 运行零依赖 Go Witness 校验测试
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 校验 Kubernetes 部署静态契约
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# 校验 Web Studio 模板（Node.js 26 Active LTS + pnpm 12）
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> 可选运行栈 `tools/runtime/.venv`（ASGI + Ed25519 + PostgreSQL）默认不随仓库提交。在 **Linux `x86_64`/`arm64` + CPython 3.14** 环境下，可通过锁定安装器从 `files.pythonhosted.org` 下载并按字节数与 SHA-256 校验后隔离安装：`PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/install_a2_container_wheels.py --lock-file tools/runtime/requirements.a3.lock.json --venv-dir tools/runtime/.venv`。详细说明见 [离线验证与审计指南](docs/VERIFICATION.zh-CN.md) 与 [项目当前状态](STATUS.zh-CN.md)。

---

## 架构约束与参考资料

Veronica 严格遵循 `Blueprint -> Contract -> Application -> Module` 单向架构约束：蓝图定义领域边界与不变量，契约将语义固化为可执行规范，应用与模块只消费上游契约，严禁越权篡改原型或治理门禁状态（正式归档见 [plans/README.zh-CN.md](plans/README.zh-CN.md)）。开放标准与外部设计上下文请参阅 [参考标准与技术资料](docs/REFERENCES.zh-CN.md)。

---

## 安全策略与开源协议

- **安全策略**：支持范围、负责任私密漏洞报告方式与生产安全加固核查清单见 [SECURITY.zh-CN.md](SECURITY.zh-CN.md)（[English](SECURITY.md)）。
- **开源协议**：本项目采用 [MIT License](LICENSE)。
