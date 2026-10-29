# r31 OAD 来源读取的有限原子追溯

[CT183计划](../CT183_R31_OAD_SOURCE_READ_ATOMIC_TRACE.md)管理本片。唯一架构输入是
[C1完整accepted r31](BLUEPRINT_INPUT_SCOPE.md)的15成员/60有效ADR及独立包外预期；
[差异页](R31_INPUT_DELTA.md)只作路由。原文在同一个r31包内解析，不读Git/旧包补
规范。下列表是Repository审计/派发，不是新类型、wire Schema、state machine、
authority、Gate或已发行Contract。完整规范优先于摘要，计数不表示功能完成率。

## 三表与精确范围

| 文件 | 内容与反查 |
|---|---|
| [r31_oad_sources.csv](traceability/r31_oad_sources.csv) | 162个源单位，精确revision/member闭行段/ADR、kind/有限处置及直接leaf/case反查 |
| [r31_oad_obligations.csv](traceability/r31_oad_obligations.csv) | 379条叶/接口义务；fact owner、original source owner、enforcer、phase、字段/条件、consumer分列，均not_proven_here |
| [r31_oad_cases.csv](traceability/r31_oad_cases.csv) | 431条未来要求：379条独立leaf故障、48条原fixture要求和4条显式可达/时态分支，全部not_executed |

每个独立字段有单独反证要求；重复原句可支持同一叶，一原段也可支持多叶。OR31
source/obligation/case ID、phase/binding_role/case_family只是本地导航标签，不定义
平台Ref/封闭判别集合/结果。多引用以竖线分隔，CSV结构沿用既有三表；标准解析、
原文行段及图一致性不证明语义实现或真实认证。

