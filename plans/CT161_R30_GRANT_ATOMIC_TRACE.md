# CT161 r30 两级Grant原子来源与消费用例追溯

## 状态、授权、输入与所有权

`accepted / r30-grant-atomic-baseline`。所有者在“r30 BP03两级Grant原子来源、当前性及
消费用例追溯，再进入实现”的建议后明确继续，授权本片交付、验证、独立双审、
提交推送和远端一致性核对。主会话唯一writer，直接负责全部原子分解/字段与阶段
判断；两名既有reviewer只读取证/独立审查，不再委派，沿用已确认同preset观测边界。
branch/HEAD/working/index/untracked已核，tracked/index净、仅原checks，执行baseline
临时锁于任务上下文。全部写入仅当前restored仓库，不改AGENTS/权限/模型或外部系统。

按根AGENTS、STATUS、plans索引/本计划读取。唯一当前架构是完整accepted r30十五
成员/六十有效ADR及C1明确独立信任。直接选源：member04 Authorization lineage and
contraction及完整Grant authority/source节（92–292）；完整ADR-BP03-001-R2 canonical
1358–1496；member01 Grant矩阵行27/Writer exclusion 65–75及直接original-owner表行；
member02 Initial grant refs 415–446及原create/spawn/authority-input直接行；member11
Grant boundary acceptance 219–242。精确源表将逐段列最终行区间/ADR/修订，不以本
概要行号或R30_INPUT_DELTA摘要代替原文。其他r30成员仍是完整输入，不在本片重分解。

C1三页、R30_INPUT_DELTA、ATOMIC_TRACE、SOURCE_INPUTS/CLOSEOUT与原Grant审计只作
设计路由/旧证据范围；旧CSV与r29包仅用于明确旧锚点/未改字节比较，不补r30含义。
实际assessment_environment binding/loader与已准入工具用于证明机器仍原r29。跨域
BP00/BP01/BP05只纳入两Grant接口的直接source/consumer/case，不声称重做整个分区。

## Scope、有限结果与Non-goals

新增一份r30 Grant追溯说明及三份独立标准CSV：source、obligation、case。source
显式绑定完整BlueprintRevision、原member/闭合行区间/ADR及结构/上下文/规范段处置；
obligation手工逐字段/条件/事务成员/消费阶段/禁止边界拆分，同义规范跨多个source
引用同一条目，不按标点自动生成碎句。分别列fact owner、原source owner/未证来源、
enforcer、phase、consumer、表面、失败/unknown边界及后继；身份/阶段标签只作本地
Repository导航，不定义新的平台type、Schema、状态机、Gate或authority。

case是未执行的验收要求，按原member11十二行与R2十二fixture逐条关联，复用同义
case，独立字段/单故障变体须能回指原谓词。正/负/unknown预期不发明closed reason或
许可；source→obligation→case及反向引用均可审。计数仅表示本片管理条目，不是唯一
全域原子义务、功能完成率或通过的运行case。来源段可含多条谓词，但每个obligation
须可独立反证；含and/or的来源不能一行笼统“全核”代替逐字段/phase/atomic成员。

核心不变量：BP03唯一发行两Grant/其current，grant-domain+完整lineage+WO key与BP01
execution key分离；WO及逐Run独立slot，同key absence/self+parent CAS/幂等/intent本地
提交；完整商业/actor/目标/parent/Port/Profile/policy/time/use/cut绑定逐维收缩。初始
planned→WO/root Grant→BP01 create无future execution/binding/第二OAD；spawn始终核
当前parent/WO祖先链、parent-scoped OAD、精确当前child Grant与原spawn谓词，后续
已创建目标use才要committed binding/当前eligibility/最终授权。创建前受保护source读
仍需独立合法权限/current proof，不因planned免权，也不要求未来BP01事实。

父/商业限制或child supersession在消费前获胜不许用历史Ref/OAD继续；未知race
排序即未决，read cut/receipt/cache不是跨owner原子/fence。失败/unknown保orphan、仅
原proposal精确合法重试，Grant不冒实例/ownership/资源准入或自动rollback。Approval-use
writer/key与实际OAD原子消费、Credential、Accounting/Resource及maturity边界独立。

原20份r29 CSV/2813源基线、C1三页及全部规范/机器锁原字节不动，不将旧R1或行号
挪成r30。差异页/索引只标本片有限源已定位及跨域未决，不关闭C2/U2/C3。三个CSV
不替代其他域全源重定位，不补wire shape/真实producer/reader/认证/App服务。本片不写
Blueprint/Contract/tools/模块/依赖或运行Grant/旧178组件，不添加历史私有兼容分支。
比较全域重建、修改旧CSV或增量独立表：前者超界，重标会失真，选独立有限表并保
原引用；复用标准CSV、原accepted verifier与标准库解析，不增加专用Gate/永久校验器。

