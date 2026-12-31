<p align="center">
  <img src="docs/assets/logo.png" alt="Veronica — 自托管多租户 AI Agent 平台与 OpenAI/MCP 网关" width="116" />
</p>

<h1 align="center">Veronica</h1>

<p align="center">
  <strong>自托管多租户 AI Agent 平台与 OpenAI / MCP 网关 —— 内置硬预算熔断、服务端 HITL 工具审批与 Python / Go 跨语言离线审计。</strong><br/>
  Python 3.14+ 零强制依赖内核（源码零依赖兼容 3.12+） · 独立零依赖 Go 1.24+ 校验器 · Node 24 LTS+ 四 SPA Web Studio · PostgreSQL 16–18
</p>

<p align="center">
  <a href="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml"><img src="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
  <img src="https://img.shields.io/badge/Go-1.24%2B-00ADD8?logo=go&logoColor=white" alt="Go 1.24+" />
  <img src="https://img.shields.io/badge/Node.js-24%2B-339933?logo=node.js&logoColor=white" alt="Node.js 24+" />
  <img src="https://img.shields.io/badge/OpenAI%20%26%20MCP-Compatible-7C3AED" alt="OpenAI & MCP Compatible" />
  <img src="https://img.shields.io/badge/PostgreSQL-16--18-2496ED?logo=postgresql&logoColor=white" alt="PostgreSQL 16-18" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="#快速上手">快速上手</a> &nbsp;·&nbsp;
  <a href="#15-行接入-openai-sdk">OpenAI SDK</a> &nbsp;·&nbsp;
  <a href="docs/EXAMPLES.zh-CN.md">实机演示</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.zh-CN.md">架构设计</a> &nbsp;·&nbsp;
  <a href="docs/DEPLOYMENT.zh-CN.md">部署运维</a> &nbsp;·&nbsp;
  <a href="STATUS.zh-CN.md">当前状态</a> &nbsp;·&nbsp;
  <a href="docs/README.zh-CN.md">文档目录</a> &nbsp;·&nbsp;
  <a href="https://shell-echo.github.io/veronica">在线文档</a>
</p>

---

## 为什么选择 Veronica？

主流开源 AI 方案大多聚焦于对话界面或模型代理，而多租户隔离、并发硬预算止损、工具即时吊销与可独立复核的离线审计往往只能事后拼凑。Veronica 将这些治理不变量直接下沉到运行时边界：

- **高并发下绝不漂移的硬预算熔断**：调用前原子预留额度、调用后硬熔断超额拦截（`403`），配合跨独立存储的崩溃自动对账，而非事后统计型计费日志。
- **原生三级多租户架构（用户 -> 租户 -> 平台）**：清晰隔离终端用户工作区、客户侧租户自助管理台（授权、模块、沙箱、预览治理）与跨租户平台运维控制平面（租户冻结 `423` / 归档 `410`、防锁死动态 RBAC、多模型路由、哈希链审计），并与四套隔离 Web SPA 一一对应。
- **受治理工具、MCP 与服务端 HITL 审批**：模块按 SHA-256 摘要准入、默认在剥离环境的子进程中执行，跨 Agent 运行与 MCP（`HTTP` / `stdio`）一键吊销即时返回 `403`，敏感操作由服务端强制人类审批（HITL）把关。
- **Python + Go 跨语言离线防篡改审计**：支持导出工作单、模块与 Agent 三库审计快照（授权、用量账本、轮次日志），并由独立零依赖的 Go 二进制工具（`tools/witness_go/`）在完全离线环境下交叉复验。
- **核心双栈零强制第三方依赖**：核心 Python 运行时（`dependencies = []`，打包基线为 Python 3.14+，源码纯标准库运行兼容 3.12+）与 Go 1.24+ Witness 校验器均仅依赖标准库；ASGI、Ed25519、PostgreSQL 16–18 与 OTLP/Langfuse 适配器严格收敛在可选边界之后。

