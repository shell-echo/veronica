# r33 原供给与首次目标 trust 的有限原子追溯

[CT209独立计划](../CT209_R33_ORIGINAL_PROVISIONING_ATOMIC_TRACE.md)限定本片。
架构输入是[C1完整accepted r33](BLUEPRINT_INPUT_SCOPE.md)的15成员/60有效ADR及
[独立接受预期](R33_BLUEPRINT_ACCEPTANCE.md)。源只从这个standalone包解析，
不加载Git、旧包或旧scratch补规范。旧r31/r30只作明确的未证依赖比较，不是
新包base、fallback或运行输入。Repository三表不定义wire、类型、authority、
Key公式、协议或Gate；完整原文优先，计数不是唯一义务数、功能率或执行结果。

## 三表与有限来源

| 文件 | 当前内容与用途 |
|---|---|
| [r33_provisioning_sources.csv](traceability/r33_provisioning_sources.csv) | 119源审阅单位，精确revision/member闭行段/有效ADR，区分新增、保留依赖、条件接口、metadata和次序引导 |
| [r33_provisioning_obligations.csv](traceability/r33_provisioning_obligations.csv) | 190条叶/接口要求，分别列fact owner、原输入owner、enforcer、phase、独立谓词、consumer和失败oracle；均not_proven_here |
| [r33_provisioning_cases.csv](traceability/r33_provisioning_cases.csv) | 218条未来要求：190个逐叶单故障、10个具名正常边界、18个原F6完整复合要求；全部not_executed |

OP33 source/leaf/case编号、group/phase/binding_role只是本地审计标签。CSV列和
竖线多引用沿用旧三表，非新Contract schema。相同原事实在producer、准备前
验证、提交重验、实际披露的义务分列；不能合并这些不同阶段，也不能把重复/
交叉要求相加为全域唯一义务。具名正常case共享适用叶，逐叶另有独立反证，
避免复制同一正常前提；未来执行仍须展开所有适用阶段/分支。

