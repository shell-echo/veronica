# BP00 项目权威与稳定内核基线

## 状态

`ready`。PC10 Git-independent Blueprint identity and Digest verification hardening 已从 baseline `ecfba8d37629fffcd907cfc5f5675182e2f34a3f` 形成计划 Commit `cfd63ec7cb186ad8d1813867b948fc5f300a7a25`、原 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c`、replan `a5b869af3149015dcff60ea8286880ab12f9a3b3`、corrected candidate `31626222ba1344361ada4bbca56a6f69d3b8dab0` 与 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0`；reviewer 对 corrected candidate 重新独立只读审查为 blocker=`0`、major=`0`、minor=`0`，原 Major 已关闭且无新增 finding。closeout Parent 精确为 corrected candidate，提交路径精确为 `STATUS.md`、`plans/README.md` 与 PC10 计划，冻结验证通过。PC10 当前为 `accepted`，本独立 readiness Commit 以该 closeout 为当前 readiness source 且不预写自身 SHA；PC08 及更早 source 只保留为历史。Blueprint 尚未开始，BP00 execution baseline 仍未锁定；未来必须由仓库所有者另行明确派发，并在实际 `ready -> in_progress` 时按当时未漂移 HEAD 锁定。本状态不形成 Blueprint Candidate/Revision、ADR、Contract、Application、Module、GateResult/Evidence 或任何平台成熟度。

## 目标

建立 Veronica 自有的术语、事实所有权和稳定内核候选，为后继 Blueprint 切片提供唯一、可验收的架构起点。

## Scope

