# 技术基础与参考项目

> 最后核对：2026-08-14

本清单用于快速访问候选技术基础、设计参考项目和互操作规范。列入清单不代表已经选型、通过依赖准入、承诺兼容或获得生产成熟度证明。实际引入前必须锁定版本，并完成许可证、来源、安全、升级和 Conformance 审查。

## 候选技术基础

| 项目 | 可复用方向 | Veronica 边界 |
|---|---|---|
| [LangChain](https://github.com/langchain-ai/langchain) | Model、Tool、Agent 与集成组件 | 候选内部实现基础，不进入稳定 Contract |
| [LangGraph](https://github.com/langchain-ai/langgraph) | 状态循环、Graph、框架 Checkpoint、人工介入 | 仅用于 AgentRuntime 私有执行机制，不替代 WorkflowRun 或 RecoveryCheckpoint |
| [Deep Agents](https://github.com/langchain-ai/deepagents) | 高层 Agent Harness、Sub-agent、文件与上下文能力 | 作为 LangGraph 上层实现候选，不形成平台 Agent 模型 |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | Agent Loop、Handoff、Guardrail、MCP | SDK 对象不得进入公共 Schema，Handoff 不得绕过治理 |
| [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | 多 Agent、Graph、企业集成 | 候选框架，采用前独立评估 |
| [Google ADK](https://github.com/google/adk-python) | Agent、Tool、多 Agent、Evaluation | 候选框架，采用前独立评估 |
| [Mastra](https://github.com/mastra-ai/mastra) | TypeScript Agent、Workflow、Evaluation | TypeScript Runtime 或模块候选，不设为稳定内核前提 |
| [LlamaIndex](https://github.com/run-llama/llama_index) | Data、RAG、Agent、Workflow | 数据与知识场景候选，不替代平台 Artifact 与 Context Contract |
| [CrewAI](https://github.com/crewAIInc/crewAI) | Role-based Multi-agent、Flow | 场景实现候选，不替代 AgentRun 树与平台治理 |

## 其他待评估技术框架

以下框架未进入当前选型，仅作为后续技术调研入口：

| 项目 | 主要方向 |
|---|---|
| [AutoGen](https://github.com/microsoft/autogen) | 多 Agent 对话、协作与应用模式 |
| [Semantic Kernel](https://github.com/microsoft/semantic-kernel) | 企业应用集成、Agent、Plugin 与 Process |
| [PydanticAI](https://github.com/pydantic/pydantic-ai) | 类型安全的 Python Agent、Tool 与 Evaluation |
| [smolagents](https://github.com/huggingface/smolagents) | 轻量 Agent、Code Agent 与模型集成 |
| [Agno](https://github.com/agno-agi/agno) | Agent、Team、Workflow 与 Runtime |
| [Haystack](https://github.com/deepset-ai/haystack) | RAG、Pipeline、Tool 与 Agent |
| [CAMEL](https://github.com/camel-ai/camel) | 多 Agent 研究、协作与仿真 |
| [MetaGPT](https://github.com/FoundationAgents/MetaGPT) | 角色化多 Agent 软件工程流程 |

## 平台基础设施候选

| 项目 | 候选角色 | Veronica 边界 |
|---|---|---|
| [PostgreSQL](https://github.com/postgres/postgres) | Authoritative Store、TechnicalUsageEntry Ledger、Outbox、Inbox | 只有 Architecture Decision Record 和依赖准入通过后才能成为 Kernel v1 选型 |
| [Temporal](https://github.com/temporalio/temporal) | Durable WorkflowHistory 与 Worker 协调 | Workflow ID、WorkflowHistory 和 Worker 身份保持 Adapter 私有，不能替代平台 WorkflowRun |
| [Redis](https://github.com/redis/redis) | Cache、Presence、Rate Limit 与持久事实后的 Wakeup | 不保存权威状态，不作为丢失后无法重建的唯一来源 |
| [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-specification) | Trace、Metric、Log 语义与导出 | 可观测数据不能替代 PlatformEvent、RuntimeRecording、EvidenceBundle 或 AuditRecord |

## Agent 与产品参考

| 项目 | 主要参考方向 |
|---|---|
| [OpenAI Codex](https://github.com/openai/codex) | Turn 与 Step Context、Context 管理、Tool Router、Agent Graph 与执行体验 |
| [OpenCode](https://github.com/anomalyco/opencode) | Coding Agent 的 Build/Plan 权限模式、Subagent、终端与桌面交互、多模型产品形态 |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) | Plugin-first Agent Harness、可组合扩展边界与 CLI/Web 产品体验；当前为 developer preview，破坏性变更风险仅作调研输入 |
| [Pi](https://github.com/earendil-works/pi) | 自扩展 Coding Agent Harness、Agent Runtime、Tool Calling、状态管理、多模型 Provider API 与终端交互；不将其进程权限视为平台安全边界 |
| [DeerFlow](https://github.com/bytedance/deer-flow) | 通用 Agent、Research 与 Coding、Sub-agent、Skill、Sandbox 与 Workbench |
| [Dify](https://github.com/langgenius/dify) | Workflow、Plugin Catalog、RAG、契约生成、SSE 与产品化体验 |
| [OpenHands](https://github.com/OpenHands/OpenHands) | Agent Server、多 Backend、远程 Workspace 与 Agent Canvas |
| [Grok Build](https://github.com/xai-org/grok-build) | Session Core、Prompt Queue、Background Task、Workspace Adapter 与工程 UX |
| [Magentic-UI](https://github.com/microsoft/magentic-ui) | Steering、Approval、Takeover 与 Browser、Desktop 交互 |
| [Open Deep Research](https://github.com/langchain-ai/open_deep_research) | Supervisor、Researcher、并行研究与 Evaluation |
| [OpenManus](https://github.com/FoundationAgents/OpenManus) | 简洁 Plan、Tool、Browser Flow |
| [AgenticSeek](https://github.com/Fosowl/agenticSeek) | 本地模型、Browser 与 Coding Agent、离线体验 |
| [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT) | Block 与 Workflow Builder、Preset 与 Marketplace UX |

## 专项能力与工程体验

| 项目 | 主要参考方向 |
|---|---|
| [browser-use](https://github.com/browser-use/browser-use) | Browser 状态、动作模型与 Evaluation |
| [Letta Code](https://github.com/letta-ai/letta-code) | Memory Block、长期上下文与 Skill 学习 |
| [LLM Space](https://github.com/deer-flow/llm-space) | 执行快照、Trace 调试、执行对比与 Evaluation UX |

## Sandbox 与执行基础设施

| 类型 | 项目 | 主要参考方向 |
|---|---|---|
| Sandbox Engine | [Quicksand](https://github.com/microsoft/quicksand) | 本地 QEMU VM、网络隔离、VM Snapshot 与 Desktop |
| Sandbox Engine | [agent-infra/sandbox](https://github.com/agent-infra/sandbox) | Browser、Shell、File、MCP 和 VS Code Server 组合的一体化容器后端；参考 DeerFlow AIO 集成形态 |
| Sandbox Engine | [BoxLite](https://github.com/boxlite-ai/boxlite) | 可嵌入、无常驻守护进程的 OCI microVM 隔离与本地执行 |
| Sandbox Control Plane | [E2B](https://github.com/e2b-dev/infra) | 分布式 Sandbox 控制面、模板、隔离环境与容量模型 |
| Sandbox Control Plane | [Daytona](https://github.com/daytonaio/daytona) | Workspace、Sandbox、Terminal 与远程开发环境生命周期 |

## 互操作规范

| 规范 | 官方仓库 |
|---|---|
| MCP | [modelcontextprotocol/modelcontextprotocol](https://github.com/modelcontextprotocol/modelcontextprotocol) |
| Agent Skills 与 Skill Package | [agentskills/agentskills](https://github.com/agentskills/agentskills) |
| A2A | [a2aproject/A2A](https://github.com/a2aproject/A2A) |
| ACP | [agentclientprotocol/agent-client-protocol](https://github.com/agentclientprotocol/agent-client-protocol) |
| AG-UI | [ag-ui-protocol/ag-ui](https://github.com/ag-ui-protocol/ag-ui) |
| A2UI | [a2ui.org](https://a2ui.org/) 与 [a2ui-project/a2ui](https://github.com/a2ui-project/a2ui) |

## 使用边界

- 技术框架可以成为 AgentRuntime 或 Module 的锁定依赖，但其私有对象不能成为平台事实、ApplicationFacingContract、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 或 PublicExtensionPort。
- Agent 与产品参考默认只用于调研和重新设计，不形成源码复用、部署、适配或兼容承诺。
- Sandbox、Browser、Memory 和 Workbench 项目不能绕过 OperationAuthorizationDecision、PolicyDecision、Budget、CapabilityInvocationGateway、NetworkEgressGateway、ArtifactDeliveryGateway、Artifact、PlatformEvent、RuntimeRecording 或其他适用运行事实；适用 Gate 在这些事实形成后再聚合 EvidenceBundle 与 EvidenceManifest。
- Sandbox Engine 与 Sandbox Control Plane 分别评估；支持某个容器、VM 或 microVM 后端不能证明容量调度、租约、租户隔离或远程控制面已经成立。
- 每项互操作规范必须按实际角色通过 Client、Server、Adapter、Importer、Renderer、Payload Mapping 或带作用域的网关角色接入；规范与其 SDK、实现分别锁定和验证，不能用 SDK 版本替代协议版本。
- A2UI 定义声明式 UI 载荷和客户端原生渲染，可通过 A2A、AG-UI、SSE 或 WebSocket 传输；支持其中一种协议不能推导出对另一种协议的兼容性。
