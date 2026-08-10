# BP00 项目权威与稳定内核基线

## 状态

`ready`。适用输入、范围、所有权和验证已确认可派发，但 Blueprint 尚未开始。只有仓库所有者未来另行明确派发并发生 `ready -> in_progress` 时，writer 才从当时未漂移的 HEAD 临时锁定 execution baseline 于可见任务上下文。

## 目标

建立 Veronica 自有的术语、事实所有权、稳定内核候选与 Git-independent Blueprint identity，为后继 Blueprint 切片提供唯一、可验收的架构起点。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- 项目定位与边界：[README.md](../README.md)。
- 项目级命名、路线图和参考边界：[TERMINOLOGY.md](../docs/TERMINOLOGY.md)、[ROADMAP.md](../docs/ROADMAP.md)、[REFERENCES.md](../docs/REFERENCES.md)。
- 本切片是首个 Blueprint 切片，不消费此前不存在的 BlueprintRevision；项目级文档中的候选领域陈述不是 accepted Blueprint 输入。

## Scope

### 项目权威与稳定事实

- 创建 `spec/blueprint/` 阅读入口、架构基线、稳定事实所有权和决策记录；定义 Business Application、Veronica、Provider 与逻辑基础设施的控制边界。
- 固定项目级命名及 ClientApplicationServicePrincipal、FactVersionRef、PlannedTargetRef、ExecutionIntent/Grant Snapshot、CapabilityScopeRef、WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation 与 InvocationAttempt 等最低边界；四类 CapabilityScopeRef 使用互斥谱系字段，既有事实版本与 expected-absent planned target 使用互斥信封。
- 对每个核心事实建立逻辑上下文与权威矩阵：唯一写入者、读模型/投影、原子事务成员、禁止跨越的写边界，以及同步事务、Outbox/Inbox、Saga/补偿或显式对账等跨上下文一致性与失败收敛方式。
- 区分 Authoritative State、Audit、Recording、Telemetry 的权威性、来源、追加/可变规则、可重建性、保留/删除和消费限制；后三者不得覆盖当前状态。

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

### Blueprint 与 ADR identity

- 首次形成 BlueprintRevision 与 ADR Decision Revision 前，决定精确成员集合、稳定仓库相对路径排序、编码与换行、规范化、Digest 算法、Revision identity 生成/绑定、自引用规避、ADR 独立 identity/Digest、ADR 是否属于 BlueprintRevision 成员及单向绑定规则，并提供可重复命令或 Fixture。机器可读 Manifest 是可选方案。
- 核心 verifier 必须在不含 `.git` 与 Git object database 的自包含导出中，仅依赖 canonical members、revision metadata/member declaration、canonicalization rules/version、declared Digest 和可执行命令/Fixture，重算 canonical Digest 并与同包 `declared expected value` 匹配。
- Revision identity 从自包含 metadata 读取并验证 Digest 绑定；除非 ADR 选择 content-addressed identity，不要求从 canonical content 重算 identity。
- Fixture 必须证明：同一输入至少两次计算一致；任一 canonical member 改变后与原声明 mismatch；明确合成非成员文件的添加、删除、修改均不改变 Digest。交付白名单和该合成文件都不得预判真实成员关系。
- 核心一致性检查只证明 recomputed Digest 与同包声明一致，不证明 authenticity、official acceptance、Release Authority 或供应链信任。未来包外 trusted expected Digest 的签名/Attestation 验证必须与核心检查分离，其必要性、owner、Schema、消费阶段和 build metadata 由后继权威决定。
- BlueprintRevision 成员文本与 ADR Decision Revision 规范文本使用英文。翻译与本地化延期到独立计划，不属于 BP00 acceptance。
- Git Commit 只作为 Repository provenance，不作为架构 identity、canonical Digest、成员或 verifier 输入。

## Non-goals

- 不设计 BP01 的执行/Context/Workspace/Recovery、多 Agent 细节，BP02 的 Provider/Module/Port，或 BP03-BP05 的安全、可靠性、Evaluation、Witness 和 Freeze 细节。
- 不创建 Contract、Application、Module、运行时代码或翻译资产，不锁定 PostgreSQL、Temporal、Redis 或 Agent 框架。
- 不把候选逻辑上下文、Kernel Admission 分类、Tenant lineage、identity 算法或项目级文档现状写成已接受事实。
- 不强制特定建模流派、机器 Manifest、content-addressed identity、真实文件成员关系或包外信任方案。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Blueprint：`spec/blueprint/AGENTS.md`、`spec/blueprint/README.md`、`spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`。
- 收缩性同步：仅在 canonical candidate 已先形成对应权威内容后修改根 `README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。
- 根 `AGENTS.md`、`docs/README.md`、`docs/REFERENCES.md`、其他计划、`spec/contract/`、Application 实现路径和 `modules/` 只读。不创建 `START_HERE.md`。

## 验证与证据

- 事实/上下文矩阵证明每个事实只有一个写入权威、明确事务成员与跨边界失败收敛；状态/Audit/Recording/Telemetry 四层不可替代。
- Kernel Admission Matrix、Tenant lineage ADR、OperationActorRef 权威矩阵和项目级文档逐节 authority audit 均有选择理由、负向 Fixture、删减结果与独立架构审查。
- identity space 矩阵含纳入依据和普通 instance 反例；ScopeRef/ActorRef 无授权负向 Fixture、三 eligibility checkpoint/无 UI Fixture、applicability 未知/缺失 Fixture 全部 fail closed。
- canonical evidence 记录成员声明、规范化/算法/identity 规则、自引用检查、两次稳定计算、成员变化 mismatch、合成非成员三种不变操作，以及完全无 Git object database 的可执行导出验证。
- Digest 证据明确同包声明不构成信任；任何包外真实性/发布信任步骤单独记录并只在后继权威明确选择后执行。
- 记录实际路径、变更相关验证、BlueprintRevision/ADR identities 与 Digests、偏差、剩余风险和独立架构审查；Repository review 不成为 Blueprint freeze 或平台 Gate。

## 停止条件

- 仓库所有者未另行明确派发、适用输入漂移或必要审查存在未关闭 finding。
- 正式术语、事实所有权、Business/Platform/Provider 边界、逻辑上下文/事务/一致性或状态分层不能唯一解释。
- identity、ScopeRef/ActorRef、eligibility 或 applicability 必须通过默认允许、所有 ID 公共化、Provider 自报或项目级文档补写才能成立。
- Kernel Admission 无法产生删减结果，Tenant lineage 必须由根文档预判，或根文档/根规则必须继续承担 Blueprint/Contract 语义。
- canonical members、identity/Digest、自引用、无 Git 导出、正负 Fixture或同包声明的信任边界任一无法闭合。
- 必须创建 Contract/Application/Module/翻译、修改根 `AGENTS.md` 或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不删除失败证据或重写历史。

## 剩余风险

- 后继执行、安全和可靠性设计可能暴露需修订的稳定事实边界。
- 技术基础尚未完成版本、许可证、安全、供应链、升级和替代评估。
- canonical members、算法、identity、Fixture、包外信任方案、Kernel Admission 结果和 Tenant lineage 均尚未决定或验证。
- 项目级文档仍含候选领域陈述；在 canonical authority 形成前只能作为待审计输入。
