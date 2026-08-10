# BP03 Business 边界、安全、多租户与数据治理

## 状态

`planned`。等待 BP02 `accepted` 及其 accepted 累计 BlueprintRevision/适用 ADR identities 与 canonical Digests。

## 目标

建立跨 BusinessApplication、Control Plane、AgentRuntime、Sandbox、ProviderInstance 与 ExternalProviderService 的可验证信任、授权、用量和数据边界。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted BP00-BP02 累计 BlueprintRevision及适用 ADR；消费 BP00 scope/actor 基础、BP01 执行/控制、BP02 capability 生命周期与 Artifact 核心状态。
- BP03 是安全、数据、Credential、用量结算和 Artifact scan 谓词 owner，不重复定义 BP02 capability/Artifact 生命周期。

## Scope

- 定义 ExecutionIntent/Grant、Snapshot、Status Snapshot 与 WorkOrderAdmission Request/Decision 的签发、撤销和幂等边界；发行者必须是 ClientApplication 绑定的唯一 BusinessApplication，ClientApplication/Tenant/Principal 谱系不可拼接。
- 定义 `BusinessApplication -> ClientApplication -> Tenant -> Principal` 复合谱系、ClientApplicationServicePrincipal 和 OperationActorRef 传播。platform、client_application、tenant、principal scope 使用互斥字段；向下转换只收缩。共享层 service principal 不能伪造 Tenant 权限。
- 区分商业 Entitlement/结算、平台 Budget 与 TechnicalUsageEntry。定义 PlatformTechnicalOperation Revision/Occurrence/Outcome、TechnicalUsageSourceRef/Adjustment、UsageSettlementScope Closure/Reopen、UsageFinalization、SettlementEvidence/NoUsageAttestation；original/correction/reversal 追加、同 Scope/来源/单位、严格向后无环，不能原地覆盖。
- 区分 WorkOrderControlCommand、Approval Request/Decision/Grant 与只允许缩减的 SystemSafetyInterventionDecision。WorkOrder 控制绑定当前 Grant Status、ControlAuthority、最终授权和 sequence。
- 对有限次数 ApprovalGrant 形成 ADR/并发 Fixture：允许路径何时形成 Grant、成功 producer、谁执行 A、Decision/Grant/预留或消费事实的原子/跨事务关系；资格、请求、幂等、expected-current、失败释放和对账分开，不能依赖可变 `used_count` 或 AuditRecord 修正。
- 定义 WorkOrderCapabilityGrant -> AgentRunCapabilityGrant -> OperationAuthorizationDecision -> CredentialGrant 的继续收缩。Secret 材料、Credential identity/version、Credential/Secret Ref 和短时 Grant 分层；平台只保存受治理 Ref/版本/来源证明，不复制长期明文，scope、用途、有效期和次数必须闭合。
- 定义数据库、队列、Cache、Object Storage、Conversation/History、Workspace、Sandbox、PlatformEvent、RuntimeRecording、EvidenceBundle、日志和运维访问的 Tenant 隔离与敏感内容策略。
- 定义 Prompt、模型输出、Tool 结果、SkillPackageRevision、Artifact、外部内容的数据分级、来源、加密、脱敏、区域、保留、删除与导出。区分必须追加保留的事实 identity/Decision/Revision/Digest/最小审计元数据，与可物理删除或密钥销毁的 Payload/Blob/Object/敏感字段及副本。
- 删除矩阵覆盖主存储、Object Storage、Cache、索引、队列、备份和派生副本，记录授权、完成证明、失败/部分完成、重试/对账及恢复后再删除；逻辑 `deleted` 不冒充字节删除，删除证明不改写历史 Decision。
- 作为安全/数据 owner 定义 ArtifactScanDecision；BP02 的 Promotion/Delivery Eligibility 核心状态只消费该决定。后续安全发现、保留期结束或删除形成新的 BP02 eligibility 后继，不产生双重权威。

## Non-goals

- 不选择 IAM、Policy Engine、KMS、Secret Store 或加密实现，不实现 RLS、扫描器、审计管道或商业结算系统。
- 不重复定义 BP02 capability scope/lifecycle 或 Artifact 状态，不创建 Contract、Application 或 Module 实现。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Blueprint：`spec/blueprint/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

- 双 BusinessApplication Fixture 覆盖独立 ClientApplication/Tenant/Principal、Conversation/History、Principal-private Skill、tenant MCP 与 revoked Grant，拒绝交叉发行者、跨 ClientApplication/Tenant/Principal input、ExecutionOrigin/Result、Context 和 Recovery。
- scope lineage 与 actor matrix 覆盖双填、漏填、跨谱系、client_application 伪造 Tenant、service principal 越权和 platform/root 收缩。
- ApprovalGrant Fixture 覆盖最后一次额度双并发、同幂等重试、不同 payload 冲突、操作失败/unknown、预留泄漏、撤销/过期竞态，且 producer/A/事务边界来自 ADR。
- Secret/Ref/Grant 字段与 scope 互斥；所有存储和调试输出具有隔离、脱敏、保留、删除矩阵和不泄漏内容的证明。
- Usage evidence 覆盖 Provider observation 与平台 Occurrence 的幂等来源、dispatch/outcome/pending/unknown、等待窗口、deferred/closed/reopened、late usage、adjustment、稳定排序求和和最终授权；未收敛不得签发 Settlement/NoUsage。
- ArtifactScanDecision 与 BP02 状态机只有单向输入关系；记录信任区图、权限/控制矩阵、删除矩阵、accepted cumulative identities/Digests、验证、独立安全审查、偏差和风险。

## 停止条件

- 上游未 accepted/漂移，或商业授权、执行终态、TechnicalUsageEntry、结算、Artifact 或安全控制存在双重权威。
- Intent/Grant 发行者与 ClientApplication 归属不匹配，谱系可交叉拼接，异步/持久化路径只能依赖入口过滤，或长期 Credential 必须暴露给模型/Module/Sandbox。
- ApprovalGrant 可双花，producer/A/事务边界无法由 ADR/Fixture 决定，或失败/unknown 只能覆盖计数/Audit 修正。
- Usage 无法追溯来源、可以绕过 Closure/等待窗口、correction/reversal 需伪造观测或允许跨 Scope/单位/循环/超额冲销。
- 数据删除必须删除全部不可变元数据或永久保留全部内容，逻辑状态替代物理证明，或副本/备份没有失败收敛。
- 必须重复拥有 BP02 生命周期、创建实现或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不删除失败证据或重写历史。

## 剩余风险

- 法规、区域和客户策略可能要求额外 SecurityProfile。
- 部分 Provider 不支持细粒度 CredentialGrant 或删除证明，需要受治理 Gateway/Adapter 补偿，否则拒绝准入。
- Artifact scan 与正式发布可能需要独立场景 Contract；ApprovalGrant 与数据删除实现成本仍待验证。
