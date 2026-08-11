# BP00 项目权威与稳定内核基线

## 状态

`accepted`。repair Candidate 已由未参与修改者完成 0 blocker / 0 major / 0 minor 独立复核，并按仓库所有者授权通过严格 AcceptanceRecord、package-external trusted tuple、九路径同步与 closeout 验证完成 acceptance。canonical Blueprint、ADR 与 verifier bytes、identities 和 Digests 均未改变。BP01-BP05 保持 `planned`；本次未执行 BP01 readiness，也未形成 Contract、Application、TF00、Gate/Evidence、Kernel Freeze、Evaluation 或任何后继成熟度。

## Acceptance/closeout 授权

repair Candidate 的全部既有 finding 已关闭，独立复核结果为 0 blocker / 0 major / 0 minor。该结果只作为 Repository closeout 输入；review 本身不等于 acceptance。仓库所有者另行授权本次 acceptance，并把 package-external trusted authority identity 固定为 `veronica-repository-owner`、authority-issued AcceptanceRecord identity 固定为 `f3af9c5f-598e-48bd-ae90-1958d144db06`。verifier 从精确记录 bytes 重算的 trusted expected AcceptanceRecord Digest 为 `sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d`；package-external tuple 已完整匹配。tracked 同包声明和状态记录只证明自包含一致性，不自行建立 authenticity 或 release trust。

closeout 分为两个不可合并、不可 amend 的显式提交：

1. replan 只修改 `STATUS.md`、`plans/README.md` 与本计划；提交后 BP00 仍为 `in_progress`、BP01-BP05 仍为 `planned`，且 `spec/blueprint/ACCEPTANCE_RECORD` 必须不存在。
2. closeout 只可修改或创建以下九个路径：
   - `spec/blueprint/ACCEPTANCE_RECORD`
   - `STATUS.md`
   - `plans/README.md`
   - `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
   - `README.md`
   - `docs/README.md`
   - `docs/ROADMAP.md`
   - `docs/TERMINOLOGY.md`
   - `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`

AcceptanceRecord 严格使用 canonical Blueprint 已定义的 `veronica-blueprint-acceptance-v1` 格式、字段顺序、UTF-8 without BOM、LF 和 exactly one final LF，绑定当前 BlueprintRevision identity/Digest 与五个 ADR Decision Revision identities/Digests exactly once and in declaration order。`declared_record_digest` 只能由未修改的 verifier 对精确 bytes 重算后回填。AcceptanceRecord 是 immutable、VCS-neutral non-member；`spec/blueprint/README.md`、`00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`DECISIONS.md`、`AGENTS.md` 与 `verify_revision.py` 全部只读，其 identity、Digest 和内容对象必须保持不变。

五个同步文档和 BP05 计划只可把 BP00 `in_progress`、未 accepted 或等待审查的当前状态改为精确 BP00 revision 已 accepted；不得改变架构语义、BP05 Scope/Non-goals/owner/validation、依赖拓扑或成熟度顺序。整个 Blueprint Candidate 阶段仍未完成，因为 BP01-BP05 保持 `planned`；不得把 BP01 改为 `ready`/`in_progress`，也不得声称 Contract、Application、TF00、Gate/Evidence、Kernel Freeze、Evaluation 或后继成熟度已经开始。

## 目标

建立 Veronica 自有的候选概念审计、事实所有权、Contract stability surface、稳定内核候选、VCS-neutral Blueprint/GateSubject identity 与 Technology Feasibility Track 边界，为后继 Blueprint 切片提供唯一、可验收的架构起点。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- 项目定位与边界：[README.md](../README.md)。
- 项目级命名、路线图和参考边界：[TERMINOLOGY.md](../docs/TERMINOLOGY.md)、[ROADMAP.md](../docs/ROADMAP.md)、[REFERENCES.md](../docs/REFERENCES.md)。
- 本切片是首个 Blueprint 切片，不消费此前不存在的 BlueprintRevision；项目级文档中的候选领域陈述不是 accepted Blueprint 输入。

## Scope

### 项目权威与稳定事实

