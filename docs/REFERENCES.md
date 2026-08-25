# 技术基础与参考项目

> 最后核对：2026-08-25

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
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) | Cordis service/context、typed event、scoped reversible effect、Profile/bundle composition、Capability seam 与 CLI/Web 产品体验；只作非权威调研输入 |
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

### DeepSeek Harness 与 Cordis 设计评估

本节只记录从 DeepSeek Harness 当前公开
[Architecture](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/architecture.md)、
[Cordis Primer](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/cordis-primer.md)、
[Scope subsystem](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/scope.md) 与
[Capability seams](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/capability-seams.md)
观察到的设计问题。它不是 Veronica Blueprint input、技术选型、依赖准入、兼容承诺或成熟度依据；后续若要改变
Veronica 架构，必须由新的 indexed Blueprint successor 独立比较候选方案、自定义方案和 accepted upstream
constraints。

| Cordis 机制 | 对 Veronica 的候选启发 | 必须保持的 Veronica 边界 |
|---|---|---|
| stable context service key 与显式 `inject` dependency | 在未来 Runtime Composition 层以 exact Capability Port/Profile 和 Provider Binding 组合可替换实现，并对缺失依赖 fail closed | service presence、load order 或成功注入不产生 scope、eligibility、authorization、trust 或 maturity |
| typed event 与 `emit`/`waterfall`/`parallel`/`serial` dispatch mode | 未来 Contract 可显式约束 observer、interceptor、ordered decision contribution 的顺序、等待、短路、错误和取消语义 | live hook 不得成为 authoritative fact writer；不得通过 waterfall listener 扩大或替代当前 final authorization |
| reversible effect 与 disposer | 注册 Tool、Prompt section、Adapter、Provider、listener 或 background work 时形成可撤销 effect，并由所属运行 Scope 统一回收 | unload 必须幂等、可等待并达到 quiescent；删除 registry entry 不能证明外部副作用、Lease、Credential 或资源已收敛 |
| per-agent scoped registration | 研究 global registration 与 exact AgentRun/ExecutionContext overlay 的确定性可见性、shadowing 和 exact undo | 进程内 opaque ScopeKey 只能是 Adapter 私有身份；持久事实继续使用 canonical Veronica identity、lineage、revision 和 scope reference |
| Profile/bundle ordered composition 与 effective-config inspection | 未来可提供脱敏、确定性的 Effective Runtime Composition projection，说明 exact revision、来源层、替换原因和最终 Binding | mutable local patch 不得静默改变 accepted authority、Credential、policy 或授权；override 必须有 provenance、允许字段、冲突检测和 fail-closed 规则 |
| Service Definition + Provider + Consumer capability seam | 可作为 Capability 完整性检查：稳定定义、可替换 Provider、受治理 Consumer 缺一不可 | 三者齐备不等于已安装、已激活、可解析、可派发、已授权、已准入或已达成熟度 |
| shared execution world | 研究把 filesystem、subprocess、shell、PTY、LSP、Workspace 与 Sandbox 绑定到同一 exact execution world/generation | 组合仍须消费 current authorization、data handling、Lease 与 fencing；禁止远程 filesystem 与未受同一边界约束的本地 process 撕裂 |
| model-visible state reconstructable from durable session log | 强化模型实际消费内容必须可追溯到 exact、immutable、provenance-bound Context source cut | 不要求无条件持久化原始敏感内容；原文、受保护引用、Digest 或脱敏投影由分类、访问、保留、删除与 export policy 决定 |

#### 当前 Veronica 处置

以下处置只解释 current selected accepted r24 已有边界和当前 Repository 计划，不把 Cordis 文档变成 r24
input，也不修改任何 accepted bytes。精确语义仍只来自 r24 的
[Agent execution/context](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)、
[Capability/Provider](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)
与 [Control-plane reliability](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)。

