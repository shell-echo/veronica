# 首个 Contract 的完整 Blueprint 输入范围

这是[CT182](../CT182_R31_CONTRACT_INPUT_SELECTION.md)选定的C1精确**设计输入**／
责任路由表，不是机器实现锁、已发行Contract、原子义务矩阵或新的authority。其规范载荷全部可从
同一包读取，无需Git／旧包／目录发现／latest。C2须逐条分解，不能把15行／60行视为
已覆盖义务数。路由B标签见[声明](CONTRACT_DECLARATION.md)，只分派Contract工作。

## 精确输入与独立信任

- BlueprintRevision：veronica-blueprint-kernel-v1-revision-0031。
- Blueprint Digest：sha256:3c61ad561a2ab32b1d4b186ef309da560bab8ce9889c5a8997cc11442331ca72。
- 包外预期authority：veronica-repository-owner。
- AcceptanceRecord identity：d4e1bf95-ae1b-4df1-93f9-bdb94129f291。
- Record Digest：sha256:35fa796a343660c034f75dd14636e9686391ce9cc1f8b4cb22402c2300904319。

消费完整同包README canonical_members与DECISIONS有效表；不读取r29基包或Git祖先。
60 inherited只作本地比较声明，effective仍60；BP03-001-R3显式原位替换R2、
BP03R2-001-R2原位替换R1，其余58项身份/Digest/载荷/相对顺序保持，旧两项不混入
有效载荷。完整差异与旧证据边界见[输入差异](R31_INPUT_DELTA.md)。15是规范成员数，
含README／DECISIONS；不是再加60文件。包还包含verify_revision.py与非规范接受记录，
共17文件用于自包含接受消费。真实包校验按与STATUS一致的外部预期元组运行，不从
包内自选信任。C2原20份CSV仍按r29锚点，另3份Grant追溯仍按r30原源，见
[旧源基线](ATOMIC_TRACE.md)；C3实际Environment仍r29、Grant来源模型仍r30，其他
loader/pins保原输入，不因本表改选而自动迁移或获得r31通过证明。

## 15个规范成员（保持包内顺序，全部纳入）

| 成员 | 架构责任 | Contract工作路由 | 必须保持的范围 |
|---|---|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/00_ARCHITECTURE_BASELINE.md) | BP00 | B00–B20 | 总边界／Tier／命名与阶段；不豁免任何适用要求 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | BP00 | B00–B20 | 事实owner／Kernel分类／事务与失败责任；不豁免任何适用要求 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | BP01 | B04–B06、B18 | 执行矩阵／Context／Workspace／树观察；不豁免任何适用要求 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP02 | B07–B10 | Capability／Provider／Module／Artifact／Skill；不豁免任何适用要求 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP03 | B01–B03、B13 | 隔离／授权／Credential与商业投影；不豁免任何适用要求 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | BP03R1 | B11、B12 | 技术用量／预算／settlement决定与应用；不豁免任何适用要求 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | BP03R2 | B06、B13 | 隐私／处理／保留／导出／Conversation数据约束；不豁免任何适用要求 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | BP03R3 | B14、B10 | 不可信内容／解释／Skill／扫描；不豁免任何适用要求 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP04 | B09、B12、B15–B17 | Lease／清理／Dispatch／发布／运维；不豁免任何适用要求 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | BP02 | B07、B08、B19、B20 | 生命周期／完整target与零公开集合；不豁免任何适用要求 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/10_KERNEL_WITNESS_AND_EVALUATION.md) | BP05 | B19、B20 | Kernel Witness／独立性／post-freeze Evaluation；不豁免任何适用要求 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/11_ARCHITECTURE_ACCEPTANCE.md) | BP05 | B19、B20及全部consumer | subject／Gate／完整前置与边界；不豁免任何适用要求 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/12_EXTENSION_AND_KERNEL_FREEZE.md) | BP05 | B08、B19、B20 | 扩展／Kernel freeze八前置与独立决定；不豁免任何适用要求 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00–BP05 | 下方60ADR逐项路由 | 同包全部有效决策载荷；不豁免任何适用要求 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md) | 包内容边界 | B00–B20／C5 | 有序成员与完整规范输入；README规范区不豁免；不豁免任何适用要求 |

