# 首个 Contract 的完整 Blueprint 输入范围

这是[CT312](../CT312_R36_CONTRACT_INPUT_SELECTION.md)显式改选的 C1 精确设计输入／
责任路由，不是机器锁、已发行 Contract、原子义务矩阵、Gate 或新 authority。
完整 15 成员／60 有效 ADR 均从同一 accepted r36 包读取，无 Git／旧包／latest
或未接受 r32/R4 输入。B 标签只分派已有边界工作，不创设 writer 或公共 API。

## 精确输入与独立信任

- BlueprintRevision：veronica-blueprint-kernel-v1-revision-0036。
- Blueprint Digest：sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0。
- 包外预期authority：veronica-repository-owner。
- AcceptanceRecord identity：fb297f3e-6f05-4ac8-9126-93cd1e49b214。
- Record Digest：sha256:30a62cb39f277e1319fd0f5af212981fefc6dec06b89c8263f6948521dc32048。

五项直接等于[预先固定的 r36 独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)，不从
待信任记录自选。完整同包 README 有序成员、DECISIONS 有效表及非规范接受
记录全部消费：60 inherited 只作本地比较，effective 仍 60，五个 R1→R2 原位
替换，另 55 身份／Digest／载荷／顺序保持；五旧 R1 仅为比较/target，不有效。
既有 BP03-001-R6 仍有效，其原 R5/R4 不进入有效集。
15 规范成员含 README/DECISIONS，加 helper／接受记录共 17 文件。

[当前义务差异](R36_INPUT_DELTA.md)比较完整 r34→r36，覆盖 01/02/03/04/09/10、
五个完整 R2 与身份/生命周期变化，分派 Memory、Provider、approval-use、Scenario
及保留义务。旧 [r34 差异](R34_INPUT_DELTA.md)、[r33 差异](R33_INPUT_DELTA.md)
和[r33 原供给追溯](R33_ORIGINAL_PROVISIONING_TRACE.md)只保各自原范围，不是新包
base／fallback。原32 CSV为 r29二十、r30 Grant三、r31 OAD三、r33原供给三、r34安装三；
原锚点与结果不改标。Environment r29、Grant 来源模型 r30、BP03 本地 OAD／
单映射模型 r31 及其它 loader/pins 保持原机器输入，未因 C1 选择满足 r36。

## 15个规范成员（保持包内顺序，全部纳入）

| 成员 | 架构责任 | Contract工作路由 | 必须保持的范围 |
|---|---|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/00_ARCHITECTURE_BASELINE.md) | BP00 | B00–B20 | 总边界／Tier／命名与阶段；不豁免任何适用要求 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | BP00 | B00–B20 | 事实owner／Kernel分类／事务与失败责任；不豁免任何适用要求 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | BP01 | B04–B06、B18 | 执行矩阵／Context／Workspace／树观察；不豁免任何适用要求 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP02 | B07–B10 | Capability／Provider／Module／Artifact／Skill；不豁免任何适用要求 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP03 | B01–B03、B13 | 隔离／授权／Credential与商业投影；不豁免任何适用要求 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | BP03R1 | B11、B12 | 技术用量／预算／settlement决定与应用；不豁免任何适用要求 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | BP03R2 | B06、B13 | 隐私／处理／保留／导出／Conversation数据约束；不豁免任何适用要求 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | BP03R3 | B14、B10 | 不可信内容／解释／Skill／扫描；不豁免任何适用要求 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP04 | B09、B12、B15–B17 | Lease／清理／Dispatch／发布／运维；不豁免任何适用要求 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | BP02 | B07、B08、B19、B20 | 生命周期／完整target与零公开集合；不豁免任何适用要求 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md) | BP05 | B19、B20 | Kernel Witness／独立性／post-freeze Evaluation；不豁免任何适用要求 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md) | BP05 | B19、B20及全部consumer | subject／Gate／完整前置与边界；不豁免任何适用要求 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/12_EXTENSION_AND_KERNEL_FREEZE.md) | BP05 | B08、B19、B20 | 扩展／Kernel freeze八前置与独立决定；不豁免任何适用要求 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00–BP05 | 下方60ADR逐项路由 | 同包全部有效决策载荷；不豁免任何适用要求 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md) | 包内容边界 | B00–B20／C5 | 有序成员与完整规范输入；README规范区不豁免；不豁免任何适用要求 |