- 创建 `spec/blueprint/` 阅读入口、架构基线、稳定事实所有权和决策记录；定义 Business Application、Veronica、Provider 与逻辑基础设施的控制边界。
- 审计项目级命名及 ClientApplicationServicePrincipal、FactVersionRef、PlannedTargetRef、ExecutionIntent/Grant Snapshot、CapabilityScopeRef、WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation 与 InvocationAttempt 等候选概念，逐项决定 retain、merge、demote、rename 或 remove 并记录依据；不得预先赋予 WorkflowRun 或其他候选稳定 Kernel 身份。
- 对每个核心事实建立逻辑上下文与权威矩阵：唯一写入者、读模型/投影、原子事务成员、禁止跨越的写边界，以及同步事务、Outbox/Inbox、Saga/补偿或显式对账等跨上下文一致性与失败收敛方式。
- 区分 Authoritative State、Audit、Recording、Telemetry 的权威性、来源、追加/可变规则、可重建性、保留/删除和消费限制；后三者不得覆盖当前状态。
- 规范概念不等于一个代码 type/struct、不等于一张表，也不等于一个 API、Schema 或 service。语义边界保持强类型；只有在不丢失 authority、validation、compatibility 与 migration 边界时，实现和 Contract primitive 才可复用。

### Identity、scope 与 eligibility 基础责任

- 只为真正跨边界、允许独立实现或允许外部参与方扩展/注册的稳定 identity space 决定 open/closed、namespace owner、canonical encoding/normalization、冲突、保留前缀、版本、废弃、迁移和 fail-closed；记录 WorkOrderId 等普通内部 instance identity 反例，避免过度形式化。
- `CapabilityScopeRef` 只表达归属、可见与激活目标谱系，`OperationActorRef` 只表达主体身份；两者不授予 discovery、resolution、installation、activation 或 dispatch。独立授权/资格缺失、冲突或谱系不匹配时 fail closed。
- 将 Discoverability、Resolvability、Dispatchability 定义为不可互相替代的责任检查点并交由 BP02 细化；不预设线性生命周期、新 Contract 类型或无 UI 路径的豁免。
- 建立 applicability owner 规则：只有 accepted Blueprint/Contract 可按精确 Capability/Profile 封闭定义适用谓词；Provider、Module、Application 不得自报 `not_applicable`，未知/缺失映射 fail closed。

### Kernel 收缩与项目文档权威

- 形成互斥、穷尽且面向删减的 Kernel Admission Matrix：`Kernel Core`、`Platform Governance`、`Post-freeze`、`Adapter-private-or-removed`。逐项记录消费者、权威责任、纳入依据、删除/降级结果和未决证据；该矩阵不替代 BP02 的 Port/Profile 分类或后继冻结决定。
- 形成 Tenant product-scoped lineage ADR，列明候选解释、跨产品/ClientApplication/Tenant 关系、身份/数据隔离风险、迁移/兼容影响、选择理由和 Fixture；本计划不预判结论。
- 审计根 `README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`：保留项目介绍、阶段、职责、规范命名和最低防冲突边界；事实所有权、字段矩阵、状态转换、CAS 与并发语义必须先进入 canonical Blueprint。仅在候选已形成对应权威内容后作收缩性同步。
- 根 `AGENTS.md` 全程只读；若其含有应由 Blueprint/Contract 决定的领域断言或与 candidate 冲突，BP00 停止并转交独立 Repository maintenance slice。
- 固定 Kernel v1 WitnessScenarioRevision 的高层输入、输出和阶段边界，不展开 BP01/BP02 细节。

### Contract Stability Surface/Tier

- 形成 Contract Stability Surface/Tier ADR，至少评估 public application、public extension、internal cross-component、persistent internal schema、experimental 与 adapter-private 等候选 surface；本计划不预判任何现有术语属于哪一层。
- 对每个最终保留的 surface 明确 consumer、authority owner、compatibility/migration commitment、versioning、promotion、demotion 与 removal 规则；同名概念不能借实现复用跨越不同承诺。
- 将稳定性层级与 Kernel Admission、Capability Port/Profile 分类和成熟度分离；任一层级都不因出现在项目级文档、代码类型、数据库或 Schema 中自动获得公共兼容承诺。

### Blueprint 与 ADR identity

