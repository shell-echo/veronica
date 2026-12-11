# CT309 r36 执行权威、多agent控制与Recovery当前处置

## Scope与阶段

`accepted / r36-execution-disposition`。原r34计划实体未写；完整accepted r36、四域有限C2
同树可读且传递边已先从原文核定，按下文输入/范围恢复。当前accepted内容树独立分支，
Root唯一writer；execution baseline仅临时锁于可见任务上下文，不声称main已消费。
处理BP01 Scope and authority、Execution boundary、Multi-agent and control boundary、
Recovery and client observation及有效ADR-BP01-001/002/003/007/008-R1全部关联原父并集：
297父。82主来源与全部原反边联合来源保留；其它808原父不因未选而免除。

## 适用权威输入与传递核查

唯一领域输入为[完整accepted r36](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及
[包外独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)。member01原owner/
authority key/事务矩阵，member02上述正文、关联闭矩阵/required cases与planned-grant
顺序，五份有效ADR及实际关联BP01-009/010。旧BP01两表仅解释原16/10列与原反边，
不是当前架构权威；CT270/280只复用未改原文定位，不把r34元组用于r36接受。
C1选择与[全域退出](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)保持。

已先核四域[当前有限C2](contract_foundation/R36_C2_INTEGRATION.md)及r36原文，恢复
边界如下，实体需逐父保留这些条件而不是把所有域同时设为所有操作前置：

- Memory（member02:85–144/有效BP01-004-R2）：Context Authority写record/cut，BP01
  checkpoint只消费实际选中的exact Context/History/Memory source cut，不从Memory
  副本/索引取得state/control/recovery权；新selection/read/reuse重验原source/BP03。
- Provider（member03:187–239、member09:72–143及两个R2）：checkpoint/Capability
  消费实际适用的原binding及其definition/projection/basis/runtime角色链和current；
  protected provider checkpoint是观察，不造binding/activation/Lease/fencing或success。
- OAD/use（member04:759–864/有效BP03-002-R2）：所有OAD由Operation Authorization
  allocation共同key序列化，各slot独立，BP01 tree key及Grant key不同。continuation/
  control按实际操作消费原current OAD；finite use在原BP03事务consume，dispatch失败/
  cancellation/recovery不undo use。admitted create不另造第二OAD，纯收敛不要求续业务
  权，但合法读证据和每个外部cleanup/effect仍独立受权，unknown ordering不positive。
- Scenario（member10:23–125/有效BP05-001-R2）：测试/后继proof实际消费才按exact
  immutable版本、window/原current及ordinary read/use约束；不为每个生产BP01请求
  新增Scenario前置，无Scenario own-current；新expiry不改历史、不免Kernel或关在途义务。

这些分配已明，不再当待选writer。真实source/current/独立allocation与信任、Credential-use、
物理事务/OS/资源及运行缺口仍未关闭。其它808父、四域其它传递父仍须后继逐项核，
本次恢复不声称其无影响或C2全闭。传递核查详细证据/适用phase落入本片impact说明。

## 交付、比较与边界

比较覆盖旧表、章节摘要、独立逐父/工作/来源三表；选第三路，追加独立impact说明。
复用原BP01两表和真实原源，不重做包/旧suite。逐父保16列、逐源保10列及全部原反边，
追加当前predicate/owner/phase、direct/context、双向work及已有子覆盖/剩余。primary/joint
只表示来源选择，不自动等于当前direct；逐父按原文支持选直接边，其余原边仍明存context。
补充当前member01/02/03/04/09/10及相关保留BP03/BP04/Accounting原源，逐字引文/定位。
work按需求给normal/single-fault/unknown/replay/phase预期，均not_executed/C3 open。

WorkOrder与AgentRun不同事实，同一WorkOrder key只序列化其树；授权/Grant/Memory/
Provider key独立。本次输出与预存输入、创建absence与原源存在、历史重放与新权限、
fresh BP01 ownership与BP04 fence、Handoff wait与criteria、Context completion与各owner
settlement分别保留。旧r27/r28候选只保真实子覆盖，不升r36来源/current或durable实现。

## 所有权和白名单

13 tracked路径：STATUS.md、plans/README.md、本计划；contract_foundation下
R36_EXECUTION_DISPOSITION.md、R36_EXECUTION_IMPACT.md、CT309_REVIEW.md、ATOMIC_TRACE.md、
SOURCE_INPUTS.md、C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；traceability下
r36_execution_disposition.csv、r36_execution_work.csv、r36_execution_sources.csv。
私有检查仅.checks/ct309-20261117/。其它只读，无其它writer。计划输入/范围已更新后
才写实体；本片不改原32表、四域已accepted资产或任何代码/锁。

## Non-goals、停止、偏差和剩余

不改Blueprint/原表/C1/机器/锁/AGENTS，不发行新架构，不把C2当C3实现或runtime。
不新增package/模型/SDK/密码/VM/真实source或执行领域case。其它BP01父/全域C2C3仍开放，
关联原父选中不等整节完成，不加总重叠source覆盖当原子穷尽。

source不支持predicate、新owner/key/Scope、输入漂移、阶段自授权、必要finding未闭即停
受影响写入，先修计划保diff；Rollback用新显式Commit不重写共享历史。独立信任、真实
source/current、OS/kernel/资源、运行及平台Gate未闭，安装执行关闭。原r34计划的输入/
source导航改为完整r36并显式四域传递guard，是本片恢复前的必要输入更新，不改原297范围。
不能用App标签移走Contract缺规范，真正端点/持久服务实现由后继App承担。

## 验证、独立双审及发布

从原source反边独立推297集合，核原16/10列和全部原反边、来源r36精确位置/引文；
revision声明差异显式记录。核primary/joint保留、每父有效direct/精确scope、work与父/
source两类边双向、四域条件/phase/原source及已有真实子覆盖/剩余。CSV唯一/列宽/往返/
UTF8LF、13路径、新链接、git diff --check；少量文档损坏拒绝只测检查器，不冒领域行为。
有限无Git资产解析不冒全Contract闭包；未改旧组件不重跑suite，已有证据仅保原范围。
冻结精确candidate后由未参与设计/实现者双独立只读审查，从原要求推正常/边界/失败再
审实体/断言；default/gpt-6-astra/high/fork_turns=none，不写/运行作者代码/联网/改refs/
再委派。backend metadata不可见如实分开；必要finding关闭再登记accepted、提交推送核
实际远端和创建附加PR；发布缺可用通道如实记录，最终人工合并，禁止auto-merge。

## 当前验证

297原16列、105原source10列/引文/反边完整保留，82主/23联合/22补充共127来源，
309工作及direct/context双向边通过。原105段仅一revision声明变化，104literal保持。
修正7种文档损坏拒绝，13路径/35链接/CSV往返/UTF8LF/Git、18文件有限无Git解析通过。
只文档检查，原case未执行/C3 open，共享guard direct依据P2及误改无关数字P2均闭，最终精确双独立复核各0/0/0；旧suite按未改scope复用。
