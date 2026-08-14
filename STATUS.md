# Veronica 项目状态

> 最后更新：2026-08-14

Veronica 处于项目初始化与 Blueprint Candidate 阶段。BP00 已按仓库所有者授权通过严格 AcceptanceRecord 与 package-external trusted tuple 完成 acceptance/closeout，当前为 `accepted`。派发 BP01 前发现 accepted BP00 package 与后继 revision 的累计有效语义共存、发现和解析机制未定义；这是 BP00-owned 的 correctness/authority blocker。BP00R1 当前为 `in_progress`：B1 已完成，已形成 `veronica-blueprint-kernel-v1-revision-0003` Candidate、`base_plus_delta` packaging/evolution 规则、`ADR-BP00-006-R1` 与非权威 verifier，未修改 accepted BP00 package。C 独立只读架构审查初审确认架构设计与验证机制本身通过，初审唯一 ProjectControl Major 已由独立窄范围复审以 0 blocker / 0 major / 0 minor 关闭，C 已完成。D0R1 已以 plan-only 方式把原先合并的 D 路径拆为 D1 的仓库外 trusted tuple 发行、D2 的单路径 AcceptanceRecord candidate、D3 的独立复审和 D4 的七路径状态同步；D1-D4 均尚未开始，新的 package-external trusted tuple 尚未由 owner 发行，Candidate 不含 AcceptanceRecord、尚未 accepted。BP01 继续为 `blocked`，等待 BP00R1 后续 closeout 后再单独 reconciliation；BP02-BP05 仍保持 `planned`。`blocked` 表示命中停止条件，不表示 BP01 implementation 已开始，也不锁定 BP01 execution baseline。整个 Blueprint Candidate 阶段尚未完成；Contract、Application、Module、TF00、Gate/Evidence、Kernel Freeze、Evaluation 或任何后继平台成熟度均未开始。

## 当前阶段

| 切片 | 状态 | 当前原因 |
|---|---|---|
| BP00 | `accepted` | 0 blocker / 0 major / 0 minor 独立复核、owner acceptance 授权、严格 AcceptanceRecord、package-external trusted tuple 与 closeout 验证均已闭合 |
| BP00R1 | `in_progress` | B1 Candidate 已形成；C 已完成；D0R1 已拆分 D1-D4 闭环，均尚未开始且等待新的 package-external trusted tuple |
| BP01 | `blocked` | 派发前命中 BP00-owned revision packaging/evolution correctness/authority blocker；BP01 implementation 未开始，execution baseline 未锁定 |
| BP02 | `planned` | 等待 BP01 accepted Blueprint 输入 |
| BP03 | `planned` | 等待 BP02 accepted Blueprint 输入 |
| BP04 | `planned` | 等待 BP03 accepted Blueprint 输入 |
| BP05 | `planned` | 等待 BP04 accepted Blueprint 输入及其后另行索引的 future TF00 完成适用高风险假设验证 |

Accepted BlueprintRevision 为 `veronica-blueprint-kernel-v1-revision-0002`，canonical Digest 为 `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`；五个 lifecycle-neutral ADR Decision Revision identities/Digests 保持本切片记录的精确值。AcceptanceRecord identity 为 `f3af9c5f-598e-48bd-ae90-1958d144db06`，authority identity 为 `veronica-repository-owner`，record Digest 为 `sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d`。该同包记录只证明自包含一致性；本次 package-external trusted tuple 的精确匹配才授权 accepted consumption，不把 integrity 当作 authenticity。BP00R1 不改变这些 bytes 或 tuple。当前 Candidate identity 为 `veronica-blueprint-kernel-v1-revision-0003`，canonical Digest 为 `sha256:53d29edab3fb02ea611abed285dba8165aa9a8902da66d115a0889beb8bf204d`；新增 ADR identity 为 `ADR-BP00-006-R1`，Digest 为 `sha256:f163a30ae2c4dfee656392e27c570bb1c800f27c484c21673fa7284b0e54cd08`。这些 Candidate 身份与 Digest 只证明内容一致性，不构成 acceptance；该 revision 没有 AcceptanceRecord。Contract、Application、Module 和 TF00 均未开始，也没有 ContractRevision、Gate/Evidence、Application Baseline、Platform Integration、Extension Qualification、Reliability、Security、Compatibility Evolution、Kernel Freeze、Evaluation、Module Admission、Deployment Qualification、Production Readiness 或 Production Approval 结果。