> 对文中提到的 **Fail-Closed（默认拒绝）**、**CAS**、**HITL**、**SoD**、**BFF** 等工程术语不熟悉？可以先看 1 分钟白话对照表：[项目术语表](docs/TERMINOLOGY.zh-CN.md)。

### 与同类开源项目对比

| 能力维度 | **Veronica** | **Open WebUI** | **Dify** | **LiteLLM** |
| :--- | :--- | :--- | :--- | :--- |
| **核心定位** | 受治理多租户 AI Agent 平台 + OpenAI/MCP 网关 | 自托管对话界面与个人/团队工作台 | 可视化 LLM 工作流与应用编排平台 | 多模型代理网关与成本统计代理 |
| **多租户控制平面** | 原生三级隔离（**用户 / 租户 / 平台**）+ 四套隔离 SPA、租户冻结（`423`）、动态 RBAC | 单界面内用户/分组权限 | 基于工作空间的多用户协作 | 组织 / 团队 / 虚拟 Key 分层 |
| **令牌预算控制** | 调用前原子预留 + 调用后硬熔断（`403`）+ 崩溃自动对账 | 基础用量控制 | 应用/工作空间配额 | 按 Key / 团队限额统计 |
| **工具治理与 HITL** | SHA-256 准入、即时 `403` 吊销、MCP HTTP/`stdio`、服务端 HITL 一次性审批令牌 | 工具与 MCP 插件 | 可视化工具节点与插件 | 工具调用透传与护栏 |
| **离线防篡改审计** | 哈希链账本 + Agent 三库审计快照 + 独立零依赖 **Go Witness** 离线校验器 | 应用日志 | 执行日志 | 请求与费用日志 |
| **核心运行时依赖** | **零**强制外部依赖（Python 标准库 + Go 1.24+ 标准库）；可选 PG 16–18 / Ed25519 / Node 24+ 前端 | Python + Node 技术栈 | Python + Node + Postgres + Redis + 向量库 | Python + Postgres / Redis |

当你需要在 OpenAI / MCP 兼容网关之上构建**真正的多租户隔离、并发 fail-closed 预算熔断、服务端 HITL 门禁与可独立复核的离线审计链**时，Veronica 正是为此而生。

---

## 15 行接入 OpenAI SDK

先通过零配置本地 Docker 演示（`docker compose -f deploy/compose/demo.yaml up --build`）或零依赖工作台（`demo-workbench`）启动 Veronica，即可将标准 OpenAI Python SDK 直接指向预置租户网关：

```python
from openai import OpenAI

# 启动 `demo-workbench` 或 `deploy/compose/demo.yaml` 后可直接运行
# （生产/联调开启签名认证后，附带 HMAC/Ed25519 请求签名头即可。）
client = OpenAI(
    base_url="http://127.0.0.1:8080/v1/tenants/tenant-demo/openai/v1",
    api_key="grant-ui-1",  # 经 Authorization: Bearer <grant_id> 传递授权 ID
    default_headers={
        "X-Veronica-Tenant-Id": "tenant-demo",
        "X-Veronica-Principal-Id": "principal-demo",
    },
)

resp = client.chat.completions.create(
    model="gpt-4o-mini",  # 自动校验模型白名单（未授权模型返回 403）
    max_tokens=64,        # 调用前原子预留预算（超额立即熔断返回 403）
    messages=[{"role": "user", "content": "请总结本次变更发布前的核查清单。"}],
)
print(resp.choices[0].message.content)
```

