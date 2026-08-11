# Veronica 项目状态

> 最后更新：2026-08-11

Veronica 处于项目初始化与 Blueprint Candidate 阶段。BP00 repair Candidate 已由未参与修改者完成 0 blocker / 0 major / 0 minor 独立复核，仓库所有者已授权同一唯一 writer 执行严格 acceptance/closeout。当前仅形成 closeout replan，真实 AcceptanceRecord 尚不存在；BP00 保持 `in_progress`，只有完成已授权的 AcceptanceRecord、package-external trusted tuple 验证、九路径状态同步与最终提交核验后才可转为 `accepted`。BP01-BP05 保持 `planned`，不得开始 BP01 readiness；Contract、Application、TF00、Gate/Evidence 或任何平台成熟度均未开始。

## 当前阶段

| 切片 | 状态 | 当前原因 |
|---|---|---|
| BP00 | `in_progress` | repair Candidate 独立复核为 0 blocker / 0 major / 0 minor，且 owner 已授权严格 closeout；replan 已形成，AcceptanceRecord 与最终九路径提交尚未形成 |
| BP01 | `planned` | 等待 BP00 accepted Blueprint 输入 |
| BP02 | `planned` | 等待 BP01 accepted Blueprint 输入 |
| BP03 | `planned` | 等待 BP02 accepted Blueprint 输入 |
| BP04 | `planned` | 等待 BP03 accepted Blueprint 输入 |
| BP05 | `planned` | 等待 BP04 accepted Blueprint 输入及其后另行索引的 future TF00 完成适用高风险假设验证 |

已形成 repair Candidate BlueprintRevision `veronica-blueprint-kernel-v1-revision-0002` 及五个 lifecycle-neutral ADR Decision Revision；它们的 canonical Digest 可在无 Git object database 的自包含导出中重算。当前包仍没有 AcceptanceRecord，因此它们尚未 accepted。仓库所有者已把 package-external trusted authority identity 固定为 `veronica-repository-owner`，并把 authority-issued AcceptanceRecord identity 固定为 `f3af9c5f-598e-48bd-ae90-1958d144db06`；trusted expected record Digest 只能在精确记录 bytes 形成后独立重算并匹配，任何同包声明本身不建立 authenticity。Contract、Application、Module 和 TF00 均未开始，也没有 ContractRevision、Gate/Evidence、Application Baseline、Platform Integration、Extension Qualification、Reliability、Security、Compatibility Evolution、Kernel Freeze、Evaluation、Module Admission、Deployment Qualification、Production Readiness 或 Production Approval 结果。

## 未关闭风险

- BP00：repair Candidate 的全部 finding 已关闭并取得 0/0/0 独立复核；当前剩余工作仅为按授权创建严格 AcceptanceRecord、验证 package-external trusted tuple、同步九个限定路径并提交 closeout。完成这些 Repository/content lifecycle 工作仍不形成 Contract、Application、Gate/Evidence、Kernel Freeze 或其他平台成熟度；包外 authenticity/release trust 的具体签名/Attestation 机制和后继精确 Contract encoding 仍故意未决定。
- BP01：执行状态、活跃 WorkOrder 输入、控制、Workspace、预算、Context/Plan、输出快照与 Recovery 的并发和权威边界仍未验收；Conversation 的 owner/participants/visibility、Message author/actor、read/append/branch/share/revoke 权限、History 进入 ExecutionContext 的授权及同 Tenant 跨 Principal 分享/拒绝仍未决定；ConversationMessage -> History -> Context -> ModelInvocationSnapshot 的多模态内容语义、instruction provenance/precedence 与 Kernel 归属尚未决定；Memory 的事实 authority/scope/provenance/execution-context/cross-session reuse 语义，以及责任树与可选协作图的分界仍未决定，数据治理谓词由 BP03 独立拥有。
- BP02：Capability family 演进、scope/visibility/cache、Provider/Module/Skill 生命周期、declarative-only 与 executable-bearing Skill 分类、Capability completion semantics、logical Gateway 部署形态、Artifact 与资格分层仍未验收；具体 target PublicExtensionPort Profiles 尚未决定，任一 accepted target 都必须以 mandatory replacement/qualification 和双真实实现为硬资格，其成本与差异证据尚未验收；policy-governed dynamic model/provider routing 的输入语义/模态约束、输出要求、representation compatibility、选择、重选与 fallback 边界仍未决定。
- BP03：Business/ClientApplication/Tenant/Principal 谱系、ApprovalGrant 并发、Credential/Secret、用量结算、数据删除证明与 Artifact 安全输入仍未验收；模型/媒体/telemetry projection 的分级、导出、保留/删除与隔离规则尚未决定；同 Tenant 跨 Principal 的 Conversation/History authorization、privacy、retention/deletion、audit 与 sharing/revocation 安全谓词，以及可执行 Skill、Principal/Tenant 长期 Memory、indirect prompt injection、confused-deputy 与不可信内容回流的 trust/isolation/data/credential/consent/retention/deletion/retrieval/逐操作授权边界仍未决定。
- BP04：权威存储、callback/poll/reconciliation、可靠 progress/partial/final 与 large Artifact delivery、派发不确定性、Fencing、分布式 clock/expiry/renew、迁移/恢复、Outbox/Inbox、容量、公平性和可靠性口径仍未验收；execution/capability-wide observability 及模型适用扩展边界尚未决定；T1-T7 是 BP04 整体高风险技术假设集合，只有 T7 是 vendor-neutral observability feasibility，全部假设及候选技术 ADR 均尚未形成 future TF00 可执行输入。
- BP05：future TF00 的 non-authoritative feasibility report 尚不存在；不依赖 target 集合的 Kernel/Core obligation Witness、target PublicExtensionPort 固有的 mandatory replacement/qualification 及其他按 Profile 适用的 Extension Witness、Kernel Freeze 精确输入、后继 Evaluation 消费点和跨 BP 完整性仍未验收。
