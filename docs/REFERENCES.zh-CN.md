<p align="right"><a href="REFERENCES.md">English</a> · <a href="REFERENCES.zh-CN.md"><strong>简体中文</strong></a></p>

# 参考标准与技术资料

本清单汇集 Veronica 兼容的开放协议标准、底层基础设施组件以及早期架构设计参考。外部参考项目仅用于技术对照，不构成强制依赖或接口兼容承诺。

## 采用与兼容的开放标准

| 标准 / 协议 | 在 Veronica 中的用途 |
|---|---|
| [OpenAI Chat Completions & Responses API](https://platform.openai.com/docs/api-reference) | 受治理 LLM 上游适配器及租户级 Chat Completions（同步与 SSE）、Responses API（`/openai/v1/responses`，同步、SSE 与 ASGI WebSocket）与 `/openai/v1/models` |
| [Model Context Protocol (MCP)](https://modelcontextprotocol.io/specification/2025-11-25) | 受治理工具宿主，支持 `2025-11-25`、`2025-06-18`、`2025-03-26`、`2024-11-05` 版本协商、`MCP-Protocol-Version` HTTP 头校验、`stdio` 与静态只读 `ToolAnnotations` 提示 |
| [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0) | 通过 `GET /openapi.json` 动态输出完整 HTTP API 规范 |
| [Prometheus Exposition Format](https://prometheus.io/docs/instrumenting/exposition_formats/) | 通过 `GET /metrics?format=prometheus` 暴露零 PII 运行指标 |
| [RFC 8032 (Ed25519)](https://datatracker.ietf.org/doc/html/rfc8032) | 多密钥请求签名、`X-Veronica-Sig-Version: 2` 规范请求签名、三阶段零停机轮换及离线治理凭证签名 |
| [ASGI 3.0 Specification](https://asgi.readthedocs.io/) | 解耦的异步 HTTP + SSE + 纯标准库 WebSocket 接口适配层（`MultiTenantAsgiAdapter`） |

## 核心与可选基础设施

| 组件 | 角色 | 边界约束 |
|---|---|---|
| [Python Standard Library](https://docs.python.org/3/library/) | 核心运行时、CLI 与 SQLite WAL 持久化 | 零第三方强制依赖，支持 Python 3.9+ / 3.13 |
| [Go Standard Library](https://pkg.go.dev/std) | 独立离线 Witness 校验器（含 `crypto/ed25519`） | 零外部 `require` 依赖，用于跨语言独立复核 |
| [PostgreSQL](https://www.postgresql.org/) | 可选共享关系型持久化后端 | 隔离于存储适配器边界，支持在线 `pg_dump` / `pg_restore` |
| [Uvicorn](https://uvicorn.dev/) | 可选生产 ASGI 服务器 | 隔离于可选运行栈（锁定 A2/A3 轮子暂不含 `websockets`/`wsproto`） |
| [Kubernetes](https://kubernetes.io/) | 容器编排与生产部署清单目标 | 遵循非 root、只读根文件系统、最小权限与网络隔离原则 |

## 架构设计参考（非权威）

以下开源项目与实时协议实践在极简内核、树形会话、多模型兼容与受控实时传输边界设计上提供了参考：

- **极简内核、树形会话与模型兼容**：[pi-mono](https://github.com/badlogic/pi-mono)、[oh-my-pi](https://github.com/can1357/oh-my-pi)、[reasonix](https://github.com/esengine/reasonix)、[DeepSeek-TUI](https://github.com/Hmbown/DeepSeek-TUI)、[nanobot](https://github.com/HKUDS/nanobot)、[awesome-deepseek-agent](https://github.com/deepseek-ai/awesome-deepseek-agent)
- **实时 CLI 与受控 WebRTC 会话代理边界**：交互式实时终端 Agent 模式（WebRTC 媒体/DataChannel 保持隔离在外部 Realtime Session Broker，避免零依赖 Python 内核直接引入媒体栈）
- **Agent 与协议网关生态**：[LangGraph](https://github.com/langchain-ai/langgraph)、[OpenAI Agents SDK](https://github.com/openai/openai-agents-python)、[Microsoft Agent Framework](https://github.com/microsoft/agent-framework)、[PydanticAI](https://github.com/pydantic/pydantic-ai)、[LlamaIndex](https://github.com/run-llama/llama_index)、[LiteLLM](https://github.com/BerriAI/litellm)、[One API](https://github.com/songquanpeng/one-api)、[MCP Servers](https://github.com/modelcontextprotocol/servers)
- **MCP 规范版本**：[2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25)、[2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18)、[2025-03-26](https://modelcontextprotocol.io/specification/2025-03-26)
- **工作流、可观测与工作台生态**：[Temporal](https://github.com/temporalio/temporal)、[OpenTelemetry](https://opentelemetry.io/)、[Dify](https://github.com/langgenius/dify)、[DeerFlow](https://github.com/bytedance/deer-flow)、[Magentic-UI](https://github.com/microsoft/magentic-ui)