如果想**无需任何 `pip install`** 直接体验完整的 SSE 流式输出、`403` 模型白名单与硬预算熔断、会话加密擦除以及离线审计复核，直接运行纯标准库端到端脚本：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py
```

---

## 系统架构与实机界面

![Veronica 系统架构总览](docs/assets/architecture.zh-CN.svg)

完整的分层职责、受治理执行与崩溃对账流程、RBAC 权限矩阵及持久化边界请参阅 [架构设计](docs/ARCHITECTURE.zh-CN.md)。

### 四 SPA Web Studio、租户管理台、平台控制平面与开发文档（`apps/web/`）

<table>
  <tr>
    <td width="50%">
      <strong>用户工作区（<code>/chat</code>）</strong><br/>
      <img src="docs/assets/studio-workspace.png" alt="Veronica 用户工作区实机截图" />
    </td>
    <td width="50%">
      <strong>租户管理台 —— Agent 预算授权（<code>/tenant</code>）</strong><br/>
      <img src="docs/assets/studio-tenant-console.png" alt="Veronica 租户管理台实机截图" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>平台控制平面 —— 租户注册与生命周期（<code>/admin</code>）</strong><br/>
      <img src="docs/assets/studio-control-plane.png" alt="Veronica 平台控制平面实机截图" />
    </td>
    <td width="50%">
      <strong>内置零 CDN 开发文档（<code>/tenant/api-docs</code>）</strong><br/>
      <img src="docs/assets/studio-developer-docs.png" alt="Veronica 内置开发文档实机截图" />
    </td>
  </tr>
</table>

更多界面说明、可直接运行的零依赖 Python 示例脚本（OpenAI SSE 与硬预算熔断、动态多模型路由与租户冻结、Office 套件预览与受控分享、OTLP/Langfuse v4 链路追踪）以及 `apps/web/extensions/` 二次定制示例，请参阅 [实机演示与可运行示例](docs/EXAMPLES.zh-CN.md) 与 [examples/](examples/README.md)。

---

## 快速上手

### 1. 本地零依赖 Web 工作台（30 秒体验）

零外部 Python 依赖直接启动（`pyproject.toml` 打包基线为 Python `3.14+`，纯标准库源码运行同样兼容 Python `3.12+`）：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

打开浏览器访问 `http://127.0.0.1:8080/ui`，即可直接操作预置的 `tenant-demo` 租户、`grant-ui-1` 初始预算授权（2,000 令牌）、受治理模块、多轮 Agent 会话、防篡改审计快照导出与会话擦除。

### 2. 零配置本地 Docker 演示

无需手工生成密钥或配置任何环境变量，使用 [deploy/compose/demo.yaml](deploy/compose/demo.yaml) 一条命令启动本地非生产演示容器（仅绑定 `127.0.0.1`）：

```bash
docker compose -f deploy/compose/demo.yaml up --build
```

服务就绪后（可通过 `VERONICA_DEMO_PORT` 修改端口，或注入 `VERONICA_LLM_BASE_URL` 与 `VERONICA_LLM_API_KEY` 切换真实上游模型）：

- **零外部 CDN 工作台**：`http://127.0.0.1:8080/ui`
- **OpenAI 兼容受治理网关**：`http://127.0.0.1:8080/v1/tenants/tenant-demo/openai/v1`（预置授权 `grant-ui-1`）
- **MCP HTTP 工具入口**：`http://127.0.0.1:8080/v1/tenants/tenant-demo/mcp`（已预准入 3 个受治理模块）
- **OpenAPI 3.1.0 规范与探针**：`GET /openapi.json`、`GET /health`、`GET /ready`

### 3. 可定制四 SPA Web Studio 与企业控制平面（`apps/web/`）

需 **Node.js 24 LTS+（`24` / `26`）** 与 **pnpm 12+**：

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

单命令启动带临时 HMAC 密钥、演示 RBAC 与 `acme` 租户的后端，并打开基于 **Vite 8 四 SPA + 独立零依赖 Node BFF** 的 `http://127.0.0.1:3000`：

