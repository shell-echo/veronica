# 完整r30输入差异与后继责任

本页是[CT160](../CT160_R30_CONTRACT_INPUT_SELECTION.md)的Repository输入/差异审计，
不是Blueprint/机器Contract、Gate或新增authority。当前C1完整设计选择和独立信任
唯一在[输入表](BLUEPRINT_INPUT_SCOPE.md)，全部原意必须从其中选定的r30包读取。
r29只是[现有C2原锚点](ATOMIC_TRACE.md)与未迁移机器模型的明确比较对象，不能给
r30补字节或成为它的base。这里列工作责任，不发行type、字段、消息或新Gate。

## 完整成员与ADR差异

十三编号成员逐字节比较，另单独排除原文当前revision的0029→0030身份陈述后，
仅01/02/04/11存在语义增量。不能把“同义”当作r30行号也相同。

| 当前完整r30编号成员 | 与已明确r29输入的差异 |
|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/00_ARCHITECTURE_BASELINE.md) | 只改当前revision身份陈述；原意相同 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 新增两Grant事实行及writer/key/slot边界 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | 新增计划身份→Grant→BP01创建消费与失败时态 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | 只改当前revision身份陈述；原意相同 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 新增两级Grant归属/来源/发行与当前消费主规则 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | 只改当前revision身份陈述；原意相同 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | 字节相同 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | 只改当前revision身份陈述；原意相同 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | 只改当前revision身份陈述；原意相同 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | 字节相同 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/10_KERNEL_WITNESS_AND_EVALUATION.md) | 字节相同 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/11_ARCHITECTURE_ACCEPTANCE.md) | 新增十二具名验收要求及未执行边界 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/12_EXTENSION_AND_KERNEL_FREEZE.md) | 字节相同 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/DECISIONS.md) | 完整60有效载荷；BP03-001-R2原位替换R1，另59的身份/Digest/载荷/顺序逐字节保持；inherited仅本地比较，不是base依赖 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/README.md) | 当前选择身份/包路径/Digest、15有序成员键、60/60显式替换及Grant profile入口；接受仍独立于规范内容 |

以上恰十五canonical成员，不是只选四个改动成员。ADR-BP03-001-R2继承旧收缩/准入
边界并明确Grant producer/planned/current；不能按R1标题或family推断替换，也不能
把59个同载荷当全部C2已适用。r30有效集不混R1旧载荷。

非canonical的verify_revision.py从原58 inherited/60 effective适配为60/60与恰一原位
替换验证；ACCEPTANCE_RECORD绑定新的revision/Digest与完整60ADR，包外预期在接受前
已独立固定。这两项参与接受解析，**不进入Blueprint Digest，不是Grant领域事实、
actor认证、producer服务或已执行case**。解析r30不读r29包/Git；比较作者读取两个
明确包不能改变这一点。

## 需要后继落实的语义差异

下方D标签只是本页管理行号；源节在r30，summary不能替代完整原文。CT161已将
BP03两Grant及其直接跨域接口建立[有限逐叶反查](GRANT_DELTA_TRACE.md)；这不代表
每个D行全部跨域来源已重定位，也不关闭C3/4实现或C6真实同输入case。

