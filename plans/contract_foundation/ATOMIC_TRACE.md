# 当前 C2 源待办与 BP01 原子基线

本页由[CT142计划](../CT142_CONTRACT_ATOMIC_TRACE.md)管理，消费[C1声明](CONTRACT_DECLARATION.md)、
[逐候选处置](CANDIDATE_DISPOSITION.md)及[完整r29输入](BLUEPRINT_INPUT_SCOPE.md)。
本片`accepted / bp01-atomic-baseline`，修正精确候选独立双审各0/0/0。**C2整体仍in_progress，U2不关闭。**
本片分解member02和10项有效BP01 ADR，其余domain明确待人工分解；不能据源分段、
CSV行数或局部结果宣称全域覆盖、已实现Contract、Conformance或Application准入。

## 实际范围与剩余分区

完整15成员／60有效ADR按段落、列表项、表行、代码语法块及结构分段，共2,813个源
审阅单位。它们是防漏导航，**不是2,813项原子义务**；每个单位保留不可变member／行
范围／ADR identity／章节，原文直接读取同包，不复制规范全文。

本片BP01的248单位有明确处置：146关联义务、99结构／ADR身份metadata、3引导或职责
提示上下文。实际表有1,105条细分追溯行，其中159条是矩阵／边界待执行case设计要求，另5条是Context质量case要求，18条是
typed operation允许关系及完整禁边差集的要求；不能将这些不同种类加总为全域唯一
义务数或已执行case数。字段／谓词与case都要在C3–C6兑现，引用旧文件不证明已实现。

| C2分区 | 当前状态与单位数 | 后继完成条件 |
|---|---|---|
| BP01 member02／10ADR | 本片248单位已人工分解，1,105追溯行已接受（仅本片） | 本片review已完成；每行后继仍须按C3/C4/C5/C6或BP01阻塞处理 |
| BP00及包metadata | 796源单位pending | 下一独立计划逐源语义分解、处理基础／Tier／identity／canonicalization与历史文字适用性 |
| BP02/BP03含R1/R2/R3 | 1,187源单位pending | 逐writer／字段／consumer／适用性和case分解，不整合未接受自动草稿 |
| BP04/BP05 | 582源单位pending | 分清publication／Inbox／Dispatch／Resource／端点及各Gate权威；逐叶分解 |

其余共2,565单位尚待处理，包含结构／metadata，不能称为2,565项未实现功能。全域
义务总量尚未形成。原C2退出条件保持：全部规范源有据分解、双向关联与缺项分派完整，
再接受C2；本片只推进其中一个完整domain。后继固定为BP00基础→BP02/BP03→BP04/BP05，
需要架构意义决定的行单独阻塞，不以继续追加局部功能绕开。

## 表与双向读取

| 资产 | 内容与用途 |
|---|---|
| [source backlog](traceability/source_backlog.csv) | 全部2,813单位；BP01处置及其余pending，完整自包含后继清单 |
| [BP01 source](traceability/bp01_sources.csv) | member02／10ADR的248单位与义务的正向关联、结构／上下文理由 |
| [BP01 obligations](traceability/bp01_obligations.csv) | 独立字段／谓词／禁止／co-commit不变量和case意图，各自source、owner、consumer及后继 |
| [surface review](traceability/surface_review.csv) | 全部A01–A08／B00–B20逐面反查本片义务及仍未覆盖分区，不标任何完整表面已通过 |

所有CSV为UTF-8／LF、标准带表头格式，多值以`|`分隔。unit／obligation本地ID仅是
Repository行标签，不是规范identity、fact owner或新的闭合Schema。原文位置相对
完整锁定r29包；行号是该不可变文件闭区间，去掉Git仍可定位与继续工作。