- 创建 Blueprint 阅读顺序、文档索引、架构基线和决策记录。
- 定义 Business Application、Veronica 与 Provider 的事实及控制权边界。
- 固定项目级命名规则，以及 ClientApplicationServicePrincipal、FactVersionRef、PlannedTargetRef、ExecutionIntent、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、CapabilityScopeRef、WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 等对象的最低定义；四类 CapabilityScopeRef 使用互斥谱系字段矩阵，既有事实版本与 expected-absent planned target 使用互斥信封，禁止无类型限定的 `Run` 或自由文本事实版本。
- 为真正跨边界、允许独立实现或允许外部参与方扩展/注册的稳定 identity space 建立纳入标准和治理责任：逐项决定 open/closed、namespace owner、canonical encoding/normalization、冲突、保留前缀、版本、废弃、迁移和 fail-closed 规则；同时列明普通内部 instance identity（例如 WorkOrderId）不自动纳入开放扩展治理的反例，禁止把所有 ID 过度形式化。
- 明确 `CapabilityScopeRef` 只表达能力归属、可见与激活目标谱系，`OperationActorRef` 只表达主体身份；两者单独或组合都不授予 discovery、resolution、installation、activation、dispatch 或其他运行权限，后继权威输入未知、缺失、冲突或谱系不匹配时必须 fail closed。
- 将 Discoverability、Resolvability、Dispatchability 作为三个独立且不可互相替代的 eligibility checkpoints 交给后继 BP02 细化；它们不是预设线性生命周期、状态机或新 PascalCase 类型。内部或无 UI 流程可以没有用户可见 discovery，但 resolution/dispatch 仍必须执行等价 scope、exposure policy 和适用授权检查。
- 建立 applicability owner 规则：只有未来 accepted Blueprint/Contract 可以按精确 Capability/Profile 类别封闭定义适用谓词；Provider、Module 或 Application 不得自行删减或声明 `not_applicable`，未知类别、缺失映射或未解析输入必须 fail closed。
- 固定 Conversation、ConversationBranch、WorkspaceRevision、Artifact、TechnicalUsageEntry、SettlementEvidence 和 NoUsageAttestation 的权威类别与最低归属，不提前定义完整生命周期。
- 定义稳定内核纳入/排除标准、逻辑基础设施角色和技术选型 ADR 状态。
- 为核心事实形成可验证的逻辑上下文与权威矩阵：每个逻辑上下文列出唯一权威写入者、允许的读模型/投影、原子事务成员和禁止跨越的写边界；跨上下文关系必须选择并说明同步事务、追加式事件、Outbox/Inbox、Saga/补偿或显式对账等一致性模型及失败收敛方式。Blueprint 可以采用最适合 Veronica 的名称，不强制使用 DDD Bounded Context 或 Aggregate Root。
- 区分 Authoritative State、Audit、Recording 与 Telemetry：分别固定其权威性、写入来源、可变/追加规则、可重建性、保留/删除边界和消费限制，明确 Audit、Recording、Telemetry 均不得反向覆盖 Authoritative State。
- 建立面向删减与责任审计的 Kernel Admission Matrix，将候选能力互斥映射为 `Kernel Core`、`Platform Governance`、`Post-freeze`、`Adapter-private-or-removed`：Kernel Core 只保留跨场景执行必需的稳定语义，Platform Governance 只保留跨边界治理责任，Post-freeze 保留不需要参与首个 Kernel 冻结的场景/产品能力，Adapter-private-or-removed 收纳实现私有或缺少平台纳入依据的候选。矩阵必须记录纳入理由、消费者、权威责任、删除/降级结果和未决证据，服务于收缩而不是为既有清单提供保留理由；它不能替代 BP02 的精确 Port/Profile 分类和后续正式冻结决定。
- 形成 Tenant product-scoped lineage ADR，明确待决问题、候选解释、跨产品/ClientApplication/Tenant 关系、身份与数据隔离风险、迁移/兼容影响和验收 Fixture；本计划不预判 ADR 结论，也不把现有根文档中的 Tenant 描述提升为已接受事实。
- 审计根 `README.md`、`docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md` 的现有内容，将项目介绍、项目级阶段、职责、规范命名和最低防冲突边界与应由 Blueprint/Contract 拥有的事实所有权、字段矩阵、状态转换和并发语义分开。只有 canonical Blueprint 候选已经形成相应权威内容后，才允许对这三份项目级文档作收缩性同步；它们不得反向成为 Blueprint 或 Contract authority。
- 根 `AGENTS.md` 对 BP00 全程只读。BP00 只检查其中是否仍存在本应由 Blueprint/Contract 决定的平台领域断言，或是否与当前 BP00 candidate 冲突；命中任一情况立即将 BP00 保持为 `blocked`，建立独立 Repository ProjectControl maintenance slice 后再恢复，不得由 BP00 自行修改根规则。
- 固定 Kernel v1 WitnessScenarioRevision 的高层输入、输出和阶段边界，不展开具体 AgentRuntime 或 Module 语义。
- 首次形成 BlueprintRevision 与 ADR Decision Revision 前，定义确定且可重复执行的 canonical 规则：列明 BlueprintRevision 精确成员集合；按稳定仓库相对路径排序；固定文本/结构化内容的编码与换行；定义规范化规则和 Digest 算法；定义 Revision identity 的生成、Digest 绑定和验证；规避成员内容、identity、Digest 或 Git Commit 之间的自引用；为每个 ADR 形成独立 Decision Revision identity + canonical Digest，并明确 ADR 是否属于 BlueprintRevision 成员及其单向绑定关系；提供可重复计算命令或 Fixture。机器可读 Manifest 可以作为 Blueprint 选择的方案，但不是计划预设或必需交付格式。
- 核心 Git-independent verifier 必须在完全不含 `.git` 与 Git object database 的临时导出目录中运行，并且只能依赖 BP00 最终接受的 canonical members、自包含 revision metadata/member declaration、canonicalization rules/version、declared Digest 和可执行命令或 Fixture；不得要求 Commit、tree、blob、index、ref、tag、Git 配置或其他 Git object database 输入。verifier 必须重新计算 canonical Digest，并与自包含元数据提供的 `declared expected value` 精确匹配；这项核心检查只证明 recomputed Digest 与声明的期望值一致，不为同包声明建立信任。
- Revision identity 必须能从自包含 revision metadata 读取，并按 BP00 最终接受的规则验证其与 canonical Digest 的绑定。除非 BP00 ADR 明确选择 content-addressed identity，否则不得要求 verifier 从 canonical content 重新计算 Revision identity；本计划不预判 identity 格式或算法。
- canonical Digest Fixture 必须证明：同一完整输入至少两次独立计算产生相同 Digest；改变任一 canonical member 后与原 `declared expected value` mismatch；Fixture 明确声明一个合成非成员文件，并证明添加、删除或修改该文件均不改变 Digest。非成员 Fixture 不得预判 `spec/blueprint/README.md`、未来翻译文件或任何现有/未来真实路径的成员关系，精确成员集合仍由 BP00 决定。
- 临时 `git init` 或以不同 Commit metadata 重新提交相同导出内容只能作为可选辅助反例，不能成为核心 Fixture 或必需 verifier；不得修改 global/local Git 配置，不得依赖持久 Git 状态，并且不得在 Veronica 仓库留下嵌套 Git repository、脚本、Fixture 或其他资产。
- canonical Digest 核心一致性检查只证明 recomputed Digest 与同包 `declared expected value` 一致，不单独证明真实性、官方 acceptance、发布授权或供应链可信度；攻击者仍可能同时修改 canonical content 与同包声明值。未来若由包外签名、Attestation、Release Authority 或其他独立信任锚提供 trusted expected Digest，基于该值的真实性或发布信任验证必须与核心一致性检查分离。该步骤及供应链策略、Application build metadata 或 `source_git_commit` 的必要性、owner、Schema 和消费阶段，留给未来 accepted Blueprint、Contract、安全与发布治理决定，不由 BP00 本基础切片预判或实现。
- BlueprintRevision 的规范成员文本与 ADR Decision Revision 的规范文本必须使用英文。Blueprint 交付路径白名单只约束 Repository 写入所有权，不等于 BlueprintRevision 成员集合；本切片仍须明确决定精确成员集合、ADR 是否属于该集合，以及 BlueprintRevision 与 ADR Decision Revision 各自独立的 identity 和 canonical Digest。
- 将翻译与本地化延期到未来独立计划；不创建翻译资产、翻译状态或翻译 Digest，不把翻译纳入 BP00 交付或 acceptance 条件。
- 明确 Repository Git Commit、BlueprintRevision identity + canonical Digest、ADR Decision Revision + canonical Digest 的成员、权威和消费边界，三者互不替代；Git Commit 只保存并锚定 Repository provenance，不能充当任一架构 identity、canonical Digest 或 Git-independent verifier 的必需输入。`plans/` 与 `STATUS.md` 中既有 Git Hash 继续作为 Repository ProjectControl 历史保留，不清理、不替换或重写。