- 首次形成 BlueprintRevision 与 ADR Decision Revision 前，决定精确成员集合、稳定仓库相对路径排序、编码与换行、规范化、Digest 算法、Revision identity 生成/绑定、自引用规避、ADR 独立 identity/Digest、ADR 是否属于 BlueprintRevision 成员及单向绑定规则，并提供可重复命令或 Fixture。机器可读 Manifest 是可选方案。
- 核心 verifier 必须在不含 `.git` 与 Git object database 的自包含导出中，仅依赖 canonical members、revision metadata/member declaration、canonicalization rules/version、declared Digest 和可执行命令/Fixture，重算 canonical Digest 并与同包 `declared expected value` 匹配。
- Revision identity 从自包含 metadata 读取并验证 Digest 绑定；除非 ADR 选择 content-addressed identity，不要求从 canonical content 重算 identity。
- Fixture 必须证明：同一输入至少两次计算一致；任一 canonical member 改变后与原声明 mismatch；明确合成非成员文件的添加、删除、修改均不改变 Digest。交付白名单和该合成文件都不得预判真实成员关系。
- 核心一致性检查只证明 recomputed Digest 与同包声明一致，不证明 authenticity、official acceptance、Release Authority 或供应链信任。未来包外 trusted expected Digest 的签名/Attestation 验证必须与核心检查分离，其必要性、owner、Schema、消费阶段和 build metadata 由后继权威决定。
- BlueprintRevision 成员文本与 ADR Decision Revision 规范文本使用英文。翻译与本地化延期到独立计划，不属于 BP00 acceptance。
- 所有 GateSubject 必须 VCS-neutral 且 self-contained，消费 subject-owned Revision identity 与适用 canonical/content/artifact/package Digest。Git Commit、branch、tag、仓库路径或工作树位置只可作为独立、可选、非权威 provenance/location metadata，不得成为 subject identity、canonical Digest、必填验证输入或 applicability 判断。
- `GateSubjectRef` 的最终判别联合、分支和字段由未来 accepted Blueprint 与 Contract 决定；本计划维护不预造该联合，也不以 Repository artifact 类别恢复 Git 必填语义。
- Git Commit 只作为 Repository project-management provenance，不作为架构 identity、canonical Digest、成员、verifier 输入或内容消费类型。

### Technology Feasibility Track

- 定义 Technology Feasibility Track 在 Blueprint Candidate 内的架构位置：BP04 accepted 后，未来另行索引的 TF00 验证高风险技术假设，BP05 只消费其报告；TF00 不创建或拥有 Blueprint/Contract 事实，也不产生 Gate/Evidence、Application、选型锁或成熟度。
- BP04 负责形成明确假设、比较标准、失败/否决条件和候选技术 ADR；future TF00 只按另行索引计划执行可逆、受限的 feasibility work 并报告结果；BP05 负责判断报告是否覆盖适用假设，以及否决结果是否已由精确上游 owner 形成新的 Blueprint/ADR Revision。
- TF00 可以证明候选架构在列明条件下不可实现并否决候选，但不能用实现结果反向定义架构。缺失适用结果、关键假设未验证，或结果已否决上游而精确 owner 未修订时，BP05 必须停止且不得进入 CT00。

## Non-goals

- 不设计 BP01 的执行/Context/Workspace/Recovery、多 Agent 细节，BP02 的 Provider/Module/Port，或 BP03-BP05 的安全、可靠性、Evaluation、Witness 和 Freeze 细节。
- 不创建 Contract、Application、Module、运行时代码或翻译资产，不锁定 PostgreSQL、Temporal、Redis 或 Agent 框架。
- 不通过修改 lifecycle-neutral canonical content、项目级文档或 Repository review 本身建立 acceptance；本次只有严格 AcceptanceRecord、完整 bindings 与 package-external trusted tuple 全部匹配后才能把精确 BP00 revision 记录为 accepted。
- 不预先决定现有术语的 Kernel 或 Contract Stability Surface/Tier 归属，不把规范概念机械映射为独立 type/struct/table/API/Schema/service。
- 不强制特定建模流派、机器 Manifest、content-addressed identity、真实文件成员关系、最终 GateSubjectRef 字段联合或包外信任方案。
- 除“独立审查受限修复”已列明的唯一、非 canonical、无第三方依赖 `spec/blueprint/verify_revision.py` 外，不执行或创建 TF00、spike、Harness、运行时源码、其他脚本、依赖锁、部署或技术选型；该 verifier 不是 Contract、Application、平台 Gate/Evidence 或 authenticity authority，可行性工作必须等待 BP04 accepted 后的独立索引计划。

## 所有权边界

