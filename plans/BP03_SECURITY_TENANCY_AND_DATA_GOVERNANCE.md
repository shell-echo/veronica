# BP03 Business 边界、安全、多租户与数据治理

## 状态

`planned`。BP02 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

建立跨 BusinessApplication、ControlPlane、AgentRuntime、Sandbox、ProviderInstance 与 ExternalProviderService 的可验证信任和数据边界。

## Scope

- 定义 ExecutionIntent、ExecutionIntentSnapshot、ExecutionGrant、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、WorkOrderAdmissionRequest、WorkOrderAdmissionDecision、撤销和幂等边界；Intent/Grant 发行者必须等于 ClientApplication 绑定的唯一 BusinessApplication，ClientApplication、Tenant 与 Principal 必须属于同一完整谱系。
- 区分商业 Entitlement 与结算、平台 Budget 与 TechnicalUsageEntry，定义 PlatformTechnicalOperationRevision、PlatformTechnicalOperationOccurrence、TechnicalUsageSourceRef、TechnicalUsageAdjustmentRequest、TechnicalUsageAdjustmentDecision、UsageSettlementScope、UsageSettlementScopeClosureDecision、UsageFinalizationDecision、SettlementEvidence、NoUsageAttestation 和重放语义；original、correction、reversal Entry 绑定同一 Scope、来源、计量维度与单位，更正或冲销只追加严格向后、无环引用的新 Entry，按锁定算法确定求和。
- 消费 BP00 唯一定义的 CapabilityScopeRef 基础谱系/字段矩阵和 ClientApplicationServicePrincipal，并消费 BP02 唯一定义的 CapabilityExposurePolicyRevision、CapabilityExposurePolicyBindingSetRevision 与作用域安装/启用/激活生命周期，定义 `BusinessApplication -> ClientApplication -> Tenant -> Principal` 复合谱系、服务身份和操作身份传播，以及这些事实的安全、数据与隔离谓词；client_application scope 必须省略 Tenant，tenant/principal scope 必须绑定同谱系 Tenant。不同 BusinessApplication、Tenant 与 Principal 的 MCP、Tool、Skill 可见性、私有导入、共享和撤销必须逐级收缩，不重复定义能力作用域生命周期。
- 区分 WorkOrderControlCommand、ApprovalRequest、ApprovalDecision、ApprovalGrant 与由 Veronica 内部安全控制权威签发、仅能缩减的 SystemSafetyInterventionDecision。
- 定义 ApprovalGrant 有限次数消费的并发协议：由 BP03 ADR 与并发 Fixture 明确允许路径是否以及何时形成 Grant、成功状态 producer、谁执行 A，以及 ApprovalDecision、ApprovalGrant、预留/提交或等价消费事实的事务边界；把 Grant 资格、消费请求、幂等身份、expected-current 水位、拒绝、失败释放和对账分开，保证同一剩余次数不能被并发操作重复消费。是否采用预留模型由 Blueprint ADR 决定，不能只靠可变 `used_count` 或审计日志推断。
- 定义 WorkOrderCapabilityGrant、AgentRunCapabilityGrant 到 OperationAuthorizationDecision、CredentialGrant 的继续收缩，以及撤销、泄漏和审计边界。Secret 材料、Credential 身份/版本、Credential/Secret Ref 信封和短时 CredentialGrant 必须分层：平台事实只保存受治理 Ref、版本和来源证明，不复制明文 Secret；ProviderConfigurationRevision、OperationAuthorizationDecision 和 CredentialGrant 的 scope、用途与有效期必须闭合。
- 定义数据库、队列、Cache、Object Storage、Conversation、ConversationHistoryRevision、Workspace、Sandbox、PlatformEvent、RuntimeRecording、EvidenceBundle、日志和运维访问的 Tenant 隔离。
- 定义 Prompt、模型输出、Tool 结果、SkillPackageRevision、Artifact 和外部内容等不可信输入，以及数据分级、来源、加密、脱敏、保留、删除、导出和区域策略。Blueprint 必须区分为保持审计与状态可解释性而追加保留的事实 identity、Decision、Revision/Digest、删除授权与最小审计元数据，和可以按策略物理删除或通过密钥销毁实现加密擦除的 Payload、Blob、Object、敏感字段及其副本；删除必须覆盖主存储、Object Storage、Cache、索引、队列、备份和派生副本的适用范围，并形成不泄漏原内容的删除证明、失败/部分完成结果与对账路径。
- 作为安全与数据治理 Blueprint 唯一所有者定义候选 ArtifactRevision 接收时的扫描谓词、数据策略与 ArtifactScanDecision，以及 RuntimeRecording 和 EvidenceBundle 的敏感内容策略；ArtifactPromotionRequest、ArtifactDeliveryEligibilityDecision 和核心状态转换由 BP02 唯一拥有，BP03 的安全决定只作为其前置输入。
- 现有计划已经包含 ArtifactDeliveryEligibilityDecision=`deleted`、保留和删除策略，因此本切片不得声称 Veronica “完全没有删除设计”；需要补齐的是逻辑删除资格、内容物理删除/加密擦除、不可变元数据保留和删除证明之间的边界。

