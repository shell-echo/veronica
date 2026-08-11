# Veronica 项目状态

> 最后更新：2026-08-10

Veronica 处于项目初始化与 Blueprint 规划阶段。VCS-neutral GateSubject、Contract Stability Surface/Tier、Technology Feasibility Track 等适用计划责任已补齐并完成独立只读审查；输入、范围、所有权和验证可执行，BP00 已具备 Repository readiness，可以由仓库所有者另行派发。该 readiness 只表示仓库计划可派发；Blueprint 尚未开始，也未形成 BlueprintRevision、ADR Decision Revision、Contract、Application、TF00、Gate/Evidence 或任何平台成熟度。

## 当前阶段

| 切片 | 状态 | 当前原因 |
|---|---|---|
| BP00 | `ready` | 适用计划责任已补齐并完成独立只读审查；输入、范围、所有权和验证可执行，等待仓库所有者未来另行明确派发；Blueprint 尚未开始 |
| BP01 | `planned` | 等待 BP00 accepted Blueprint 输入 |
| BP02 | `planned` | 等待 BP01 accepted Blueprint 输入 |
| BP03 | `planned` | 等待 BP02 accepted Blueprint 输入 |
| BP04 | `planned` | 等待 BP03 accepted Blueprint 输入 |
| BP05 | `planned` | 等待 BP04 accepted Blueprint 输入及其后另行索引的 future TF00 完成适用高风险假设验证 |

Blueprint 尚未开始；尚未形成 BlueprintRevision 或 ADR Decision Revision。Contract、Application、Module 和 TF00 均未开始，也没有 ContractRevision、Gate/Evidence、Application Baseline、Platform Integration、Extension Qualification、Reliability、Security、Compatibility Evolution、Kernel Freeze、Evaluation、Module Admission、Deployment Qualification、Production Readiness 或 Production Approval 结果。

## 未关闭风险

- BP00：项目级候选概念审计、事实所有权、逻辑上下文、状态/Audit/Recording/Telemetry 分层、Kernel Admission、Tenant lineage、identity/eligibility/applicability、VCS-neutral GateSubject identity/Digest、Contract Stability Surface/Tier 与 Technology Feasibility Track 边界仍未决定或验证。
- BP01：执行状态、活跃 WorkOrder 输入、控制、Workspace、预算、Context/Plan、输出快照与 Recovery 的并发和权威边界仍未验收；Conversation 的 owner/participants/visibility、Message author/actor、read/append/branch/share/revoke 权限、History 进入 ExecutionContext 的授权及同 Tenant 跨 Principal 分享/拒绝仍未决定；ConversationMessage -> History -> Context -> ModelInvocationSnapshot 的多模态内容语义、instruction provenance/precedence 与 Kernel 归属尚未决定；Memory 的事实 authority/scope/provenance/execution-context/cross-session reuse 语义，以及责任树与可选协作图的分界仍未决定，数据治理谓词由 BP03 独立拥有。
- BP02：Capability family 演进、scope/visibility/cache、Provider/Module/Skill 生命周期、declarative-only 与 executable-bearing Skill 分类、Capability completion semantics、logical Gateway 部署形态、Artifact 与资格分层仍未验收；具体 target PublicExtensionPort Profiles 尚未决定，任一 accepted target 都必须以 mandatory replacement/qualification 和双真实实现为硬资格，其成本与差异证据尚未验收；policy-governed dynamic model/provider routing 的输入语义/模态约束、输出要求、representation compatibility、选择、重选与 fallback 边界仍未决定。
- BP03：Business/ClientApplication/Tenant/Principal 谱系、ApprovalGrant 并发、Credential/Secret、用量结算、数据删除证明与 Artifact 安全输入仍未验收；模型/媒体/telemetry projection 的分级、导出、保留/删除与隔离规则尚未决定；同 Tenant 跨 Principal 的 Conversation/History authorization、privacy、retention/deletion、audit 与 sharing/revocation 安全谓词，以及可执行 Skill、Principal/Tenant 长期 Memory、indirect prompt injection、confused-deputy 与不可信内容回流的 trust/isolation/data/credential/consent/retention/deletion/retrieval/逐操作授权边界仍未决定。
- BP04：权威存储、callback/poll/reconciliation、可靠 progress/partial/final 与 large Artifact delivery、派发不确定性、Fencing、分布式 clock/expiry/renew、迁移/恢复、Outbox/Inbox、容量、公平性和可靠性口径仍未验收；execution/capability-wide observability 及模型适用扩展边界尚未决定；T1-T7 是 BP04 整体高风险技术假设集合，只有 T7 是 vendor-neutral observability feasibility，全部假设及候选技术 ADR 均尚未形成 future TF00 可执行输入。
- BP05：future TF00 的 non-authoritative feasibility report 尚不存在；不依赖 target 集合的 Kernel/Core obligation Witness、target PublicExtensionPort 固有的 mandatory replacement/qualification 及其他按 Profile 适用的 Extension Witness、Kernel Freeze 精确输入、后继 Evaluation 消费点和跨 BP 完整性仍未验收。
