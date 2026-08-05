# PC02 加固架构切片计划

## 状态

`in_progress`，当前为 `pending independent review`。计划加固与本地验证已经完成；BP00 在独立审查和关闭流程完成前保持 `planned`。

## 目标

在不开始 Blueprint、Contract、Application 或 Module 的前提下，加固 BP00-BP05 的职责、输入、验收和关闭证据，使后续 Blueprint 工作先明确可验证的权威边界、并发问题、数据删除边界和评价分层，而不是由根文档或计划文字预先替代架构决定。

本切片只形成 RepositoryChangePlan、计划正文和状态记录。它不是 Blueprint Candidate、BlueprintRevision、Contract Artifact、GateResult、EvidenceBundle、EvidenceManifest 或任何平台成熟度结论。

## 授权、基线与启动事实

- 仓库：`/Users/echo/Projects/shell-echo/veronica`，分支必须保持 `main`。
- 派发基线 Commit：`312c5b14d9039a1997e26227a2c139efb740aea2`。
- 仓库所有者已授权本切片必要的本地提交；未授权 push、PR、部署、生产写入或外部发布。
- 启动时已只读确认派发基线是当前 `HEAD`，working、staged 和 untracked 均为空，且 `blueprint/`、`contract/`、`application/`、`modules/` 不存在。
- PC01 保持 `accepted`；不得恢复 `scripts/validate-project-control.sh`，不得重新引入仓库专用 validator、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。
- 本切片消费的是仓库所有者派发的架构计划审查结论；这些结论只构成计划加固输入，不是 Veronica Blueprint 或 Contract authority。

## Scope

- 创建并索引 PC02，记录跨 BP00-BP05 的计划加固范围、验证、审查和关闭流程。
- 将 BP00 从 `ready` 退回 `planned`；新审查已推翻当前 readiness 前提，Blueprint 仍未开始。
- 加固 BP00，使其明确要求后续 Blueprint 交付逻辑上下文、权威写入边界、事务边界、跨边界一致性模型，区分 Authoritative State、Audit、Recording、Telemetry，并将候选能力分为 Kernel Core、Platform Governance 与 Post-freeze；不强制采用 DDD Bounded Context 或 Aggregate Root 名称。
- 加固 BP01，使其拥有活跃 WorkOrder 的澄清/追加输入协议，以及精确状态操作与单调 reduction-only 取消意图的区分；把 denied Decision 是否参与状态转换 CAS 保持为必须通过 ADR 和并发 Fixture 解决的待决问题。
- 加固 BP03，使其明确不可变事实元数据与可物理删除或加密擦除的 Payload、Blob、Object 边界和删除证明，保留已经存在的 Artifact 删除路径，不作“完全没有删除设计”的错误断言。
- 加固 BP05，使 Kernel 语义、契约、可靠性、安全和兼容性评价与模型效果、任务质量、时延、成本等场景或产品评价分层，保留各自适用的 Evaluation，而不是无条件删除 Evaluation。
- 将无类型的“交付 Commit 与 Digest”改为按实际阶段可消费的身份：RepositoryChangePlan 依赖精确 Git Commit；Blueprint 依赖 BlueprintRevision identity 与 canonical Digest；架构决定依赖 ADR Decision Revision 与 canonical Digest；Contract 后继阶段依赖具体 Contract Artifact 的内容 Digest。每个 BP 只要求实际适用类型。
- 将历史七项 finding 和本次新增问题映射到责任 BP、验收判据和关闭证据；术语出现、计划修改或仓库验证通过均不单独构成架构 finding 关闭。
- 必要时收敛 `ROADMAP.md` 与 `TERMINOLOGY.md` 的项目级职责，使其只保留阶段边界、命名和最低语义边界，不反向定义 Blueprint 或 Contract。
- 保持 `STATUS.md`、`plans/README.md`、PC02 和 BP00-BP05 状态与依赖一致。

## Non-goals

