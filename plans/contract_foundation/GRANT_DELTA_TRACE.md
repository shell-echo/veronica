# r30 两级Grant有限原子追溯

[CT161计划](../CT161_R30_GRANT_ATOMIC_TRACE.md)管理本片。唯一架构输入是[C1完整r30](BLUEPRINT_INPUT_SCOPE.md)
的十五成员/六十有效ADR及独立接受绑定；[原r29 C2](ATOMIC_TRACE.md)保留原20CSV，
本片不用它们补造r30来源或把R1重标R2。[差异页](R30_INPUT_DELTA.md)只作导航。
本页与三CSV是Repository审计/派发，不定义字段wire形态、平台Schema/类型/状态机/
Gate/authority。完整原文仍为规范，不以摘要或计数替代。

## 表与精确有限来源

| 文件 | 当前内容与反查 |
|---|---|
| [r30_grant_sources.csv](traceability/r30_grant_sources.csv) | 102个选定source单位，显式完整revision、member闭区间/ADR、kind及direct atom/case反查 |
| [r30_grant_obligations.csv](traceability/r30_grant_obligations.csv) | 268条手工分解，fact owner、original source owner、enforcer、适用phase、字段/条件、consumer与case分开 |
| [r30_grant_cases.csv](traceability/r30_grant_cases.csv) | 320条未执行case要求；可复用同义positive setup，字段/守卫故障、unknown/race及protocol regression分别列source/atom与oracle |

102单位包含53个直接规范段、5个original-owner接口支持行、24个原case requirement
行、18个metadata及2个context。结构/上下文只定位，不新造运行义务。268条目不是
全平台唯一atom数，320也不是已运行测试数；所有implementation_status为not_proven_here，
所有execution_state为not_executed。一个原段可映射多个独立字段，多个同义原段也可
支持同一条目；不能把source/atom/case行数相加为功能完成率。

