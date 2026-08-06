# Veronica

> A governed execution platform for reliable, long-running AI agents.

Veronica 是一个面向多个 Business Application（正式角色为 `BusinessApplication`）的通用、多租户 Agent 执行与治理平台。它为研究、编码、浏览器操作、文件处理和内容生成等复杂任务提供可治理、可恢复、可观测、可扩展的长任务执行基础设施。

> <em>Veronica 取自《复仇者联盟 2：奥创纪元》中负责装载、投送、补充、维修和约束 Hulkbuster 的支援系统。本项目借用其作为 Agent 装备仓、控制中心和运行保障系统的寓意。Veronica 当前仅作为项目代号；未来公开开源或商业化前，需要单独评估名称及商标可用性。[来源][mcu-veronica]</em>

## 项目定位

Veronica 位于 Business Application 与受治理的能力实现、运行资源及外部服务之间：

```mermaid
flowchart TB
    business["Business Applications"]
    veronica["Veronica<br/>Stable Kernel · Control Plane"]
    providers["Governed Capability Boundaries<br/>Runtime · Sandbox · Model · Tool · Skill Import"]

    business -->|"ExecutionIntent · ExecutionGrant"| veronica
    veronica -->|"Governed · Versioned Capability Ports"| providers
```

它不是单一 Agent、Agent Framework、大模型 SDK、Workflow Engine 或 Sandbox Runtime，也不负责用户、订单、支付等商业事实。

### 核心职责

1. **接入与会话**：以 `ClientApplication` 表达 Business Application 在 Veronica 内的注册调用方与产品入口，以 `Tenant` 作为数据、资源、策略和配额隔离边界，管理同一谱系下的 `Principal`、`Conversation`、`ConversationBranch`、`ConversationTurn`、`ConversationMessage`、`Workspace` 和 `WorkspaceRevision`。
2. **任务与编排**：通过 `WorkOrder`、`WorkflowRun`、`AgentRun`、`ExecutionStatusRevision`、`CapabilityInvocation` 和 `InvocationAttempt` 驱动长任务。
3. **执行治理**：管理 `BudgetEnvelopeRevision`、追加式 `BudgetLedgerEntry`、`PolicyRevision`、`PolicyDecision`、`ApprovalRequest`、`ApprovalDecision`、`ApprovalGrant`、AgentRun 树、`WorkOrderControlCommand`、`AgentRunSubtreeControlCommand` 和 `SystemSafetyInterventionDecision`。
4. **能力装载**：解析并锁定 AgentRuntime、ModelInvocation、ToolInvocation、SkillImport 和 SandboxLifecycle 五个 Port family 的精确 `CapabilityPortProfileRef`、`ProviderBindingRevision` 与 `ProviderBindingProfilePairSetRevision`；通过 `CapabilityScopeRef`、`CapabilityExposurePolicyRevision` 和 `ExecutionCapabilitySetRevision` 隔离不同 ClientApplication、Tenant 与 Principal 的可见能力。Package、Binding 与 Skill 必须先进入受治理的 `registered` 状态；测试或正式准入、安装、启用、配置 active、激活与单次授权仍分别决定，package 级结论不能隐式覆盖未验证的 Binding/Profile。MCP Client/Server 互操作与 `SkillPackageRevision`、`SkillInstallationRequest`、`SkillInstallationDecision`、`InstalledSkill`、`SkillActivationDecision` 构成的内容生命周期分别治理。
5. **运行保障**：通过幂等、`FencingToken`、`WorkerLease`、`TransactionalOutboxEntry`、追加式发布/处理尝试与回执、资源生命周期决定、`ReconciliationRecord` 和 `RecoveryResumeDecision` 处理故障与未知结果。
6. **结果交付**：以 `PlatformEvent`、`Artifact`、`TechnicalUsageEntry`、`UsageSettlementScopeClosureDecision`、`UsageFinalizationDecision` 和 `RuntimeRecording` 支撑交互、审计与交付。

## 架构原则

### 平台契约与治理语义保持框架中立