## 60项有效ADR（保持有效表顺序，全部纳入）

身份／canonicalization／Digest由已接受包固定，不在这里重新编码或另发载荷。下面
逐项链接本地规范区；精确Digest继续消费同包DECISIONS有效表。family只指架构责任，
不会让BP00/BP05写入其他领域事实。附加cross-owner消费必须由C2逐谓词展开。

| Decision Revision | 主责任 | Contract路由／义务域 |
|---|---|---|
| [ADR-BP00-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-003-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-005-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-006-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-007-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP00-008-R4](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP01-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-008-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP02-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP02-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02 | B07–B10、B19/B20：能力／生命周期／资格及目标 |
| [ADR-BP03-001-R6](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP03R1-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R1-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R1-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R1 | B11、B12：usage／budget／settlement |
| [ADR-BP03R2-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-003-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R2-004-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R2 | B06、B13：隐私／生命周期／导出 |
| [ADR-BP03R3-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP03R3-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03R3 | B14、B10：安全与Artifact |
| [ADR-BP04-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-005-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-006-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-007-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-008-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP04-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP02R3-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP02R3-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP02R3 | B07/B08、B19/B20：生命周期／适用性／完整目标 |
| [ADR-BP05-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-002-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-003-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP05-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP05 | B19/B20：Witness／Gate／Evidence／freeze及演进 |
| [ADR-BP00-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP00 | B00–B20：基础／owner／Tier／阶段与完整约束 |
| [ADR-BP01-009-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP01-010-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP01 | B04–B06、B18：执行／Context／控制与观察 |
| [ADR-BP04-010-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |
| [ADR-BP03-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP03 | B01–B03、B13：身份／授权／数据 |
| [ADR-BP04-011-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) | BP04 | B09、B12、B15–B17及相应consumer：控制面／可靠性／资源 |

## r36 新增 allocation 的强制专项

完整 [r36差异](R36_INPUT_DELTA.md)逐源路由五R2：Memory两个概念/六维与record、cut
各自原子key；Provider三fact及basis→binding→runtime两role；同allocation全部
OAD/use共同key/逐对象slot/完整局部原子事务；Scenario永久version-content claim/
无own-current与窗口、普通合法读和原source/current、in-flight分离。
这些是accepted新含义，不从旧r34缺口表或旧代码推导。M7/P7/A15/S20共49
架构要求仍not_executed；新source验证/typed载荷/current/phase及actual consumer
须后继C2/C3，独立认证/物理耐久性/平台Gate/安装执行前置不由本表关闭。

## 有限首次安装的新增输入

Member00/01/04/11 与 BP03-001-R6 另行定义一个精确新安装的初始 Lineage／BP03
建立。外部 commissioning authority 的合法委任、验证材料／current、安装／
authority-state allocation、精确 payload／一次性 claim 和允许读取范围须独立
供给；外部委任者不是 OperationActorRef、Kernel 类型或事实 writer。

仅 Lineage 写初始既有分支中的 governed Veronica service actor／认证来源，
仅 BP03 写精确有限管理 policy，Audit 只写自身记录。不能据此生成 Tenant／
Principal／ClientApplication／商业原件或 CT210 所缺 service-principal mapping。
初始化动作的执行 Grant 链不适用来自源的明确规则，不从缺输入推 N/A，
也不免实际适用 Handling／approval／原披露，更不授业务 OAD 或 CredentialGrant。

两个 owner 消费同一独立 mandate 和 claim 的各自命名子步，各自局部比较／
提交／publication／expected-audit，不形成联合事务。staged 不得作普通消费；
最终需两个 current 结果／耐久写入关闭／外部 terminal claim／审计收敛。
写入口关闭仍容纳精确只读 final-handoff 验证，结束后 commissioning-only
读凭据也失效，后续回普通 Lineage/BP03／原供给／A/B。当前性须在各实际边界
独立重验；旧 token-active／cut／回执不证明现在可用。

同 payload 重试只完成同 claim 尚未提交步骤或返回历史，变 payload 冲突；
撤销／expiry／unknown 阻断新 use，partial 不满足交接。轮换走普通当前治理，
改变 partial 输入须另有独立合法 recovery mandate，绑定原 claim 及两真实
owner state，不冒充 absence／重开首发。外部 custody continuity 独立于本地
restore／clone／删除；不可证明或不可用即停止，无离线 positive／万能恢复。
此 route 不选 crypto/store/transport 或新公共 Port，真实供给和初始化未执行。

## 既有根下原供给与首次目标 trust 的保留输入

member01职责指向、member04原producer表/四项先存前置/五步次序、F6十八场景及
member11原供给验收义务和现行R6引用全部纳入。Lineage提供既有canonical actor/
parent/namespace/mapping及当前性；各原source owner提供自身material归属、当前
处置和披露约束；BP03仅消费这些独立输入，在原治理授权下写自身trust/read
policy。transport/deployment只交付/保护存储配置，不取得领域authority。

本节既有根下的原供给 profile 不创建首身份／治理根；另见独立的有限首次安装节。若原治理操作需要own OAD，BP03在先存根下
本地验证自己的已提交决定/current，不通过正在创建的目标A/B binding回取；
不免任何适用grant/approval/Handling/原披露。提交前重验全部原current，自己的
absence/predecessor CAS、幂等、publication/audit在BP03本地提交；其它owner仍
各自持未闭义务，不形成跨owner事务。后继A/B披露仍重验全部原前置；历史重试/
收据不恢复已受限trust。原十八场景／有限原子追溯仍按 r33 原锚点；本次选择差异见[R36差异](R36_INPUT_DELTA.md)。

## 强制专项与下一层禁止事项

BP03-001-R6的两级Grant唯一BP03 writer/独立grant key、逐Run current slot、首发
absence/后继parent CAS、计划身份预发行与BP01 create/spawn精确消费、orphan/重放/
商业及ancestor当前收缩、跨owner时态与独立原source读取继续适用。原r30有限追溯
保留其锚点；旧r31来源/重定位仍须逐case核验，不自动继承为 r36 证明。十二
具名Grant case仍是未执行要求，不因本次五 R2 替换或输入选择自动通过。

member01/04/06及BP03-001-R6、BP03R2-001-R2明确OAD来源的有限治理profile：独立
供给且当前的BP03 trust/read policy、Lineage认证reader及各原owner披露许可分别
成立。A只核一个精确OAD读取所需的BP03/Lineage/DHA/DCA封闭控制对象，不要求
另一个Handling或OAD；其它原谓词不得借DHA/DCA旗标代证或偷偷扩入A。B需这个
OAD自身精确当前Handling/完整分类与独立原谓词闭包、原披露准入及BP03 own-cut
可消费性证明，但不要求第二OAD。普通投影/业务操作仍遵守谓词→Handling→最终
OAD→执行；合法披露不把native denied/unresolved变为授权。实际披露重验A/B
各自前置，业务效果再核原outcome/所有适用原输入，cut不授跨owner原子性或fence。
member11原19项来源读取要求及原12项Grant case继续适用；CT183有限r31追溯
保留原锚点，不是 r36 全域退出。原 r33 原供给十八场景的有限逐叶映射见 CT209，其全域依赖仍须核，均未执行真实服务case；
初始WO/root仍无第二OAD或未来实例前置。当前 approval-use/OAD writer/key
由 member04/BP03-002-R2 明定，下节路由不代表物理事务或原 source 已证明。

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
从旧r26/r27/r28/r29/r30/r31载荷补造 r36 含义，不因选定首个内部场景跳过mandatories。C2所有适用
要求必须映射或给出有源依据的阶段／零target适用判定；无法判定就阻塞对应后继。