- replan 状态与记录：只修改本计划、`plans/README.md`、`STATUS.md`；AcceptanceRecord 和其他路径只读。
- closeout 写入边界：只修改“Acceptance/closeout 授权”列明的九个路径；其中 `README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md` 与 BP05 计划只同步 BP00 accepted 当前状态。
- Blueprint：`spec/blueprint/AGENTS.md`、`spec/blueprint/README.md`、`spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`。
- 本次审查修复 verifier：新增 `spec/blueprint/verify_revision.py`，明确为非 canonical 验证辅助文件。
- 收缩性同步：仅在 canonical candidate 已先形成对应权威内容后修改根 `README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。
- 本次 current-state 同步：`docs/README.md` 与 `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md` 仅限“独立审查受限修复”列明的各一句；除这两个限定句子外，根 `AGENTS.md`、`docs/README.md`、`docs/REFERENCES.md`、BP01-BP05、其他计划、`spec/contract/`、Application 实现路径和 `modules/` 只读。不创建 `START_HERE.md`。
- Technology Feasibility Track 的架构位置、责任接口和停止语义属于 BP00 Blueprint；具体 T1-T7 假设属于 BP04，future TF00 的执行资产与报告属于未来另行索引计划，BP00 不写入或预造。

## 验证与证据

- 事实/上下文矩阵证明每个事实只有一个写入权威、明确事务成员与跨边界失败收敛；状态/Audit/Recording/Telemetry 四层不可替代。
- Kernel Admission Matrix、Tenant lineage ADR、OperationActorRef 权威矩阵和项目级文档逐节 authority audit 均有选择理由、负向 Fixture、删减结果与独立架构审查。
- identity space 矩阵含纳入依据和普通 instance 反例；ScopeRef/ActorRef 无授权负向 Fixture、三 eligibility checkpoint/无 UI Fixture、applicability 未知/缺失 Fixture 全部 fail closed。
- 候选概念审计逐项具有 retain/merge/demote/rename/remove 结果与依据，不预设 WorkflowRun 或其他术语的 Kernel 身份；每个规范概念与实现/Contract primitive 的复用关系证明未丢失 authority、validation、compatibility 或 migration 边界。
- Contract Stability Surface/Tier ADR 至少比较六类候选 surface，并逐项记录 consumer、compatibility/migration commitment、versioning、promotion/demotion/removal；任何现有术语的归属均由证据决定。
- canonical evidence 记录成员声明、规范化/算法/identity 规则、自引用检查、两次稳定计算、成员变化 mismatch、合成非成员三种不变操作，以及完全无 Git object database 的可执行导出验证。
- GateSubject evidence 在完全无 `.git` 的自包含验证输入中，以 subject-owned identity 与适用 Digest 完成主体识别、完整性验证和解析；GateDefinitionRevision、VCS-neutral subject metadata 与适用 typed inputs 按 accepted applicability predicate 完成 applicability 检查。上述任一判断均不依赖 Git；添加、删除或改变可选 Git provenance/location metadata 不改变 canonical Digest 或适用性。
- Digest 证据明确同包声明不构成信任；任何包外真实性/发布信任步骤单独记录并只在后继权威明确选择后执行。
- Technology Feasibility Track ADR 明确 BP04、future TF00、BP05 的单向责任、非权威/可否决边界、缺失或否决结果的停止语义，以及不得反向定义 Blueprint、替代 Gate/Evidence 或形成成熟度的负向检查。
- 记录实际路径、变更相关验证、BlueprintRevision/ADR identities 与 Digests、偏差、剩余风险和独立架构审查；Repository review 不成为 Blueprint freeze 或平台 Gate。

## 当前 Accepted BP00 记录

BP00 当前为 `accepted`。英文 lifecycle-neutral revision、五个 ADR Decision Revisions、独立 AcceptanceRecord 与 package-external trusted tuple 已按 canonical consumer precedence 完整闭合；0 blocker / 0 major / 0 minor 独立复核、偏差、风险和 writer 验证已记录。该结论只接受精确 BP00 revision，不构成整个 Blueprint Candidate 阶段完成、Blueprint freeze、Contract authority、Application、平台 Gate/Evidence、Kernel Freeze、Evaluation 或后继成熟度。

### Semantic identities

| 类型 | Identity | Canonical Digest |
|---|---|---|
| Accepted BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0002` | `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06` |
| Tenant lineage ADR Decision Revision | `ADR-BP00-001-R2` | `sha256:90659a04bd4c088ad4ff0e3149f4c833d6aa63ddc3c271f09c10476aa17b9566` |
| Contract Stability ADR Decision Revision | `ADR-BP00-002-R2` | `sha256:71176035d883da0e4e6f6dd80b4a8d39579bdf35ecf0123cd71c769fc90625d5` |
| Blueprint/ADR identity ADR Decision Revision | `ADR-BP00-003-R2` | `sha256:adc3174c9dd1afbf6e2bf1e7895e2ef7dd03a76d9dccacad26d872024a0f89d7` |
| GateSubject ADR Decision Revision | `ADR-BP00-004-R2` | `sha256:da36388b155cecc3101e64b9786860861614edd8e049dbe9bdf721baee5dfc8f` |
| Technology Feasibility Track ADR Decision Revision | `ADR-BP00-005-R2` | `sha256:c90a32916e9c7c9f53c4518f27287efa6efb69099449ce55b9ac1860c3152b75` |
| AcceptanceRecord | `f3af9c5f-598e-48bd-ae90-1958d144db06` | `sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d` |