- `/chat` 与 `/workspace`（`spa/studio`）：实时 SSE 对话、Markdown/Artifacts、分支树图与服务端 HITL 工具审批
- `/tenant`（`spa/tenant-console`）：独立的客户侧租户自助管理台与租户视角零 CDN 开发文档
- `/admin`（`spa/control-plane`）：跨租户平台运维、多模型 Provider 路由、动态 RBAC、审计账本与全量开发文档
- `/share/:token` 与 `/p/:token`（`spa/public-surfaces`）：只读受控分享页与隔离移动端媒体交接页

下游品牌换肤、垂直插件、`/ext/<slug>` 自定义页面与增量 HITL 策略请统一写在升级安全区 `apps/web/extensions/`（或直接复制 [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.zh-CN.md) 独立起步）。详见 [Web 应用模板开发指南](docs/WEB_DEVELOPER_GUIDE.zh-CN.md)、[平台扩展底座能力台账](docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)、[扩展开发 SDK 指南](docs/EXTENSION_SDK_GUIDE.zh-CN.md) 与 [apps/web/README.md](apps/web/README.md)。

### 4. 生产形态多副本容器栈（ASGI + Ed25519 + PostgreSQL 16–18）

内置 Compose 默认使用 `postgres:18-alpine`，外部托管 PostgreSQL `16–18` 在协议与 SQL 层完全兼容：

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

如需叠加四 SPA Web Studio，可执行 `docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build`。核心运维端点包括 `GET /health`、`GET /ready`、`GET /openapi.json`、`GET /ui` 与 `GET /metrics?format=prometheus`（开启认证模式需验签）。更多 ASGI、MCP `stdio`、密钥轮换与 Kubernetes 部署指南请参阅 [快速入门](docs/QUICKSTART.zh-CN.md) 与 [部署与运维指南](docs/DEPLOYMENT.zh-CN.md)。

---

## 核心能力一览

| 能力域 | 核心实现 |
| :--- | :--- |
| **多租户企业控制平面** | 默认拒绝的 `/v1/platform/*` API，覆盖租户生命周期（`active` / 冻结 `423` / 归档 `410`）、带版本 CAS 与防锁死的动态 RBAC、租户感知多模型 Provider 注册中心（仅存环境变量名、`/models` 实时探测、确定性自动路由与被动熔断器）、预算冻结/恢复及哈希链平台审计账本 |
| **受治理 Agent 运行时** | 模型白名单、调用前原子预算预留、调用后硬熔断、跨库崩溃对账、工具调用幂等去重、协作式运行取消、分叉树形会话与可验证全树擦除墓碑，以及 `reasoning_content` 三重隔离 |
| **OpenAI、流式与 MCP 网关** | 受治理 OpenAI Chat Completions（同步与 SSE）、Responses API（`/openai/v1/responses`，同步/SSE/ASGI WS）、`/agent/ws` ASGI WebSocket，以及支持 `2025-11-25` 至 `2024-11-05` 协商矩阵的 MCP HTTP / `stdio` 工具宿主 |
| **受治理模块与扩展体系** | SHA-256 模块准入、默认 `subprocess` 子进程隔离与进程组回收、即时 `403` 吊销、自描述工具清单、升级安全区扩展加载（`VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR`）与编译期按需官方前端插件包（`VITE_VERONICA_PLUGIN_PACKS`） |
| **四 SPA Web Studio 与 Office 预览** | Node 24 LTS+ + Vite 8 四 SPA 与零外部运行时依赖独立 Node BFF、OIDC PKCE + 原生 JWKS、RBAC 实时会话驱逐、内置零 CDN 开发文档、项目空间、可组合代码/Office 沙箱、20 种格式三边界独立预览 + Collabora 原生 Office 主题、动态防泄密水印与受控对外分享 |
| **OTLP 遥测与 Langfuse v4（`partial`）** | 纯标准库内部 Trace 管线（`src/veronica/telemetry/`），每流隔离 ContextVar、`prod_zero_pii` / 脱敏 `dev_whitebox` 模式、fail-closed 外部导出授权边界、`standard` / `langfuse_v3` / `langfuse_v4` OTLP/HTTP JSON 投影器，以及本地自建与外部云覆盖层 —— 详见 [OTLP 遥测与 Langfuse 集成指南](docs/OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) |
| **生产运维、高可用与离线校验** | 非 root 只读容器（`Dockerfile` `core`/`a2`/`a3` 多目标）、PostgreSQL 16–18 共享 CAS + `pg_advisory_lock` + WAL 持久防重放 Nonce（内置 Compose 默认 `postgres:18-alpine`）、`X-Veronica-Sig-Version: 2` 规范签名、三阶段零停机 Ed25519 密钥轮换、有界背压限流（`429`）与优雅停机排水、Kubernetes 基线（`deploy/k8s/`）、零 PII Prometheus 指标及 13 子命令 Go 1.24+ Witness 离线校验器 |