- 不创建或修改 `blueprint/`、`contract/`、`application/` 或 `modules/`。
- 不修改 `AGENTS.md`、`README.md` 或 `REFERENCES.md`。
- 不替 Blueprint 决定逻辑上下文划分、状态机、denied Decision 的 CAS 语义、删除实现或最终 Kernel 分类。
- 不创建 BlueprintRevision、ADR Decision Revision、Contract Artifact、ContractManifest、ConformanceSuite 或任何平台 Gate/Evidence。
- 不形成 Blueprint Candidate、Contract 通过、Application 可运行、Kernel Freeze、Module Admission、Production Readiness 或 Production Approval 结论。
- 不恢复或创建 Repository ProjectControl 专用 Schema、Gate、Evidence、Manifest 或 validator。
- 不执行 push、PR、部署、生产写入或外部发布。

## 阶段

1. **计划提交**：创建 PC02、更新索引、将 BP00 退回 `planned` 并同步状态；不修改 BP00-BP05 正文。
2. **计划加固**：在白名单内修改 BP00-BP05，必要时只为收敛项目级职责而修改 `ROADMAP.md`、`TERMINOLOGY.md`，并持续保持 PC01=`accepted`、BP00-BP05=`planned`。
3. **交付候选**：运行全部范围和语义验证，记录精确计划提交、交付候选 Commit、实际路径、命令、结果、偏差和剩余风险；PC02 保持 `in_progress` 或明确 `pending independent review`，BP00 保持 `planned`。
4. **独立审查**：由未参与修改的审查者只读检查精确交付候选 Commit。审查前不把 PC02 标记为 `accepted`，不把 BP00 标记为 `ready`。
5. **条件关闭**：只有收到总控继续指令且独立审查无阻塞发现时，先形成记录精确候选 Commit 和审查结论的 PC02 closeout Commit，此时 BP00 仍为 `planned`；再形成独立 BP00 readiness Commit，以前一个 closeout Commit 为新基线。若有阻塞发现，PC02 保持 `blocked` 或 `in_progress`，BP00 保持 `planned`，更正后重新验证和审查。

## 所有权边界

允许修改的精确白名单：

