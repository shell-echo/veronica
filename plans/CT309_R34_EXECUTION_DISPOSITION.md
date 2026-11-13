# CT309 r34 执行权威、多agent控制与Recovery当前处置

## Scope与阶段

`planned / r34-execution-disposition`。owner已批准四项r36方向，优先进入独立
发行/接受；本片实体尚未写入，恢复前须明确选择届时完整输入与受影响范围。从实际main独立分支，Root唯一writer，
execution baseline仅临时记录于任务上下文。处理BP01 Scope and authority、
Execution boundary、Multi-agent and control boundary、Recovery and client observation
及有效ADR-BP01-001/002/003/007/008-R1全部关联原父并集：297父。82主来源与
全部原反边联合来源保留；其它808原父不因未选而免除。不要依赖未合并CT301–308。

## 适用权威输入

唯一设计输入是[完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：
member01原owner/authority key与事务矩阵，member02上述正文、关联闭矩阵与required cases，
五份有效ADR及实际关联BP01-009/010。BP02 completion、BP03原授权/Handling/Grant、
Accounting、BP04原Lease/Fencing/迁移/投递分别保原owner与真实适用phase；不是每次
操作固定运行所有服务，也不把架构已明但真实服务未部署自动归Blueprint缺口。
C1选择及[全域退出](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)保持。

## 交付、比较与边界

比较覆盖旧表、章节摘要与独立逐父/工作/来源三表，选第三路；复用原BP01两表、
CT270/280有效定位以及main既有有限组件，不重做包/旧suite。逐父保16列、逐源保10列
及所有原反边，追加当前predicate/owner/phase、精确direct/context、双向work与已有
真实子覆盖/剩余。primary/joint只表示来源选择，不自动等于当前direct；逐父审原源
语义，引用不足保context，确需其它r34原输入时显式列出补充位置，不补造旧边。
work按需求形成normal/single-fault/unknown/replay/phase预期，均not_executed/C3 open。

WorkOrder与AgentRun不同事实，同一WorkOrder key只序列化其树；授权/Grant key独立。
本次输出与预存输入、创建absence与原源存在、历史重放与新权限、fresh BP01 ownership
与BP04 fence、Handoff wait与criteria、Context completion和各owner settlement分别。
旧r27/r28模型不能被升格为r34真实source/current或durable实现。

## 所有权和白名单

12 tracked路径：STATUS.md、plans/README.md、本计划；contract_foundation下
R34_EXECUTION_DISPOSITION.md、CT309_REVIEW.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；traceability下
r34_execution_disposition.csv、r34_execution_work.csv、r34_execution_sources.csv。
私有可再生检查仅.checks/ct309-20261113/。其余只读，无其它writer。

## Non-goals、停止、偏差和剩余

不改Blueprint/原表/C1/机器/锁/AGENTS，不发行或接受r35/r36；Memory/Provider/
approval-use/Scenario方向已获owner批准进入独立r36发行/接受流程，本片不代行。无新包、安装、模型/SDK/密码/
VM/真实source/领域case或运行。其它BP01原父/全域C2C3仍开放，关联原父选中不等
其所在整节全部完成，也不加总重叠source覆盖当原子穷尽。

source不支持predicate、新owner/key/Scope、输入漂移、阶段自授权、必要finding
未闭时停止受影响写入，先修计划并保diff；回滚用新显式提交，不重写共享历史。
独立信任、真实source/current、OS/kernel/资源、运行及平台Gate未闭保持安装执行关闭。
当前无偏差；后继真实端点/持久化由App落实，但不能用App标签移走Contract缺规范。

## 验证、独立双审及发布

从原source反边独立推297集合，核原16/10列、来源当前位置/边界与理由；逐父direct/
context精确性由原需求而非计数证明。核全部原边、work父/source双向、补充原输入、
CSV唯一/列宽/往返/UTF8LF、实际12路径、新链接及git diff --check。未改旧组件不重跑
suite，已有有效证据仅保其范围。冻结实体精确candidate后由未参与设计实现者独立双审，
显式default/gpt-6-astra/high、fork_turns=none，只读取证/分析、不写文件、不运行作者
代码、不联网或建子代理。请求配置和不可见独立后端元数据分别说明。必要finding关闭
后登记结果、提交推送、核实际远端、创建并附加PR，最终人工合并。