---

## 常用 CLI 命令

| 子命令 | 用途 |
| :--- | :--- |
| `demo-workbench` | 一键启动零依赖本地 Web 演示工作台（`/ui`） |
| `serve-multitenant` | 启动纯标准库多租户 HTTP 服务（可选 `--require-hmac`） |
| `serve-asgi` | 启动可选 Uvicorn ASGI 服务（支持 SQLite 或 PostgreSQL 及 Ed25519 / HMAC 认证） |
| `serve-mcp` | 启动绑定单一租户/主体的 MCP `stdio` JSON-RPC 工具宿主 |
| `export-openapi` | 零外部依赖确定性导出 OpenAPI 3.1.0 JSON 规范（支持 `--out`、`--compact`） |
| `verify-audit-snapshot` | 离线防篡改校验工作单审计快照 |
| `verify-module-audit-snapshot` | 离线防篡改校验受治理模块审计快照 |
| `verify-agent-audit-snapshot` | 离线防篡改校验 Agent 三库审计快照（授权、用量账本、轮次日志） |
| `verify-production-readiness` | 执行 8 项生产就绪综合自检（支持 `--verify-archived-crypto`） |
| `verify-signed-gate-bundle` | Ed25519 公钥环验签与职责分离（SoD）校验 |
| `verify-k8s-contracts` | 静态核验 Kubernetes 生产基线清单安全契约 |

完整 Python 命令与 Go Witness 13 项独立校验子命令列表请参阅 [离线验证与审计指南](docs/VERIFICATION.zh-CN.md) 与 [Go Witness 工具手册](tools/witness_go/README.zh-CN.md)。

---

## 仓库目录结构

| 路径 | 职责说明 |
| :--- | :--- |
| `src/veronica/` | 核心 Python 运行时（`pyproject.toml` 为 `3.14+`，纯标准库源码兼容 `3.12+`）、企业控制平面、CLI、多租户 HTTP/ASGI 适配器、Ed25519/HMAC 验签、Agent 网关、MCP 宿主、遥测与离线验证器 |
| `apps/web/` | 解耦的 Node.js 24 LTS+ + Vite 8 四 SPA Web Studio、租户管理台、平台控制平面、公开界面、零外部依赖独立 BFF、内置开发文档、`sdk/index.ts` 与 `templates/minimal-app/` |
| `examples/` | 零外部依赖的可运行端到端 Python 示例脚本（OpenAI SSE + 预算熔断、动态多模型路由 + RBAC、Office 预览与分享、OTLP/Langfuse v4 链路追踪） |
| `modules/` | 内置受治理模块（`echo`、`audit_summary`、`workspace_search`、`json_policy_eval`） |
| `extensions/` | 内置声明式技能与下游升级安全扩展区（`VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR`，详见 [extensions/README.md](extensions/README.md)） |
| `deploy/` | 根目录生产形态 `compose.yaml`、专用 Compose 编排（`deploy/compose/`，含本地零配置 [demo.yaml](deploy/compose/demo.yaml)）、Collabora 主题包（`deploy/office/`）、按需沙箱插件（`deploy/sandbox/plugins/office/`）与 Kubernetes 基线（`deploy/k8s/`） |
| `tools/witness_go/` | 零外部依赖 Go 1.24+ 离线校验器（13 个独立校验子命令） |
| `tools/runtime/` | 可选 ASGI/Ed25519/PostgreSQL 锁定依赖清单（`CPython 3.14`）与 SHA-256 校验安装器（[tools/runtime/README.md](tools/runtime/README.md)） |
| `tools/contract/` | 契约基线制品还原工具（干净检出时运行 `--download-artifacts-only`） |
| `spec/` | 单向架构蓝图（`spec/blueprint/`）与机器可执行契约定义（`spec/contract/`） |
| `tests/` | 契约测试、单元测试以及 SQLite / PostgreSQL / ASGI / Go 一致性集成测试套件 |
| `docs/` | 中英文双语架构图、快速入门、部署运维、离线验证、SDK 手册、术语表与参考标准 |
| `plans/` | 治理归档与正式签批记录索引 |