| 原文（均在同一r30包） | 所选行段及边界 |
|---|---|
| [member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 21–24、26–27：原owner接口/Grant行；64–75：新writer/key排斥。接口行只追Grant交界，不重做Lineage/Admission/Execution整个事务域。 |
| [member02](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | 359–360、401、407–410、415–446、450–452、456–457：原authority/create/spawn谓词与新Grant创建前后；不搬其他matrix行。 |
| [member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 92–292：授权链及完整两Grant节；294起cleanup不是本片新增范围。 |
| [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/11_ARCHITECTURE_ACCEPTANCE.md) | 219–242：十二具名case逐行与未执行/Gate非提升；244起Evidence节不在本片重分解。 |
| [完整BP03-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/DECISIONS.md#commercial-projection-admission-and-authoritative-grant-contraction) | 1358–1496完整canonical块，含商业/准入/OAD继承语义及Grant新增/十二fixtures，旧R1的相同句子不替当前R2来源。 |

source_id/obligation_id/case_id及phase、binding_role、case_family只是本地管理标签。
多引用以竖线分隔；source的obligation_ids是直接规则来源，case requirement行可只
通过case_ids连接相应atom，不能把case表本身当事实producer。M11-01…12/ADR-01…12
只用于原验收表反查；derived-*是从其他直接规范条款形成的用例要求，不增加平台
case分类或GateDefinition。标准CSV解析/完整引用只能证明导航一致，语义仍须原文
核对与独立审查。

## 已分解的边界与当前未证项

BP03独占两Grant及各自current；原Lineage/商业/Admission/Execution/OAD责任不因
同服务或key字段重叠合并。Grant key为BP03 domain+完整适用lineage+WO；WO及每Run
分别slot，identity/slot claim、初发absence、后继self三维Ref/全部parent heads比较，
immutable revision/current/idempotency/intent同一个BP03 local transaction。兄弟Grant
不互相覆盖；replay只返历史，异payload/fork/多head不再发current。

原子表逐项列Ref kind/namespace/不可回收identity/revision/Digest；immutable Grant的
commercial snapshot/独立status、lineage、actor、WO/Run/root-parent、target/proposal/
source cuts、Port/Profile/lifecycle、purpose/operation/policy/time/use/idempotency/
payload/predecessor绑定；各bound收缩与self prior/upstream current约束不以缺维度作
wildcard。字段标签是原意描述，不选择实际JSON键、Ref元组长度、enum或存储表示。

绑定条目描述immutable输出及每个exact Ref的不变量，不把尚未发行的self Grant Ref
或future execution变成派生输入。派生只取其步骤已经存在且适用的upstream；新Grant/
Ref在原owner提交时形成。phase列只是适用步骤导航，具体用例仍须按WO/root/child、
first/successor和原required_when实例化，不能由一个phase标签推出所有输入无条件必需。

首发identity/slot claim只发生在BP03 first issuance；successor保持原claim并执行self/
parent CAS。Ref输出逐项约束新提交的self Ref；另列已存在upstream/self predecessor输入
的逐项校验，不将future self revision作为前置。每个immutable字段、Ref及收缩维度都
覆盖grant_successor；capability、Port、Profile各自有独立反证。admission planned身份、
absence、Intent/Grant/status投影与admitted/current/unused分别列叶；OAD exact/current/
authorized/bound revisions和source-read保护/认证/typed cut/current-proof分别有故障要求。

后续消费的committed binding、target、root/parent和execution资格保BP01 fact owner，
lineage保原Lineage Authority，final OAD保BP03。其他domain前置只保原规则引用接口，
不重定义原predicate。surfaces列是按C1声明的条件路由，实际consumer才执行守卫：

| 适用应用边界 | 条件消费路由 |
|---|---|
| A01首次创建 | B02/B03/B04按独立planned create协议，无第二create OAD或future binding |
| A02执行/control | B03/B04，观察派生另到B18 |
| A03内容/Workspace | B05/B06，按实际动作独立依B03/B13/B14/B15 |
| A04 Capability交互 | B07/B08/B09，各原资格/调用边界独立 |
| A05 Artifact/交付 | B10/B07，按实际动作依B03/B13/B14 |
| A06数据治理 | B13/B03及各原owner |
| A07技术账务/容量 | B11/B12及各原owner |
| A08事件/恢复观察 | B16/B17/B18，按实际动作依B03/B13 |

只有原operation实际消费本WO/Run Grant profile时才套相应postcreate守卫；不是把所有
admission/Gate/观测管理操作都强制挂execution。每个禁止动作也只路由到其原owner：
approval/Credential保B03，execution保B04，Resource保B15，accounting/capacity保B11/B12。
既存Grant Ref、immutable content/parent/contraction、外源current/restriction及protected/
authenticated read/typed cut/current-proof的每个共享postcreate叶，都显式列相同条件
consumer依赖边。因此B09/B10等实际依赖者可逐叶反查，不只停在O221汇总。该扩展
不改变BP03供源、原owner的fact writer或各步骤输入；issuer-only/local CAS及BP01
create/spawn/handoff专属行继续原路由，非本profile操作不增加execution前置。
原case的历史authorization、Provider/content及其他观察替代、每种失败原因和assurance
输入→结论提升分别列可辨单故障，不用一个合并case证明整行覆盖。仍全部未执行。

三个阶段必须保持：

- 首发：current admitted及BP01 authenticated planned proposal→BP03 WO Grant→root
  Grant→BP01原create。首发不要求future BP01 execution/binding或第二create OAD；
  BP01只在本事务claim WO/root、ready/open、exact refs/proposal/criteria/cuts、消费
  admission并提交各publication intent，其他原create前置含accounting均独立。
- spawn：已有parent running/WO open/ancestors允许new work，当前WO/parent Grant链、
  parent-scoped OAD与精确current planned child Grant都在BP01边界重核，再按expected-
  current parent/absent child和原accounting/result-role等谓词原子写parent/child/claim/
  intents。future child不能当自己的spawn授权源；child发行后父限制或child supersession
  先赢不能凭旧Ref/OAD继续。
- 已创建目标的业务use/read/材料释放：核exact committed creation binding、目标/
  lineage/root/parent与current eligibility/Grant-ancestor-source和独立final current
  authorization。合法successor须从creation-bound Grant证明链，不把current Ref机械
  要求等于初始Ref。创建前protected Grant/source read另有合法权限/current proof，
  不属于需future BP01 binding的业务读取；proposal或governance名不补读取授权。

失败/unknown保原Grant历史和orphan知识，unknown不推success/absence，只有原proposal
exact retry且所有输入current才完成；changed proposal须新比较/收缩或另admitted新
目标，不能改old identity/已成功创建。Grant不等于实例、active ownership、容量或
真实effect，handoff也不mint/扩大Grant。

BP03 own committed cut/逐Grant current/完整ancestor/restriction/gaps不是商业issuer-
current、BP01 topology、BP02 lifecycle或原policy真实性；protected read合法返回
自身知识不等于允许业务use。parent先限/child先提交后限、商业revoked、scope/source
漂移或expiry/exhaustion/unknown均阻受影响新消费；read cut/cache/receipt不是跨owner
同时current、one-use/Lease或physical fence，无法证明排序即unresolved。当前命名
owner已从r30定位，真实服务/reader/身份与来源证明仍未在本片获得。

| 交界 | 本片已定位的有限规则 | 尚未关闭的来源/工作 |
|---|---|---|
| BP00/Lineage | Grant versioned Ref、key域及原lineage writer接口 | 原actor/lineage认证、完整BP00 r30源重定位；不以label/Digest证明issuer |
| BP01 | proposal、create/spawn原谓词/原子成员、后续binding/eligibility/current消费与orphan知识 | 真实proposal/已创建execution来源与current cut、其余r30 BP01原子重定位及运行实现 |
| BP03 | Grant唯一writer/slot/事务/read/current/收缩与三阶段guard，完整R2支持条款 | 实际producer/受保护reader、commercial issuer-current/原policy/actor证明、wire/current-cut编码与完整来源closure |
| BP02/其他原源 | Port/Profile/lifecycle与原policy/current作为适用独立输入，Grant不代写 | 每个实际source/reader/阶段与当前合法读取证明；不接管其writer或省略未核来源 |
| BP05 | member11十二case与R2十二fixture都有source/atom/case反查，全部未执行 | 真实同输入Conformance、Gate/evidence/Environment资格与完整其余源，不以本片冒充结果 |
| 独立义务 | Grant不consume ApprovalUseReservation、不issue CredentialGrant/分配资源/记账/移动执行；不扩Kernel/公开target | approval-use原子writer/key/OAD consumption、Credential原source/use、Memory/Provider与C2/U2/C3整体保持开放 |

## 后继可派发边界

本片只接受有限source/atom/case设计追溯；原r29二十CSV/2813单位和机器模型不重标，
新三CSV不补齐其他r30全域source重定位。其他域可按真实内容/consumer依赖逐项复用，
不可按59ADR相同或本片计数推出全域已闭。O-03C-0394/0395仍属原r29行，不修改它们
的pending文字来冒充r30 producer服务/来源认证。

下一有限实现片先核可达范围与精确上游接口/阶段：可以从r30已明确的两Grant原生
内容/来源读取候选边界着手，但必须显式锁完整r30，保独立预期请求、原source和
current/unknown知识，不反向从决定自选trust。真实BP01 proposal、商业issuer-current
和actor/reader证明未就绪时仍未证，不得称实际Grant发行/消费通过；旧Environment的
r29硬锁也不能只改常量掩盖新语义。实现、测试、实际source/Gate验收分别派发。
