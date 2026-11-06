# member06 r34差异与既有OAD来源定位

沿[完整C1输入](BLUEPRINT_INPUT_SCOPE.md)和[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)
选择完整r34。原r29 member06共273行，当前315行；旧42来源单位中41
literal、一处context改写。见[映射](bp03r2-member06-r34-reanchor.json)、
[计划](../CT274_BP03R2_MEMBER06_SOURCE_REANCHOR.md)、
[入口](../../tools/source_trace_probe/README.md)及[审查](CT274_REVIEW.md)。

## 实际差异与已有覆盖

M06-U0020原88行“The only authorization direction is:”变为当前88–89行
ordinary data/projection reads及business operations的授权方向声明。
这不是revision identity变化；原context、reason及空义务链接完整保持，
不把旧context重标rule、mapped或当前case通过。旧90–102行后移1，
后续旧来源后移42；原kind/heading/处置/义务/reason均保持。

当前104–144行插入bounded OAD source-read Handling段（标题在105行），
由原r31的OR31-S047至S051五记录定位。r31同一成员与r34字节相同，
原25记录均literal，保原版本/区间/source_kind/heading/处置/叶/case/note。
旧OR31-S044本来就是r31的rule，不与r29的M06-U0020 context合并或
互相重标。旧profile按原输入保未执行要求，不能将同成员字节相同
推广为整包相同、r31当前base或当前全行语义迁移。

移除新增段并还原改写句后正文等于r29。旧来源与原r31记录的联合
定位覆盖当前全部非空文字，仅是来源定位覆盖，不是原子义务穷尽、
领域case执行、真实current或合法披露准入。r30 Grant/r33供给/r34安装
三张固定表没有该成员记录，只是固定选择，不是N/A、无依赖或全覆盖。

当前ordinary链仍需predicates→Handling→最终OAD→executor。A只核一个
精确OAD读取的BP03/Lineage/DHA/DCA封闭控制对象，不添Handling/OAD
前置；B需该OAD自身精确current allowed Handling、完整分类/原谓词
及独立原来源/current/披露与own-cut可消费性，不添第二OAD。native
OAD源和其授权读取的projection不混同；实际披露独立重验，cut不授
跨owner事务、one-use准入或fence。定位本身不证明这些前置已成立。

## 原义务和开放风险

原654关联义务ID/顺序/双向source链接及definition_gap/refnone保持；
完整owner/predicate/case/跨ADR/followup仍在不变原CSV中自包含。旧
148来源中的四ADR106单位、完整680追溯行各保原scope，不重做整域。
654是原追溯行，不是唯一规范义务总数或通过率。原[BP03R2边界](ATOMIC_TRACE.md#bp03r2-隐私处理与生命周期边界)
保各自原r29输入，不能用旧普通方向文字覆盖当前显式A/B限定。

accepted class registry、classifier policy、handling policy及
RetentionPolicyRevision精确producer/source/current key仍待C3证明；
accepted governing/non-consent profile和BP04物理coverage来源，以及
原五项首发/阶段适用性证明保持。PrivacyPolicyRevision已有明确issuer，
不改列未分配；不能借同名authority/selfseal/Boolean补证，不能预存
未来决定、删required或断言全部R2不可实现。必要新含义返Blueprint。
BP01六Memory事实/source-cut阻塞保留，不在本片跨成员/ADR重裁当前
全域writer。各原owner独立，真实合法来源与current未由定位解决。

## 校验及剩余边界

入口复用已审member00纯函数/stdlib，固定三版成员、source/obligations
和四增量表共9输入pin；无网络/Git/原包helper/写入或新依赖。pin及
C1 tuple仅Repository输入限制，不认证publisher/current或重验完整包接受。
20定向测试通过，实际CLI当前/12文件最小无Git结果相同；11路径/
18新增本地链接含anchor及结果登记/UTF8LF/diff通过，独立双审各
P1/P2/P3=0/0/0。非领域case、
全行语义迁移、完整包或全仓无Git验收。原32表/Blueprint/机器/锁/旧工具/guard保持，六proof/五false和
C2/U2/C3及CT267停点/kernel反证、真实current/独立供给认证与安装执行
SDKVM未闭保持，不重跑旧矩阵/密码/SDK或旧大制品hash。