### 实际路径

- closeout replan 增量路径：`STATUS.md`、`plans/README.md`、`plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`。
- closeout 实际路径与授权路径精确一致：`spec/blueprint/ACCEPTANCE_RECORD`、上述三份状态/计划文档、`README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`、`plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`。
- 前次唯一 minor 修复增量路径：`STATUS.md`、`plans/README.md`、`plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`；该次未修改 `spec/blueprint/` 或其他路径。
- 状态与计划：`STATUS.md`、`plans/README.md`、`plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`、`plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`。
- canonical Blueprint 与目录规则：`spec/blueprint/AGENTS.md`、`spec/blueprint/README.md`、`spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`。
- 非 canonical verifier：`spec/blueprint/verify_revision.py`。
- 收缩性与 current-state 同步：`README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。

### Writer 自检结果

- closeout 增量路径与授权九路径精确一致；AcceptanceRecord 严格字段顺序、UTF-8 without BOM、LF 和 exactly one final LF 通过，self-digest 重算匹配声明。
- package-external authority/record/digest tuple 的 accepted consumption 通过；缺失 trust 或 authority、record、digest 任一错配均非零拒绝。同包 record 仍不自行证明 authenticity。
- canonical Blueprint 与五个 ADR 连续两次稳定重算，完全无 `.git` 的导出 accepted consumption 通过；AcceptanceRecord 作为 non-member 未改变 Blueprint/ADR Digests。
- 相对 acceptance 输入，`spec/blueprint/README.md`、`00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`DECISIONS.md`、`AGENTS.md` 与 `verify_revision.py` 内容对象完全未变。
- BP00=`accepted`、BP01-BP05=`planned`；本次没有执行 BP01 readiness，成熟度负向边界、Markdown 本地链接、whitespace/diff 与提交检查通过。
- 前次 minor 增量实际路径精确为三份状态/计划文档；canonical Blueprint、非 canonical verifier、semantic identities 与 Digests 均未修改。
- 累计实际路径与 15 个授权路径精确一致；本次五份状态同步文档与 BP05 计划只修改获准的当前状态句，其他只读输入、BP01-BP04、Contract、Application、Module 和外部路径未修改。
- whitespace/diff、canonical UTF-8/LF/final-LF 和全仓 Markdown 本地链接检查通过；新 Candidate 的五个 ADR 与 Blueprint Digest 均连续两次稳定重算并匹配声明。
- 完全无 `.git` 或 Git object database 的自包含导出连续两次读取 Revision identity、解析全部成员并重算相同 Digests；合成非成员添加、修改、删除均保持 Blueprint Digest 不变。
- canonical member、Revision identity 与五个 ADR payload mutation 均非零 mismatch；missing/surplus final LF、CRLF、BOM、invalid UTF-8、duplicate/missing metadata marker/field、duplicate/missing ADR marker、producer read failure 及 member symlink escape 全部非零拒绝，未通过 pipeline 掩盖内部失败。
- AcceptanceRecord 正向 Fixture 只有在完整 identity/Digest bindings 与包外 trusted authority/record identity/expected Digest 全匹配时可消费；缺失记录或 trust、candidate/unknown decision、identity/Digest 错配、重复/冲突、篡改，以及篡改后重算内部 Digest 但不匹配 trusted input 均非零拒绝。
- authority、Kernel Admission、identity/scope/eligibility/applicability、四层信息模型、Technology Feasibility Track、Witness 阶段和成熟度负向边界完成 writer 语义核对；这些检查仍不是独立复审、acceptance、Gate/Evidence 或成熟度。