- `plans/PC02_HARDEN_ARCHITECTURE_PLANS.md`
- `plans/README.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
- `STATUS.md`
- `ROADMAP.md`
- `TERMINOLOGY.md`

`AGENTS.md`、`README.md`、`REFERENCES.md` 全程只读。任何白名单实质扩展都必须先停止，更新本计划并重新确认状态；`blueprint/`、`contract/`、`application/`、`modules/` 为禁止创建或修改的边界。

## Finding 责任与关闭矩阵

| Finding 或加固事项 | 责任计划 | 计划验收判据 | 后续关闭证据 |
|---|---|---|---|
| OperationActorRef 的主体类别、谱系与权威写入边界 | BP00 定义基础边界，BP03 验证安全谱系 | BP00 要求 actor、authority、write owner 和事务参与者可逐项验证；BP03 要求跨谱系 Fixture | 精确 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest；后继 Contract Artifact 的 actor/scope Fixture 内容 Digest |
| ControlAuthority 的来源、动作集合与优先级 | BP01 | 控制协议区分普通精确状态操作和 reduction-only 安全意图，并覆盖 WorkOrder、子树与安全控制优先级 | 精确 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest；后继并发/优先级 Contract Fixture 内容 Digest |
| Credential、Secret 与引用信封边界 | BP03，BP02 提供 Provider 配置消费边界 | 计划要求材料、版本引用、短时授权和作用域分离，Provider 配置只消费受治理 Ref | 精确 BlueprintRevision identity + canonical Digest；后继安全和作用域 Contract Artifact 内容 Digest |
| KernelInternalPort 分类与外部消费边界 | BP02 | 每个候选按 Kernel Core、Platform Governance、Post-freeze 归属及端口分类验证，不因术语出现获得兼容承诺 | 精确 BlueprintRevision identity + canonical Digest；分类 ADR Decision Revision + canonical Digest；后继端口 Contract Artifact 内容 Digest |
| ProviderResolution 首次激活条件 | BP02 | 首次激活、expected-absent/current、解析前生命周期闭包和并发失败矩阵明确 | 精确 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest；后继 lifecycle/activation Fixture 内容 Digest |
| ApprovalGrant 并发消费 | BP03 | 有限次数 Grant 的预留、消费、幂等、CAS、失败和释放语义可执行，不能仅靠 `used_count` 描述 | 精确 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest；后继并发 Contract Fixture 内容 Digest |
| ROADMAP 权威边界 | PC02 与 BP00 | ROADMAP 只保留阶段顺序和阶段边界；BP00 要求在 Blueprint 中定义领域事实，不从根文档反向消费规范语义 | 本切片精确 Git 交付候选 Commit及独立 RepositoryReviewRecord；后继 BlueprintRevision identity + canonical Digest |
| 逻辑上下文、写入、事务和跨边界一致性 | BP00 | 每类核心事实列出逻辑上下文、唯一写入权威、原子事务成员、跨边界一致性/对账模型 | 精确 BlueprintRevision identity + canonical Digest；相关 ADR Decision Revision + canonical Digest；后继事务/一致性 Contract Fixture 内容 Digest |
| Authoritative State、Audit、Recording、Telemetry 分层 | BP00，BP04 消费运维层次 | 四层的权威性、可重建性、保留和禁止替代关系明确 | 精确 BlueprintRevision identity + canonical Digest；后继存储/事件 Contract Artifact 内容 Digest |
| 活跃 WorkOrder 澄清和追加输入协议 | BP01 | 覆盖请求/回复关联、接受/拒绝、幂等、并发排序、原任务恢复与后继 WorkOrder 分界、终态输入处理 | 精确 BlueprintRevision identity + canonical Digest；协议 ADR Decision Revision + canonical Digest；后继状态机和并发 Fixture 内容 Digest |
| 精确状态操作与 reduction-only 取消意图 | BP01 | 精确操作绑定 expected-current 状态；单调取消意图在状态漂移后仍只能缩减，并定义重试与对账 | 精确 BlueprintRevision identity + canonical Digest；控制 ADR Decision Revision + canonical Digest；后继竞态 Fixture 内容 Digest |
| denied Decision 是否参与状态转换 CAS | BP01 | 计划不得预判共享 sequence 错误；Blueprint 必须以 ADR 和并发 Fixture决定 denied 是否消费状态转换 CAS，并评估 Decision audit sequence 与 State Revision/generation 分离方案 | 精确 BlueprintRevision identity + canonical Digest；必须具有 ADR Decision Revision + canonical Digest；后继并发 Fixture 内容 Digest |
| 不可变事实元数据与可删除/可擦除内容 | BP03 | 列出必须保留的事实/Decision/audit 元数据和可物理删除或加密擦除的 Payload、Blob、Object；定义删除授权、状态、证明、备份/副本传播与失败结果 | 精确 BlueprintRevision identity + canonical Digest；删除 ADR Decision Revision + canonical Digest；后继删除/恢复 Contract Fixture 内容 Digest |
| Kernel 评价与场景/产品评价分层 | BP05，BP04 提供可靠性口径 | Kernel 语义/契约/可靠性/安全/兼容性评价不被模型质量替代；任务质量、时延、成本等只在锁定场景/Profile 下评价 | 精确 BlueprintRevision identity + canonical Digest；评价 ADR Decision Revision + canonical Digest；后继各自适用 Contract Artifact/Profile 内容 Digest |
| 交付身份和 Digest 类型 | BP00-BP05 各自依赖段，PC02 做一致性验证 | Repository 依赖写精确 Git Commit；Blueprint 依赖写 BlueprintRevision identity + canonical Digest；ADR 依赖写 Decision Revision + canonical Digest；Contract 阶段只写具体 Contract Artifact 内容 Digest | 本切片精确 Git 交付候选 Commit与无残留检查；后继按类型形成的实际身份和 Digest |

矩阵中的“后续关闭证据”是后继 Blueprint/Contract 工作的验收要求，不表示本切片已经生成这些对象。任何 finding 都不能因术语已写入计划、Markdown 链接有效或仓库 diff 检查通过而关闭。

## 验证

- 使用 `SLICE_BASE_REV=312c5b14d9039a1997e26227a2c139efb740aea2` 执行 `plans/README.md` 的统一范围检查；基线到 `HEAD` 的 committed 路径、working、staged 和 untracked 路径并集必须全部属于本计划白名单。
- 执行 `git diff --check "$SLICE_BASE_REV" HEAD`、`git diff --check` 和 `git diff --cached --check`。
- 验证当前分支为 `main`、派发基线仍是 `HEAD` 祖先、没有无法归因的提交或工作树变更。
- 检查所有 Markdown 本地链接指向存在路径；URL、页内锚点和示例占位符不作为本地路径。
- 检查 PC01 在 PC01 计划、索引和状态中始终为 `accepted`；BP00=`planned`、BP01-BP05=`planned`，Blueprint 尚未开始，PC02 在独立审查前不得为 `accepted`。
- 检查 `blueprint/`、`contract/`、`application/`、`modules/` 不存在且相对基线无变更；检查 `AGENTS.md`、`README.md`、`REFERENCES.md` 无变更。
- 检查 `scripts/validate-project-control.sh` 未恢复，且没有新增 Repository ProjectControl Schema、GateResult、EvidenceBundle、EvidenceManifest、全量 Manifest 或自定义 validator。
- 检查 BP00-BP05 和索引中不存在无类型限定的“交付 Commit 与 Digest”或“交付 Commit 和 Digest”，并逐项确认实际依赖使用适用的精确 Git Commit、BlueprintRevision identity + canonical Digest、ADR Decision Revision + canonical Digest 或具体 Contract Artifact 内容 Digest。
- 检查七项历史 finding 与本次新增事项均在责任计划的 Scope/验证/停止条件中得到可执行映射，并在本矩阵中具有验收判据和关闭证据；仅出现术语不算通过。
- 若修改 `ROADMAP.md` 或 `TERMINOLOGY.md`，人工核对改动只收敛项目级阶段、职责、命名和最低语义边界，没有发布 Blueprint 事实所有权、状态机字段矩阵或 Contract 规范。
- 交付候选形成后记录所有验证命令、退出码、实际路径、偏差和剩余风险；文档在验证后如有实质修改，必须重跑受影响验证，不复用旧结果。

## 停止条件

- 分支不再是 `main`、派发基线不再是当前历史祖先、出现无法归因的提交/工作树变更或发现其他写者。
- 需要扩展白名单、修改只读文件、创建禁止目录或开始 Blueprint/Contract/Application/Module 才能完成本切片。
- PC01 不能保持 `accepted`，或当前流程再次依赖已删除的仓库专用校验脚本。
- Scope、Non-goals、输入、验证或停止条件发生实质变化而本计划尚未先更新。
- 无法为 finding 指定唯一主要责任计划、可执行验收判据和类型化关闭证据，或必须由根文档预先决定 Blueprint/Contract 语义。
- denied Decision 是否参与状态转换 CAS 只能通过计划预判，无法保留为 ADR 与并发 Fixture 的明确待决问题。
- 数据删除方案必须删除不可变事实/Decision/audit 身份才能成立，或无法区分内容删除与事实元数据保留。
- Kernel 评价与场景/产品评价无法分层，或任一评价被另一类结果隐式替代。
- 任一范围、链接、状态、禁区、残留短语或映射完整性验证失败。
- 独立审查存在未关闭阻塞发现。

## Rollback

提交前可撤销本切片未提交修改。计划提交或交付候选提交形成后，只能使用新的显式 Git Commit 回滚；不得重写共享历史。若后继计划已引用本切片，必须先索引独立回滚计划。回滚不得恢复 `scripts/validate-project-control.sh`，除非仓库所有者另行明确授权且有新的已索引计划。

## 偏差

- Scope、Non-goals、输入和所有权边界无偏差。
- Markdown 本地链接检查的首次内联 Ruby 命令因 shell 引号冲突退出非零，未修改文件，也未被计为通过结果；修正命令后对全部 tracked Markdown 重跑并 exit `0`。状态检查器的两次调用在命令构造阶段失败、没有执行仓库命令；改用无插值的显式断言后执行并 exit `0`。这些命令修正不改变验证目标，最终结果均来自修正后的完整重跑。
- 若后续所有权边界、输入或验证发生实质变化，立即停止并在本节记录原因、影响和恢复条件；旧验证结果失效。

## 剩余风险

- 本切片只能加固计划，不能证明后续 Blueprint 的架构结论正确或 Contract 可执行。
- 根文档当前承载较多接近 Blueprint/Contract 的规范细节；是否以及如何收敛必须限于项目级职责，避免用本切片直接重写领域语义。
- denied Decision 的并发模型、逻辑上下文划分和删除实现仍需后续 Blueprint ADR 与 Contract Fixture 验证。
- 独立审查尚未执行；在精确交付候选 Commit 获得无阻塞结论前，PC02 不能 `accepted`，BP00 不能 `ready`。

## 交付记录

- 计划提交：`f9ecca373e681334b96b7d479ca9272c433baeb8`。
- 交付候选 Commit：`PENDING_DELIVERY_CANDIDATE_COMMIT`。Commit identity 只能在本记录提交后由 Git 确定；本任务向总控报告精确值，独立审查后的 PC02 closeout Commit 再将其写回，避免候选 Commit 自引用。
- 实际路径：相对派发基线的 committed、working、staged、untracked 路径并集共 11 条：`ROADMAP.md`、`STATUS.md`、`TERMINOLOGY.md`、`plans/README.md`、`plans/PC02_HARDEN_ARCHITECTURE_PLANS.md` 和 BP00-BP05 六份计划；全部位于白名单。`AGENTS.md`、`README.md`、`REFERENCES.md` 无变更，四个禁止目录不存在。
- 计划提交范围：`git show --format='%H%n%P%n%s' --name-only f9ecca373e681334b96b7d479ca9272c433baeb8` 确认 parent 为派发基线，且第一提交仅修改 `STATUS.md`、`plans/README.md`、`plans/PC02_HARDEN_ARCHITECTURE_PLANS.md`，未修改 BP00-BP05 正文。
- 统一范围与空白验证：以 `SLICE_BASE_REV=312c5b14d9039a1997e26227a2c139efb740aea2` 执行基线存在/祖先检查、`git diff --check "$SLICE_BASE_REV" HEAD`、`git diff --check`、`git diff --cached --check` 和四来源路径并集比较，最终均 exit `0`。
- Markdown 与边界验证：修正后的 Ruby 本地链接检查覆盖全部 tracked Markdown 并 exit `0`；禁止目录、只读输入、已删除 validator、branch=`main` 和 HEAD 漂移检查均 exit `0`。
- 状态与类型验证：PC01=`accepted`、PC02=`in_progress`/`pending independent review`、BP00-BP05=`planned`、Blueprint/Contract 未开始的显式断言通过；BP00-BP05 与索引不存在无类型限定的“交付 Commit 与 Digest”或旧占位符，每份 BP 计划均按实际阶段绑定精确 Git Commit、BlueprintRevision identity + canonical Digest 和适用 ADR Decision Revision + canonical Digest，最终 exit `0`。
- Finding 映射验证：对七项历史 finding 和逻辑上下文/状态分层、活跃 WorkOrder 输入、reduction-only 取消、denied/CAS 待决 ADR、删除边界、评价分层逐项检查 PC02 矩阵与责任 BP，最终 exit `0`；人工复核确认每项同时具有 Scope、验证或停止条件及类型化后续关闭证据，术语出现不算关闭。
- 根文档权威审查：`ROADMAP.md` 与 `TERMINOLOGY.md` 的 diff 只增加候选清单/最低防冲突语义边界，撤回 denied/CAS 的预判并分层评价；未新增 Blueprint 已接受事实或 Contract 字段/Artifact。BP00 明确要求后续逐节迁移、删除或降级越界语义。
- 验证时间：`2026-08-05T18:15:53+08:00`。交付候选提交形成后将再次对 frozen diff 重跑全部适用命令；任何后续实质修改使本记录失效。
- 独立审查：`PENDING_INDEPENDENT_REVIEW`。在总控回传精确候选 Commit 的无阻塞审查结论前，本切片不得 `accepted`，BP00 不得 `ready`。