## 60项有效ADR（保持有效表顺序，全部纳入）

身份／canonicalization／Digest由已接受包固定，不在这里重新编码或另发载荷。下面
逐项链接本地规范区；精确Digest继续消费同包DECISIONS有效表。family只指架构责任，
不会让BP00/BP05写入其他领域事实。附加cross-owner消费必须由C2逐谓词展开。

| Decision Revision | 主责任 | Contract路由／义务域 |
|---|---|---|
| [ADR-BP00-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-003-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-005-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-006-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-007-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-008-R4](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP01-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-008-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP02-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP03-001-R3](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03R1-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R1-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R1-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R2-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-003-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R3-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP04-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-008-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP02R3-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP05-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP00-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP01-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-010-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP04-010-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP03-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP04-011-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |

## 强制专项与下一层禁止事项

BP03-001-R3的两级Grant唯一BP03 writer/独立grant key、逐Run current slot、首发
absence/后继parent CAS、计划身份预发行与BP01 create/spawn精确消费、orphan/重放/
商业及ancestor当前收缩、跨owner时态与独立原source读取继续适用。原r30有限追溯
保留其锚点，新r31来源/重定位仍须逐case核验，不能用旧一般收缩行替代。十二
具名Grant case仍是未执行要求，不因两项替换或本次输入选择自动通过。

member01/04/06及BP03-001-R3、BP03R2-001-R2明确OAD来源的有限治理profile：独立
供给且当前的BP03 trust/read policy、Lineage认证reader及各原owner披露许可分别
成立。A只核一个精确OAD读取所需的BP03/Lineage/DHA/DCA封闭控制对象，不要求
另一个Handling或OAD；其它原谓词不得借DHA/DCA旗标代证或偷偷扩入A。B需这个
OAD自身精确当前Handling/完整分类与独立原谓词闭包、原披露准入及BP03 own-cut
可消费性证明，但不要求第二OAD。普通投影/业务操作仍遵守谓词→Handling→最终
OAD→执行；合法披露不把native denied/unresolved变为授权。实际披露重验A/B
各自前置，业务效果再核原outcome/所有适用原输入，cut不授跨owner原子性或fence。
member11的19项新增来源读取要求必须另片逐叶映射，当前均未执行真实服务case；
初始WO/root仍无第二OAD或未来实例前置，Approval-use原子边界仍独立未决。

BP00-002的六Tier、member01互斥四类Kernel admission、BP00-009的BP03 admission／BP01
唯一创建、BP01-009闭合执行矩阵、BP01-010及BP04-010 writer/work/use/fence链、
BP03-004及BP04-011的独立cleanup授权／Binding／最终准入／Dispatch／端点，以及
member09独立Capability Operation／Interop Mapping／Offering／Selection、Module／Provider／
Skill Lifecycle、Test Admission／Compatibility Qualification／Formal Module Admission
authority（BP05结果只是独立输入）、member08
Provider Convergence／Publication／Inbox／ReliabilityProfile／event／observability authority必须由C2
显式拆解，不能以旧局部同名predicate代替。零public-target依据是member09规范选择，
不是缺文件／候选标签／演示排期。后继新target须BP02新decision/revision与完整适用性。

Application-facing A01–A08是member11/12所需最终Contract表面，不能被内部子合同
替代；精确consumer绑定／支持政策／版本与fixture须在C5发行前兑现。
ContractArtifactGate按member11对精确ContractRevision及完整accepted输入验收；内容
解析或本页双审不产生GateResult。ApplicationDependencyLockGate仍须消费实际passed
ContractArtifactGate。member10独立实现与Kernel Witness、member12的八前置及真正
ExtensionFreezeGate零成员结果不得遗漏；post-freeze Evaluation不前移为freeze前置。

发现源含义缺失或冲突时保留具体原文／受影响consumer，返回相应Blueprint owner；不
从旧r26/r27/r28/r29载荷补造r31含义，不因选定首个内部场景跳过mandatories。C2所有适用
要求必须映射或给出有源依据的阶段／零target适用判定；无法判定就阻塞对应后继。