---

## 验证基线

在全新的 `git clone` 检出目录下，先还原 9 个 SHA-256 锁定的契约制品（`tools/contract/artifacts/` 已被 `.gitignore` 忽略），再运行完整验证套件：

```bash
# 还原锁定的契约制品（干净检出前置步骤）
python3 -B tools/contract/setup.py --download-artifacts-only

# 运行单元与全量集成测试（零第三方强制依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 运行零依赖 Go Witness 校验测试（Go 1.24+）
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 校验 Kubernetes 部署静态契约
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# 校验 Web Studio 套件（Node.js 24 LTS+ 与 pnpm 12+）
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> 如需在 **Linux `x86_64`/`arm64` + CPython 3.14** 环境下构建可选运行栈 `tools/runtime/.venv`（ASGI + Ed25519 + PostgreSQL），请参阅 [tools/runtime/README.md](tools/runtime/README.md)、[离线验证与审计指南](docs/VERIFICATION.zh-CN.md) 与 [项目当前状态](STATUS.zh-CN.md)。

---

## 支持范围与治理边界

Veronica 严格遵循单向架构约束 `Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)`，并保持以下诚实边界：

- **正式治理标志**：代码内建验证器仅输出客观候选工程证据，正式治理标志（`prototype_only=true`、`production_approved=false`）严格保持诚实、不得被脚本或文档篡改；详见 [项目当前状态](STATUS.zh-CN.md)、[治理归档索引](plans/README.zh-CN.md) 与 [参考标准与技术资料](docs/REFERENCES.zh-CN.md)。
- **模块信任边界**：内置模块均为经过仓库审计的可信代码（默认通过 `subprocess` 子进程启用环境剥离、超时、输出上限与进程组回收，亦可设置 `VERONICA_MODULE_EXECUTION_ISOLATION=in_process` 显式进程内执行）；托管第三方不可信代码需在外部配置独立容器或微虚拟机隔离边界。
- **WebSocket 传输说明**：`MultiTenantAsgiAdapter` 实现了纯标准库 ASGI WebSocket（`scope['type'] == 'websocket'`），但锁定可选 ASGI/PostgreSQL 依赖清单（`requirements.*.lock.json`）当前未包含 `websockets` 或 `wsproto`，生产网络 WebSocket 传输需外部接入支持 WebSocket 的 ASGI 服务器；纯标准库 HTTP 服务仅支持 HTTP 与 SSE。

---

## 参与贡献、安全策略与开源协议

- **参与贡献**：架构边界、运行环境要求与本地验证步骤请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。
- **安全策略**：支持范围、负责任私密漏洞披露方式与生产安全加固核查清单见 [SECURITY.zh-CN.md](SECURITY.zh-CN.md)（[English](SECURITY.md)）。
- **开源协议**：本项目采用 [MIT License](LICENSE)。
