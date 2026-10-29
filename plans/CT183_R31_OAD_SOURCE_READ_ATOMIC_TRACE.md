# CT183 r31 OAD 来源读取的有限原子追溯

## 状态、授权与所有权

`accepted / r31-oad-source-read-atomic-baseline`。所有者明确授权先核剩余缺口与实际
可达范围、选有限切片、原子来源/义务追溯、验证、独立双审、提交推送及本地远端
一致核对；PR留人工合并。主会话唯一writer；两名未参与修改的reviewer只读、
不再委派，沿用已确认角色配置及真实型号metadata不可见限制，不改权限/模型/AGENTS。

已核当前分支/HEAD、三棵树、STATUS、计划索引、C1与r31输入；execution baseline
仅锁于可见任务上下文。父CT182分支已推送且PR未合并，本片独立分支/依赖PR，
不改另一checkout或触发任何合并。Git状态不决定架构或Contract authority。

## 适用输入、已核缺口与实际可达范围

唯一架构输入是C1完整accepted r31的15成员/60有效ADR及其独立包外预期；重点为
member01/04/06/11、完整BP03-001-R3/BP03R2-001-R2。C1四实质、R31_INPUT_DELTA仅
作已选范围/责任导航，不反向定义架构。旧r29/r30表只作为保留锚点/证据，不能补
r31规范、按offset重标或视为完整当前覆盖。

实际Grant入口仍锁r30，Environment仍r29。grant_read.assess接caller canonical
bytes，经spawn/双投影/Handling/最终read OAD guard只核reported知识一致性，结果
仍unverified_source_candidate及原七项UNPROVEN。没有fetch、独立治理供给、issuer/
reader认证或合法current服务。新增追溯不把opaque cut/正面旗标变为真实证明。

## Scope、有限来源与Non-goals

选择一个端到端有限OAD source-read profile：独立trust/reader/精确原披露准入，
封闭A、OAD自身完整Handling的B、authenticated response/own-current cut，以及
实际披露/业务效果重验。沿用三CSV的source→owner/predicate→consumer→case双向
结构；每个独立字段/条件/失败边界分叶，原owner、original_source_owner与enforcer
分别记录，不将复用代码/同host当事实合并。

同包精确有限扫描范围：member01第22/26行及64–70；member04第142–274及324–335；
member06第9–144（原authority及classification/Handling为必要支持）；member11第
340–368；DECISIONS完整BP03-001-R3 canonical块1359–1568、BP03R2-001-R2块
1999–2136。源单位按段/独立列表项/原fixture行定位；metadata/标题/上下文明确
分类，不生成领域事实。member01/06原owner接口只取本profile依赖，不重做整个
Lineage/Privacy/Lifecycle/Export等事务域。

两个完整ADR及全部fixture均读取并建立当前r31反查：member11十九行、BP03十九行、
BP03R2十行分别保原source/序位，重叠不相加为唯一义务或已执行用例。BP03原Grant/
admission段和其旧十二fixture是仍开放的接口依赖，按当前r31原文建立有限依赖叶/
case，不声称r31全Grant原子重基线或把r30的268条旧叶直接重标。新增source-read
段不能用context/dependency标签免分解。分类/Handling支持叶按原DCD/DHD发行/消费
及本profile读取已有proof的适用阶段区分，A不因这些发行规则新增DHD/OAD前置。

A自身无另一个Handling/OAD；B自身无第二OAD，但仍须完整OAD-specific Handling、
原谓词与own-cut。普通谓词→Handling→最终OAD→executor方向、native denied/
unresolved、初始WO/root无第二OAD或future实例、原approval/OAD-use缺口均保持。
registry/classifier-policy等原source若无法唯一绑定writer，明确未决并阻塞该真实
proof，不以DCA/DHA代写。不选Grant head/key、wire/签名/PKI/服务/数据库或新Kernel类型。

Non-goals：不写Blueprint/接受记录/helper、C1、R31_INPUT_DELTA、旧23 CSV及旧
Grant追溯，不改任何spec/contract或tools，不实现认证/读取/producer服务，不发行
Contract/Gate/Conformance或关闭C2/U2/C3–C7/Application。未上线模型不补兼容wrapper。
复用既有CSV与标准库离线校验，比另建registry/控制Schema/ProjectControl Gate更
符合当前导航/分派需要；无新增依赖或外部设施。

## 路径、验证与审查

12条writer路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
下CT183_REVIEW.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、
OAD_SOURCE_AUTHORITY_GAPS.md、OAD_SOURCE_READ_TRACE.md；以及traceability下
r31_oad_sources.csv、r31_oad_obligations.csv、r31_oad_cases.csv。scratch仅此目录
忽略的`.checks/ct183-20261029/`，保留旧证据。不写README/C1/旧计划或其它资产。