## Non-goals

- 不设计 Prompt 组装、ExecutionContextRevision、长期 Memory、RecoveryCheckpoint、多 Agent 协调或 Workspace 合并细节。
- 不设计 Provider、Module、Model、Tool、Skill 或 Sandbox 具体 Port。
- 不完成安全、可靠性、SLO、Evaluation 或 Extension Freeze 细节。
- 不创建或修改 Contract、Application、`modules/` 或任何实现。
- 不把 PostgreSQL、Temporal、Redis 或候选 Agent 框架直接确定为已准入依赖。
- 不要求采用 DDD Bounded Context、Aggregate Root 或其他特定建模流派的术语；只要求权威、写入、事务和一致性边界可验证。
- 不把计划中的逻辑上下文划分、四类 Kernel Admission Matrix、Tenant product-scoped lineage 候选结论或根文档审计结论写成已接受 Blueprint 事实。
- 不把所有普通内部 instance identity 纳入开放 namespace/extension 治理，不在没有跨边界扩展依据时为 WorkOrderId 等对象发明 Registry、迁移协议或公共编码承诺。
- 不把 Discoverability、Resolvability、Dispatchability 定义为线性状态机、Capability 生命周期或新的 PascalCase Contract 类型，不由 BP00 列出每个具体能力的 dispatch 谓词。
- 不修改根 `AGENTS.md`；发现其平台领域断言或 candidate 冲突时只允许阻塞并转交独立 ProjectControl maintenance slice。
- 不在计划阶段强制机器可读 Blueprint Manifest、预写尚未形成的 Revision identity/Digest 或用 Git Commit 替代 canonical 规则。
- 不依赖 `.git`、Git object database、Commit/tree/blob/index/ref/tag 或 Git 配置完成核心 BlueprintRevision identity/Digest 验证；可选临时 Git 反例不成为核心 Fixture，也不在仓库留下资产。
- 不在没有 BP00 ADR 明确选择 content-addressed identity 时要求从 canonical content 重算 Revision identity；只要求读取自包含 identity 并验证其 canonical Digest 绑定。
- 不预判 `spec/blueprint/README.md`、未来翻译或任何其他真实文件是否属于 canonical members；交付路径白名单和非成员合成 Fixture 都不能替代最终 member declaration。
- 不把 recomputed Digest 与同包 `declared expected value` 的匹配解释为信任、真实性、官方 acceptance、发布授权或供应链证明，也不把该同包声明自动称为 trusted expected Digest。不实现包外真实性或发布信任验证，不决定签名、Attestation、Release Authority、其他独立信任锚、供应链策略、Application build metadata 或 `source_git_commit` 的必要性、owner、Schema 或消费阶段。
- 不创建 `README.zh-CN.md`、任何 `*.zh-CN.md`、翻译目录、翻译治理或翻译工具；翻译与本地化不属于本切片 acceptance。

## 权威输入与就绪条件

