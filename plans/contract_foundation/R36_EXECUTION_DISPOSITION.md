# r36 执行权威、控制与Recovery当前处置

[CT309计划](../CT309_R34_EXECUTION_DISPOSITION.md)已在写实体前从原r34改为
[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)与[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。
本文只交付有限C2；不改变原BP01两表/32CSV、机器、C1或上游，原case全部未执行、
C3全部open。原writer已有明确分配，真实源/规范/consumer缺项不再表述为待选writer。

## 原范围、来源与读取

| 当前资产 | 可复原范围与边界 |
|---|---|
| [逐父处置](traceability/r36_execution_disposition.csv) | 297原父原16列逐值保留；选择BP01四节及BP01-001/002/003/007/008-R1的原source反边并集。原migration_required/definition_gap和旧case文字是历史输入，新列解释r36当前phase/规范，不重标原pass。其它808父另待。 |
| [工作](traceability/r36_execution_work.csv) | 297个原predicate各自一工作，保原正常/单fault/unknown要求并显式当前phase、重放及phase-error；另12个共享/条件guard只关联所选子scope，不伪装每字段独立whole-fact事务。共309工作，非原子穷尽总数。 |
| [来源](traceability/r36_execution_sources.csv) | 82原主source加23只因原反边加入的source共105，保原10列/原完整文字/全部反边，另21个r36补充区间共126。原105段中仅包revision声明一段变化，其余literal相同；原段逐项定位并保完整当前引文，不由行号导航代语义。 |
| [传递影响](R36_EXECUTION_IMPACT.md) | 四域已有有限C2与r36原文的条件关系、phase/owner/key、选择原因和剩余，不能当所有808父也已核或真实producer通过。 |

逐父direct工作只其原predicate；该工作的direct source是明确支持该predicate的原首source；历史completion合法读另
显式direct补member02的convergence-read原文，不能由completion段单独推出读权。
其它原反边全部保为context，既不删除也不因joint/同carrier当直接实现。来源表保全部原
obligation_ids（含本片外父）；它们不是新增direct边。metadata/headings只导航，无伪造
work；原case段对case要求为direct，不能当用例已运行。12个共享guard的补充原文为direct，
对旧父关联为context，区别whole事务/当前消费与旧字段的直接含义；两类关系分别双向。

原逐父predicate中的r29文字只保原输入，新列的revision明确选r36；其它原字段完整保留。
原表、当前源、当前工作和本文在当前树内可读，不依赖Git/私有生成器恢复唯一含义。
计数、来源重复和关系边不是新的Contract类型或原子义务数，不相加推全域完成。

## 执行事实、控制与原子边界

WorkOrder与AgentRun是不同事实；root/child是一AgentRun identity家族的topology。
Runtime/model/scheduler/WorkflowRun/callback和protected Provider观察不能写state/
authorization/recovery/terminal。WorkflowRun仍Adapter-private-or-removed；若需平台
fact须独立consumer/writer/transaction/compatibility/migration及必要BP00新决定。

一个BP01 WorkOrder authority key序列化整树run current slots、root/child/admission/
idempotency/checkpoint claims。只有原matrix允许的row可以同事务写多个执行fact。
A：比较expected-absence或精确current，全部row声明immutable revisions/current slots、
identity/consumption claims、causal binding、request disposition及durable publication同提交。
B不写state/generation/claim/success intent；C独立denied audit不改B为A或使用state顺序。

create/create-root只消费一个当前admitted planned WorkOrder/request，原WO/root唯一claim；
planned root是BP01提案，不是额外BP03 admission产物，不要求第二create OAD。初始WO/root
Grant由BP03先按planned identities派生；parent链及proposed child bounds先支持spawn
授权，不以future child Grant/执行revision自举。prepared proposal不创造实例或grant；
BP01成功creation才记录exact binding及原grants，postcreate/activation再查原current资格。
unknown creation/ordering或CAS失败不active、retarget或绕accounting/source缺口。

spawn：parent running且WO/祖先准新work，expected-current parent/expected-absent child；
parent successor/child初始revision/current/identity claim和双方publication同提交。Handoff只
running parent→ready direct child，当前child activation/fence等独立；双successor、转移职责、
精确child-bound wait和双方publication同提交。self/ancestor/sibling/间接/跨branch/tree拒。
协作图不授control/Workspace/budget/capacity/result权。exact control绑定原current BP03/
ControlAuthority/lineage/idempotency；cancel只收缩，不扩scope/state/grant/继续权限。

## 授权phase与收敛不互相替代

EX36-K02/03区分admitted create、当前BP03 continuation/control、protective BP01 reduction和
state-only convergence。protective decision不能发行SystemSafetyIntervention或续grant。
纯收敛可以在续业务权撤销后记录有证明的停止，但只读BP03仍允许的原证据，缺合法proof
保持unresolved；不是豁免Handling/保留/分类。每个actual cleanup/fence request/dispatch/
merge等外部effect仍独立需当前BP03/BP04。durable intent或旧receipt不是该permission。
所有applicable ancestor/current输入在apply前重验；unknown跨owner revocation ordering不能
猜合法。原exact same-id/payload历史disposition保持，变payload冲突，unknown commit先核原claim；
不能把旧denied/unresolved改success或重试当absence。OAD/use完整原边界见传递说明。

## Checkpoint、Handoff wait与结果历史

checkpoint绑定exact Run/lineage、Context/History cuts、optional plan/step或显式absence、
Workspace head、effect watermark、适用binding/protected Provider checkpoint与旧Lease/fence。
字段不是另一个whole注册事务，也不要求新checkpoint预存。resume先restrict/quiesce/fence旧
owner，再当前recovery decision+unused checkpoint/current cuts/原auth及条件latest reconciled
succeeded migration，原tree事务一次claim、新BP01 ownership generation/新successor/publication。
新BP04 Lease/fence独立，旧owner不复活，后代分别resume；unknown effect不silent resend。

Handoff wait只exact child committed closed/result cut（包括失败/取消/无result）能解；
progress/partial/callback/receipt/别child不解。当前parent wait比较、唯一消费、successor/
publication同提交。wait resolve不等parent criteria满足；checkpoint保未消费wait与原Handoff，
resume回waiting后比新current，不经activation/replan绕过。late result不能写旧parent；stop/
close可以终continuation但不能假称wait解或result delivered。

root stopping与WO closing同事务，reduction禁新work。传播只由各parent/WO自己CAS，保
exact child/root/tree/result cuts。未知effect/cleanup或已知失败cleanup未安全收敛不终态；
optional-result child仍须归还ownership。conclusive required failure优先，其次已commit适用
cancel，最后全部immutable criteria证明才success。late冲突保留阻future消费，不改历史或
复活。execution close不关闭Accounting/Artifact/Gate；Context completion/work/use settlement
各由原owner收敛，late usage/expected-audit/publication义务不消失。

## 已有覆盖与仍待C3

| 既有候选 | 有效子覆盖与限制 |
|---|---|
| [CT06](../../spec/contract/candidates/execution_v1/README.md)、[CT75](../../spec/contract/candidates/execution_matrix_trace_v1/README.md) | r27合成18row Machine/有限row追溯；不是本r36完整predicate/current/source或真实durability。 |
| [CT58](../../spec/contract/candidates/execution_authority_v1/README.md) | r27非creation授权类与native apply组合，原auth/source premises保持，非真实信任。 |
| [CT62](../../spec/contract/candidates/recovery_bridge_v1/README.md)、[CT64](../../spec/contract/candidates/execution_recovery_v1/README.md) | r27 migration/checkpoint/source与native resume有限组合；非authenticated migration、持久checkpoint/fence/真实原源。 |
| [CT61](../../spec/contract/candidates/execution_publication_v1/README.md) | r27 same-Principal至多8slots发布/receipt/reconnect；非实际transport/独立client Handling权限来源。 |
| [CT76](../../spec/contract/candidates/execution_terminal_trace_v1/README.md)、[CT77](../../spec/contract/candidates/execution_result_consumption_v1/README.md) | r27所选22terminal predicate/单操作单Artifact内容消费；非所有child/results或物理cleanup。 |
| [CT127](../../spec/contract/candidates/execution_completion_v1/README.md) | r28 serial work settlement，原BP04 use/allocation仍独立；非full-tree closure/physical durability。 |

不重跑未改候选或换pin冒r36通过。后继C3必须编码完整execution/decision/原source/row选择/
current和actor/grant/Accounting/capability消费、所有原子成员/claim/unknown commit恢复、
wait/checkpoint/result/cleanup/late dispute及合法证据链。四域原内容/producer/current关系
继续，不能只给App或“未部署”标签；真实认证、持久物理/隔离/资源/fence实现由适用
后继App/Gate补证。当前文档/双向边检查不是领域case、Conformance或平台Gate。
其余808父及全域原子/传递追溯、强制C3继续；安装执行关闭。[审查](CT309_REVIEW.md)。
