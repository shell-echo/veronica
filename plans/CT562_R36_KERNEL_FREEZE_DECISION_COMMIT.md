# CT562 r36 独立冻结决定的本地提交

`accepted`（有限 C3）。将显式零目标的独立冻结决定及其发布意图写入
Kernel Freeze Authority 自有的本地 SQLite 日志。

## 范围与权威

采用 accepted r36 member12 第 5–18、44–72、129–141 行及 ADR-BP05-003-R1。
复用 CT561 对首版及后继版的九项结果比较。在同一次决定事务内核独立选定的
支持政策、精确授权主体、绑定全部请求的 BP03 合成许可、当前/缺席前驱与请求
身份。正向决定带摘要、理由、行动者、支持与过期条件。在同一事务写决定、
当前头及含确切空激活集合的发布意图。同一历史请求在单独当前读取证明下恢复。
冲突请求、未验证证据及无许可输入阻断写入。

沿用现有 SQLite 立即写事务和恢复思路。CT53 的 r27 串行夹具用于比较行为，
数据库事务用于并发 CAS 与故障回滚验证。本片无新增依赖。实际发行方服务、
拒绝及未决决定的持久流程、撤回后的实际消费与恢复、非空目标、跨 owner 顺序、
BP04 投递、目标环境及正式 Gate 证据留后继验收。
[CT561](CT561_R36_KERNEL_FREEZE_DECISION_GATE_INPUTS.md) ·
[冻结追溯](contract_foundation/R36_KERNEL_FREEZE_TRACE.md)

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_KERNEL_FREEZE_TRACE}.md` 和
`spec/contract/source_inputs/contract_subject_r36/{README.md,kernel_freeze_decision_store.py,kernel_freeze_predecessors.py,test_kernel_freeze_decision_store.py,test_kernel_freeze_predecessors.py}`。
与 CT561 共用保护读取的一致性检查。测试共用的构造器允许新评估使用新结果身份。

本机 CPython 3.9 和 3.13 默认断言模式核首次提交、期望头替换、竞争提交、各成员
故障回滚、受保护历史重读、复用请求冲突及授权/证据/期限的隔离负例。验证原表、
白名单、链接和 Git 空白。两位独立 reviewer 审查精确候选。权威漂移、越界或 P1/P2
未关闭时停止接受，已提交变更用显式新提交回滚。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0765 | B5-W0718 | freeze-activation | partial | 消费当前合成 BP05 支持政策及精确 BP03 许可。 |
| O-05-0766 | B5-W0719 | freeze-activation | partial | 理由进入请求与持久决定摘要。 |
| O-05-0767 | B5-W0720 | freeze-activation | partial | 行动者与选定政策、作用域及签过的许可绑定。 |
| O-05-0768 | B5-W0721 | freeze-activation | partial | 单流唯一请求及受保护历史恢复。 |
| O-05-0769 | B5-W0722 | freeze-activation | partial | 规范摘要覆盖全部命令与持久结果。 |
| O-05-0770 | B5-W0723 | freeze-activation | partial | 事务校验缺席或精确当前头。 |
| O-05-0771 | B5-W0724 | freeze-activation | partial | 核决策时刻和支持、结果有效窗口。 |
| O-05-0774 | B5-W0727 | freeze-activation | partial | 同一 SQLite 事务提交不可变决定及当前头。 |
| O-05-0775 | B5-W0728 | freeze-activation | partial | 显式零目标分支随决定写入精确空集合。 |
| O-05-0776 | B5-W0729 | freeze-activation | partial | 精确逻辑发布意图同事务持久化。 |

原父为 `open`，原案例为 `not_executed`。

## 验收

CPython 3.9.6 与 3.13.16 默认断言模式各通过 39 项相关测试，含本片 8 项、
冻结前置与决定输入 24 项、受保护内联证据 7 项。核十组原映射、十个白名单路径、
七条新增相对链接及 Git 空白。无实施偏差。

最终独立语义和结构复核均为 P1/P2/P3 0/0/0。已修正当前支持政策观察、保留输出身份、
历史恢复时序、同一引用的摘要和完整记录冲突，以及持久 Gate 结果引用冲突。测试核第一笔
提交、精确后继、并发争用及三个写入点失败后的全量回滚。关闭并重开 SQLite 后用独立读
证明恢复同一历史结果。发布意图与决定、当前头同事务，包含精确空激活集合。

跨评估夹具仍会复用没有进入本片决定日志的合成执行、观察和证据身份，实际权威生命周期、
撤回后的新使用、非空目标、投递及正式 Gate 待验收。十条原父仍为 `open`，原案例为
`not_executed`。全域 C2/C3 继续进行。
