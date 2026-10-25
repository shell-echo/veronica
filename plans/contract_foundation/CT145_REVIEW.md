# CT145 BP03 基础授权／批准与Credential复核

[计划](../CT145_BP03_CORE_ATOMIC_TRACE.md) · [追溯说明](ATOMIC_TRACE.md) · [收口板](CONTRACT_CLOSEOUT.md)

`accepted / bp03-core-atomic-baseline`。本片仅基础BP03的源分解和缺口分派，C2/U2仍开放，
结构／精确输入检查通过，修正实质candidate独立双审各0/0/0；最终状态复核与实际Git交付分别核对，不宣称机器实现或平台成熟度。

## 实际范围与实施

220 source单位＝member04 121＋四BP03 ADR 99（25/27/28/19），146 mapped／69 metadata／
5 context。528追溯行含54去重后未执行case要求；4条blueprint_blocked对应一项
approval-use原子owner/key未决问题，不是四个独立新问题。另四producer/source映射
pending是WO/Run中间grant、CredentialRevision及Credential-use链与真实release来源：结构/收缩已知，具体producer或可信
source proof仍先由C3核，不能由consumer自seal；需新logical归属则返上游。既有6项
Memory与3项Provider阻塞保持，未因新表字段存在而关闭。剩余R1 181／R2 148／R3 243
及BP04/BP05 582共1,154单位仍pending，不计功能率或独立义务总数。

主会话独占writer，亲读完整member04和四ADR，手列字段/独立条件/禁止及use失败窗口，
再生成标准CSV；未用旧未接受自动草稿。完全同义case只在完整oracle一致时合source。
两名未写入reviewer先只读取证，再审精确candidate。所有source位置、predicate/owner/
consumer/适用性/case/后继在tracked内容自包含，不依赖生成器或Git才能继续含义。

Admission不创建execution，BP01一次合法consume与root创建不加第二OpAuth前置；
actualdispatch逐次核current Auth，历史/内容/receipt不授权。Approval的authorized commit
耗用与Credential的实际authorizedmaterialrelease耗用不同；release只允许经原owner
证明前一阶段未commit/未effect的相应分支，unknown不可重试取用。resolverenforcement
不mintGrant，secret不进入持久/诊断/模型/facts。cleanupcreationauth→technicalBinding→
finaleffectauth→admission/dispatch/endpoint保留非循环阶段，晚观察另外collection/read/
handling。R1/R2/R3 predicates只消费适用输入，不在base补producer或认为已分解。

原源明确同BP03事务发行authorized并消费ApprovalUseReservation、写consumed successor，
但其reservation/current/successor精确writer/key未定位；member01又禁止跨authority
本地事务。此为高影响归属未决，不是已证明架构矛盾。4行保留required成员及co-commit
且停受影响正向producer实现，返BP03决定，不在C2默选Approval/Control或Authorization
ownership、不改异步；独立无finiteapproval分支继续。C2行有义务不表示相关实现已就绪。

## 验证与独立审查

十路径实际路径/symlink/UTF-8/LF/链接、全2,813单位非空行span无遗漏/重叠、
220source↔528rows↔29面反向图、1,154 pending、C1/前三域六表及STATUS历史tail
字节保持与git diff --check均通过。当前及17文件独立无Git导出按锁定包外信任核
精确r29接受消费均退出0，admitted runtime/tools版本与完整package metadata核对退出0。
结构通过不替代语义，两轮集中修正后的精确实质candidate独立双审各0/0/0。case均未执行，未跑组件套件/Conformance/Gate/性能；
本片只文档和表，不能把结构校验等同语义或把localcase当真实producer认证。

## 首轮问题与集中修正

首轮精确candidate未接受：authority复核P1/P2/P3＝0/2/1，semantic复核0/4/0。
两者指出immutable发行绑定被简化为consumer guard、重放/并发拒绝条件合并、实际
resolver current检查和Credential-use producer/source收敛不足，以及case反查面与
approval blocker扩散过宽。主会话集中修正：四类载体字段改为record_binding、为
已明普通OpAuth issuer逐字段实例化；发行/consume的current/CAS与静态record分开，
各独立重放/冲突及六项实际release current guard拆行。新增Credential-use来源待核、
真实release来源绑定和consumed-use收敛，不假称外部effect与ledger同事务；保留原
approval-use一项上游未决和四阻塞行。54 case按实际type/consumer缩窄surface并重建
双向图，只有真实依赖finite approval链的case强制等待该未决恢复。

范围、accepted输入与10路径白名单未变化；54未执行case数保持，528追溯行不是
新机器类型或已运行结果。新增结构回归核对上述绑定角色、22项普通OpAuth发行字段、
独立失败叶、六项release guard、四来源待核、精确case路由和局部阻塞说明。该轮复审
仍各余一项P2，后续集中闭合见下；首轮结果不记通过。

## 第二轮集中修正

修正版复审各剩一项P2：通用商业grant链/普通OpAuth发行字段仍向27面扇出；
actual release的Revision与Ref、四种Provider引用仍合并独立失败条件。本轮将所有
同类通用授权/字段规则反查收窄至B03（前两edge另含已明B04 consumer），其他scope/
owner/deferred条目按自身职责路由；实际动作依专条映射，不把A01创建或BP05事实
当商业链消费者。四种Provider引用与Revision/Ref分别为独立current guard和仅改单项
oracle，新增4行共528，十项actualrelease检查。重建完整反查并增强回归检查；
四来源待核及四阻塞行/一项上游未决不变。第二轮修正精确实质双审各0/0/0，先前两次未接受结果不计通过。
本轮结构回归曾误要求两条实际dispatch专条也仅归B03；核原源和目标consumer后，
保留其具体目标路由，收窄该校验的通用规则范围，再完整退出0；未删业务条件。

## 剩余范围

C2/U2仍开放，下一BP03R1账务，后R2/R3及BP04/BP05。approval-use归属／既有Provider与
Memory上游缺口按原owner恢复；C3 type/current/source proof、C4迁移、C5发行、C6最终
同输入全Conformance、C7合法Gate及Application全部未通过。最终精确双审与Git同步
分别核对，STATUS历史tail/C1/前三域六表均应保持。