source表列为
`unit_id,source_member,start_line,end_line,adr_id,section,kind,disposition,obligation_ids,reason`。
其mapped必须有义务且引用双向一致；context／metadata必须有具体理由。source backlog
在前7列后使用`c2_group,disposition,obligation_ids,remaining_action`，pending明确不计
覆盖；其余域即使结构分段已有，也不自动认为语义已审。BP01 mapped仅表示已分解，
不表示其Memory阻塞或机器缺口已关闭。

obligation表列为
`obligation_id,source_units,authority_owner,subject,predicate,consumer,surfaces,applicability,implementation_ref,implementation_status,case_positive,case_negative,case_unknown_failure,followup,notes,binding_role`。
binding_role区分input_guard（由当前边界核验的原source／条件，不要求额外预存guard fact）、decision_parameter（本次选定、planned
目标不要求fact已存在）、record_binding（owner产生/读取record后检验内容）、atomic_output
（本次owner共同创建提交、不得外部预造）、post_commit_message（从原事实及intent派生）、
behavioral_invariant及case_requirement。产生checkpoint、merge revision/current、claim、
publication intent、Handoff wait或首次ownership都不能被要求在该首次事务前已存在。
一项字段绑定／条件／禁止为一行，多个事务输出分别追溯，另有共同提交／失败无写入
不变量。原成员与ADR的相同语义以多来源关联；source引用是联合语义追溯，不代替
机器proof。surface使用C1 A/B标签；每个原事实仍归accepted owner，不按路由合并writer。

Conversation身份／可见性record与message author/actor按其各自载体生成／校验，首次
创建不要求Conversation current已存在；命令idempotency/payload是本次命令参数。
Workspace fork、sharing、request、decision、policy/result各约束自己的载体，未来merge
结果不得成为先前immutable contribution的字段或要求改写它。active的21个immutable
字段逐项等于current pending，不因fresh decision可重选；只有新执行identity的创建分支
使用absence，上游Capability／Grant／Accounting／source-cut引用仍须原owner已发行有效。
initial cuts精确记录所选值：只有实际选用的existing引用需要原owner存在及当前合法
消费；适用规则允许的明确absence/空值不要求先发行source fact，required未知不能填空。
模型输出来源按已明确原owner区分：Dispatch normalized outcome、Provider callback/poll
观察或Artifact内容由各自原owner持有，BP01只校验/保留provenance；其他表示先由C3
明确规范映射，不新增闭合source-kind集合或BP01 payload writer。历史completion引用原
committed work/use admission身份和source intent，旧准入已消费/Lease负面不抹历史；发布
仍须当前read/handling合法，不要求旧使用许可复活，也不另造native intent。

implementation_status为reference_only、definition_gap、migration_required或blueprint_blocked，
不标passed。implementation_ref给真实旧文件的owner级素材入口或明确none，**不宣称
该文件存在这一原子predicate／类型／完整consumer实现**；逐项r29机器编码／实现映射
缺口交C3/C4。不能从这一列推导既有case已覆盖或把旧r26/r27/r28结果改标r29。

case列均为**未执行的用例意图**，不是现存fixture、测试结果或独立实现证据。它们
明确单字段替换、单guard失效、并发／crash／unknown下应保留的事实。禁边case集合按
各type有限phase域减去18行允许关系给出；record-progress必须同phase，Handoff按两事实
parent／direct-child关系计算，resume的ready／waiting分支另受原wait义务约束。不将
一个unlisted-edge规则复制成数百个“新义务”，C6须真正实例化并执行全部差集反例。

## 精确矩阵索引与关键跨owner链