| 关注项 | r24 当前处置 | 当前资产与后继动作 |
|---|---|---|
| service key 与 dependency activation | Capability Port/Profile、scope、checkpoint 和 Provider Binding 已覆盖稳定语义边界；具体 DI container、service key 与 boot ordering 没有成为平台事实 | 当前没有 Application Runtime 可改；后继 Application 可比较成熟 composition/DI 方案并保持 Adapter 私有，无需仅为该机制修订 r24 |
| durable event 与 live hook | authoritative fact 与 immutable `PlatformEvent` projection 已严格分离；live interceptor 的 dispatch mode 尚未成为 Blueprint/Contract | 当前 TF00 不实现 Agent hook；后继 Contract/Application 只有在 hook 影响受治理操作时才需固定 ordering、short-circuit、error 和 cancellation，且不得改变唯一 fact writer |
| reversible effect 与 quiescent disposal | BP04 已覆盖 Worker、Runtime、Sandbox、Provider session 和外部资源的 activation/drain/revoke/release/cleanup/destroy/recovery；进程内 Tool/listener/Prompt registration 没有独立规范生命周期 | 当前生产实现不存在，无代码迁移；BP05 先判定该问题是实现私有、post-freeze Module lifecycle，还是 accepted Kernel obligation 的真实缺口，最后一种必须返回 BP02/BP04 successor |
| per-agent scoped registry overlay | `CapabilityScopeRef`、AgentRun/ExecutionContext lineage 与 non-grant boundary 已覆盖 canonical scope；global-plus-overlay、shadowing 与 opaque `ScopeKey` 是未选实现机制 | 不新增第二套持久 Scope identity；Application 可以采用 scoped registry，但必须从 canonical refs 投影并对 stale/cross-lineage input fail closed |
| effective composition projection | exact Profile/Binding/configuration references、配置轮换和 operability 已有边界；面向运维的 effective composition view 尚未定义 | 后继 Application/operability 设计可增加脱敏 projection；若它参与 authorization、admission 或 recovery，则必须先由适用 Blueprint owner 明确 writer/currentness，而不是从本地 patch 推断 |
| Definition + Provider + Consumer seam | Port/Profile、Provider definition/external-service/binding 已部分覆盖；完整 Tool、Model、offering/routing、Provider instance/activation 与 formal Module governance 明确 deferred | 不因 Cordis 补写 r24；只有进入 accepted target 或 Kernel obligation 的 surface 才在独立 successor/Contract 中补齐 Consumer、activation 与 qualification |
| coherent execution world | Workspace source cut、Sandbox/resource lifecycle、filesystem/network/Credential scope、generation/Lease/fencing 与 T6 veto property 已覆盖所需安全性质；未规定名为 `ExecutionWorld` 的 canonical object | TF00 按既有 T6 验证性质，不选择 Cordis 抽象；只有候选实现无法在不提升私有对象的情况下满足 T6，才由 TF00 fail 路由到精确上游 owner |
| model-visible reconstruction | BP01 已要求 exact immutable Context source cut、provenance、representation 与每次 side-effect dispatch 重验；BP03R2 已约束分类、访问、保留、删除和 export | 不采用“原始模型输入全部永久写 Session Log”；未来 Contract 编码 provenance-bound context admission/reconstruction，并按数据治理选择原文、保护引用、Digest 或脱敏投影 |

当前仓库没有 Contract、Application、Module 或生产 Runtime 实现；`feasibility/tf00/**` 只是受限、非权威的
技术可行性 Harness。因此本次评估不要求修改现有 Python/PostgreSQL/Temporal feasibility 代码，也不把 Cordis
加入依赖。当前唯一计划调整是在 BP05 readiness 增加 runtime-composition completeness disposition；TF00
F3B2-F7 的既有候选验证顺序保持不变。

Cordis 的“所有组件均可作为 peer plugin、没有 privileged core”不直接适用于 Veronica。Agent Loop、Model
Adapter、Tool、Sandbox backend、UI 与 telemetry 可以作为可替换实现；canonical identity、authoritative fact、
final authorization、admission、Lease/fencing、data handling、audit 和 failure convergence 必须继续由 accepted
Blueprint 分配的稳定 authority owner 决定，不能降为普通插件间的注册顺序或短路结果。

后继 Blueprint/readiness 若消费本评估，至少应分别回答以下问题，不能以“采用 Cordis”合并跳过：

1. Runtime Composition 是否需要独立于 authoritative control plane 的规范边界，哪些对象只允许为 Adapter 私有。
2. Scoped registration 的 identity、visibility、lifetime ownership、quiescent disposal、error/cancellation 和 crash recovery 如何闭合。
3. Authoritative fact、immutable append-only projection、durable context-admission record 与 ephemeral runtime hook 如何分类，谁是唯一 writer。
4. Effective composition 如何绑定 exact Profile/Port/Provider/Binding revision、来源和 override provenance，同时排除 secret 泄露和本地漂移。
5. Execution world 如何让 Workspace、Sandbox、filesystem 与 process capability 共享同一 scope、generation、Lease 和 fencing boundary。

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