## 路径、验证与审查

十四路径：STATUS.md、README.md、plans/README.md、本计划
plans/CT161_R30_GRANT_ATOMIC_TRACE.md；plans/contract_foundation/下CT161_REVIEW.md、
GRANT_DELTA_TRACE.md、R30_INPUT_DELTA.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、
CONTRACT_CLOSEOUT.md、GRANT_AUTHORITY.md；traceability/下r30_grant_sources.csv、
r30_grant_obligations.csv、r30_grant_cases.csv。源码/旧20CSV/C1三页/旧计划/AGENTS不写。
STATUS只增当前本片与同步独立当前架构节的C2旧/新增增量说明，五tuple保持，该节
前后CT139起历史两块保持。scratch只plans/contract_foundation/.checks/ct161-20261026/。

核14实际路径/UTF-8/LF/无symlink/Markdown链接、标准CSV表头/列数/唯一ID、精确
revision/ADR/member/行范围、所选跨度非空行覆盖/metadata与context明确处置、所有
规范source有原子映射、每atom有case/consumer/原owner与适用阶段、双向引用无悬空，
十二member11和十二R2 fixtures原source全部保留未执行。逐原文手工复核绑定字段、
local atomic成员/identity+slot/parent CAS、共同current前置、三阶段和源读反例；不
把引用完整、词匹配或计数当语义穷尽证明。case不运行，不把设计oracle当测试pass。

完整当前/仅r30十七文件无Git/旧包实际accepted-consumption；原r29 accepted及当前
Environment绑定仍r29，admitted工具字节前后核。76保护文件含两接受包/C1三页/旧
20CSV/受测机器来源，所有spec/Contract/tools无diff。新增CSV不得成为原机器的隐式
输入；核实际引用/依赖。不重跑未改旧组件，CT159接受负例只在17包未变范围复用。
Git diff/show --check与精确实质candidate独立权威/架构及语义/逐叶/覆盖双审，必要
finding零后冻结8实质产物，只6状态Markdown收口/最终精确复核；再非force推同origin
分支，核HEAD/tracking/FETCH_HEAD/实际remote相等和0/0，结束自有命令/SSH。

## 停止、Rollback、偏差与风险

任一新authority/字段意义/closed outcome无法从r30定位、atom碎句/笼统复合遗漏、阶段
前置循环/current被移错、Grant/actor/source真实性被假设、缺source/case/原owner、
旧CSV/锁漂移、必要finding未闭或成熟度误升即停受影响后继。范围/输入/验证实变先
更新计划，默认最多两轮集中返修；仍有必要finding保现场待决定，不降断言或绕开。
回滚用新显式提交/独立片，不重写共享历史或清理用户工作。初始无偏差，结果交付补记。

本片仅完成有限Grant新源的逐叶分解/路由/case意图。跨域其他r30来源重定位、真实
BP03 producer/current reader、BA issuer-current、actor与BP01 proposal/创建来源认证、
BP02 lifecycle/policy来源及跨owner时态证明仍待C3/App实现；Approval-use/Credential/
Memory/Provider和C2/U2/C3整体、C4–C7/Application继续开放。下一实现片必须另核实际
可达范围/独立计划，不能因表中owner已明确就把源认证或消费标为完成。

## 实质审查前验证记录

首版102源单位（53直接规范/5接口支持/24原case/18metadata/2context）、241追溯条目、
238未执行case要求已形成。当前/仅r30包与三新CSV的无Git/旧包副本：accepted-
consumption与追溯检查各exit0；371条所选非空原文行无遗漏/越界/重叠，direct source-
atom及case反向引用完整，两个原case表各12行均保留、全case未执行。十四路径/链接/
UTF-8/LF/无symlink、76保护文件、原20CSV/C1及全部规范/机器字节不变；历史两块和
独立接受元组保持。实际Environment binding/accepted_inputs仍r29，admitted工具与
完整旧接受输入前后核验通过。未查到新表进入既有机器依赖。

这些只验证有限结构/来源定位/完整性；逐原文语义由主会话及独立审查核对，不据
371/102/241/238推语义穷尽/运行通过。CT159的31接受负例只按未变17包范围复用，
未新跑旧178或Grant case。现待精确实质candidate双审，状态仍in_progress。

## 集中修正一：首轮必要finding