## Non-goals

- 不选择 IAM、Policy Engine、KMS、Secret Store 或加密实现。
- 不实现 RLS、CredentialGrant 发放边界、扫描器、审计管道或商业结算系统。
- 不创建 Contract、Application 或模块实现。

## 权威输入与就绪绑定

- Repository ProjectControl 必须消费状态为 `accepted` 的 BP00-BP02 计划和精确 BP02 Git 交付 Commit：`PENDING_BP02_ACCEPTED_GIT_COMMIT`。
- Blueprint 内容必须消费精确累计 BlueprintRevision identity + canonical Digest：`PENDING_BP02_CUMULATIVE_BLUEPRINT_REVISION_IDENTITY_AND_CANONICAL_DIGEST`，以及本切片实际依赖的精确 ADR Decision Revision + canonical Digest：`PENDING_BP02_ADR_DECISION_REVISIONS_AND_CANONICAL_DIGESTS`。任一占位符存在时保持 `planned`；不得用 Git Commit 替代 Blueprint 或 ADR identity。

## 阶段与成熟度

只产生安全与数据治理 Blueprint Candidate，不形成隔离、安全认证、合规或生产批准结论。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：`spec/blueprint/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。继续使用唯一 `README.md` 入口，不创建 `START_HERE.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 以两个 BusinessApplication、各自绑定的 ClientApplication、Tenant 与 Principal、独立 Conversation/ConversationHistoryRevision、一个 Principal 私有 Skill、一个租户自带 MCP Server 和一个被撤销 ExecutionGrant 追踪准入、能力解析、执行、控制、TechnicalUsageEntry、Artifact、RuntimeRecording 和 UsageSettlementScope 边界；Fixture 必须显式拒绝任一 BusinessApplication 为另一个 ClientApplication 签发的 Intent/Grant，以及跨 ClientApplication、跨 Tenant 和跨 Principal 的组合输入，并拒绝跨 ClientApplication/Tenant 的 ExecutionOriginRef、ExecutionResultRef、历史上下文与恢复输入。
- 分别检查作用域谱系与操作主体矩阵。CapabilityScopeRef、PlatformEvent、AuditRecord、TransactionalOutboxEntry 与 CredentialGrant 的四分支 scope lineage matrix 固定为：platform 省略 Business 谱系，client_application 只绑定 ClientApplication 并省略 Tenant/Principal，tenant 绑定同谱系 ClientApplication/Tenant 并省略 Principal，principal 绑定完整谱系；platform 是所有合法谱系的根，向下转换仍只可收缩。OperationActorRef 与 OperationAuthorizationContextRef 的 actor matrix 固定为：platform 使用获授权 platform_service，client_application 使用匹配 ClientApplicationServicePrincipal 或具有显式管理授权的 platform_service 并省略 Tenant，tenant/principal 的普通 Business 操作使用同谱系 tenant_principal。ClientApplicationServicePrincipal 只能管理同一 ClientApplication 共享层，不能伪造 Tenant 或获得任一 Tenant 内权限；双填、漏填、跨谱系和使用任意 Tenant 代填 client_application scope 的 Fixture 必须拒绝。
- 检查 WorkOrderControlCommand 由 Principal 发出并绑定 ControlAuthority、OperationAuthorizationDecision、当前 ExecutionGrantStatusSnapshot 与 CAS/command sequence；Grant 非 active 时不能继续或恢复。检查其与 SystemSafetyInterventionDecision 权威互斥，后者只能缩减能力。
- 检查 ApprovalRequest 与 ApprovalDecision 绑定被批准操作的 payload Digest 和 OperationTargetRef；ADR/Fixture 必须决定允许路径是否以及何时形成 ApprovalGrant、成功状态 producer、A 的执行者及其与并发消费事实的事务边界，根术语不得替代该决定；可复用时 ApprovalGrant 才包含有效期和使用次数。ModuleInstallationRequest/Decision、ModuleEnablementRequest/Decision、ProviderBindingActivationRequest/Decision、SkillInstallationRequest/Decision 与 SkillActivationRequest/Decision 均沿用同一 Request 的 OperationActorRef、payload Digest、OperationTargetRef 与幂等身份，Decision 绑定对该精确 Request 作出的 OperationAuthorizationDecision 及适用的 sequence/CAS；CredentialGrant 通过 OperationAuthorizationContextRef 绑定 WorkOrder 或精确非 WorkOrder Request，不伪造 AgentRun，也不暴露平台主凭据。
- 检查 ApprovalGrant 并发 Fixture 覆盖：最后一次额度的两个并发消费者、相同幂等身份重试、不同 payload 冲突、授权后操作失败、超时未知结果、预留泄漏、Grant 撤销/过期与消费竞态；任何结果都不能双花次数，也不能只凭 AuditRecord 修正权威消费状态。
- 检查 Secret 材料、Credential identity/version、Credential/Secret Ref 和 CredentialGrant 的字段与作用域互斥；Ref 不含明文或可直接使用的长期材料，Grant 不脱离精确授权上下文、用途、有效期和次数，配置缓存/去重不能扩大谱系。
- 检查每类持久化和调试输出都有隔离、脱敏、保留和删除策略，并形成数据删除矩阵：不可变事实元数据保留项、可物理删除/加密擦除内容、执行主体、授权、目标存储与副本、完成证明、失败/部分完成状态、重试/对账、备份到期与恢复后再删除。Artifact 已有 `deleted` 资格状态不能替代字节删除证明，删除证明也不能改写历史 Decision 或伪造内容仍可读取。
- 检查拒绝与接受路径、晚到 ProviderUsageObservation、`DispatchDisposition=possibly_dispatched`、`CapabilityInvocationOutcome=pending|unknown`、`PlatformTechnicalOperationOutcome=pending|unknown` 与等待窗口结束前，UsageSettlementScopeClosureDecision 只能保持 `closure_deferred`；只有唯一最新 `closed` 决定允许经最终授权的 UsageFinalizationDecision 签发 SettlementEvidence 或 NoUsageAttestation。关闭后的晚到用量、获授权调整或 `usage_unresolved` 必须先形成 `reopened` 决定，再以更高水位重新关闭和最终结算；既有决定与证据保持不可变。
- 检查同一 ProviderUsageObservation 或 PlatformTechnicalOperationOccurrence 只幂等归一化一次；外部能力来源 Entry 绑定 ProviderBindingRevision，original 还绑定该观测；平台内部来源绑定精确 Occurrence 并省略 Provider 字段。Occurrence 绑定具名 PlatformTechnicalOperationRevision、OperationActorRef、最终操作授权和 UsageSettlementScope，派发知识与结果分别由后继 DispatchDisposition 和 PlatformTechnicalOperationOutcome 追加；未决结果只由 ReconciliationRecord 支撑唯一后继 Outcome，Occurrence 不反向引用它。只有唯一最新 succeeded/failed/cancelled Outcome 且其他 closure 条件满足时才可关闭 Scope。correction/reversal Entry 绑定 TechnicalUsageAdjustmentDecision 而不伪造 Provider 观测。所有调整保持同一 UsageSettlementScope、TechnicalUsageSourceRef、计量维度与单位，引用按 sequence 严格向后且无环，reversal 不超过尚未冲销贡献；SettlementEvidence 按锁定稳定顺序和有符号求和算法覆盖全部 Entry 闭包。
- 检查 CapabilityExposurePolicyBindingSetRevision 在 platform、ClientApplication、Tenant 与可选 Principal 层只取当前有效策略的交集；私有 SkillPackageRevision、InstalledSkill、ProviderConfigurationRevision、ExternalProviderServiceRef、Credential、ToolOfferingSnapshot 和 ExecutionCapabilitySetRevision 不因缓存、去重、发现或共享跨 CapabilityScopeRef 泄漏。ProviderResolutionDecision 与 CapabilityInvocation 必须绑定同一作用域、当前策略链、精确 CapabilityPortProfileRef 和最终 OperationAuthorizationDecision。
- 检查 ArtifactScanDecision 只提供安全与数据策略结果，不与 BP02 的 ArtifactDeliveryEligibilityDecision 或 Artifact 核心状态机形成双重权威；后续安全发现、保留期结束和删除会形成新的 Eligibility Decision 并立即阻止交付。
- 确认 Business Application 与 Veronica 不重复拥有商业或技术事实。

