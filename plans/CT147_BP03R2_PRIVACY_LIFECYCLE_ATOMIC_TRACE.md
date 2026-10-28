# CT147 BP03R2 隐私、数据处理与生命周期原子追溯

## 状态、范围与授权

`accepted / bp03r2-atomic-baseline`。所有者授权继续有限切片、独立双审、提交并推送。
主会话在可见任务上下文锁定未漂移HEAD为execution baseline，不回填tracked提交链。
起始tracked/index干净，仅旧checks未跟踪且保留。主会话负责原源核实、关键分解、
整合和验收，独占writer；两名未参与写入reviewer审精确candidate。沿用已接受同preset
型号元数据不可见边界，agents.enabled=true、features.multi_agent未显式关闭，不改配置
或递归委派。

本片完整148源单位＝member06的42＋四项ADR的106（28/27/26/25）。此前BP00/BP01/
BP02/BP03基础/R1分别接受；本片后R3 243与BP04/BP05 582共825单位仍pending。单位、
追溯行与case数量不是唯一规范义务总量、功能完成率或上线比例。C2/U2仍开放，既有
Memory六项、Provider三项、approval-use归属四阻塞行及BP03基础/R1来源与因果适用性
待核保持；R2不补原owner，也不把语义谓词当真实物理执行或生产成熟度。

## Scope、适用权威输入与设计

按根AGENTS→STATUS→plans索引／本计划→C1三声明CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE及CONTRACT_CLOSEOUT／ATOMIC_TRACE读取。
唯一架构输入是完整accepted r29十五规范成员／六十有效ADR；精确Digest和包外信任
见BLUEPRINT_INPUT_SCOPE。实际分解member06与同包ADR-BP03R2-001-R1、002/003/004-R2；
同包member00/01、02、03/04、07/08及相关ADR核相应交界，不读旧包/Git补源，不以
C1路由选择或旧候选反向定义Blueprint含义。

1. 分类、处理、Consent投影、Privacy Access、Lifecycle和Export治理authority分别
   约束自己载体、幂等域/current-policy水位/事务，BA独占原Consent，BP01写执行事实/
   source-cut，BP02写transformation，BP03最终OpAuth，BP04执行/对账不写语义。
2. DataClassRef是governed-open身份，不是输出处置枚举。分类证据每item的精确字段、
   规范顺序/唯一性、完整coverage、已知适用registry output及classified非空/unresolved
   空各自分解。未知/partial/stale/noncurrent不能给positive classification。
3. Handling按exact actor/action/purpose/source/destination/environment/representation
   和完整canonical current classification序列绑定，privacy/lifecycle/export与适用
   content-safety各自核；classification-dependent谓词必须同sequence/output/coverage。
   唯一方向predicates→Handling→OpAuth→executor，不给前置privacy等增加最终OpAuth
   的循环输入。实际动作重核两决定及required current，不能靠static字段自证。
4. BA ConsentSource/status successors与verified Snapshot分开，投影记录发行绑定后
   的watermark/freshness不冒充原source的未来current。PrivacyPolicy明确原issuer，
   consent与non-consent basis分别消费规范来源；未知profile/issuer/kind/mapping阻断。
   Conversation/Memory各type的操作、actor/owner/lineage/scope/cut/适用分类和unique
   current allowed分开，跨scope访问、withdraw/revoke/source-cut竞态独立拒绝。
5. Retention/Hold/SemanticDeletion/Completion四决定分别发行及消费，outcome按对应
   consumer语义适用，不粗分一项全域positive。首发expected-absence不要求未来自身
   输出预存；Handling本源只给expected-current，不擅自把分类的first-absence规则
   移植给它。released/retention-not-required不单独授权删除，unknown不升级成功。
6. metadata/Digest/keys/payload及每份权威数据、Audit、Recording、Artifact、cache/index/
   queue、backup、derived projection分别纳coverage/classification/retention。没有
   identity/Decision/Revision/Digest永久保留的默认；只留精确policy允许的最低因果字段，
   同时维持剩余事实的引用/因果完整性，不靠删一层或invisibility/tombstone推全删除。
   SemanticDeletion授权与后验Completion分开，实际删除不能要求未来物理proof/Completion
   预存；case只在对应type/阶段真实required边界校验，适用性无法证明则先停C3。
