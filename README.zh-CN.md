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

## 为什么选择 Veronica？

`veronica` 是面向企业与多租户生产环境设计的**受治理 AI Agent 执行平台**，将强隔离运行时、硬预算熔断与 Python / Go 跨语言离线防篡改审计统一在同一套零强制依赖内核之上。

| 核心支柱 | 为你带来的能力 |
| :--- | :--- |
| **三级多租户隔离** | 清晰划分 **终端用户（Principal）→ 租户业务层（Tenant）→ 平台核心层（`/v1/platform/*`）**，内置租户/平台 RBAC、多模型动态路由、租户冻结/归档以及服务端请求签名（HMAC-SHA256 / 零停机轮换 Ed25519）。 |
| **受治理 Agent 与开放协议** | 提供模型白名单、调用前原子预算预留、超额硬熔断、崩溃自动对账、分叉树形会话与可验证数据擦除，原生兼容 OpenAI Chat/Responses 网关与 MCP 工具宿主（HTTP / `stdio`）。 |
| **四 SPA 可定制 Web 套件** | 提供与内核解耦的 **Node.js 26 + Vite 8** 前端套件（`apps/web/`）：四套隔离 SPA（工作区、租户台、平台面、公开页）、零依赖独立 Node 26 BFF、内置 **开发文档** 与零冲突 `extensions/` 扩展区。 |
| **Python + Go 跨语言离线审计** | Python 内核与独立 Go Witness 均零强制外部依赖，共享严格规范 JSON 规则，可在断网环境下交叉复核审计快照与签名门禁包。 |

> 对文中提到的 **Fail-Closed（默认拒绝）**、**CAS**、**HITL**、**SoD**、**BFF** 等工程术语不熟悉？可以先看 1 分钟白话对照表：[项目术语表](docs/TERMINOLOGY.zh-CN.md)。

---

## 实机运行效果（四 SPA 工作区、租户管理台、平台控制平面与开发文档）

<table>
  <tr>
    <td width="50%">
      <strong>用户工作区（<code>/chat</code>）</strong><br/>
      <img src="docs/assets/studio-workspace.png" alt="Veronica 用户工作区实机截图" />
    </td>
    <td width="50%">
      <strong>租户管理台（<code>/tenant</code>）</strong><br/>
      <img src="docs/assets/studio-tenant-console.png" alt="Veronica 租户管理台实机截图" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>平台控制平面（<code>/admin</code>）</strong><br/>
      <img src="docs/assets/studio-control-plane.png" alt="Veronica 平台控制平面实机截图" />
    </td>
    <td width="50%">
      <strong>内置开发文档（<code>/tenant/api-docs</code>）</strong><br/>
      <img src="docs/assets/studio-developer-docs.png" alt="Veronica 内置开发文档实机截图" />
    </td>
  </tr>
</table>

更多界面导览、零依赖可运行 Python 示例脚本、`export-openapi` CLI 用法与 `apps/web/extensions/` 定制示例，请参阅 [实机演示与可运行示例](docs/EXAMPLES.zh-CN.md) 与 [examples/](examples/README.md)。

---

## 系统架构总览

![Veronica 系统架构总览](docs/assets/architecture.zh-CN.svg)

完整的分层职责、受治理执行与崩溃对账流程、RBAC 权限矩阵及持久化边界请参阅 [架构设计](docs/ARCHITECTURE.zh-CN.md)。

---

## 核心能力

