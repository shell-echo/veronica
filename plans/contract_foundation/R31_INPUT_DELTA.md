# 完整 r31 输入差异与后继责任

本页是[CT182](../CT182_R31_CONTRACT_INPUT_SELECTION.md)的Repository输入/差异分派，
不是Blueprint、机器Contract、原子义务全集或Gate。当前完整设计选择/独立信任在
[C1输入表](BLUEPRINT_INPUT_SCOPE.md)，含同包15成员/60有效ADR。r31独立解析不读
旧包或Git；下面读取明确r30/r31仅为比较，不能拼接或用旧包给r31补含义。

## 完整15成员及两项替换

逐字节比较13编号成员，单独归一化当前revision身份后，仅01/04/06/11有语义变化。
“同义”不等于行号相同，以下15项全部仍是选中输入，不是只选择增量。

| r31完整成员 | 与明确旧r30的差异 |
|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/00_ARCHITECTURE_BASELINE.md) | 只更新当前revision身份，原意不变 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | Operation Authorization事实行扩展source-trust/read policy、own restriction/currentness和本地义务，补原owner及治理边界 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | 只更新当前revision身份；创建/树/Workspace等原意不变 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | 只更新当前revision身份，原意不变 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 新增独立trust/reader、封闭A、受控B、authenticated cut/own-current及实际消费边界；Grant派生角色不取得该读权限 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | 只更新当前revision身份，原意不变 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | 普通操作保留原Handling方向，显式限定A/B的窄规则、完整分类/原谓词和披露重验；不形成一般豁免 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | 只更新当前revision身份；安全原谓词不因A/B免除 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | 只更新当前revision身份；transport/端点/fence原责任不变 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | 字节相同，零public-target及全部内部资格/生命周期要求不变 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/10_KERNEL_WITNESS_AND_EVALUATION.md) | 字节相同，Witness/独立实现/Evaluation阶段不变 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/11_ARCHITECTURE_ACCEPTANCE.md) | 新增19项OAD source trust/lawful-read架构验收要求，原Grant十二case及其它强制要求保持 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/12_EXTENSION_AND_KERNEL_FREEZE.md) | 字节相同，freeze八前置和独立决定不变 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md) | 完整60有效载荷，BP03-001-R3替换R2、BP03R2-001-R2替换R1；其余58身份/Digest/载荷/相对顺序不变；inherited仅本地比较 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md) | 精确r31身份/包路径/Digest、15有序键、60 inherited/effective及两替换；候选内容和独立接受分离 |

两项替换均在原位置，不按family/数字后缀推断，旧两项不混入r31有效载荷。
BP03-001-R3保留原完整Grant规则并增加source-read治理/own-current及7项新fixture；
BP03R2-001-R2限定普通Handling方向、增加窄A/B规则及4项fixture，并将原“无当前
Handling不得请求final authorization”明确为普通操作。它没有取消普通授权链。
两份完整ADR的全部既有/新增fixture都必须消费，不能只取下面member11的19项，
也不能把重叠条目相加当唯一义务总数或已执行用例数。

非canonical helper从一替换适配为精确两替换及其负例；非规范接受记录绑定r31和
完整60项，包外预期由CT181先独立固定再另行发行。helper/record不进入Blueprint
Digest，也不形成BP03 trust root、actor/source认证、read policy或运行服务。

## 全部语义增量的责任路由

E标签仅是本页工作分组，不能代替C2逐叶源/字段/predicate/case。每行原文/owner
仍为权威，缺失的真实供给必须保留为未证，不能把本表摘要编成新协议。

