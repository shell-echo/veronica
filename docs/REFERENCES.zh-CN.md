<p align="right"><a href="REFERENCES.md">English</a> · <a href="REFERENCES.zh-CN.md"><strong>简体中文</strong></a></p>

# 参考标准与技术资料

本清单汇集 Veronica 兼容的开放协议标准、底层基础设施组件以及早期架构设计参考。外部参考项目仅用于技术对照，不构成强制依赖或接口兼容承诺。

## 采用与兼容的开放标准

| 标准 / 协议 | 在 Veronica 中的用途 |
|---|---|
| [OpenAI Chat Completions API](https://platform.openai.com/docs/api-reference/chat) | 受治理 LLM 上游适配器及 `/v1/tenants/{tenant}/openai/v1/chat/completions` 非流式兼容代理子集 |
| [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) | 受治理工具宿主，支持 HTTP JSON-RPC 与 `stdio` 双传输 |
| [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0) | 通过 `GET /openapi.json` 动态输出完整 HTTP API 规范 |
| [Prometheus Exposition Format](https://prometheus.io/docs/instrumenting/exposition_formats/) | 通过 `GET /metrics?format=prometheus` 暴露零 PII 运行指标 |
| [RFC 8032 (Ed25519)](https://datatracker.ietf.org/doc/html/rfc8032) | 多密钥请求签名、三阶段零停机轮换及离线治理凭证签名 |
| [ASGI Specification](https://asgi.readthedocs.io/) | 异步 Web 服务器适配接口，与具体服务器解耦 |

## 核心与可选基础设施

| 组件 | 角色 | 边界约束 |
|---|---|---|
| [Python Standard Library](https://docs.python.org/3/library/) | 核心运行时、CLI 与 SQLite WAL 持久化 | 零第三方强制依赖，支持 Python 3.9+ / 3.13 |
| [Go Standard Library](https://pkg.go.dev/std) | 独立离线 Witness 校验器（含 `crypto/ed25519`） | 零外部 `require` 依赖，用于跨语言独立复核 |
| [PostgreSQL](https://www.postgresql.org/) | 可选共享关系型持久化后端 | 隔离于存储适配器边界，支持在线 `pg_dump` / `pg_restore` |
| [Uvicorn](https://uvicorn.dev/) | 可选生产 ASGI 服务器 | 隔离于可选运行栈，不污染核心依赖 |
| [Kubernetes](https://kubernetes.io/) | 容器编排与生产部署清单目标 | 遵循非 root、只读根文件系统、最小权限与网络隔离原则 |

## 架构设计参考（非权威）

以下开源生态项目在 Agent 编排、工作流可靠性、插件隔离与工作台设计上提供了有益参考：

- **Agent 与编排生态**：[LangGraph](https://github.com/langchain-ai/langgraph)、[OpenAI Agents SDK](https://github.com/openai/openai-agents-python)、[Microsoft Agent Framework](https://github.com/microsoft/agent-framework)、[PydanticAI](https://github.com/pydantic/pydantic-ai)、[LlamaIndex](https://github.com/run-llama/llama_index)
- **工作流与可观测性**：[Temporal](https://github.com/temporalio/temporal)、[OpenTelemetry](https://opentelemetry.io/)
- **工作台与隔离生态**：[Dify](https://github.com/langgenius/dify)、[OpenHands](https://github.com/OpenHands/OpenHands)、[DeerFlow](https://github.com/bytedance/deer-flow)、[Magentic-UI](https://github.com/microsoft/magentic-ui)
