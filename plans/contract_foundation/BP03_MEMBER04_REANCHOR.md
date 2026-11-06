# member04 r34差异与既有多版本覆盖定位

原r29 member04的121来源单位已定位到当前C1 r34：120字面同、1个revision
声明显式变化。四增量表中该成员共135原记录分别定位：r30 Grant32、
r31 OAD23、r33供给60、r34安装20，保原输入/ID/kind/heading/处置/叶/
case和原note。见[映射](bp03-member04-r34-reanchor.json)、
[计划](../CT272_BP03_MEMBER04_SOURCE_REANCHOR.md)、
[入口](../../tools/source_trace_probe/README.md)及[审查](CT272_REVIEW.md)。

## 实际差异与已有来源

r29到r34只改变第6行revision声明，并在当前141–662、904–926插入两段
区域。前者包括OAD独立trust/合法读取、首次安装、原供给、A/B披露、
cut及Grant source/创建/current规则；后者为F6原供给场景。两区域是
文本差异分组，不是两条唯一义务或新的Gate。定位表逐段列出与既有
135记录相交的完整引用，覆盖当前全部非空文字，但只是**来源定位
联合覆盖，不是原子义务穷尽、全行语义迁移、case执行或当前准入**。

只有G30-S038不能按literal复用：原r30的191–200行对应当前559–570，
前9行相同，末行扩为3行，补明只有显式bounded OAD读取规则具有独立
current policy/原owner admission，Grant派生角色不是该读权限。
这不赋予新的读取许可；旧Grant case仍保原r30输入，当前新增限定的
实际满足性和消费者仍须独立证明，不能因原record标mapped就重标通过。

既有CT161/183/209/215表按原scope保留，不复制新leaf/case；metadata、
dependency_open、原not_proven/not_executed边界不变。r34有限commissioning
不授外部principal为OperationActorRef或普通操作权；Lineage、BP03和
Audit分别保各自原事实/局部提交与义务，shared host/receipt不合并owner。
同理，A/B的实际披露/材料/current/Handling前置不由Grant或历史cut替代。

## approval-use原子缺口不由Grant key修补

原O-03C-0249至0252四记录完整保留blueprint_blocked/refnone、
M04-U0047|MD-U0732及原owner/predicate/case/followup。它们涉及exact
authorized OAD、consume当前ApprovalUseReservation、immutable consumed
successor及整体co-commit；具体use-chain writer/key没有由本片选定。
不能用BP03同名、Grant WorkOrder key、首次安装owner或异步回执补义。

这里仅保原r29未闭输入，不跨成员/完整ADR重裁当前全局owner；文字
定位成功不证明当前缺口已闭，也不宣称已穷尽r34所有规范发行路径。
其它已明确producer/原表状态仍按各自旧范围，不被此映射改写。

## 校验及剩余风险

沿[完整C1输入](BLUEPRINT_INPUT_SCOPE.md)和[独立预期](R34_BLUEPRINT_ACCEPTANCE.md)
选择r34，旧5版文本只解释各自定位，不作当前base。11固定inputpin锁
5版member04/5来源表/原BP03义务表，仅Repository限制，不认证publisher/
current或重验完整包接受。入口复用已审member00纯函数和stdlib，本地
固定路径只读，无网络/Git/原包helper或写入，不新增通用Markdown框架。

20个定向测试通过，覆盖对象集合/顺序/type/区间、identity/changed误标、
原profile状态/叶/case、新区域/过度覆盖结论、原approval-use状态/key/
跨ADR、源漂移、额外字段/重复JSON键及往返。实际CLI当前/14文件最小无Git结果相同，
11路径/16新增本地链接/UTF8LF/diff通过，独立双审各P1/P2/P3=0/0/0。只是
Repository校验器行为，非领域case、完整包或全项目noGit验收，旧
未受影响证据直接复用。

原32表/上游包/机器/Schema/loader/锁/旧工具和运行guard不改，六proof
false，C2/U2/C3、真实current/合法供给/认证和运行前置仍开放。CT267
停点、kernel反证、五false及安装执行SDKVM关闭保持，未重跑旧矩阵/
密码/SDK或旧大制品hash，不由来源覆盖、测试或发布提升成熟度。