### 偏差与待关闭项

- repair Candidate 的独立复核结果为 0 blocker / 0 major / 0 minor，既有 finding 全部关闭；该结果只是 Repository closeout 输入，acceptance 另外要求的 owner 授权、严格记录、包外 trusted tuple 与全部验证现均已闭合。
- 本次 replan 没有架构 Scope 偏差；唯一新增内容是精确 acceptance authority/record identity、两提交顺序、九路径白名单及同步/成熟度限制。Git Commit 继续只存在于任务上下文和 Repository provenance，不进入 tracked 内容 identity 或 acceptance binding。
- 前次 repair replan 精确增加唯一非 canonical verifier 及两个 current-state 同步路径，架构 Scope 未扩大；但 Non-goals 的无例外脚本禁令没有同步该 verifier 例外，构成当前独立复审确认的唯一 ProjectControl 文字偏差。
- 原独立审查的 0 blocker / 2 major / 1 minor 已由 repair Candidate 实质关闭；本次独立复审为 0 blocker / 0 major / 1 minor。该唯一 minor 已在三份状态/计划文档内窄修复，未修改 canonical Blueprint、verifier、semantic identity 或 Digest，也未创建新文件。
- closeout 已按 replan 完成，无未关闭 review finding 或架构 Scope 偏差；AcceptanceRecord 是唯一新增 non-member，其他八个路径只记录或同步 BP00 accepted 当前状态，canonical/ADR/verifier 未修改。
- AcceptanceRecord 的 binding、consumer precedence 与 fail-closed 规则已定义；包外 trusted input 的具体签名/Attestation、Release Authority 和供应链机制仍由后继权威决定。同包 Digest 只证明一致性，不证明 authenticity。

## 停止条件

- 仓库所有者未另行明确派发、适用输入漂移或必要审查存在未关闭 finding。
- 正式术语、事实所有权、Business/Platform/Provider 边界、逻辑上下文/事务/一致性或状态分层不能唯一解释。
- identity、ScopeRef/ActorRef、eligibility 或 applicability 必须通过默认允许、所有 ID 公共化、Provider 自报或项目级文档补写才能成立。
- Kernel Admission 或候选概念审计无法产生 retain/merge/demote/rename/remove 结果，Tenant lineage 或 Stability Surface/Tier 必须由根文档预判，或根文档/根规则必须继续承担 Blueprint/Contract 语义。
- canonical members、identity/Digest、自引用、无 Git 导出、VCS-neutral GateSubject、正负 Fixture 或同包声明的信任边界任一无法闭合。
- Stability Surface/Tier 无法为 consumer、compatibility/migration、versioning、promotion/demotion/removal 建立单一责任，或规范概念必须机械等同于代码/存储/API 单元才能成立。
- Technology Feasibility Track 无法保持 BP04 假设 -> future TF00 非权威报告 -> BP05 消费的单向关系，或 TF00 必须拥有架构事实、形成 Gate/成熟度、锁定选型或反向修补 Blueprint 才能成立。
- 必须创建 Contract/Application/Module/翻译、修改根 `AGENTS.md` 或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不删除失败证据或重写历史。

## 剩余风险

- BP00 已 accepted，但 BP01 readiness 尚未执行且 BP01-BP05 仍为 `planned`；整个 Blueprint Candidate 阶段和所有后继成熟度均未完成。
- 后继执行、能力、安全和可靠性设计仍可能暴露需要新 BP00/ADR Revision 的事实边界。
- GateSubjectRef 最终判别联合、Contract Schema、包外 trust 机制和规范概念到实现 primitive 的复用映射仍由后继权威决定。
- 技术基础尚未完成版本、许可证、来源、安全、供应链、升级、替代和成本评估。
- future TF00 尚未索引或执行；候选技术的可行性、失败模式与否决结果未知，且报告即使成功也不能证明架构、Contract 或成熟度。