7. Lifecycle只有在BP04证明exact copy/projection覆盖且current SemanticDeletion为
   deletion-authorized后才可发completed；partial/unknown、不可达store、key作用域
   歧义/shared-key erasure、可恢复backup、restore水位未收敛分别阻完成。恢复须先
   重放current deletion disposition再可见/消费，proof reference不能复活payload/授权。
8. Export plan、BP02 transformation completion、Eligibility、BP04 delivery、外部消费
   分开；治理者发plan/Eligibility，不发transformation或最终OpAuth。eligible→Handling
   →OpAuth严格收缩，实际export重核required current，no-export/denial优先。字段/
   representation/recipient/purpose/expiry/payload等变化与redaction/leakage独立拒绝，
   hashing/metadata-only等技术不自行证明匿名、脱敏或可导出。
   plan不预存未来transformation结果，export当前Eligibility不能被无据扩成所有准备
   动作的前置；按exact operation/purpose/representation证明适用矩阵，不造循环豁免。
9. 新增bp03r2两表并更新2,813 backlog及29面R2独立反查，保留此前五分区。通用字段
   反查B13，Conversation/Memory专条B06及其实际consumer、export/transform/restore
   按专条映射，不默认扇出所有面或给A01 create加R2全域前置。同义才合source，不把
   adoption/引导段扇出全字段。case逐单项错误与真实发生边界列为C6待执行要求。

沿用标准CSV/纯文本和已admitted Python结构核验。现有工具可表达逐源/owner/consumer
与剩余缺口；外部需求管理服务或新增policy/DLP框架不能代替原源权威判断，因此不引
依赖、不自造ProjectControl Gate/Evidence schema，技术选型归后继索引切片。

首轮同范围约束补充：classification重复/乱序/字段mismatch及不合法output cardinality
须拒该候选决定的发行和消费，不能接纳携坏证据的unresolved。evidence authority与
可信原source归属逐项相符，pair唯一性不代真值。上游privacy/lifecycle/export先各自
绑定自身完整current分类序列；后续Handling比较不匹配只阻该Handling/动作，不能
反向改上游immutable outcome或要求未来Handling预存。竞态按原owner/type/key局部
target治理，BA/P/V/BP01/BP04记录可各自存在，不造global CAS或将BP01 cut交V写。
除Handling首发外，ConsentStatusSnapshot、PrivacyPolicyRevision、PrivacyBasisDecision
也仅明定expected-current predecessor而无genesis，分别列C3首发/后继来源适用性待核，
不移植他type absence；无法据完整上游闭合返BP03R2，Lifecycle阶段矩阵另保留。

## Non-goals

不改Blueprint、机器Contract候选／Application／tools／锁／AGENTS或C1三声明，不发行
ContractRevision/Manifest/API，不运行组件Conformance/Gate、真实删除/导出/Consent/
生产写入，不选数据库/KMS/DLP/IAM/telemetry/policy engine，不构造未发行私有格式的
历史兼容分支。不完成R3/BP04/BP05全域分解，不替Memory选择writer，不用Boolean/
自seal证明物理coverage，也不把R2语义决定当privacy compliance或真实删除证明。

## 所有权与十路径白名单

唯一writer主会话：STATUS.md、plans/README.md、本计划，及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT147_REVIEW.md，
traceability/source_backlog.csv、surface_review.csv、bp03r2_sources.csv、
bp03r2_obligations.csv（四CSV在plans/contract_foundation/下）。其余tracked不写。
C1三声明和BP00/BP01/BP02/BP03基础/R1十表字节保持；STATUS自CT139起历史tail与
baseline逐字保持。仅修改当前已定位段落，不全局替换数字/Digest/身份。

source十列、obligation十六列含binding_role；surface新增bp03r2_obligation_ids和
bp03r2_source_units，前五分区列保持。UTF-8/LF、多值`|`，ID仅Repository定位，不是
平台identity或新closed schema。临时生成/检查/审查/传输仅置
plans/contract_foundation/.checks/ct147-20261025/，不清理旧材料。reviewer只读、无网络/
组件/子委派；原源意见不替代Blueprint授权。