### 双栈零强制依赖内核
- Python 核心运行时（`pyproject.toml` 核心依赖为空）与 Go Witness 校验器（`tools/witness_go/go.mod` 无外部 `require`）均仅依赖语言标准库。
- `uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 等可选生产组件严格隔离在适配器边界之后。

### 受治理 Agent 运行时
- **预算与并发防护**：调用前原子预留预算，调用后按实际用量硬熔断；通过并发租约防护防止滞后工作进程重复扣费，并在跨库崩溃后自动幂等对账。
- **分叉会话与可验证擦除**：支持树形会话分支切换（`POST .../branch`）、协作式运行取消（`POST .../cancel`）、模型推理过程（`reasoning_content`）严格隔离，以及全树数据擦除与防篡改墓碑存证。
- **OpenAI 与 MCP 原生接入**：兼容租户级 OpenAI Chat Completions（同步/SSE）、Responses API（同步/SSE/ASGI WebSocket）、`/v1/tenants/{tenant}/agent/ws`，以及支持 `2025-11-25` 至 `2024-11-05` 协商的 MCP HTTP/`stdio` 工具宿主。

### 企业控制平面与可定制 Web 套件（`apps/web/`）
- **平台控制平面（`/v1/platform/*`）**：租户生命周期（`active` / 冻结 `423` / 归档 `410`）、带乐观锁与防锁死的动态 RBAC、多模型 Provider 注册与动态路由（仅保存环境变量名）、预算冻结/恢复及哈希链审计账本。
- **四套隔离 SPA + 独立 BFF**：隔离构建的 `spa/studio`、`spa/tenant-console`、`spa/control-plane` 与 `spa/public-surfaces`，配套零依赖 Node 26 BFF，内置 OIDC PKCE/JWKS 登录、RBAC 变更实时驱逐、4 层目录多语言、跨 SPA 零闪烁切换以及零 CDN **开发文档**（`/tenant/api-docs`、`/admin/api-docs`）。

### 可观测性与生产级高可用
- **可选 OTLP 与 Langfuse v4 追踪（`partial`）**：纯标准库内部 Trace 管线（`src/veronica/telemetry/`），默认零 PII、默认拒绝外部业务上报，提供本地自建或对接外部 Langfuse Cloud 的 Compose 叠加层（见 [OTLP 遥测与 Langfuse 集成指南](docs/OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)）。
- **生产部署与多副本**：非 root 只读容器（`Dockerfile` `--target a3`、`compose.yaml`）、PostgreSQL 18 共享状态与 WAL 持久防重放 Nonce、规范请求签名（`X-Veronica-Sig-Version: 2`）、有界背压限流（`429`）、优雅停机排水、Kubernetes 清单（`deploy/k8s/`）、零停机 Ed25519 密钥轮换与零 PII Prometheus 指标。

> **支持范围与诚实边界**
> - **受治理模块**：内置模块均为经审计的可信代码（默认在剥离环境变量的子进程中运行）；接入不可信第三方代码时仍需在外层配置独立容器或微虚拟机隔离。
> - **WebSocket 传输**：`MultiTenantAsgiAdapter` 实现了纯标准库 ASGI WebSocket，但可选锁定依赖清单暂未打包 `websockets`/`wsproto`，生产开启网络 WebSocket 需外配支持该协议的 ASGI 服务器；纯标准库 HTTP 服务仅支持 HTTP 与 SSE。
> - **治理标志边界**：内置验证器仅产出客观工程证据，正式治理标志保持诚实（`prototype_only=true`、`production_approved=false`，详见 [plans/README.zh-CN.md](plans/README.zh-CN.md)）。

---

## 3 分钟快速体验

### 1. 本地零依赖 Web 工作台（`/ui`）

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

打开终端输出的地址（默认 `/ui`），即可体验工作单调度、模块准入/吊销、Agent 预算授权、审计快照导出与会话擦除。

### 2. 四 SPA Web Studio 与企业控制台（`apps/web/`）

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

单命令启动带演示 RBAC、`acme` 租户和 4 个内置模块的本地运行时，并打开 `http://127.0.0.1:3000`：

- **用户工作区（`/chat`、`/workspace`）**：实时 SSE 对话、Markdown/代码高亮、沙箱隔离 Artifacts 预览、分支树图与 HITL 工具审批门禁。
- **租户管理台（`/tenant`）**：面向客户的自助管理台（授权、模块、能力编排、沙箱、预览策略、审计快照）与租户视角 **开发文档**（`/tenant/api-docs`）。
- **平台控制平面（`/admin`）**：跨租户生命周期、模型 Provider 与路由、动态 RBAC、平台审计账本与全量 **开发文档**（`/admin/api-docs`）。
- **公开免登录页面（`/share/:token`、`/p/:token`）**：只读对外分享页与隔离移动端媒体交接页。

**需要做业务二次开发？** 直接在升级安全区 `apps/web/extensions/` 注册品牌、插件、`/ext/<slug>` 页面与增量 HITL 规则，或复制极简起步模板 [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.zh-CN.md)。详见 [Web 应用模板开发指南](docs/WEB_DEVELOPER_GUIDE.zh-CN.md)、[扩展开发 SDK 指南](docs/EXTENSION_SDK_GUIDE.zh-CN.md) 与 [apps/web/README.md](apps/web/README.md)。

### 3. 生产形态容器栈（ASGI + Ed25519 + PostgreSQL 18）

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

在不修改根目录 `compose.yaml` 的前提下叠加启动 Web Studio：

```bash
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```

启动后可直接访问：`GET /health`、`GET /ready`、`GET /openapi.json`、`GET /ui` 与 `GET /metrics?format=prometheus`。更多用法见 [快速入门](docs/QUICKSTART.zh-CN.md) 与 [部署与运维指南](docs/DEPLOYMENT.zh-CN.md)。

---

## 核心 CLI 命令

| 子命令 | 用途 |
| :--- | :--- |
| `demo-workbench` | 一键启动零依赖本地 Web 演示工作台（`/ui`） |
| `serve-multitenant` | 启动纯标准库多租户 HTTP 服务（可选 `--require-hmac`） |
| `serve-asgi` | 启动可选 Uvicorn ASGI 服务（SQLite 或 PostgreSQL，Ed25519 或 HMAC） |
| `serve-mcp` | 启动绑定单一租户/主体的 MCP `stdio` JSON-RPC 工具宿主 |
| `export-openapi` | 零外部依赖确定性导出 OpenAPI 3.1.0 JSON（支持 `--out`、`--compact`） |
| `verify-audit-snapshot` | 离线防篡改校验工作单审计快照 |
| `verify-module-audit-snapshot` | 离线防篡改校验受治理模块审计快照 |
| `verify-agent-audit-snapshot` | 离线防篡改校验 Agent 会话与擦除审计快照 |
| `verify-production-readiness` | 执行 8 项生产就绪综合自检（支持 `--verify-archived-crypto`） |
| `verify-signed-gate-bundle` | Ed25519 公钥环验签与职责分离（SoD）校验 |
| `verify-k8s-contracts` | 静态核验 Kubernetes 生产基线清单安全契约 |

完整 Python 命令与 Go Witness 13 项子命令见 [离线验证与审计指南](docs/VERIFICATION.zh-CN.md) 与 [Go Witness 工具手册](tools/witness_go/README.zh-CN.md)。

---

## 仓库目录结构

| 路径 | 职责说明 |
| :--- | :--- |
| `src/veronica/` | 平台核心运行时、控制平面、CLI、HTTP/ASGI/WebSocket 适配器、验签、Agent 网关、MCP 宿主与离线验证器 |
| `apps/web/` | 解耦的 Node 26 + Vite 8 四 SPA Web 套件（`studio`、`tenant-console`、`control-plane`、`public-surfaces`）、独立 BFF、内置开发文档、SDK 与 `templates/minimal-app/` |
| `examples/` | 零依赖可运行端到端示例（OpenAI SSE 与预算熔断、模型路由与 RBAC、Office 预览与分享隔离、OTLP/Langfuse 追踪） |
| `modules/` | 内置受治理模块（`echo`、`audit_summary`、`workspace_search`、`json_policy_eval`） |
| `extensions/` | 内置声明式技能（`extensions/skills/`）及下游零冲突扩展区（`VERONICA_EXTRA_MODULES_DIR`、`VERONICA_EXTRA_SKILLS_DIR`，见 [extensions/README.md](extensions/README.md)） |
| `deploy/` | 专用 Compose 编排（`deploy/compose/`）、Collabora Zinc 主题包（`deploy/office/`）、按需 `office` 沙箱插件（`deploy/sandbox/plugins/office/`）与 Kubernetes 清单（`deploy/k8s/`） |
| `tools/witness_go/` | 零外部依赖 Go 离线校验器（13 个独立子命令） |
| `tools/runtime/` | SHA-256 锁定的可选 ASGI/Ed25519/PostgreSQL 依赖清单与纯标准库安装器 |
| `tools/contract/` | 契约基线制品还原工具（`--download-artifacts-only`） |
| `spec/` | 单向架构蓝图（`spec/blueprint/`）与可执行契约定义（`spec/contract/`） |
| `tests/` | 单元测试、契约回归、集成测试、PostgreSQL 并发压测与 Python/Go 一致性测试 |
| `docs/` | 中英文双语文档、架构图、SDK 手册与运维指南（[docs/README.zh-CN.md](docs/README.zh-CN.md)） |
| `plans/` | 治理归档与正式签批记录索引 |

---

## 验证基线

在全新的 `git clone` 检出目录下，先还原 9 个 SHA-256 锁定的契约制品（`tools/contract/artifacts/` 已被 `.gitignore` 忽略）：

```bash
# 1. 还原锁定契约制品（干净检出前置步骤）
python3 -B tools/contract/setup.py --download-artifacts-only

# 2. 核心单元与全量集成测试（零第三方强制依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 3. 零依赖 Go Witness 校验测试
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 4. 校验 Kubernetes 部署静态契约
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# 5. 四 SPA Web Studio 测试、类型检查与构建（Node 26 + pnpm 12）
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> 如需在 **Linux `x86_64`/`arm64` + CPython 3.14** 环境下构建可选运行栈 `tools/runtime/.venv`（ASGI + Ed25519 + PostgreSQL 18），请参阅 [tools/runtime/README.md](tools/runtime/README.md) 与 [离线验证与审计指南](docs/VERIFICATION.zh-CN.md)。

---

## 架构约束、安全策略与开源协议

- **架构权威顺序**：Veronica 严格遵循 `Blueprint -> Contract -> Application -> Module`，下游层只消费锁定上游契约，不篡改门禁或正式批准标志（见 [plans/README.zh-CN.md](plans/README.zh-CN.md) 与 [参考标准](docs/REFERENCES.zh-CN.md)）。
- **安全策略**：支持范围、负责任漏洞私密披露流程与生产加固核查清单见 [SECURITY.zh-CN.md](SECURITY.zh-CN.md)（[English](SECURITY.md)）。
- **开源协议**：本项目采用 [MIT License](LICENSE)。
