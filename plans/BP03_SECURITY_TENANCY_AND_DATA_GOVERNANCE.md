# BP03 Business 边界、安全、多租户与数据治理

## 状态

`planned`。等待 BP02 `accepted` 及其 accepted 累计 BlueprintRevision/适用 ADR identities 与 canonical Digests。

## 目标

建立跨 BusinessApplication、Control Plane、AgentRuntime、Sandbox、ProviderInstance 与 ExternalProviderService 的可验证信任、授权、用量和数据边界，并为多模态模型执行与 vendor-neutral telemetry projection 提供不泄漏内容的治理输入。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted BP00-BP02 累计 BlueprintRevision及适用 ADR；消费 BP00 scope/actor 基础、BP01 执行/控制、BP02 capability 生命周期与 Artifact 核心状态。
- BP03 是安全、数据、Credential、用量结算和 Artifact scan 谓词 owner，不重复定义 BP01 execution/context 语义或 BP02 capability/Artifact/Skill 内容生命周期。

## Scope

- 定义 ExecutionIntent/Grant、Snapshot、Status Snapshot 与 WorkOrderAdmission Request/Decision 的签发、撤销和幂等边界；发行者必须是 ClientApplication 绑定的唯一 BusinessApplication，ClientApplication/Tenant/Principal 谱系不可拼接。
- 定义 `BusinessApplication -> ClientApplication -> Tenant -> Principal` 复合谱系、ClientApplicationServicePrincipal 和 OperationActorRef 传播。platform、client_application、tenant、principal scope 使用互斥字段；向下转换只收缩。共享层 service principal 不能伪造 Tenant 权限。
- 区分商业 Entitlement/结算、平台 Budget 与 TechnicalUsageEntry。TechnicalUsageEntry 保持 `dimension`/`unit`/`quantity` 中立，不假定 token-only 计量；Provider observation 只是非权威输入，不能成为结算或账本权威。定义 PlatformTechnicalOperation Revision/Occurrence/Outcome、TechnicalUsageSourceRef/Adjustment、UsageSettlementScope Closure/Reopen、UsageFinalization、SettlementEvidence/NoUsageAttestation；original/correction/reversal 追加、同 Scope/来源/单位、严格向后无环，不能原地覆盖。
- 区分 WorkOrderControlCommand、Approval Request/Decision/Grant 与只允许缩减的 SystemSafetyInterventionDecision。WorkOrder 控制绑定当前 Grant Status、ControlAuthority、最终授权和 sequence。
- 对有限次数 ApprovalGrant 形成 ADR/并发 Fixture：允许路径何时形成 Grant、成功 producer、谁执行 A、Decision/Grant/预留或消费事实的原子/跨事务关系；资格、请求、幂等、expected-current、失败释放和对账分开，不能依赖可变 `used_count` 或 AuditRecord 修正。
- 定义 WorkOrderCapabilityGrant -> AgentRunCapabilityGrant -> OperationAuthorizationDecision -> CredentialGrant 的继续收缩。Secret 材料、Credential identity/version、Credential/Secret Ref 和短时 Grant 分层；平台只保存受治理 Ref/版本/来源证明，不复制长期明文，scope、用途、有效期和次数必须闭合。
- 定义数据库、队列、Cache、Object Storage、Conversation/History、Workspace、Sandbox、PlatformEvent、RuntimeRecording、EvidenceBundle、日志和运维访问的 Tenant 隔离与敏感内容策略。
- 作为安全/数据 owner，消费 BP01 决定的 Conversation ownership/participation/visibility 与访问动作，定义同 Tenant 跨 Principal 的 Conversation/History authorization、privacy、retention/deletion、audit 与 sharing/revocation 安全谓词，并形成允许分享与拒绝越权的正负 Fixture；不反向定义 BP01 的 Conversation/execution/context 语义、最终字段或共享模型。
- 对模型输入/输出、媒体内容、Tool 结果、SkillPackageRevision、Artifact、外部内容与 telemetry projection 定义数据分级、来源、Secret 检测、加密、脱敏、区域、保留/删除、`no-export`、Tenant/Principal 隔离与访问审计。以 `full`、`redacted`、`digest-only`、`metadata-only`、`forbidden` 作为待 ADR/矩阵比较的候选处理方式，而非预先接受的枚举；最终规则不得默认导出原始 Prompt、Image、Audio 或 Video。区分必须追加保留的事实 identity/Decision/Revision/Digest/最小审计元数据，与可物理删除或密钥销毁的 Payload/Blob/Object/敏感字段及副本。
- 消费 BP01 的 instruction/context source、provenance 与 precedence 语义，定义 indirect prompt injection、confused-deputy、不可信内容进入控制上下文、模型生成 action intent 及 Tool/Provider 输出回流的 threat model、安全谓词和负向 Fixture。Prompt、Conversation/History、Memory、检索内容、Tool/Provider/模型输出、Skill/Artifact 与外部内容均不能扩大 Grant、Policy、Credential、Capability、scope 或控制权威；每项有副作用操作必须独立消费当前有效的最终 OperationAuthorizationDecision，未知来源、冲突 precedence 或授权漂移 fail closed。BP03 不反向拥有 BP01 的 Context 组装或 instruction precedence 语义。
- 将多媒体风险类别保持为开放集合，至少覆盖来源或类型伪造、恶意/active payload、parser/decoder 攻击、资源耗尽、Secret/隐私泄漏、lineage 篡改及跨 trust boundary transformation；不得把当前列举固化为永久 taxonomy 或封闭枚举。opaque storage、download 或 pass-through 只有在显式 policy 和 authorization 允许时才可发生，且 opaque retention 不授予内容解释能力；parse、render、execute、model-consume 及跨 trust boundary transformation 必须分别通过适用 admission 与 authorization。
- BP03 拥有 opaque pass-through authorization/policy，以及 transformation authorization、data-safety 和 trust-boundary predicates；BP02 拥有 transformation operation/lifecycle/completion semantics。BP03 不因安全检查结果创建、重排或完成 transformation operation，也不把 telemetry privacy、redaction、`no-export` 或隔离规则交给 exporter/backend 自行决定。
- 作为 executable-bearing Skill 的 trust/isolation/data/credential/tenant safety owner，消费 BP02 的 declarative-only/executable-bearing 内容分类，定义代码与资源来源、供应链、minimum test admission 所需安全谓词、安全执行、Sandbox/Isolation、Credential、network/file/process、数据访问、cleanup、revocation 与跨 Tenant 防逃逸谓词；不反向决定 Skill 内容类型、admission 或生命周期。
- 对 BP01 提供的 Principal long-term memory 与 Tenant-shared memory 候选拥有数据治理责任：定义数据分类、consent、retention、删除及 deletion proof、cross-session/cross-scope isolation、retrieval authorization、导出和审计要求；不替 BP01 决定 execution/context semantics、Kernel 归属或检索产品行为。
- 删除矩阵覆盖主存储、Object Storage、Cache、索引、队列、备份和派生副本，记录授权、完成证明、失败/部分完成、重试/对账及恢复后再删除；逻辑 `deleted` 不冒充字节删除，删除证明不改写历史 Decision。
- 作为安全/数据 owner 定义 ArtifactScanDecision；BP02 的 Promotion/Delivery Eligibility 核心状态只消费该决定。后续安全发现、保留期结束或删除形成新的 BP02 eligibility 后继，不产生双重权威。