| 差异与r30原文入口 | 原owner、consumer及后继责任 |
|---|---|
| D01 [member01事实矩阵/Writer exclusion](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#writer-exclusion-rules)：唯一Grant writer、独立key与逐Run slot | B03 BP03独占两Grant；B00分别编码身份域，B04只消费。禁止BP01 mint、单WO head覆盖兄弟或因同服务合并事务；Approval-use原子key不随分配。 |
| D02 [member04 Identity, scope and local serialization](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#identity-scope-and-local-serialization)：versioned Ref、身份/slot claim、first absence与successor/parent CAS | BP03在同grant-domain/完整lineage/WO key内提交immutable revision、各自current、幂等disposition和durable intent。B03内部消息与persistent_internal分开映射；重放不新授权，竞争/多头不选赢家。 |
| D03 [member04 Planned targets](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#planned-targets-and-bp01-creation-ordering)：完整source/actor/lineage/proposal/界限 | B01 lineage/B02商业原件投影与独立issuer-status、原policy/BP02 Port/Profile/lifecycle均为各自原源；B03不得自证外部来源、用缺维度作wildcard或从待发行Grant取得发行/源读取权限。 |
| D04 同节及[member02 Initial grant references](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#initial-grant-references-and-planned-execution-identities)：root bootstrap | B02 admission→BP01 immutable planned proposal→B03 WO/root Grants→B04原子create/claim及admission消费。A01保完整输入和accounting等独立前置，不加第二create OAD、不要求未来执行revision。 |
| D05 同两节：spawn/child与handoff | A02/B03现有parent chain支持parent-scoped spawn OAD，planned child Grant在B04 spawn之前；proposal不是committed SpawnDecision。之后handoff只消费已创建direct child/当前Grant，不mint、不依未来child Grant给自己的spawn授权。 |
| D06 同两节：planned/existing、changed proposal与孤儿 | BP01拥有创建/对账证据，BP03只拥有Grant history/restrictive successor；精确创建绑定与creation-lineage链、changed proposal新比较/收缩、仅原proposal幂等重试。失败/unknown不得推成功或absence，不得换child、activate/dispatch或自动rollback Grant。B18观察不代为结算/许可。 |
| D07 [member04 Current source](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#current-source-restriction-and-consumption)：自己的committed cut与ancestor heads | BP03只证明自己Grant history/slots/限制/gaps；商业issuer-current、BP02生命周期及原policy分别合法读取。初始planned Grant不要求未来BP01 current execution；spawn核已存在parent而非未来child。BP01当前树/ownership和committed creation binding仅在已创建目标的适用消费阶段复核；创建前核Grant当前的受保护source读取仍须独立合法权限/current证明，但不以future BP01 binding为前提。不得把projection freshness、cache/子head或同字节当独立原source。 |
| D08 同节：父子竞争与持续单向收缩 | 父限制与子派生在BP03同key串行；先子后限保历史但新消费须核当前ancestors与source。过期/耗尽/revoked/superseded/未知阻新消费；successor不超prior或upstream，换幂等名/旧OAD不能恢复权利。 |
| D09 同节：actual creation/effect边界时态 | B04 create/spawn及后续effect消费均重核当下适用Grant/ancestor链、商业及其他独立原source，缺失/负面/unknown不positive。初始create核planned proposal、当前admission、当前WO/root Grants及accounting等原create谓词，无future binding或第二OAD；spawn核existing parent、当前WO/parent祖先Grant链、当前parent-scoped OAD、精确当前planned child Grant及其余原spawn谓词，在事务内建立binding。B09等已创建目标的后续业务operation/read/材料释放另核committed binding、精确目标及独立最终当前授权；创建前受保护Grant/source读取仍需自身合法权限/current证明，不要求future BP01事实。Grant read cut不是跨owner事务、Lease/one-use admission或物理fence；无法证明race排序/适用性即unresolved，不由回执/缓存/隐形全局快照修复。 |
| D10 同节及新ADR：独立边界 | Grant派生不consume ApprovalUseReservation、不issue CredentialGrant、不分配资源/移动执行/记账；B03其他原owner及B04/B11/B12/B15保自己的事务，既有approval-use logical writer/key缺口不因此关闭。 |
| D11 [member11 Grant acceptance obligations](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/11_ARCHITECTURE_ACCEPTANCE.md#workorder-and-run-grant-boundary-acceptance-obligations)：十二具名case | C2/C6必须分别覆盖root正例、循环拒绝、spawn正例、孤儿、兄弟slot、错issuer/维度/扩权、重放与竞争、多头、parent限制竞争、旧child/OAD与source失效、跨owner未知、authority/maturity替代。按原表十二行分解，不把本摘要或包验证计为case执行。B19/B20只作适用原职责，不新增Gate。 |
| D12 [ADR-BP03-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/DECISIONS.md#commercial-projection-admission-and-authoritative-grant-contraction)：完整有序替换与fixtures | C2须把旧R1一般收缩义务与R2新增发行/current/创建义务分别定位；B03/A01/A02/B04等consumer反查到新源/独立case。保持原商业准入及其余59ADR，不用旧边名称冒充新增规则覆盖。 |

D11摘要合并若干自然语言，数量/边界以member11十二行原文为准；包括对candidate
integrity/review/header→accepted/真实permission的替代反例，不因r30已正式接受而
免除真实源与Grant许可验证。Kernel四类、member09零public-target、A01–A08/B00–B20
全选择和未来正式应用面支持窗口原样保留，无新分类/公开扩展/通过的Gate。

## 旧来源与依赖证据怎样继续使用

| 原件/依赖 | 本片核到的事实 | 可复用范围与未完成动作 |
|---|---|---|
| 现有C2二十CSV、2813源审阅单位、九域处置与surface review | 全部仍锁[精确r29](ATOMIC_TRACE.md)，不改原unit id、行号、R1或case状态 | 作为明确旧基线可审阅。r30新增占用了旧行号，不能全局改路径或加offset；先逐叶处理上述受影响源，再逐项建立其余r30定位/同义复用，不宣称r30全源pending=0。 |
| 旧同义编号成员与59 ADR | 本页完整比较确认未改的含义/载荷 | 只支持有明确原source/owner/predicate/consumer的逐项内容复用；依赖新增Grant/current前置的consumer仍要重核，不能把旧通过直接改为r30通过。 |
| [C3原source_binding](../../spec/contract/source_inputs/assessment_environment/source_binding.json)及[实际loader](../../spec/contract/source_inputs/assessment_environment/run.py) | 实际仍固定r29、原工具/codec/verifier字节；独立binding/accepted_inputs也报告r29 | 原178等接口测试仍在其原r29快照有效，不称r30发行/当前消费。机器Grant source/current/身份编码及完整实际闭包未交付，本片不改锁/代码或补兼容wrapper。 |
| [110候选素材](CANDIDATE_DISPOSITION.md)及其pins/bootstrap/loader | 类别/主目标/旧显式r26/r27/r28/r29来源保持 | C4逐资产实现/归并/依赖证明仍待做；旧C29码不等于r30闭包，更不能选几个新功能就删除适用mandatory或复制原owner。 |
| accepted r30与当前admitted工具 | 本片独立当前/无Git消费和字节核验的输入 | 只证明内容/接受绑定及工具未漂移；不证明现实actor/原issuer、current/源读取权限、跨owner时态、物理effect/fencing或App/Gate。 |

例如旧M01-U0018的r29 member01行27、M02-U0084的member02行415、M04-U0037的
member04行142，在r30落到新Grant段；旧R1相关source也不是R2的新来源。它们必须
保留自己的r29锚点，不可据文件名相同重定向。旧O-03C-0092/0093的一般edge不等于
唯一issuer、CAS、计划target与竞态义务；O-03C-0394/0395也不能仅把pending改BP03
就称C2语义退出。来源字符串改变不产生机器实现、原source认证或新的权限。

## 后继顺序与退出边界

[CT161](../CT161_R30_GRANT_ATOMIC_TRACE.md)按本页差异，给BP03两Grant及直接接口
建立独立r30 source→owner/field/current/predicate→consumer→case反查，含完整R2和
member11原case行，全部case未执行。原20CSV/旧行号仍保持r29；BP00/BP01/BP05及
其他域未在本片完整更新的来源/consumer仍须逐项核定/复用。C2/U2不因此整体接受，
缺真实source或阶段proof不能靠fixture构造/Boolean替代。

只有输入/原owner/阶段与验证可证明后，才另派有限Grant消息/producer/source-cut/
current和消费实现；每个实际对外副作用边界继续独立核真实源。Approval-use原子key、
Credential、Memory/Provider、C3完整closure、C4–C7及Application均保持未完成状态。