## 证据

交付后记录精确 Git 交付 Commit、累计 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、信任区图、权限与控制矩阵、Tenant 数据路径和删除矩阵、验证命令与结果、独立安全审查、偏差和剩余风险。审查存在阻塞发现时状态保持 `blocked`，不得标记 `accepted`。

## 停止条件

- 上游绑定未验收或漂移。
- 任一商业授权、终态、TechnicalUsageEntry、结算或安全控制存在双重权威。
- WorkOrderAdmissionRequest 接受了与 ClientApplication 所属 BusinessApplication 不匹配的 Intent/Grant 发行者，或 ClientApplication、Tenant、Principal 谱系可交叉拼接。
- Conversation、ConversationHistoryRevision、ExecutionOriginRef 或 ExecutionResultRef 可以跨 ClientApplication/Tenant 谱系被读取、写回、执行或恢复。
- TechnicalUsageEntry 无法按来源类别追溯 Provider 观测或精确 PlatformTechnicalOperationOccurrence，平台内部操作被迫伪造 ProviderBindingRevision，必须让 Occurrence 反向引用尚未形成的 ReconciliationRecord，或必须原地覆盖账本项才能更正用量。
- UsageSettlementScope 可以绕过覆盖全部派发、结果、对账与等待窗口的 UsageSettlementScopeClosureDecision 直接最终结算。
- correction/reversal 必须伪造 ProviderUsageObservation，缺少 TechnicalUsageAdjustmentDecision，或净额算法允许跨 Scope、跨计量维度、循环引用或超额冲销。
- BP03 必须直接改变 Artifact 核心状态而不能通过 ArtifactScanDecision 作为 BP02 状态机输入。
- Tenant 隔离只能依赖入口过滤，无法贯穿异步和持久化路径。
- 长期 Credential 必须直接暴露给模型、Module 或 Sandbox 才能工作。
- Secret 材料、Credential identity/version、Credential/Secret Ref 和 CredentialGrant 无法分层，受治理 Ref 必须携带可直接使用的长期明文，或 Ref/Grant 的作用域能在缓存、配置和授权路径中扩大。
- ApprovalGrant 的有限次数可以被并发双花，允许路径 producer、A 执行者和 Decision/Grant/消费事务边界无法由 ADR 与 Fixture 决定，操作失败/未知结果后只能覆盖 `used_count` 或审计记录修正，或撤销/过期与消费无法通过原子状态和对账收敛。
- 数据删除只能二选一地删除全部不可变事实/Decision/audit 元数据或永久保留所有 Payload、Blob、Object；逻辑 `deleted` 状态可以伪装为物理删除证明，或主存储、Object Storage、Cache、索引、队列、备份和派生副本没有范围与失败收敛规则。
- Business 用户的私有 Skill 或 MCP 配置无法限定 CapabilityScopeRef，或必须扩大到其他 ClientApplication、Tenant 或 Principal 才能被发现和执行。
- 完整追溯只能通过无条件保存敏感 Prompt 或 RuntimeRecording 实现。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若 BP03 已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 法规、区域和客户策略可能要求额外 SecurityProfile，不能由 Kernel v1 默认推导。
- 部分 Provider 不支持细粒度 CredentialGrant 或删除证明，需要受治理 Adapter、CapabilityInvocationGateway 或 ArtifactDeliveryGateway 补偿，否则拒绝准入。
- Artifact 扫描和正式发布可能需要独立场景 Contract。