| r33同包原文 | 精确范围与处置边界 |
|---|---|
| [member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 22/26/33，仅原Lineage、BP03和Audit writer/原子及跨边界接口，不重做完整三域 |
| [member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#original-provisioning-producers-and-bounded-first-trust-ordering) | 179–262完整新增供给节；144–177和264–329是独立trust/精确准入/A/B条件接口，未在本片重做其全部原叶；755–776含18个F6原行 |
| [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/11_ARCHITECTURE_ACCEPTANCE.md#original-provisioning-boundary-acceptance-obligations) | 244–260，八类具名正常/单故障覆盖、prior path/适用前置、fixture根假设和成熟度分离 |
| [完整BP03-001-R5](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/DECISIONS.md#commercial-projection-admission-and-authoritative-grant-contraction) | 1358–1588完整canonical块；1488–1507新增producer/顺序段直接反查，其余商业/Grant/A/B/own-cut/fixtures保dependency_open，不冒称本片完整分解旧域 |

119单位中22条新增原文单位、18条F6原行已直接分派，14条保留条件接口支持
本片叶；41条保留规则/接口仍dependency_open，23条metadata，1条次序引导。
dependency_open不是无关/已排除，也不是实现通过；保留规则的所有原义务继续
约束其consumer。整个C2及旧r30/r31全源定位、U2/原owner退出尚未完成。

## 原owner、适用阶段与关键叶

| 叶范围 | 唯一原责任与消费边界 |
|---|---|
| O001–O028 | 受治理操作仍在既有BP03上下文；Lineage提供既有actor/namespace/parent/product/mapping/current；各精确source owner分别提供source/fact/representation/material/current/disclosure/lifecycle；BP03仅供自己的原policy/target revision。transport/deployment只交付私有输入，不授身份/许可 |
| O029–O061 | 准备前核既有已准入actor，由Lineage在独立先存identity/authentication输入下认证；精确原操作的当前授权与既有authority/policy独立成立；source/material validity和revocation分别核；所有原输入读取合法，proposal/幂等/absence或current predecessor显式 |
| O062–O079 | 后继A/B披露时，BP03 policy与原source disclosure分别准许九维度：reader、product lineage、target Ref、action、purpose、representation、destination、environment、request。不是prepare阶段要求future target/reader，也不是一项positive替另一项 |
| O080–O109 | 原根发行/准入仍属各原authority；不循环target OAD/binding/同未准入请求policy，无first-user/installer/repository-owner/service-account例外。prepare不授trust/identity/read；required own OAD在BP03既有原治理路径本地核原已提交/current，不通过待建A/B，不自动发行OAD、不免适用grant/approval/Handling/disclosure；未知不推N/A |
| O110–O130 | 紧邻提交重核Lineage identity eligibility、BP03 operation eligibility、source、material、authorization/policy revision及每个原current。仅BP03本地提交自身不可变revision、精确比较、幂等/current及耐久publication/audit义务。Audit Append Authority保原AuditRecord writer；本地expected-audit不等于已append |
| O131–O148 | 后继A/B只消费committed binding并在实际披露核各自全部原current。A封闭四owner控制读集且无另一个Handling/OAD；B要自身完整Handling/原predicate/own cut但无第二OAD；合法披露不提升native denied/unresolved，不授业务effect |
| O149–O166 | 同payload重试只历史，不同payload冲突；同authority key的expected-absence竞争至多一current。轮换/恢复须独立当前原授权，replacement不自授。撤销/policy drift阻新消费、不改历史；不选择crypto/schema/PKI/Port/topology或新Kernel/actor |
| O188–O190 | 原治理评价分别复核原source object scope、representation scope与BP03原policy的exact operation适用性；O096只消费Lineage产品lineage，原owner逐项分开 |
| O167–O187 | 原验收八个覆盖面分别具名；prior roots缺失仍unresolved。保适用Grant/Approval/Handling/原披露，fixture根假设显式且不证明真实安装，content/Digest/Repository检查不执行供给、不认证source或发行GateResult |

上表O后缀对应OP33-O编号，不是平台对象。fact_owner是该条事实/边界规则的
原writer/责任方；original_source_owner是被消费原输入的独立来源；enforcer只
在自身边界检查，不接管输入writer。“每个source/current原owner”是逐对象参数：
后继必须按精确type/Ref/lineage/representation解析原owner，缺唯一来源就阻塞。
尤其不能将content/current-cut来源泛化成身份/治理root authority；BP03 own cut、
Lineage、DHA/DCA及其它原content/predicate分别保持自己的证明。

新增object/representation scope两叶分别指向原source owner、原source输入及跨scope/
缺失表示的原场景；BP03 policy适用性指向BP03 producer、原操作授权及缺许可场景。
三者不以own-OAD循环场景为依据，case边和原文引用均按各自谓词保留。

本片不定义trust key公式，不借Grant WorkOrder key、MappingStorage context、PID
或私有数据库路径决定authority；r33只要求该原操作的精确比较与至多一current。
跨owner部分工作/未知结果仍分别留未闭义务，不以复制字节宣称全链trusted。
publication/Inbox/旧成功是历史知识，不证明披露时许可。自己的cut也不授另一
owner事务、one-use、Lease或物理fence；原Approval-use/atomic OAD-use缺口保留。

## 原场景、正常覆盖与独立oracle

F01–F18直接逐字保留member04 F6原premise和完整Required boundary result，
原序不变，均original_requirement。原复合场景不是单故障已测；C001–C190
分别只破坏本叶，其它适用原输入由未来fixture显式假设合法。N01–N10为具名
正常边界，复用前提不提升为真实原根证明，条件分支仍须在后继逐项执行。

| member11覆盖面 | 具名正常要求 | 单故障及原场景反查 |
|---|---|---|
| actor identity | N01/N02，既有精确canonical身份/Lineage/current | O004–O010/O029–O038的逐叶C；F03/F04/F08 |
| producer authority | N01/N09，各原owner与私有delivery分离 | O011–O028/O045–O054逐叶C；F09/F10 |
| operation eligibility | N02/N03，既有当前原治理path与required own OAD | O039–O044/O094–O109/O188–O190逐叶C；F05/F06/F07 |
| exact applicability | N02/N03/N06/N07，exact proposal、原治理scope及各profile九维许可 | O055–O079/O096/O188–O190逐叶C；F04/F11 |
| current-input ordering | N04/N06/N07/N08，commit/披露各自重验 | O110–O116/O131–O141/O149–O157逐叶C；F14/F15/F16 |
| single-writer commit | N04/N05，BP03自身本地事务与原Audit边界 | O117–O130逐叶C；F01/F02/F10/F12/F13 |
| Kernel non-admission | N10，仅既有actor/分类与私有对象 | O158–O166逐叶C；F17 |
| maturity separation | N10，明示fixture/真实输入/接受/实现各阶段 | O175–O187逐叶C，另C174元检查；F18 |

上述八类具名正常与实际逐叶故障已回链各自CSV验收leaf/source，并保持反向集合。
C167–C174“漏覆盖”元故障作为附加要求，不代替实际actor/producer/时序等故障；
N10仅覆盖类型/成熟度，不替其它类别的正常原治理前提。

failure oracle据对应原源，不把缺输入统一写成业务deny：完整policy拒绝可deny，
缺合法/当前路径保持unresolved；changed payload冲突，竞争至多一current，
原根缺失不按N/A。拒绝错误的递归实现仍须保合法prior path/有限A/B可达，不能
以“拒绝循环”为由又要求未来binding或第二OAD。原F6正例只允许BP03自己的
目标提交，不授后来读取或其它owner写入。所有这些case仍未执行。

## 与旧追溯和实际入口的关系

| 原资产/范围 | 保留、受影响与后继 |
|---|---|
| [CT183 r31追溯](OAD_SOURCE_READ_TRACE.md)原三表，O001–O008及O026–O041 | 原writer、first trust/治理绑定未证状态保持；r33将供给producer、Lineage actor认证及准备前独立来源/顺序具体化，须按本片O001–O061/O080–O130重核，不能把旧列直接重标r33通过 |
| 原r31 O042–O083、A/B/own-cut及O295–O333 | reader/九维准入、完整A/B/本地cut/实际边界规则仍适用。r33新增target提交前后约束由本片直接接口衔接；旧379叶/431要求及其源码锁仍是r31原范围，不宣称已迁机器或全域r33闭包 |
| [原r30 Grant追溯](GRANT_DELTA_TRACE.md)、R5其余完整保留规则 | Grant/ancestor/commercial/creation接口与全部原fixtures继续适用；新供给不选Grant key或补Approval-use/atomic OAD-use。原r30全域差异及C2/U2退出继续开放 |
| [MappingStorage/MappingStore](../../spec/contract/source_inputs/service_account_mapping/local.py) | caller给定SQLite连接/预选根，内部context分配、current/完整binding/PID守卫；当前构造调用在其测试，仍锁r31。无原Lineage identity/root producer、合法认证或真实原current供给 |
| [BP03 LocalStore](../../spec/contract/source_inputs/oad_local_disposition/local.py) | owner内部登记已发OAD的register/restrict/supersede、局部cut/current及未发送intent/pending audit；不发行target trust/read policy、actor认证或合法A/B，仍锁r31 |
| [Grant reader](../../spec/contract/source_inputs/capability_grant/grant_read.py)及[最终read guard](../../spec/contract/source_inputs/capability_grant/projection_read_authorization.py) | caller bytes/reported资料的一致性frontier，保unverified_source_candidate与七项UNPROVEN；无真实获取/认证/current来源服务，仍锁r30 |

原26CSV保持：20份r29、3份r30 Grant、3份r31 OAD；本片另加3份r33表，共29份。
旧页中链接可导航当前C1，但其原r31/r30源锚点只按本页列明旧范围解释，不由
可变导航选择重定向其规范。新r33原文和全部当前义务在无Git的新输入树中可读，
不依赖旧包完成本片验证；旧比较页不参与新accepted消费。

## 验证、未证状态与下一步

追溯内容/双向关系、真实CSV变异拒绝、当前及独立无Git新输入树消费分别核。
它们只检内容与追溯一致性，不执行218条领域要求、不产生运行时来源证据。
旧26表、C1四实质、所有Blueprint/Contract/tools和原受测字节保持；没有迁移锁、
新增typed runtime/认证wrapper、服务、密钥或原根。独立双审和实际Git同步另核。

下一片先据本表选择单个原producer的可消费原输入，核其唯一owner、独立认证/
既有治理授权、current/撤销和合法原读取；这些前置可核后才写有限C3载体或
consumer。原根缺失仍blocked，通用genesis不在此profile；C2全域、U2、C3–C7、
Contract Gate和Application均未据本片退出。