首轮精确实质双审权威0/4/0、语义0/3/0，均未接受，双方只读命令已结束。主会话
在原选源/十四路径内集中修正：首发claim不列消费阶段，self Ref明确提交产出与
已存在upstream输入，后继逐Ref/字段/收缩不遗漏；AgentRun current守卫只用于适用的
existing WO/parent及后续目标，spawn child比较absence，初始create另按原行。

对capability/Port/Profile、admission planned/absence/三投影/admitted/current/unused、
OAD exact/current/authorized/bound revisions、final Auth/其他原predicate、protected/
authenticated read与typed cut/current-proof分别拆独立叶及单故障。原case的每种assurance
替代/历史授权与Provider/content观察、全失败原因分别挂真实源/条目，不用source数
替语义覆盖。postcreate引用事实逐叶保BP01/Lineage/最终Auth各原owner，actual consumer
才是enforcer；跨业务表面按C1 conditional route列明，不把B03/B04当穷尽，也不让每个
禁止动作都扇出全部原域。初始r30包/原20CSV/C1/机器字节不改；本轮计数可按实际
拆分增加，旧严格源范围/引用/不执行case的验证不弱化，最终计数同步导航与断言。

集中修正一结果：102选定source/371非空行范围不变，268条义务、320未执行case要求。
主会话已核对逐Ref输出/已存在输入、first claim与successor逐字段、复合条件分拆、
十四类失败、历史/内容替代及assurance提升各变体；输出不要求future self/current。
当前与新无Git/无旧包副本实际accepted-consumption及三表源/双向引用检查各exit0；
14路径/76保护文件/旧20CSV/C1/机器与工具前后保持，旧31反例按原包范围复用，
没有运行旧178或Grant case。现待修正版精确实质双审，未接受/推送。

## 集中修正二：实际消费方逐叶条件路由

修正版独立双审均0/1/0、未接受；首轮其他必要问题已闭，双方只读命令已结束。
残余同根：Ref/content/contraction/source-read/独立current的若干postcreate叶仍默认
B03/B04，不能让B09实际dispatch或B10交付按表面反查。第二轮仅在原十四路径/来源
与268义务/320未执行case内，给明确actual postcreate consumer的共享叶补条件依赖边，
保持原fact owner/phase/predicate/source/case不变。issuer-only、local CAS、create/spawn、
handoff与动作专属行保各自原域，不强加所有operation/独立Gate或admission。

复验受影响CSV/来源图和文档，并在新无Git副本验证同输入；未变包/机器与原验证
范围复用，仍不运行Grant case或旧组件。需精确修正版双审全零后才冻结八实质产物；
若第二轮仍有必要finding，保留现场等待所有者决定，不继续第三轮或推送。

第二轮结果：78条义务仅surfaces/required_when变化（含orphan动作补B09），其余字段/
三表source/case字节保持，计数仍102/268/320。共享消费者的B09/B10依赖与issuer/CAS/
create/spawn/handoff专属路由逐项核对；当前/新无Git副本接受消费及表图检查各exit0，
14路径/76保留输入、旧20CSV/C1/机器及工具前后不变。现待第二修正版精确双审。

## 交付接受、最终收口与后继

第二修正版权威/架构与语义/逐叶审查均0/0/0、接受，全部必要finding已关闭，双方
只读命令已结束。八份实质产物按已测快照冻结，主会话仅六份状态Markdown收口。
本片交付已提交；当前/新无Git来源包及三表检查通过，14路径、76保护文件、历史
两块/独立r30信任、旧20CSV/C1/规范/机器/tools保持。第二轮仅路由/条件变化，既有
语义与用例检查按未变范围复用；状态文档变化只补路径/链接/措辞/Git检查，不重跑
未受影响的表图/接受包或旧组件。原31接受负例仅按未变17包复用，320 case及旧178
本片未执行。最终精确六状态复核与实际非force推送/四ref及0/0同步按计划分别核对。

偏差：初版未通过双审，已在两轮集中修正中关闭，来源范围/输入/交付目标不变；
条目由首版241/238经必要分叶至268/320，计数不作成熟度。当前只接受本有限追溯。
C2/U2/C3全域/跨域r30重定位、真实Grant source/producer/reader、商业issuer-current、
actor/BP01 proposal/创建认证、BP02/原policy及时序证明、Approval-use/Credential和
C4–C7/Application仍开放。下一独立实现片核原生Grant内容/来源读取候选与current知识，
须显式完整r30输入；不得只改旧loader常量或把matching label/Digest提升为真实权限。