## 验证与接受

主会话亲核原始目标、全部原文/组合、类型/绑定/current/consumer和case断言。
核十路径/真实路径/symlink/UTF-8/LF/链接/Markdown结构，15成员/60ADR，2,813源span
完整无重叠、148逐源处置、source↔row↔29面双向图、825 pending、C1/十表/历史tail
保持与git diff/show --check。结构结果不替代语义；逐章节/四ADR人工复核，独立双审
精确candidate。当前及17文件独立无Git核精确r29接受消费，核admitted tools metadata。
仅文档/CSV变化，不跑约53分钟旧组件套件；case/Conformance/Gate/性能均未执行。
必要finding闭合后收口冻结受审CSV，仅状态文档更新，再复核精确最终提交，授权
非强推送本片提交；核HEAD/tracking/FETCH_HEAD/实际远端、ahead/behind，清点命令/
关闭自有SSH。不把Repository review变成平台通过。

## 停止、Rollback、偏差与剩余风险

baseline/源漂移、越界/共享写入、无源扩义、wrong writer/consumer、未来输出预存、
current静态化、全type强造不适用CAS/前置、循环授权、unknown当N/A/positive、必要
审查未关闭时停受影响部分。范围/输入/验证实变先修计划；Rollback用新显式提交或
独立索引切片，不重写共享历史。语义不足保留义务返原Blueprint owner，仅缺规范
编码/来源/适用性先列C3待核，不以服务名字/部署拓扑补writer或新增隐藏原子事务。

只读取证确认accepted class registry、classifier policy、handling policy和
RetentionPolicyRevision未逐fact唯一定位issuer/current producer/key。先交C3核既有
合法source，需新归属或循环则返BP03R2；PrivacyPolicyRevision已有明确Privacy Access
issuer，不误列缺源。accepted governing/non-consent profile和BP04物理coverage仍须
独立可信source/适用性证明，不能把名字/传输receipt当内容或全copy闭包。当前未证明
新架构不可能，不将这些来源待核无条件升级为全R2 Blueprint blocker。

输入/Scope偏差目前无；新问题按原owner记录并停受影响positive。C2/U2、R3/BP04/
BP05、C3编码/来源/适用性、C4迁移、C5发行、C6完整Conformance、C7合法Gate及
Application均未通过。本片只接受源分解和缺口分派，不提升成熟度或按行数报功能率。

148源单位已处置（95 mapped／51 metadata／2 context），680追溯行及37未执行case
要求。主会话十路径/Markdown结构/源span/双向图/825 pending、C1十表与历史tail保持
检查通过；当前及17文件无Git精确r29消费各退出0，admitted runtime/八包完整metadata/
依赖与路径检查退出0。仅文档/CSV，case/组件/Conformance/Gate/性能未执行。

首轮authority 0/2/0、semantic 0/3/0未接受。第一轮集中修正原owner局部竞态、坏分类
候选拒发行消费、evidence authority真值、上游独立发行/Handling下游比较及三类额外
首发前驱待核；重建图后680行。复审均余0/1/0：批量模板反转两项合法cardinality，
还错拒另发合法canonical unresolved。第二轮只修两条组合/正负unknown oracle，
classified非空、unresolved为空合法，反向组合拒；合法新决定仍需所有原owner/phase/
identity/Digest/幂等/current条件，不洗白坏evidence或同key异payload。精确实质独立
双审各0/0/0，旧未接受结果不记通过。脚本语法未执行退出与oracle字面断言失败均
未计通过，明确反例并复核后的组合/回归检查通过，没有删业务断言或跑组件。

输入、Scope及十路径白名单未漂移；四项producer/source、两source proof和五阶段
适用性保持待核，不补writer/genesis/未来输出/global CAS。只接受本片分解/缺项分派，
C2/U2与C3–C7不关闭。状态收口冻结受审四CSV，仅六Markdown更新后核精确最终
提交；最终双审、实际非强推送/本地远端一致及自有SSH关闭分别核对。
下一优先BP03R3内容安全243源单位独立计划，BP04/BP05 582继续pending，余825源
不是825功能数；不自动扩写机器实现或提升完整Contract/平台成熟度。