| 同包原文 | 精确扫描范围与覆盖边界 |
|---|---|
| [member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 22、26及64–70。原Lineage/OAD事实行只追本profile原owner接口，不重做完整Lineage/admission/Approval事务。 |
| [member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 142–274完整有限profile；324–335仅proposal/Grant治理角色不补protected read权的接口，非完整BP01创建重分解。 |
| [member06](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | 9–144。原authority分配、classification/Handling内容与顺序作为必要支持；不是Privacy/Lifecycle/Export等整个域的当前语义闭包。 |
| [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/11_ARCHITECTURE_ACCEPTANCE.md#oad-source-trust-and-lawful-read-acceptance-obligations) | 340–368，十九原fixture逐行保留来源/序位/完整oracle，不执行source-service测试。 |
| [完整BP03-001-R3](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md#commercial-projection-admission-and-authoritative-grant-contraction) | 1359–1568完整canonical块。1377–1472的旧商业/admission/Grant段是dependency_open接口；新source-read段全部直接分叶。十九原fixture全部反查，包括旧十二行。 |
| [完整BP03R2-001-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md#adr-bp03r2-001-governed-classification-and-purpose-specific-handling) | 1999–2136完整canonical块；classification/Handling/普通方向与窄A/B均有来源，十条原fixture全部反查。 |

metadata/标题/背景显式区分；interface_support/mapped_slice只标本profile依赖，
retained_rule/dependency_open不表示原Grant所有字段已原子化或通过。后者11条接口
义务仍not_proven_here，其原句全部继续适用。没有把r30旧268条或旧行号改为r31。
当前C2全域、原r30差异及其它r31重定位/原owner退出仍开放。

## 原owner、独立输入与实际边界

BP03只治理版本化source-trust/read policy及自己的OAD committed identity/local
restriction/successor/current-disposition；Lineage先独立认证既有reader，DCA/DHA
各写自身DCD/DHD，Privacy/Lifecycle/Export/内容安全及其它原源保各自writer。
共同host不合并事务/证明；参数化“原source逐type owner”不是聚合新authority，
后继必须按exact对象/类型绑定，缺writer或独立合法路径就阻塞该proof。

治理first trust/source mappings/read policy/每次rotation及revocation分别要求既有、
独立认证且获授权的OperationActorRef在原authority边界供给。字段叶分别核authority、
scope/lineage、verification material、policy revision/epoch/current disposition；
reader身份不授读权限。BP03当前read policy与原source当前disclosure分别核完整
reader/lineage/target/action/purpose/representation/destination/environment/request；
缺维度不wildcard。响应绑定exact authority/Ref/revision/Digest/query/context/表示/
epochs/own cut/restrictions/gaps，独立验证origin/integrity/current trust。

所求OAD/response、caller/service/admin标签、Digest/Blueprint接受tuple、同一未准入
请求取得的policy均不能自举。旧材料验历史不证明自身当前未撤销；cache/clock/
re-signing或new self-signed root不恢复未知/失效准入。合法read不授权改root/policy/
recovery；未准入回复不泄露存在性、分类、subject、purpose或policy信息。

- A仅一个精确OAD读取的BP03 commitment/本地处置/已独立可信policy绑定、已认证
  reader Lineage/current、OAD源表示DHA Handling/current及其精确DCA完整证据/
  coverage/output/current。只最小必要可验证控制表示，不native OAD/业务/Grant/
  WO/Run/secret/目录枚举，不授任意Tool/file/network/process，真实route仍核BP02/BP04。
  A自身不需另一个DHD或OAD；原披露/privacy/lifecycle/export等限制独立成立，
  必需binding不能合法披露则unresolved，不能裁字段/用opaque aggregate代证。
- B需独立当前trust/policy、已认证reader、原披露准入、此OAD自身精确当前allowed
  Handling、完整同序DCD identity/revision/evidence/coverage/outputs、registry/
  classifier-policy和原privacy/lifecycle/export/适用content-safety当前proof，及
  BP03 own-cut可消费性证明。B无第二OAD，projection Handling不能代OAD Handling。
  DHA/DCA不能代另一owner proof，闭合A不能扩入其它owner以填缺原proof；direct/
  indirect cycle或未知合法路径保持unresolved。

Classification/Handling支持叶中的issue/consume描述原DCA/DHA事实的阶段规则；
A-control-proof只验证已经存在且为本次控制读取所需的精确绑定，不触发新DHD/OAD
发行，不要求普通业务outcome变allowed。合法已认证的native denied/unresolved OAD
在B其它前提合法完整时仍可披露该表示，但业务operation保持其原拒绝/未决。
递归协议反例的oracle拒绝错误实现并保合法A/B可达，不是错误地以缺第二授权阻读。

Own-cut覆盖其内全部committed local restriction/successor及有序历史、本地比较/
幂等/耐久publication与audit义务，竞争/损坏unresolved，签旧authorized字节不能
省cut内限制。它不承诺cut后无撤销，不证明BA issuer、Grant ancestors、BP01执行、
BP02 lifecycle、Handling或原policy/time/use当前；每个适用原输入在实际consumer
boundary独立重核。A/B也在实际披露核各自前置，A后B前drift停止payload。源cut
不授跨owner事务、lease、one-use或fence，不选择Grant head/key或关闭approval/
atomic OAD-use；初始WO/root仍无第二OAD或future实例前置。

Registry/classifier-policy只按accepted原文作独立输入；本片没有把具体registry或
classifier-policy writer分配给DCA。未从完整源唯一绑定writer/current/合法路径时，
该真实proof及受影响C3后继继续受阻，不能从DCD字段或fixture构造推authority。

fact_owner表示本行所声明事实的writer，original_source_owner另列其所引用原输入的
独立来源；派生DCD/DHD字段不令DCA/DHA拥有所引用policy、registry或evidence。
治理actor身份/独立认证须按具体OperationActorRef branch及原治理authority核定，
不能把A/B reader的Lineage规则套全部provisioner；原治理scope授权另追独立来源。
reader与Handling漂移
分别追Lineage与DHA。跨owner顺序/重验行的多来源参数须逐type独立绑定，不是
一个复合issuer、共享事务或新增A读取owner；enforcer只负责自己的披露/消费。

## 原fixture与条件consumer反查

M11-01…19、D3-01…19、DH-01…10各对应本包精确原行，不据family/suffix推新规范。
48行是重复/交叉的原要求数量，不是48个独立全局义务。case表分别记录原premise/
完整oracle及leaf引用；original_requirement保留原复合要求，后继须实例化其全部
条件/分支，不能把一行当单故障已测。derived-*的379个字段/条件故障与4个明确
可达/时态分支另列，不以原表的宽泛失败描述替每叶反证。全部尚未执行。

| 条件consumer | 所需原输入/禁止替代 |
|---|---|
| 独立治理供给/轮换撤销 | 原authority的既有actor/认证/授权及exact provision bindings，不由A/B输出供给 |
| A控制披露 | 精确A四owner/object、当前read policy与各原披露约束；不变成普通内容读取入口 |
| B native表示披露 | 自身完整Handling/原谓词与own-cut，实际披露重验；native结果不被提升 |
| DCA/DHA及原predicate producer/consumer | 各自exact字段/序列/current与原writer；不从其它positive旗标推本项 |
| 普通projection/business operation | 原谓词→Handling→final OAD→executor及所有适用current；A/B不改变原链 |
| 初始create/spawn/Grant后继 | 保原BP03/BP01阶段规则及仍开放接口，不因source-read增加future实例/第二create OAD或复活旧权 |

surfaces列的B标签是C1条件路由，不令每一个owner/阶段无条件执行全部predicate。
例如ordinary_effect下的BP01执行/current只在该已有目标阶段按原规则适用；初始创建
不能为满足这一列去要求future BP01事实。context/接口叶不代完整原域的C2退出。

## 实际可达、验证与后继

[Grant实际入口](../../spec/contract/source_inputs/capability_grant/grant_read.py)仍锁r30，
其assess只消费caller bytes并保unverified_source_candidate及七项UNPROVEN；经
[spawn/双投影调用](../../spec/contract/source_inputs/capability_grant/spawn_authorization_content.py)
到[最终OAD读取guard](../../spec/contract/source_inputs/capability_grant/projection_read_authorization.py)
只检查reported read_access/currentness与gap。正面reported资料仅继续一致性frontier，
没有fetch/认证/current服务；本表不新增reported层或真实权限。

当前/无Git的追溯一致性验证和实际r31接受消费、旧r30/工具核验，与未来case执行
分别报告。本片实测当前/只含新r31包及必要C1/追溯输入的无Git导出，内容/双向引用
检查通过，各35个内存破坏反例被拒绝（含8类原owner路由回归）；实际C1独立预期的r31 accepted消费均通过。
另核r31/r30当前/各单包导出接受及admitted工具前后通过，108旧保护输入、17包
文件、56受测机器及23旧表字节保持。反例只检追溯结构/来源与声明，不执行上述
431领域要求或真实服务；原377+377/246及既有接受/候选反例仅复用未变范围。
原C1四实质保持，旧证据只复用原适用范围。
本片完成后可据可定位叶/原owner另选有限C3证明载体/consumer计划；须先解决该
typed source的真实writer/认证/current/合法供给与验证能力。不能用更多布尔或
伪造公钥将独立来源变成已证明，所有真实服务/披露效果排序仍待。

本片不接受全域C2/U2，也不交付C3–C7或Application。真实来源未知、原owner缺失、
规范含义不足或必要proof不可验证时，停止受影响实现并按原owner恢复；新增语义
必须回Blueprint，不由CSV/Repository review补权。