| 分组与原文 | 负责落实的原owner/consumer及未完成要求 |
|---|---|
| E01 [member01事实矩阵](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#logical-context-and-fact-authority-matrix)、member04原owner边界 | B03/BP03治理版本化trust/read policy及自己的OAD有序限制/后继、本地比较/幂等和发布/审计义务。B01/Lineage、B13/DHA/DCA和其它原源只写自身事实；同host不合并writer，不增Kernel类型。 |
| E02 [独立trust与reader准入](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-trust-and-reader-admission) | B03及原authority边界先有独立可信治理供给，绑定authority/scope/lineage/verification material/policy epoch/当前处置及轮换撤销；B01先独立认证既有reader。所求OAD/response、同一未准入请求取回policy、Digest/服务名/Blueprint tuple均不能自举；旧root验历史不证明当前未撤销，read不授权改root/policy/recovery。 |
| E03 同节精确原披露准入 | BP03当前policy和各原owner当前disclosure/其它适用约束分别准许精确reader、lineage、target/action/purpose/representation/destination/environment/request，缺维度不作wildcard；不合法回复不泄露存在性、分类、subject或policy信息。 |
| E04 [A封闭控制验证](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#a-bounded-control-source-verification) | B03/B01/B13仅映射一个精确OAD读的BP03 commitment/own disposition及已独立可信policy绑定、既有reader Lineage/current、OAD源表示DHA Handling/current和其精确DCA完整证据/覆盖/输出/current。A自身明确无另一个Handling/OAD前置，权限来自独立当前policy与每个原owner当前约束；仅最小必要可验证表示，缺完整合法披露则unresolved，不用opaque摘要补。 |
| E05 同节排除及transport边界 | A不释放native OAD/业务/Grant/WO/Run/secret，不目录发现/枚举/wildcard，不mint/effect或授任意Tool/file/network/process权限。实际B07/B08/B09/B15等route仍满足BP02/BP04原能力/端点谓词，元数据准入不等于transport授权。 |
| E06 同节封闭集外的原谓词 | Privacy Access、Data Lifecycle、Export Governance、content-safety、registry等原owner各自有独立合法读取及current证明；A不加入这些owner，DHA/DCA不代证。任何直接/间接循环、缺合法路径/原谓词均使相应读取unresolved，不能多加reported层自证。 |
| E07 [B原生表示披露](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#b-controlled-native-oad-representation)、[member06 Handling边界](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md#bounded-oad-source-read-handling-boundary) | B03/B13及read consumer核独立当前trust/policy、已认证reader、原披露准入、该OAD自身精确当前allowed Handling和完整同序DCD identity/revision/outputs/证据/coverage、registry/classifier-policy及独立privacy/lifecycle/export/适用content-safety当前原证明，再核BP03 own-cut。B无第二OAD，投影Handling不能代替自身Handling，positive旗标或两个自洽输入不能替代完整闭包。 |
| E08 同节披露与native outcome | B只披露该表示；native denied/unresolved不因合法来源认证/读取变为authorized。普通投影和业务consumer仍核原outcome及所有适用输入，不由A/B输出、所求OAD或future child填缺root/Handling/proof。 |
| E09 [authenticated cuts](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#authenticated-cuts-and-actual-consumption) | 原source response绑定authority、exact Ref/immutable revision/Digest、query及consumer request/context、representation、current trust/policy epochs、own committed cut、restriction和显式gaps，独立验证origin/integrity/current trust。replay不借新request/epoch；URL、signature alone、transport/publication/Inbox/Audit不代证。 |
| E10 同节own-current完整性 | BP03独占OAD committed identity/local disposition，保留有序本地restriction/successor全知识及本地比较/幂等/耐久义务。证明覆盖所报cut内全部已提交限制且未漏后续限制；损坏/竞争不选赢家。cut不承诺其后无撤销，不选择Grant key/per-Run head或Approval-use key，不关闭原子OAD-use。 |
| E11 实际披露及效果边界重验，member04/06 | A/B各在实际披露核各自独立当前前置；A到B之间trust/policy/reader/Handling/own disposition drift停止payload。业务consumer在自己的accepted action边界再核local OAD和每个BA issuer/grant祖先/BP01执行/BP02生命周期/Handling/policy/time/use原输入；读cut不授跨owner事务、lease、one-use或physical fence，排序未证停止新消费。 |
| E12 member04 Grant角色限定、member06普通方向、两完整替换ADR | 保留普通谓词→Handling→最终OAD→执行；Grant derivation角色不拥有A/B准入。初始WO/root仍无第二OAD/未来实例前置；spawn仍核existing parent/current OAD/planned child等原规则。source读通过不自动证明spawn/效果/审批use等边界，B03/B04等原事务保持。 |
| E13 [member11新增要求](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/11_ARCHITECTURE_ACCEPTANCE.md#oad-source-trust-and-lawful-read-acceptance-obligations)及两ADR Required fixtures | C2/C3/C6按完整源分别拆解19项新要求及两ADR全部fixture，保留旧12项Grant及全部强制前置；C1和包校验不是场景执行、Evidence或GateResult。 |

## 新19项要求的consumer分派

按member11原表顺序纳入；下列R标签不是正式case ID/闭合判别集合。结果/边界以
完整原文为准，**全部仍是未执行的架构要求**，下一C2必须逐叶反查而非改为passed。

| 顺序与原case范围 | 待落实consumer/责任 |
|---|---|
| R01 完整独立trust/reader/Handling/own-current | B03/B13与B披露；仅允许该表示，不授业务效果 |
| R02 合法披露native denied/unresolved | 普通operation consumer保持原拒绝/未决 |
| R03 A到B之间前置漂移 | A/B read consumer实际披露重验 |
| R04 自述/服务/Blueprint tuple自举root | BP03独立治理与准入拒绝 |
| R05 同一未准入请求获取policy | BP03/read consumer拒绝直接/间接循环 |
| R06 旧root/未知epoch/轮换撤销 | 原治理owner与reader保持unresolved |
| R07 reader/lineage/target/目的/表示/request等漂移 | 各原owner和reader核精确scope及replay |
| R08 A超封闭集/枚举/secret/native内容 | 原source与A披露consumer拒绝 |
| R09 真实transport原谓词失败 | 原BP02/BP04 route/endpoint consumer阻断 |
| R10 敏感控制/存在性/必要字段不可合法披露 | 各原source不泄露、不裁字段后positive |
| R11 A递归Handling/OAD、B第二OAD | C3实现/consumer拒绝该递归方案 |
| R12 投影Handling替换OAD自身Handling | B13/B披露核source/representation |
| R13 DCD/registry/原谓词缺失或失效 | 各原owner独立证明，B无allowed披露 |
| R14 DHA/DCA旗标代另一owner current | B13及各consumer拒绝代证 |
| R15 authentic字节漏cut内限制/后继 | BP03 own-current producer及read verifier拒绝 |
| R16 local可用但其它适用原输入失效/未知 | 实际operation consumer不消费 |
| R17 read后撤销/排序无法证明 | 实际披露/operation边界停止新消费，无fence推断 |
| R18 初始创建增加第二OAD/future实例 | B03/B04保持原acyclic创建顺序 |
| R19 package/helper/review成功替代实际证明或成熟度 | C1–C7/AP owner不得提升服务/信任/验收结论 |

## 旧来源、证据与实际可达范围

- 原20份r29 CSV、九域2,813源审阅单位及旧case保持[明确r29锚点](ATOMIC_TRACE.md)；
  原pending=0不等于当前r31闭包。独立3份r30 Grant追溯继续按[原源](GRANT_DELTA_TRACE.md)
  及[原r30差异](R30_INPUT_DELTA.md)解释；那些尚未完成的增量/重定位不能因本页跳过。
  新member04/06/11插入占用旧行号，禁止全局替换路径或统一offset。
- r31其余58 ADR载荷相同只支持明确source/owner/predicate/consumer的逐项内容复用；
  依赖新独立read/current前置的consumer仍须重核，不把旧通过改称r31通过。
- [Grant实际binding](../../spec/contract/source_inputs/capability_grant/source_binding.json)及
  [loader](../../spec/contract/source_inputs/capability_grant/run.py)仍锁r30和既有工具/codec；
  [原Environment binding](../../spec/contract/source_inputs/assessment_environment/source_binding.json)
  仍锁r29。原有独立预期完整保留，不靠新C1反推旧输入，不在本片升级机器锁。
- [实际Grant读取](../../spec/contract/source_inputs/capability_grant/grant_read.py)仍只消费
  caller bytes/reported知识；经parent/spawn、双projection、Handling及read OAD guard
  的一致性链没有真实fetch/issuer-reader认证或独立current服务。原UNPROVEN不消失，
  增加声明或本地签名不能把unknown升为允许。
- [110素材取舍](CANDIDATE_DISPOSITION.md)保持55改编/46归并/7参考/2排除，所有旧
  lock/loader和业务证据仍按原输入有效。当前r31/旧r30接受及工具核验只证明包绑定/
  工具未漂移；旧377+377/246未重跑，不构成r31真实来源或Conformance证明。

## 后继顺序与退出条件

下一片先对上述有限OAD source-read差异建立C2原子来源/owner/predicate/consumer/
case追溯，消费完整两ADR及member11原要求，明确每一外部proof的原owner、独立
合法来源/当前性和未证状态；其它r30全域重定位与原owner退出继续开放。C2/U2不因
C1选择接受；Approval-use原子key、Memory/Provider/Credential等独立缺口不关闭。

输入/原owner/可验证前置明确后，再独立Contract片定义无损证明载体、read policy/
own-cut/current与失败/重放consumer；比较成熟认证/传输方案并按规则锁版本/来源/
安全/升级退出，不由本页选择wire/crypto/数据库。最终C4实现、C5同输入闭包、C6
Conformance和C7实际Gate仍须各自交付。Application须在适用passed上游与输入锁
后落实真实服务和披露/效果排序，架构/C1接受均不提供运行权限或生产成熟度。
