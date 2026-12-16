# Veronica

Veronica 是一个面向企业级与多租户场景的**受治理 AI Agent 执行平台（Governed Agent Platform）**。它将工作单调度、Agent 会话、模型网关、工具模块准入与防篡改离线审计统一在同一套强隔离、可验证的内核与运行时之上。

## 核心能力

- **多租户与细粒度权限控制（RBAC）**：按租户（Tenant）与主体（Principal）隔离数据与操作边界，支持角色分级（`tenant_admin`、`agent_operator`、`auditor`）及请求级加密验签（HMAC-SHA256 / 多密钥 Ed25519 零停机轮换）。
- **受治理 Agent 运行时**：内置组合式令牌预算熔断（调用前按 Prompt 估算 + 最大输出上限联合预检、调用后按实际用量硬熔断与超额可见）、模型白名单授权（Grant）、独立存储崩溃对账、多轮会话状态管理、数据擦除墓碑（SQLite 支持 `secure_delete` 与 WAL 截断校验，PostgreSQL 为逻辑删除与墓碑记录）以及零外部 CDN 依赖的内置 Web 工作台（`GET /ui`）。
- **开放协议兼容**：提供 OpenAI 兼容的非流式受治理子集代理入口（`/v1/tenants/{tenant}/openai/v1/chat/completions` 与 `/v1/tenants/{tenant}/openai/v1/models`，SDK 配置带租户前缀的 `base_url` 即可接入），以及支持 HTTP 与 `stdio` 双传输的 MCP（Model Context Protocol）受治理工具宿主。
- **受治理模块生命周期**：支持经审计内置模块的显式准入（Admit）、清单与入口完整性校验、调用（Invoke，默认进程内执行并支持可选 `subprocess` 子进程隔离）、弃用（Deprecate）与即时吊销（Revoke），吊销后立即 fail-closed 阻断。
- **跨语言离线防篡改审计**：核心运行时零第三方强制依赖（Python 3.9+ / 3.13 纯标准库即可运行），并配备独立的零依赖 Go Witness 校验器，可在离线环境下独立验证所有审计快照、签名链与发布资格证据。

## 3 分钟快速体验

### 1. 本地启动内置工作台（零外部依赖）

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

启动后在浏览器访问输出的本地地址（默认 `/ui`）即可体验工作单、模块准入、受治理 Agent 对话、审计导出与会话擦除全流程。

### 2. 使用 Docker Compose 运行完整容器栈（ASGI + Ed25519 + PostgreSQL）

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose -f compose.a3.yaml up --build
```

服务启动后可访问：

- 健康探针：`GET /health`、`GET /ready`
- OpenAPI 规范：`GET /openapi.json`
- 内置工作台：`GET /ui`
- Prometheus 指标：`GET /metrics?format=prometheus`（需签名认证）

更多本地开发、MCP/OpenAI 网关配置与容器/Kubernetes 部署步骤，请参阅 [快速入门](docs/QUICKSTART.md) 与 [部署与运维指南](docs/DEPLOYMENT.md)。

## 仓库结构

| 路径 | 说明 |
|---|---|
| `src/veronica/` | 核心平台运行时、CLI、多租户 HTTP/ASGI 适配器、Ed25519 验签、Agent 网关、MCP 宿主与离线验证器 |
| `modules/` | 内置受治理模块（只读工作区检索、JSON 策略检查、审计摘要与确定性回显） |
| `deploy/k8s/` | Kubernetes 生产部署清单（Deployment、Service、ConfigMap、NetworkPolicy 等） |
| `tools/witness_go/` | 零外部依赖的 Go 离线校验器（13 个独立校验子命令） |
| `tests/` | 核心单测、集成测试及 Python/Go 跨语言一致性测试套件 |
| `spec/` | 架构蓝图（`spec/blueprint/`）与机器可执行契约定义（`spec/contract/`） |
| `docs/` | 面向研发与运维的项目文档 |
| `plans/` | 治理归档与正式签批记录索引 |

## 文档导航

- [文档索引](docs/README.md)
- [快速入门](docs/QUICKSTART.md)：本地环境、CLI 常用命令、工作台、OpenAI 网关与 MCP 配置
- [部署与运维指南](docs/DEPLOYMENT.md)：Docker、PostgreSQL、Kubernetes、Ed25519 密钥轮换、备份恢复与监控
- [离线验证与审计指南](docs/VERIFICATION.md)：审计快照防篡改校验、Go Witness 工具与验证边界
- [项目术语表](docs/TERMINOLOGY.md)：核心领域概念与命名规范
- [路线图](docs/ROADMAP.md)：已完成能力与后续演进方向
- [参考与协议](docs/REFERENCES.md)：互操作标准与架构设计参考
- [当前状态](STATUS.md)：已验证能力现状与已知待改进项

## 架构与验证边界

Veronica 遵循 `Blueprint -> Contract -> Application -> Module` 的单向架构约束：架构蓝图定义领域边界，契约定义机器可校验语义，应用层与模块只能消费已锁定规范，不能反向改写语义。代码内建的自检与离线验证器用于提供客观、可复现的工程验证证据，正式的发布审批与生产准入仍由独立的治理流程与授权负责人签发（归档见 [plans/README.md](plans/README.md)）。