| type／operation | from | to | 另外必须消费的规范约束 |
|---|---|---|---|
| WorkOrder.create | absent | open | current admitted一次消费、唯一root ready、完整成员共同提交 |
| WorkOrder.request-cancel | open/closing | closing | 授权或适用介入、root停止／drain及整树限制共同提交 |
| WorkOrder.begin-termination | open | closing | root conclusive failure／completion、root停止与no-new-work共同提交 |
| WorkOrder.record-convergence | closing | closing | 只更新有据tree／obligation cut，无新work或criteria改变 |
| WorkOrder.close | closing | closed | root与所有descendants closed、全部terminal谓词、原root outcome |
| AgentRun.create-root | absent | ready | 只在WO create事务内 |
| AgentRun.spawn | absent | ready | parent running／WO open／祖先允许、授权、Grant／Accounting收缩、双方原子成员 |
| AgentRun.activate | ready | running | ownership／Lease／fence／source／授权等current，不代表dispatch |
| AgentRun.await | running | waiting | 精确wait与source/effect cut，不授timeout成功或replay |
| AgentRun.continue-wait | waiting | running | 精确wait解决与current owner／授权；Handoff只消费绑定child closed result |
| AgentRun.record-progress | ready/running/waiting | 原phase | 授权active input变化在criteria内，ownership不变 |
| AgentRun.handoff | parent running＋direct child ready | parent waiting＋child running | 独立决定／child激活前置、唯一wait与责任／双方后继共同提交 |
| AgentRun.request-suspend | ready/running/waiting | suspending | 授权或适用介入，立即禁止新work并发布fence/drain意图 |
| AgentRun.confirm-suspend | suspending | suspended | old owner fenced或never-active、descendants quiescent、checkpoint共同提交 |
| AgentRun.resume | suspended | ready/waiting | checkpoint一次claim、fresh ownership/fence、current源／授权、必要迁移；保留wait |
| AgentRun.request-stop | ready/running/waiting/suspending/suspended | stopping | 合法取消／conclusive failure／completion，整subtree no-new-work |
| AgentRun.record-drain | stopping | stopping | 更新closure知识，保留不可移除取消／失败限制 |
| AgentRun.close | stopping | closed | 所有terminal谓词已解析；required failure→已提交cancel→完整success优先 |

矩阵索引不能替代原子行。创建admission不另造第二OperationAuthorizationDecision；纯
Execution收敛不要求续业务权限，但仍须合法读取与handling。任何新cleanup／fence／
dispatch仍须自身current BP03/BP04前置；durable intent不是权限。

Workspace链保留Context pending→Resource allocation→Context active→Execution一次work→
Resource一次use→受保护端点及Context merge／assignment消费的各独立序列点。completion
经发布分别收敛Execution／Resource义务，不是distributed atomic commit。Context revoked、
Lease逻辑限制、物理fence与Execution禁止新work不合并Boolean。单scope证据不证明整树
quiescence。已准入在途effect与scoped fence必须排序：fence先赢拒迟到旧写，effect先赢
保留已提交结果，顺序或结果unknown保持原义务并对账、不能confirm-suspend。
启用live profile还须分别实现并验证Context／Execution／Resource producer、对应来源
认证、真实端点精确消费、fence顺序及completion发布/两个owner各自消费收敛；只有
holder认证和端点顺序不够。这些是实际write前置，不是本片新Gate或已通过。unknown／failed cleanup在原owner证明安全收敛前仍阻terminal。

## Memory阻塞与实际后继

6条Memory事实／source-cut绑定行保留blueprint_blocked：当前源只给BP01归属，未选定
可验证的具体唯一writer，不能默认为Context Authority。字段包括fact authority、scope、
provenance、execution/Context role、source-cut用途与跨session复用意义。其他BP03隐私／
handling决定只被消费，不复制其生命周期。缺口返回BP01，在明确accepted意义前停止
该事实的规范发行／实现；不阻塞其他独立源分解。详细ID可按表中status筛出。

C3定义typed输入／current／failure与consumer，C4选择唯一实现并完成r29迁移；C5发行
完整成员／consumer／版本闭包，C6实际同输入Conformance，C7合法授权执行与Gate结果。
本片没有上述通过结果、组件套件／性能优化或真实服务。所有检查与独立审查见
[CT142复核](CT142_REVIEW.md)，当前收口仍以[收口板](CONTRACT_CLOSEOUT.md)为准。