## Non-goals

- 不选择 IAM、Policy Engine、KMS、Secret Store 或加密实现，不实现 RLS、扫描器、审计管道或商业结算系统。
- 不重复定义 BP02 capability scope/lifecycle 或 Artifact 状态，不创建 Contract、Application 或 Module 实现。
- 不决定 Conversation 的最终 owner/participants/visibility 字段、访问动作语义或共享产品模型；只为 BP01 已决定的对象、动作与撤销边界定义安全和数据治理谓词。
- 不预判 executable-bearing Skill 或长期 Memory 的最终分类，不定义 Memory execution/context 语义、检索质量、Agent 行为或跨会话产品策略。
- 不拥有 trace/span 模型、model routing 或多模态产品语义；BP03 只向其 owner 提供安全、数据、隔离、导出与审计谓词。
- 不拥有 transformation operation/lifecycle/completion semantics，不把多媒体风险当前示例固化为永久 taxonomy，也不因 opaque storage/download/pass-through 被允许而默认允许 parse、render、execute、model-consume 或跨 trust boundary transformation。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Blueprint：`spec/blueprint/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

- 双 BusinessApplication Fixture 覆盖独立 ClientApplication/Tenant/Principal、Conversation/History、Principal-private Skill、Tenant-shared MCP 与 revoked Grant，拒绝交叉发行者、跨 ClientApplication/Tenant/Principal input、ExecutionOrigin/Result、Context 和 Recovery。
- scope lineage 与 actor matrix 覆盖双填、漏填、跨谱系、client_application 伪造 Tenant、service principal 越权和 platform/root 收缩。
- ApprovalGrant Fixture 覆盖最后一次额度双并发、同幂等重试、不同 payload 冲突、操作失败/unknown、预留泄漏、撤销/过期竞态，且 producer/A/事务边界来自 ADR。
- Secret/Ref/Grant 字段与 scope 互斥；所有存储和调试输出具有隔离、脱敏、保留、删除矩阵和不泄漏内容的证明。
- 模型输入/输出、媒体内容与 telemetry projection 的正负矩阵逐项比较 full/redacted/digest-only/metadata-only/forbidden 候选，覆盖 Secret 检测、加密、保留/删除、no-export、Tenant/Principal 隔离、访问审计和原始 Prompt/Image/Audio/Video 导出拒绝；每项最终规则都由 ADR 明确，不能由 Telemetry exporter 默认决定。
- 多媒体安全 Fixture 证明风险类别可扩展且未知类别 fail closed；opaque storage/download/pass-through 分别绑定显式 policy/authorization，parse/render/execute/model-consume/cross-trust transformation 分别绑定适用 admission/authorization，并证明 BP03 谓词不会创建、重排或完成 BP02 transformation lifecycle。
- Prompt-injection/confused-deputy Fixture 覆盖嵌套外部指令、检索/Memory 污染、Tool/Provider 结果注入、模型生成高权限 action intent、过期授权与跨 Principal/Tenant 内容；证明不可信内容不能取得 instruction authority、不能扩大权限，且每个副作用在派发时重新绑定当前 source cut 与最终 OperationAuthorizationDecision。
- executable-bearing Skill Fixture 覆盖伪装声明式内容、动态下载/安装、Credential、网络/文件/进程、跨 Tenant 数据、撤销、销毁和失败清理；每项谓词单向追溯到 BP02 内容分类。
- Principal/Tenant long-term memory Fixture 覆盖明确 consent、同意撤回、保留到期、物理删除/密钥销毁及 deletion proof、跨 session reuse、跨 Principal/Tenant 拒绝、retrieval authorization 漂移和备份恢复后再删除；execution/context 含义只引用 BP01 决定。
- Conversation/History 正负 Fixture 覆盖同 Tenant 跨 Principal 的显式分享、无参与资格读写拒绝、read/append/branch 与 History-to-ExecutionContext 授权、分享幂等/并发、撤销竞态、撤销后新消费拒绝、privacy、retention/deletion、deletion proof 与 Audit；所有对象和动作语义只引用 BP01 决定。
- Usage evidence 覆盖 Provider observation 与平台 Occurrence 的幂等来源、dispatch/outcome/pending/unknown、等待窗口、deferred/closed/reopened、late usage、adjustment、稳定排序求和和最终授权；未收敛不得签发 Settlement/NoUsage。
- ArtifactScanDecision 与 BP02 状态机只有单向输入关系；记录信任区图、权限/控制矩阵、删除矩阵、accepted cumulative identities/Digests、验证、独立安全审查、偏差和风险。

## 停止条件

- 上游未 accepted/漂移，或商业授权、执行终态、TechnicalUsageEntry、结算、Artifact 或安全控制存在双重权威。
- Intent/Grant 发行者与 ClientApplication 归属不匹配，谱系可交叉拼接，异步/持久化路径只能依赖入口过滤，或长期 Credential 必须暴露给模型/Module/Sandbox。
- ApprovalGrant 可双花，producer/A/事务边界无法由 ADR/Fixture 决定，或失败/unknown 只能覆盖计数/Audit 修正。
- Usage 无法追溯来源、可以绕过 Closure/等待窗口、correction/reversal 需伪造观测或允许跨 Scope/单位/循环/超额冲销。
- TechnicalUsageEntry 必须退化为 token-only、Provider observation 必须成为账本/结算权威，或模型/媒体/telemetry 内容只能默认完整导出而不能由数据策略选择更小投影或禁止导出。
- 多媒体风险必须固化为封闭 taxonomy，opaque pass-through 可以绕过显式 policy/authorization，opaque retention 被当作 parse/render/execute/model-consume 能力，跨 trust boundary transformation 可绕过 admission/authorization，或 BP03 必须复制 BP02 transformation operation/lifecycle 才能约束安全。
- 数据删除必须删除全部不可变元数据或永久保留全部内容，逻辑状态替代物理证明，或副本/备份没有失败收敛。
- executable-bearing Skill 的任一代码/资源行为可凭 Skill 名称绕过 trust/isolation/data/credential/tenant safety，或必须由 BP03 复制 BP02 生命周期才能约束。
- indirect prompt injection、confused-deputy 或不可信输出回流可以把内容提升为控制指令、扩大任何 Grant/Policy/Credential/Capability/scope，或有副作用操作能复用模型意图代替当前最终授权。
- Principal/Tenant long-term memory 缺少 consent、retention、deletion proof、cross-session/cross-scope isolation 或 retrieval authorization，或 BP03 必须反向决定 BP01 execution/context 语义。
- 同 Tenant lineage 被当作跨 Principal Conversation/History 默认授权，sharing/revocation 缺少 authorization、privacy、retention/deletion、audit 或正负 Fixture，撤销后仍可形成未授权新消费，或约束这些行为必须由 BP03 反向定义 BP01 Conversation/execution/context 语义。
- 必须重复拥有 BP02 生命周期、创建实现或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不删除失败证据或重写历史。

## 剩余风险

- 法规、区域和客户策略可能要求额外 SecurityProfile。
- 部分 Provider 不支持细粒度 CredentialGrant 或删除证明，需要受治理 Gateway/Adapter 补偿，否则拒绝准入。
- Artifact scan 与正式发布可能需要独立场景 Contract；ApprovalGrant 与数据删除实现成本仍待验证。
- executable-bearing Skill 的动态行为检测、Sandbox 成本与撤销后清理可能迫使其保持不可执行或被删除。
- 长期 Memory 的跨 session 效用与最小化、可删除性、共享价值和隔离成本可能冲突；数据治理验收不能证明检索质量或 Kernel 必要性。
- Conversation/History 撤销不能自动抹除已形成的不可变执行或审计事实；隐私、删除义务、最小留存与撤销后禁止新消费之间的精确边界仍待 BP01/BP03 ADR 和 Fixture 验收。
- 不同 Provider 和 telemetry backend 对原始内容、usage 维度、删除与审计能力的支持不一致，可能要求 Gateway/Adapter 收缩投影或拒绝接入；这不构成放宽 no-export、隔离或结算权威边界的依据。
- Prompt injection 攻击方式会随模型、Tool、检索源与内容类型演进；静态过滤或模型自我声明不能替代最小权限、来源/precedence、逐操作授权和持续攻击 Fixture。
- 新媒体编码、容器、active content 与 parser/decoder 漏洞会持续扩展风险集合；opaque pass-through 降低解释面但不消除存储、下载、跨 trust boundary 传递或资源耗尽风险。