核精确12路径、CSV UTF8/LF/quote/重复列及ID、链接/行段/ADR完整边界、Git diff/show
--check。选中源窗口逐行无漏/重，非规范结构与保留接口依赖显式处置；每个selected
规则有直接叶，叶与case/source双向一致、无孤儿/悬挂、条件/phase/原owner/consumer
可反查，原48 fixture行分别有case-family及oracle。所有implementation_status保持
not_proven_here、execution_state保持not_executed；不把验证CSV导航称领域测试通过。

当前和只带完整r31包/C1必要输入/新追溯的无Git/旧包导出实际重复内容/引用检查，
显式消费C1选定外部预期做accepted校验；删/重/乱源、错revision/ADR/范围、缺叶/
悬挂case、错误backlink、原fixture漏项、伪造已实现/已执行等临时反例必须拒绝。
原包17、四C1实质及108旧保护输入/56受测机器/23旧CSV保持，所有Blueprint/
Contract/tools无diff。r31/r30当前/独立导出及admitted工具前后核；未变的CT182
19选择反例、CT181各42接受反例、CT180各89候选断言和原377+377/246只复用原范围，
不重跑旧623全量或声称执行真实source/Grant/Handling/服务case。

两路独立审查同一精确实质Commit的权威/原owner与语义/叶粒度/来源闭包/反例；
必要finding闭合后冻结四实质（主追溯页和三CSV），只八状态/规划页收口并最终
精确复核。提交推送本分支，依赖PR以CT182分支为base，核HEAD/upstream/FETCH_HEAD/
实际远端一致、0/0/干净并关闭自有命令/传输。父PR若人工合并/漂移，先核真实
输入/树再调整base；不代合并或绕过保护。

## 停止、Rollback与剩余风险

缺accepted源、强制原句漏分解、字段/owner/phase冲突、误增A/B递归前置、将B披露
当业务授权、原source不独立、把own-cut提升为外源current/fence、旧源误重标、必要
finding未闭、输入/工具/信任漂移或越界即停受影响动作。Scope/输入/验证实变先
更新计划；初次交付后默认最多两轮集中返修，不靠换reviewer清零。
Rollback用新显式提交/独立切片及合法旧输入选择，不重写共享历史或清用户工作。

本片只完成所选profile的Repository追溯，case均为未来未执行要求。真实独立治理、
认证/合法当前读取、原谓词/registry来源、own-cut完整性/披露效果排序仍未实现；
全域r30/r31源定位、原owner退出和C2/U2/C3–C7不因本片计数或审查关闭。

## 当前执行与验证

162源单位、379叶/接口义务和431未来要求已建立，含48原fixture行及11条保留
Grant接口；全部not_proven_here/not_executed。当前与仅含选定r31包/必要C1/追溯
输入的无Git导出，内容、行段和双向引用各通过，35项内存破坏反例各拒绝；显式
消费C1独立预期做accepted核验通过。另核r31/r30当前/独立单包接受与工具前后
通过，108保护输入/17包/56机器/23旧表保持；业务全量未重跑，真实服务未执行。
本地校验器初次把两个M01事实表行的临时family标签留入fixture统计，已按实际
interface_support清除；原48 fixture及CSV不变，失败导出和诊断保留，不弱化断言。
12路径/链接/编码/Git及保护检查通过。两轮返修后，独立精确修复双审各P1/P2/P3
及blocker/major/minor均0/0/0，无必要finding；四实质冻结，仅八状态/规划页收口。
最终精确复核与推送/远端一致分别核对，PR最终合并由人工执行。无计划范围偏差。

第1轮集中返修针对原来源owner与派生声明/消费执行者混写：DCA保自己的DCD，
classifier-policy/registry/evidence追独立typed原来源；reader/Handling漂移分别追
Lineage/DHA，治理actor的原认证/授权及跨owner重验也按原输入分开。未确定writer
仍阻塞，未新增authority/服务。补7类owner错配临时反例，与原27项一并复验；
48原fixture与162/379/431范围不变；最终修复审查见下。

第2轮集中返修撤回provisioner全部归Lineage的全称误派及其M01身份表锚点；既有
OperationActorRef按具体actor branch/原治理authority核身份和独立认证，未知阻塞。
真正A/B reader仍按原规则归Lineage。再补一类全称误派反例，当前/无Git各35项
拒绝（原27加8类owner回归）；范围/判据/oracle不变。累计两轮，最终修复精确双审
均0/0/0，P2已关闭，无新增必要finding。此accepted只接受有限Repository追溯交付，
不发行Contract/真实来源proof或关闭C2/U2/C3；下一有限C3计划须先核原writer/
认证/current/合法供给与验证能力。