## 未关闭风险

- BP00：已 accepted 并完成 Repository closeout，当前无未关闭 review finding。AcceptanceRecord、完整 Blueprint/ADR bindings 与 package-external trusted tuple 已闭合，但具体签名/Attestation、Release Authority 实现和供应链机制仍由后继权威决定；accepted BP00 仍不形成 Contract、Application、Gate/Evidence、Kernel Freeze 或其他平台成熟度。
- BP00R1：B1 已形成 `revision-0003` Candidate、`ADR-BP00-006-R1` 与非权威 verifier；Candidate 选择 `base_plus_delta`，显式定义 package selection、base binding、lineage、rollback、consumer precedence、无 registry/index 与 revision-scoped acceptance 边界。C 初审曾为 0 blocker / 1 major / 0 minor，唯一 Major 是三份 Repository ProjectControl 文档未同步 B1 后状态；未参与该状态修复的独立窄范围只读复审以 0 blocker / 0 major / 0 minor 确认其关闭，C 已完成。D0 的合并路径会使 D2 candidate 的独立复审结果无法由同一 candidate 如实记录，D0R1 因此将其替换为：D1 的仓库外 owner trusted tuple、D2 的单路径 AcceptanceRecord candidate、D3 对精确 D2 candidate 的独立 0/0/0 复审、D4 的七路径低风险事实同步。D4 的自检或可选一致性扫描不再构成必须回填的前置。D1-D4 均未开始，新的 tuple 未发行。Candidate 没有 AcceptanceRecord、尚未 accepted，也未形成 Gate/Evidence 或成熟度。
- BP01：已从 `ready` 转为 `blocked`。虽然 B1 Candidate 已提出 accepted BP00 package 与后继 revision 的共存/解析规则，但该 revision 尚未 accepted，直接派发仍会使适用 authority/identity 边界不可证明；BP01 implementation 未开始，execution baseline 未锁定。只有 BP00R1 closeout 后，按单独 reconciliation 重新验证 accepted 输入、Scope、所有权和验证，才可恢复 `ready`。
- BP02：Capability family 演进、scope/visibility/cache、Provider/Module/Skill 生命周期、declarative-only 与 executable-bearing Skill 分类、Capability completion semantics、logical Gateway 部署形态、Artifact 与资格分层仍未验收；具体 target PublicExtensionPort Profiles 尚未决定，任一 accepted target 都必须以 mandatory replacement/qualification 和双真实实现为硬资格，其成本与差异证据尚未验收；policy-governed dynamic model/provider routing 的输入语义/模态约束、输出要求、representation compatibility、选择、重选与 fallback 边界仍未决定。
- BP03：Business/ClientApplication/Tenant/Principal 谱系、ApprovalGrant 并发、Credential/Secret、用量结算、数据删除证明与 Artifact 安全输入仍未验收；模型/媒体/telemetry projection 的分级、导出、保留/删除与隔离规则尚未决定；同 Tenant 跨 Principal 的 Conversation/History authorization、privacy、retention/deletion、audit 与 sharing/revocation 安全谓词，以及可执行 Skill、Principal/Tenant 长期 Memory、indirect prompt injection、confused-deputy 与不可信内容回流的 trust/isolation/data/credential/consent/retention/deletion/retrieval/逐操作授权边界仍未决定。
- BP04：权威存储、callback/poll/reconciliation、可靠 progress/partial/final 与 large Artifact delivery、派发不确定性、Fencing、分布式 clock/expiry/renew、迁移/恢复、Outbox/Inbox、容量、公平性和可靠性口径仍未验收；execution/capability-wide observability 及模型适用扩展边界尚未决定；T1-T7 是 BP04 整体高风险技术假设集合，只有 T7 是 vendor-neutral observability feasibility，全部假设及候选技术 ADR 均尚未形成 future TF00 可执行输入。
- BP05：future TF00 的 non-authoritative feasibility report 尚不存在；不依赖 target 集合的 Kernel/Core obligation Witness、target PublicExtensionPort 固有的 mandatory replacement/qualification 及其他按 Profile 适用的 Extension Witness、Kernel Freeze 精确输入、后继 Evaluation 消费点和跨 BP 完整性仍未验收。