- 当前项目级文档：`AGENTS.md`、`README.md`、`docs/README.md`、`docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`STATUS.md`、`docs/REFERENCES.md`。
- PC06 计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3` 的 Parent 精确为 `12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`，只索引 Specification 与实现布局治理并撤回 BP00 readiness；候选 Commit `1c1cd343980fdb9c95885ca31db33feb31cb7780` 的 Parent 精确为计划 Commit，独立只读审查为 blocker=`0`、major=`0`、minor=`0`。PC06 closeout `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 的 Parent 精确为候选，提交路径精确为 `STATUS.md`、`plans/README.md` 与 PC06 计划，冻结验证通过，PC06 当前为 `accepted`。
- PC05 当前为 `accepted`；原候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 的独立审查结论 blocker=`0`、major=`1`、minor=`0` 保留为历史失败输入。replan `c6c1f0b5b1987ec070a583f5f2a16290b82d0e81` 后的修正候选 `355df87dfceee08b7b8e79f753a21ba0d92b6cdb` 经重新独立审查得到 blocker=`0`、major=`0`、minor=`0`，原 BP04 路径 finding 已关闭且无新 finding；PC05 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 的 Parent 精确为该修正候选，并已通过冻结验证。
- PC07 当前为 `accepted`。计划 `39259899851a466e630979f9753888bf77a1866b`、原 candidate `990b72ff348a06c8f1a1a17876fd4fecf2866ec4`、replan `b9a5cb0260d285ff9bc6a76582374663832d3c23`、corrected candidate `7f15ba8b0bd08b87ab7f6ff15485daca51411e98` 与 closeout `ba07f578d16dcba10450bcab1f629ca6797dd71c` 形成完整线性链；reviewer threadId=`019fda0d-3044-7133-b017-26c24a56ee3f`、hostId=`local` 的两次精确审查依次为 blocker=`0`、major=`1`、minor=`0` 和 blocker=`0`、major=`0`、minor=`0`，原 Major 已关闭且无未关闭 finding。closeout 已冻结，曾支撑 PC08 前的 BP00 readiness；现在只保留为历史 readiness source，不形成 BP00 execution baseline 或任何平台成熟度。
- PC08 当前为 `accepted`。启动与 execution baseline 为 `3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`；计划 Commit `95eac946b36012aa59cff04da4028f807e2c271c`、候选 `734c07db41cddcc279a06ae94b2d01683f36cee0` 与 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 形成精确线性链。候选获得 0/0/0 独立只读审查，closeout 的 Parent 精确为候选且提交路径精确为 `STATUS.md`、`plans/README.md` 和 PC08 计划；冻结验证通过。
- PC09 当前为 `accepted`。启动与 execution baseline 为 `e6f0e20d43aab7fa880724ea8a7872d134b4e71a`；计划 Commit `1154eeecc240c43a7ca008156968f76825946145`、候选 `a0ad345ecd7fc7b941d1a8b6b9fb6d86899dfe45` 与 closeout `ecfba8d37629fffcd907cfc5f5675182e2f34a3f` 形成精确线性链，候选独立只读审查为 0/0/0 且无未关闭 finding。PC09 只关闭 BP02 计划歧义，不形成 BP00 execution baseline 或平台成熟度。
- PC10 当前为 `accepted`。启动与 execution baseline 精确为 PC09 closeout `ecfba8d37629fffcd907cfc5f5675182e2f34a3f`；计划 Commit `cfd63ec7cb186ad8d1813867b948fc5f300a7a25`、原 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c`、replan `a5b869af3149015dcff60ea8286880ab12f9a3b3`、corrected candidate `31626222ba1344361ada4bbca56a6f69d3b8dab0` 与 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 形成精确线性链。corrected candidate 重新独立审查为 blocker=`0`、major=`0`、minor=`0`，原 Major 已关闭且无新增 finding；closeout Parent/三路径和冻结验证通过，并成为本 readiness 的当前 source。
- PC01 已完成且保持 `accepted`；当前规则不依赖仓库专用校验脚本。
- PC02 已经普通独立审查确认无阻塞并标记为 `accepted`。其 closeout Git Commit `e707ebc3177427dcee4c6b11b9a681eff0ca802e` 保留为历史 `readiness source commit`，只解释 `ee4a5dd...` 的历史 readiness 判断，不形成 Blueprint/Contract authority，也不是 BP00 的 `execution baseline commit`。
- BP00 是首个 Blueprint 切片，不消费此前不存在的 BlueprintRevision。其交付必须首次形成精确 BlueprintRevision identity + canonical Digest，并为实际作出的架构决定形成精确 ADR Decision Revision + canonical Digest；Git Commit 只锚定仓库交付，不替代两类架构身份。
- 历史 readiness source 后存在完整中间治理链：`ee4a5dd9cfbb0b12d7ee683774e9c40b0341e535` 仅形成 BP00 readiness 记录；`84e6f98e7a5e1abcd9b59390c4959970274ef78f` 仅增加非权威 OpenCode 参考与 PC03 计划；`029a5b10c5c2a48117a7821b2bf86430672aad9a` 仅关闭 PC03；`b1bf33bf8e620430b486ab67d7d97eb5649f84da` 仅修正 PC03 阶段检查；PC04 计划提交 `7e5606b756c83ca80ed43cd2a9afbef9ec64f274` 只索引并定义治理修复；候选 `45a94aa8e945a55e0c786872d25d3520da1adfc0` 形成三项修复；closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 关闭 PC04；PC05 计划提交 `7ae0744ba199ff411b651c55107a948b7658d78b`、原候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03`、replan `c6c1f0b5b1987ec070a583f5f2a16290b82d0e81`、修正候选 `355df87dfceee08b7b8e79f753a21ba0d92b6cdb` 与 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 依次形成并保留两轮审查历史；PC06 计划 `3859c1fa63f91d5d15326b1d11d86f02a789e3f3`、候选 `1c1cd343980fdb9c95885ca31db33feb31cb7780` 与 closeout `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 再依次形成。各 Commit 的精确 Parent/path/diff 已审计；本 readiness Commit 自身不预写 hash，也不隐藏中间治理提交。
- `readiness source commit` 只指向支撑一次 readiness 判断的已审查 Repository ProjectControl closeout。当前 source 精确为 PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0`；PC08 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 与更早 source 继续作为历史记录保留。本 readiness Commit 不预写自身 SHA，也不成为 BP00 `execution baseline commit`；后者仍未锁定，只能在仓库所有者另行派发 BP00、实际 `ready -> in_progress` 时按当时未漂移 HEAD 锁定。
- PC06 Repository ProjectControl execution baseline `12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`、PC08 execution baseline `3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`、PC09 execution baseline `e6f0e20d43aab7fa880724ea8a7872d134b4e71a` 与 PC10 execution baseline `ecfba8d37629fffcd907cfc5f5675182e2f34a3f` 都只用于各自 Repository ProjectControl 切片范围验证，不是未来 BP00 execution baseline。BP00 当前为 `ready` 但尚未派发；任何历史 baseline、计划、candidate、closeout、source 或 readiness Commit 都不得提前作为 BP00 execution baseline。
- PC07 计划 Commit `39259899851a466e630979f9753888bf77a1866b` 的 Parent 精确为 `d4a6a54e7883849948b55b40c133c3b520d2b81f`，提交路径精确为 `STATUS.md`、本计划、PC07 计划与 `plans/README.md`，冻结验证通过。原 candidate、replan、corrected candidate 和 closeout 依次形成；已冻结 closeout `ba07f578d16dcba10450bcab1f629ca6797dd71c` 只保留为历史 readiness source，任何 PC07 Commit 都不是 BP00 execution baseline。
- PC00、BootstrapRevision candidate 和 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 仅为历史证据；其 validator、Manifest 与 ProjectControl Evidence 不作为当前派发条件。

## 阶段与成熟度

只产生 Blueprint Candidate 输入，不发布 Contract，不形成组件、集成、可靠性、安全、冻结或生产批准结论。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：仅 `spec/blueprint/AGENTS.md`、`spec/blueprint/README.md`、`spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`。文件扁平化到同一 canonical 根路径，`README.md` 是唯一阅读入口，不创建职责重复的 `START_HERE.md`。该路径白名单仍不等于 BlueprintRevision 成员集合。
- 项目级文档同步：仅在 canonical Blueprint 候选已经形成对应权威内容后，允许同步修改根 `README.md`、`docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md`，删除或降级其越界的 Blueprint/Contract 规范语义并保留项目介绍、项目级阶段、职责、规范命名和最低防冲突边界；不得用项目级文档反向补充 Blueprint 或 Contract。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- `AGENTS.md`、`docs/README.md`、`docs/REFERENCES.md`、其他任务计划、`spec/contract/`、全部仓库根 Application 实现路径和 `modules/` 全程只读。根 `README.md` 只在上一条列明的 canonical Blueprint 候选形成后进入收缩性同步白名单；在此前保持只读。

## 验证

- 只有 BP00 实际 `ready -> in_progress` 并锁定 `BP00_EXECUTION_BASE_REV` 后，才运行 `plans/README.md` 的统一范围验证；逐项将该 execution baseline 到 `HEAD`、working、staged、untracked 的完整路径并集与本计划所有权白名单比较。历史 readiness source、PC04 基线或 PC04 closeout 均不得替代该变量。
- 确认 `spec/contract/`、`modules/` 和所有未列入本计划白名单的仓库根 Application 实现路径无变更。
- 检查正式术语、事实所有权、Business、Platform、Provider 边界和逻辑基础设施角色无冲突；所有跨切片中性引用使用 FactVersionRef，后继切片不能修改早期信封。
- 检查每个核心事实都唯一映射到逻辑上下文、权威写入者、事务边界和跨边界一致性/对账模型；同一事实不能由两个上下文独立提交当前状态，跨边界失败不能依靠最后写入覆盖。
- 检查 Authoritative State、Audit、Recording、Telemetry 四层具有明确的写入来源、可重建性、保留/删除与消费矩阵，后三者不能充当状态转换权威。
- 检查 Kernel Admission Matrix 对 `Kernel Core`、`Platform Governance`、`Post-freeze`、`Adapter-private-or-removed` 四类实现互斥、穷尽且面向删减，逐项记录消费者、权威责任、纳入依据、删除/降级结果和未决证据；分类标准可验证，但不伪造 BP02 的精确 Port/Profile 分类或后续正式冻结决定。
- 检查 Tenant product-scoped lineage ADR 明确问题、候选解释、谱系/隔离风险、迁移与兼容影响、选择理由和验收 Fixture，且其结论不由本计划或根文档预判。
- 对根 `README.md`、`docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md` 逐节形成权威审计：项目介绍、项目级阶段/职责/命名可保留，事实所有权、字段矩阵、状态转换、CAS 和并发语义必须追溯到精确 BlueprintRevision 和适用 ADR；只有 canonical Blueprint 候选形成相应权威后才执行收缩性同步，项目级文档无权威的详细陈述必须删除、降级为候选问题或明确转交 Blueprint，不得直接成为 Contract 输入。
- 检查根 `AGENTS.md` blob 相对 BP00 execution baseline 不变；语义检查若发现平台领域断言或与当前 BP00 candidate 冲突，必须产出 blocked 记录与独立 ProjectControl maintenance slice 索引，不得由 BP00 修改或以 Blueprint 内容反向解释根规则。
- 检查 OperationActorRef 的每个 actor kind 都有唯一身份来源、作用域谱系、管理权边界和允许写入的逻辑上下文；平台服务身份不能因 actor 类型本身自动扩权。
- 对每个候选 identity space 记录跨边界消费者、外部扩展/注册需求和普通 instance identity 反例；只有前者进入 open/closed、namespace owner、canonical encoding/normalization、冲突、保留前缀、版本、废弃、迁移与 fail-closed 验收矩阵，且矩阵不得把存在一个字符串 ID 当作开放治理依据。
- 通过负向 Fixture 检查 `CapabilityScopeRef` 与 `OperationActorRef` 只表达谱系/身份，不授予 discovery、resolution 或 dispatch；缺失独立授权、适用资格或谱系闭包时全部拒绝。
- 检查 Discoverability、Resolvability、Dispatchability 的责任、输入和失败结果分别列出且不可互相替代；无 UI 路径省略用户可见 discovery 时仍具有等价 scope/policy 检查。检查 Blueprint 没有把三者定义为线性状态或新正式类型。
- 检查 applicability matrix 按精确 Capability/Profile 类别封闭且 owner 唯一；Provider、Module、Application 无法自报 `not_applicable` 或删减谓词，未知/缺失映射 fail closed，并把详细谓词责任单向交给 BP02。
- 检查任何具体技术采用都进入 Decision 状态机，候选项未被提前写成既成事实。
- 对 BlueprintRevision 与每个 ADR Decision Revision 的 canonical 规则建立要求矩阵，逐项验证成员集合、稳定仓库相对路径排序、编码与换行、规范化、Digest 算法、identity 生成/绑定、自引用规避、ADR 独立身份、ADR 是否属于 BlueprintRevision 成员的明确规则，以及可重复计算命令或 Fixture。BlueprintRevision 核心验证必须在不含 `.git`/Git object database 的临时导出中，仅依赖 canonical members、自包含 revision metadata/member declaration、canonicalization rules/version、declared Digest 与可执行命令/Fixture，重新计算 Digest 并匹配同包 `declared expected value`；该结果只证明一致性，不建立信任，Git Commit 只能作为 Repository provenance。
- 对同一完整输入至少独立计算两次并确认 canonical Digest 相同；改变任一 canonical member 后必须与原 `declared expected value` mismatch；对 Fixture 明确声明的合成非成员文件分别执行添加、删除和修改，canonical Digest 均必须不变。Fixture 不得以交付路径白名单预判 `spec/blueprint/README.md`、未来翻译或其他真实路径的成员关系。
- 从自包含 revision metadata 读取 Revision identity 并验证其与 canonical Digest 的绑定；只有 BP00 ADR 明确选择 content-addressed identity 时才验证从内容重算 identity，否则不得把 identity 重算作为通过条件。
- 检查机器可读 Manifest 若被采用，只是满足上述规则的一种 Blueprint 决定；没有 Manifest 时仍必须有明确、自包含的 member declaration、revision metadata 和可重复命令或 Fixture。检查 Git Commit、BlueprintRevision identity + canonical Digest、ADR Decision Revision + canonical Digest 的消费位置互不替代，Git object database 不进入核心 verifier。
- 若执行临时 git init/recommit 辅助反例，检查其不成为核心 Fixture、不修改 Git 配置、不依赖持久 Git 状态且清理临时目录；不执行该可选反例时必须明确记录不适用，而不能据此削弱无 Git 导出验证。
- 检查核心 Digest 结论只覆盖 recomputed Digest 与同包 `declared expected value` 的一致性，不把同包声明自动称为 trusted expected Digest，也不提升为真实性、官方 acceptance、Release Authority 或供应链证明。未来包外签名、Attestation、Release Authority 或其他独立信任锚若提供 trusted expected Digest，检查其真实性/发布信任步骤与核心一致性检查分离；该步骤及 Application build metadata、`source_git_commit` 的必要性、owner、Schema 和消费阶段保持未来权威待决。
- 检查 BlueprintRevision 的全部规范成员文本和 ADR Decision Revision 的规范文本使用英文；交付路径白名单未被当作成员集合，ADR 成员关系和两类独立 identity/canonical Digest 具有显式决定与验证。
- 检查不存在 `README.zh-CN.md`、任何 `*.zh-CN.md`、翻译目录、翻译状态、翻译 Digest 或翻译工具；翻译延期不构成 BP00 交付或 acceptance 条件。

## 证据

交付后分别记录精确 Git 交付 Commit、首次 BlueprintRevision identity + canonical Digest、适用 ADR Decision Revision + canonical Digest、精确 Revision 成员集合、稳定仓库相对路径排序、编码与换行、规范化规则、Digest 算法、identity 生成与绑定规则、自包含 revision metadata/member declaration、canonicalization rules/version、declared Digest 及其作为 `declared expected value` 的角色、完全不含 `.git`/Git object database 的临时导出路径与可执行命令或 Fixture、至少两次相同 Digest 结果、canonical member 变化后的 mismatch、明确合成非成员文件添加/删除/修改后的不变结果、自引用规避检查、ADR 独立 Decision Revision 身份及其是否属于 BlueprintRevision 成员的规则、Kernel Admission Matrix 的四类逐项结果、Tenant product-scoped lineage ADR 与 Fixture、稳定 identity space 纳入/反例及 namespace/canonicalization/evolution 矩阵、CapabilityScopeRef/OperationActorRef 不授予运行权限的负向 Fixture、Discoverability/Resolvability/Dispatchability 独立责任矩阵与无 UI Fixture、按精确 Capability/Profile 封闭的 applicability owner matrix 与未知/缺失 fail-closed Fixture、根 README/ROADMAP/TERMINOLOGY 的 authority 审计和收缩性同步 diff、根 AGENTS 只读检查、两类规范文本的英文检查、实际路径、验证命令与结果、独立架构审查结论、偏差和剩余风险。证据必须明确 Revision identity 是从自包含元数据读取并验证其 Digest 绑定，只有显式 content-addressed ADR 才记录从内容重算 identity；Git Commit、BlueprintRevision identity + canonical Digest、ADR Decision Revision + canonical Digest 三类消费身份互不替代，Git Commit 只作为 Repository provenance。机器可读 Manifest 仅在 Blueprint 实际选择时记录；可选 git init/recommit 反例若执行，还须记录 Git 配置未变化与临时目录清理，未执行则记录不适用。核心 Digest 一致性证据只证明 recomputed Digest 与同包声明的期望值一致，不得把该声明自动称为 trusted expected Digest，也不得提升为真实性、官方 acceptance、发布授权或供应链证明；未来若由包外独立信任锚提供 trusted expected Digest，相应真实性/发布信任验证必须作为分离步骤记录，其必要性和精确结构仍由未来 accepted authority 决定。`accepted` 只关闭 BP00 仓库切片并提供 Blueprint Candidate 输入，不形成 Blueprint 冻结、Contract GateResult 或平台成熟度。翻译与本地化没有本切片证据要求。

## 停止条件

- PC01-PC10 未保持 `accepted`，当前 readiness source 不能精确追溯到 PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0`，历史 source 被冒充为当前 readiness source 或 execution baseline，或当前计划、项目级文档和路径白名单不明确。
- 未来重新 `ready -> in_progress` 时无法核验 readiness source、未漂移 HEAD 或锁定 execution baseline commit。
- 计划要求的验证失败，或独立架构审查存在未关闭阻塞发现。
- 无法唯一解释正式术语或事实所有权。
- 无法区分真正跨边界/外部扩展 identity space 与普通内部 instance identity，必须把所有 ID 过度形式化，或 open/closed、namespace owner、canonical encoding/normalization、冲突、保留前缀、版本、废弃、迁移、fail-closed 任一维度没有唯一责任和验证。
- `CapabilityScopeRef` 或 `OperationActorRef` 可以单独或组合授予运行权限，或缺失独立授权/资格/谱系输入时不能 fail closed。
- Discoverability、Resolvability、Dispatchability 必须合并为线性生命周期/状态机/新 PascalCase 类型，或内部/无 UI 路径可以因缺少可见 discovery 绕过等价 scope/policy 检查。
- Provider、Module 或 Application 必须自行删减 applicability 谓词、声明 `not_applicable`，或未知/缺失 Capability/Profile applicability 不能 fail closed。
- BusinessApplication 与 Veronica 对授权、TechnicalUsageEntry 或结算事实存在双重权威。
- 逻辑基础设施角色只能依赖某个候选产品私有对象成立。
- 任一核心事实无法唯一归属逻辑上下文和权威写入者，原子事务成员不明，或跨边界一致性只能依赖无记录共享写入、分布式事务假设或最后写入覆盖。
- Authoritative State、Audit、Recording 与 Telemetry 无法区分，或后三者可以覆盖当前状态。
- `docs/ROADMAP.md`、`docs/TERMINOLOGY.md` 或本计划必须直接定义 Contract 字段/状态机才能弥补 Blueprint authority 缺口。
- Kernel Admission Matrix 无法把候选互斥归入四类、无法产生删减结果，Tenant product-scoped lineage 无法通过 ADR 与 Fixture 决定，或必须把根文档现状当作已接受架构结论才能继续。
- 根 `AGENTS.md` 仍含本应由 Blueprint/Contract 决定的平台领域断言或与当前 BP00 candidate 冲突；命中时必须保持 `blocked` 并建立独立 ProjectControl maintenance slice，不能由 BP00 修改。
- 无法确定 BlueprintRevision 成员集合、稳定仓库相对路径排序、编码/换行、规范化、Digest 算法、identity 生成与绑定或自引用规避；ADR Decision Revision 缺少独立 identity + canonical Digest、是否属于 BlueprintRevision 成员的明确规则，或没有自包含 member declaration/revision metadata、canonicalization rules/version、declared Digest 与可重复计算命令/Fixture。
- 无法在完全不含 `.git` 与 Git object database 的临时导出中仅依赖上述 canonical inputs 重算并匹配同包 `declared expected value`，或 Git Commit/tree/blob/index/ref/tag/Git 配置必须成为核心 verifier 输入。
- 同一完整输入至少两次计算不能产生相同 canonical Digest，改变任一 canonical member 后不能与原 `declared expected value` mismatch，或 Fixture 明确声明的合成非成员文件在添加、删除或修改后会改变 Digest。
- 必须预判 `spec/blueprint/README.md`、未来翻译或其他真实路径的成员关系，或必须把 Blueprint 交付白名单当作 canonical members。
- 未经 BP00 ADR 明确选择 content-addressed identity 就必须从内容重算 Revision identity，或无法从自包含 revision metadata 读取 identity 并验证其与 canonical Digest 的绑定。
- 临时 git init/recommit 必须成为核心 Fixture、修改 global/local Git 配置、依赖持久 Git 状态或在 Veronica 仓库留下资产。
- recomputed Digest 与同包 `declared expected value` 的匹配必须被解释为信任、真实性、官方 acceptance、Release Authority 或供应链证明，同包声明必须被称为 trusted expected Digest，未来包外信任验证无法与核心一致性检查分离，或必须由 BP00 预判签名、Attestation、发布治理、其他独立信任锚、Application build metadata/`source_git_commit` 的必要性、owner、Schema 或消费阶段。
- BlueprintRevision 规范成员文本或 ADR Decision Revision 规范文本不能使用英文，交付路径白名单必须充当成员集合，或必须预判 ADR 成员关系才能继续。
- 必须创建翻译/本地化资产、治理、状态、Digest 或工具，或把翻译纳入 BP00 交付/acceptance 才能完成本切片。
- 必须用 Git Commit 替代 BlueprintRevision/ADR identity 或 canonical Digest，必须让两类架构 identity 互相替代，必须让 Git 成为 Git-independent verifier 的必需输入，或必须在 Blueprint 选择前强制机器可读 Manifest 才能交付。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若交付已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 后继执行、安全或可靠性设计可能暴露需要修订稳定事实边界的问题。
- 技术基础尚未完成版本、许可证、安全、供应链、升级和替代评估。
- 见证场景只有高层轮廓，必须由 BP05 聚合验证后才可进入 Contract。
- canonical 规则目前只是 BP00 的完整验收要求，尚未形成实际算法、命令、Fixture、BlueprintRevision 或 ADR Decision Revision；PC04 不能替代后续架构交付。
- Git-independent export、self-contained metadata/member declaration、Digest 正负 Fixture 与 Revision identity 绑定目前都只是新增验收要求；尚未形成 actual canonical members、算法、Fixture 或独立架构审查结果。核心 Digest 匹配只能发现 recomputed Digest 与同包 `declared expected value` 是否一致；攻击者仍可能同时修改内容和声明值，因此它不能单独解决 authenticity、official acceptance、Release Authority 或供应链信任。未来包外独立信任锚及其分离验证步骤仍未决定或实现。
- BP00 execution baseline 尚未锁定；PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 是当前 readiness source，PC08 及更早 closeout 只保留为历史。未来派发仍须由仓库所有者另行明确授权，并在实际 `ready -> in_progress` 时核验未漂移 HEAD；不能把任何历史 closeout、baseline、计划、候选、source、readiness Commit 或其他结果当作 BP00 execution baseline。
- PC10 当前为 `accepted`，BP00 当前为 `ready`；这只表示 Repository 计划输入、范围和验证命令可派发，不形成 Blueprint Candidate、BlueprintRevision、ADR Decision Revision 或任何平台成熟度，也不授权 Blueprint 修改。
- stable identity space 纳入标准、ScopeRef/ActorRef 与权限的分离、三个 eligibility checkpoints 和 applicability owner 目前都只是新增验收要求；尚无 accepted Blueprint/ADR/Contract、矩阵或 Fixture，不能从本计划推导平台结论。
- 四类 Kernel Admission Matrix 和 Tenant product-scoped lineage 目前只是验收要求；尚无 accepted ADR、删减结果或 Fixture，不能从计划文字推导架构结论。
- 翻译与本地化已延期，当前没有可交付资产或一致性证据。