Veronica 可以在 AgentRuntime 或 Module 内部依赖并复用成熟框架，但平台的稳定契约、权威事实和治理语义由自身 Blueprint 与 Contract 定义。第三方 RuntimeSession、Thread ID、ProviderCheckpointHandle、动态 Tool 列表和 Provider Event 必须先归一化为受治理引用、快照或事件，不能直接成为平台事实。外部能力先以精确 `CapabilityPortProfileRef` 作为 PublicExtensionPortCandidate 通过真实差异验证，由 ExtensionPortQualificationDecision 形成不可外部消费的 QualifiedExtensionPortCandidate；只有 KernelFreezeDecision 能将该精确候选激活为 PublicExtensionPort 并形成兼容承诺。

### 受治理的生态互操作

Kernel v1 通过协议中立的 Protocol/SDK Revision、Role Binding、Payload Mapping 和 Transport Binding 治理 [MCP](https://github.com/modelcontextprotocol/modelcontextprotocol) 与 [Agent Skills](https://github.com/agentskills/agentskills)，并保持 MCP Client、MCP Server 与 Skill Importer 的角色边界。它们不能绕过平台授权、PolicyDecision、Budget、PlatformEvent、RuntimeRecording 和不可变运行事实边界；适用 Gate 再将这些事实聚合为 EvidenceBundle 与 EvidenceManifest。

[A2A](https://github.com/a2aproject/A2A)、[ACP](https://github.com/agentclientprotocol/agent-client-protocol)、[AG-UI](https://github.com/ag-ui-protocol/ag-ui) 和 [A2UI](https://a2ui.org/) 是 Kernel Freeze 后按场景引入的候选协议。每项都需要独立定义 Module Blueprint、Module Contract、Conformance 与 Module 边界，不能改写已冻结 KernelBaselineRevision，也不因平台已有互操作基元而自动获得兼容承诺；需要新增 PublicExtensionPort 时进入下一 Kernel Revision 的 Extension/Freeze 流程。

### 可靠执行

平台以至少一次投递、幂等、`FencingToken`、事务 Outbox 与 Inbox、未知结果对账和不可变证据为可靠性基础，不宣称全局 Exactly-once。

## 数据与基础设施边界

- `BusinessApplication` 拥有用户、组织、产品、订单、支付、Entitlement 和商业结算，并签发 `ExecutionIntent` 与 `ExecutionGrant`。
- Veronica 拥有的核心事实包括 `ClientApplication`、`Tenant`、`Principal`、`Conversation`、`WorkspaceRevision`、`ExecutionIntentSnapshot`、`ExecutionGrantSnapshot`、`ExecutionGrantStatusSnapshot`、`WorkOrderAdmissionRequest`、`WorkOrderAdmissionDecision`、`WorkOrder`、`WorkflowRun`、`AgentRun`、Capability Grant 收缩链、`WorkOrderExecutionManifest`、`CapabilityInvocation`、`InvocationAttempt`、`RecoveryCheckpoint`、`RecoveryResumeDecision`、`PlatformEvent`、`Artifact`、`ArtifactRevision`、`TechnicalUsageSourceRef`、`TechnicalUsageEntry`、`UsageSettlementScope`、`ProviderBindingRevision`、`ProviderResolutionDecision`、`ProviderInstance`、`ProviderLease`、`SandboxAllocation` 和 `AuditRecord`；Conversation、History、Workspace、Artifact、事件、缓存、队列、Recording 与审计都必须保持同一 ClientApplication/Tenant 谱系隔离。完整规范清单以 [TERMINOLOGY.md](docs/TERMINOLOGY.md) 和后续 Blueprint 为准。
- `ProviderInstance` 与 `ExternalProviderService` 只拥有各自实现内部的 `RuntimeSession`、`ProviderCheckpointHandle`、`ProviderCursor`、VM ID、Container ID、File ID 等私有运行状态；Veronica 只保存受治理的 `ProviderCheckpointRef` 信封，这些私有状态不能决定 Veronica 的授权、`ExecutionStatusRevision`、正式 Artifact 或 TechnicalUsageEntry。

BusinessApplication 通过版本化 `ExecutionIntent` 与 `ExecutionGrant` 表达任务和商业授权；Veronica 固化 `ExecutionIntentSnapshot` 与 `ExecutionGrantSnapshot`，作出 `WorkOrderAdmissionDecision`。`UsageSettlementScopeClosureDecision` 只有在派发、调用结果和晚到用量全部收敛后才能关闭范围；随后 `UsageFinalizationDecision` 才能基于全部 `TechnicalUsageEntry` 及其追加式更正、冲销引用闭包产生 `SettlementEvidence`，或产生互斥的 `NoUsageAttestation`。Veronica 不能自行改变商业 Entitlement。

目标基础设施分为 Authoritative Store、Durable Workflow、Object Storage，以及非权威 Cache、Presence 和 Wakeup；Durable Workflow 私有的 WorkflowHistory 不替代平台 WorkflowRun。PostgreSQL、Temporal、对象存储实现与 Redis 是 Kernel v1 候选，而不是由 README 直接完成的技术选型；采用结论必须进入 Architecture Decision Record 并通过依赖准入。

## 技术基础与设计参考

### 候选技术基础

[LangChain](https://github.com/langchain-ai/langchain)、[LangGraph](https://github.com/langchain-ai/langgraph)、[Deep Agents](https://github.com/langchain-ai/deepagents)、[OpenAI Agents SDK](https://github.com/openai/openai-agents-python)、[Microsoft Agent Framework](https://github.com/microsoft/agent-framework)、[Google ADK](https://github.com/google/adk-python)、[Mastra](https://github.com/mastra-ai/mastra)、[LlamaIndex](https://github.com/run-llama/llama_index) 和 [CrewAI](https://github.com/crewAIInc/crewAI) 是待评估的候选技术基础，覆盖 Agent Runtime、编排、工具调用、RAG 和多 Agent 协作；列入清单不表示已经选型或达到生产准入要求。

Veronica 优先复用适用且成熟的通用能力，但仍由自身 Contract 定义平台治理语义。具体选型必须遵守 Blueprint 边界并锁定精确依赖版本，框架 API 和私有对象不得成为 ApplicationFacingContract、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 或 PublicExtensionPort。项目级规范名称见 [TERMINOLOGY.md](docs/TERMINOLOGY.md)。

### 参考项目

- **Agent 与产品**：[OpenAI Codex](https://github.com/openai/codex)、[OpenCode](https://github.com/anomalyco/opencode)、[Pi](https://github.com/earendil-works/pi)、[DeerFlow](https://github.com/bytedance/deer-flow)、[Dify](https://github.com/langgenius/dify)、[OpenHands](https://github.com/OpenHands/OpenHands)、[Grok Build](https://github.com/xai-org/grok-build)、[Magentic-UI](https://github.com/microsoft/magentic-ui)、[Open Deep Research](https://github.com/langchain-ai/open_deep_research)、[OpenManus](https://github.com/FoundationAgents/OpenManus)、[AgenticSeek](https://github.com/Fosowl/agenticSeek) 和 [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT)。
- **专项能力与工程体验**：[browser-use](https://github.com/browser-use/browser-use)、[Letta Code](https://github.com/letta-ai/letta-code) 和 [LLM Space](https://github.com/deer-flow/llm-space)。
- **Sandbox 与执行基础设施**：[Quicksand](https://github.com/microsoft/quicksand)、[agent-infra/sandbox](https://github.com/agent-infra/sandbox)、[BoxLite](https://github.com/boxlite-ai/boxlite)、[E2B](https://github.com/e2b-dev/infra) 和 [Daytona](https://github.com/daytonaio/daytona)。

这些项目只用于研究产品架构、能力设计、执行模式和交互体验，不自动成为 Veronica 的依赖、兼容目标或平台事实源。完整分类与采用边界见 [REFERENCES.md](docs/REFERENCES.md)。

[mcu-veronica]: https://marvelcinematicuniverse.fandom.com/wiki/Veronica "Veronica | Marvel Cinematic Universe Wiki"
