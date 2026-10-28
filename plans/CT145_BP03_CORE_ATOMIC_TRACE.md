# CT145 BP03 基础授权／批准与 Credential 原子追溯

## 状态、范围与授权

`accepted / bp03-core-atomic-baseline`。所有者授权继续有限切片、独立双审、提交并
推送。主会话从未漂移HEAD锁execution baseline于任务上下文，不回填tracked提交链。
起始tracked/index干净，仅旧checks未跟踪，全部保留。主会话直接负责核实、关键
分解、整合与验收；两名未参与写入reviewer先只读取证后审精确candidate。配置维持
agents.enabled=true、features.multi_agent未显式关闭，实际型号元数据不可见限制沿用
此前已接受的同preset边界，不修改配置。只有主会话为writer。

剩余BP03共792源单位：基础220、R1账务181、R2隐私生命周期148、R3内容安全243。
本片完整基础220＝member04的121＋四项BP03 ADR的99（25/27/28/19）。后继R1/R2/R3
572及BP04/BP05 582共1,154单位pending。源单位和追溯／case行数不等于功能或唯一
规范义务数，也不用于计算上线完成率。C2／U2仍开放，既有BP00/BP01/BP02接受范围、
Memory六项及Provider三项上游阻塞保持，不恢复清理细节模型追加。

## Scope 与适用权威输入

先读根AGENTS、STATUS、plans索引、本计划、C1的CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE和CONTRACT_CLOSEOUT／ATOMIC_TRACE。
唯一架构输入是完整accepted r29十五规范成员／六十有效ADR，Digest及包外信任见
BLUEPRINT_INPUT_SCOPE。实际分解member04及同包ADR-BP03-001/002/003/004-R1。
按完整同包member00/01、02、03/09、05–08及相关ADR核交界，不读取旧包/Git补源，
不以C1路由设计或旧candidate反向补Blueprint含义。

1. 原商业Intent/Grant/status与Veronica verified projection分开，product lineage、
   exact source/revision/Digest、freshness/revoke/current及验证理由逐字段／条件分解。
2. Admission planned expected-absence、三outcome／幂等冲突与BP01一次创建分开；
   不由BP03 capacity/approval/决策代写WO/root，不额外造create授权前置。
3. 按最小grant链与operation字段收缩，明确actual dispatch boundary重核current；
   absence只有accepted适用规则允许才可不适用，不能wildcard/unknown猜N/A。
4. ApprovalDecision/Grant/reservation/use successor/control/safety各自载体、producer与
   semantic use/失败窗口分开；授权提交才耗批准用量，dispatch失败不能返还。保留
   co-commit要求；Reservation/current/successor精确writer未定位的原子边界另阻塞。
5. Credential identity/revision/ref/material/grant/finite use分开；resolver成功释放
   material才耗用，unknown阻再释放至BP04对账；secret只可在原授权最小边界短暂持有。
6. cleanup actor/source认证、Binding-creation授权、BP04技术Binding、最终effect授权、
   BP04准入/dispatch和实际endpoint分开；BP02 exact current route贯穿，晚观察独立
   current collection/read/handling。reduction/intent/旧holder/可读basis均不授effect。
7. 原句逐独立字段／条件／禁止／case映射owner/consumer/适用性/缺口及后继；同义才
   合source，采用关系不能整章扇出。新输出不预存，dynamic current不是record Boolean。
   相关case保留单项错误、并发／crash／replay和unknown/conclusive negative差别。
8. 新增bp03_core两表，更新全部2,813 backlog与29面BP03基础反查列，保留前三域
   映射；只接受本片分解和缺口分派，不关闭全部BP03或C2，也不覆盖R1/R2/R3原源。

沿用标准CSV／纯文本与隔离Python结构核验。外部需求管理服务／新框架不能代替
当前原源/owner判断，故不引依赖，不另造ProjectControl Gate/Evidence schema。

## Non-goals

不改Blueprint、Contract候选源码／Application／tools／锁／AGENTS或C1三声明，不发行
ContractRevision／Manifest／API、执行组件Conformance/Gate/真实凭据释放/外部效果，
不选IAM/KMS/policy engine/secret store/部署，不建立历史私有格式兼容分支。不用
fixture/seal/Boolean补原owner或把授权当执行／安全／usage结果，不反向修上游。
R1/R2/R3 classification/handling/safety只按适用规则消费，不在本片发行那些决定。

## 所有权与十路径白名单

唯一writer主会话：STATUS.md、plans/README.md、本计划，及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT145_REVIEW.md和
traceability/source_backlog.csv、surface_review.csv、bp03_core_sources.csv、
bp03_core_obligations.csv（后四项均在plans/contract_foundation/下）。其余tracked不写；
C1三声明和BP00/BP01/BP02六表字节保持。STATUS从CT139起历史tail与baseline逐字保持，
所有计数／状态更新只限当前已定位段落，不全局替换数字／Digest／身份。
source沿用十列，obligation十六列含binding_role；surface新增bp03_core_obligation_ids
及bp03_core_source_units，既有三组列保持。UTF-8/LF，多值`|`；ID仅Repository定位。
临时生成／验证／审查／传输日志只置plans/contract_foundation/.checks/ct145-20261025/，
旧checks不清理。reviewer只读、无网络／组件／子委派，无共享writer。

## 验证与接受

主会话亲自核原始目标、全部组合／原文、owner/consumer和case oracle。十路径、真实
路径/symlink/UTF-8/LF/链接、15成员/60ADR有序来源、全2,813源span完整无重叠、220
单位具体处置、source↔row↔29面双向图、1,154 pending与前三域/C1/历史状态字节保持，
git diff/show --check。结构计数不证明语义，逐章节/四ADR人工复核及两名独立精确
candidate审查。校验当前及17文件独立无Git精确r29接受输入，核admitted tools metadata。
仅文档/表变化，不跑既有约53分钟组件套件；case只是待执行设计，非fixture或Gate。
必要finding闭合后状态收口保持受审CSV，再审最终精确提交，授权非强推送全部本片
提交，核HEAD/tracking/FETCH_HEAD/真实远端及ahead/behind，清点命令和关闭自有SSH。

## 停止、Rollback、偏差和剩余风险

baseline/源漂移、越界/共享写入、原子/语义遗漏、无源扩义、wrong writer或consumer、
创建输出被当前置、dynamic current静态化、unknown当N/A/成功、必要review未关时停
受影响部分。范围/输入/验证实质变化先修计划。Rollback用新显式提交或索引切片，不
重写共享历史。含义不足返原Blueprint owner，不由Contract起名/实现便利自行选owner。

只读取证确认高影响归属未决：member04/ADR002要求authorized OperationAuthorization
事务原子消费ApprovalUseReservation并写consumed successor，但未唯一定位reservation/
current/successor的具体logical writer；member01同时禁止跨authority本地事务。不能据
ADR语义owner推定它们归Approval/Control，也不能默定全归Authorization或改异步消费。
这不是已证明架构不可实现：保留原子不变量、停止受影响正向producer/原子实现映射，
明确blueprint_blocked返BP03核定owner/authority key及事务成员。其余输入/字段/拒绝
与独立领域分解继续。其他type的具体issuer仅在源有据时绑定；若只明确领域职责则
区分消费约束、C3 producer proof与需上游语义决定的缺口，不强制每个envelope为权威fact。
C2/U2、后继R1/R2/R3和BP04/BP05、C3编码/source proof、C4迁移、C5发行、C6完整
Conformance、C7合法Gate及Application均未通过；本片不提升任何成熟度。

主会话十路径/完整源span与双向图、当前和17文件无Git精确r29、admitted tools
metadata检查均通过。首轮独立双审未接受（authority 0/2/1、semantic 0/4/0）：
发行record绑定、普通OpAuth字段、独立重放/CAS、actualrelease current/source收敛及
case反查/局部阻塞说明需补齐。第一轮修正复审各余一项P2：通用授权规则仍宽映射、
Revision/Ref及Provider引用current失败叶仍合并。第二轮集中修正已闭合两类根因，
共528追溯行、十项actualrelease独立guard、54未执行case；最终精确实质双审各0/0/0。
结构回归一次误把两条实际dispatch专条也强制只归B03，核原consumer后保留其业务
路由、收窄通用规则断言，再完整退出0；未删业务条件，未把失败计通过。

输入、Scope及十路径白名单未变化；四C3来源待核与4原子阻塞行仍只对应各自未决
边界，没有补owner/隐藏外部原子性。只接受本片源分解/缺口分派，case/组件/Gate未
执行，C2/U2不关闭。受审四份CSV在状态收口中保持字节，最后仅六Markdown更新，
再核精确最终提交；最终双审与实际非强推送/本地远端一致及自有SSH关闭分别核对。
下一优先BP03R1 181源单位独立计划，R2/R3及BP04/BP05继续pending；不自动扩写代码。
