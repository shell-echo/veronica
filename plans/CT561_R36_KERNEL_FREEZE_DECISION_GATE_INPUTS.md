# CT561 r36 独立冻结决定的 Gate 输入

`accepted`（有限 C3）。核同一 Kernel 的八项有序前置、独立 KernelFreezeGate
结果及选定的决定输入。

## 范围与权威

采用 accepted r36 member11 第 203–217、320–345 行，member12 第 5–54、129–141 行及
ADR-BP05-003-R1。BP05 Kernel Freeze Authority 为本片合成决定输入的消费者。其受保护
读取核九个精确当前通过结果。独立 KernelFreezeGate 结果绑定同一 Kernel、八项按原顺序
的结果、结论与证据。前置结果的有效窗口须覆盖该 Gate 执行和结果生效，另核消费当次的
保护证明。决定输入在独立选定的
不可变摘要中绑定 Kernel、该八前置、Gate 结果和零目标资格。

复用 CT559/CT560 的定义目录、结果与证据比较及当前信任存储，补决定消费专用目的。
Schema 可以核有序形状，精确结果关系、当次受保护证据与时间窗口需合成执行验证。
本片无新增依赖。完整主体原件、原政策与适用性、决定行为的授权、持久 CAS、发布、
正式 Gate 和目标环境读写留后继验收。
[首版适用性](CT560_R36_FIRST_KERNEL_BASELINE.md) · [冻结追溯](contract_foundation/R36_KERNEL_FREEZE_TRACE.md)

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_KERNEL_FREEZE_TRACE}.md` 和
`spec/contract/source_inputs/contract_subject_r36/{README.md,kernel_freeze_predecessors.py,test_kernel_freeze_predecessors.py}`。

本机 CPython 3.9 和 3.13 默认断言模式核九项受保护输入、次序、错项与陈旧、错误读取
目的、循环回引及原入口。核原表、路径、文档链接与 Git 空白。两位独立 reviewer 审查
精确候选。权威漂移、越界或 P1/P2 未关闭时停止接受，已提交内容用新提交回滚。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0761 | B5-W0714 | freeze-activation | partial | 决定输入绑定精确 Kernel 的不可变引用。 |
| O-05-0762 | B5-W0715 | freeze-activation | partial | 分别核 Gate 结果与决定输入中的相同八项原顺序。 |
| O-05-0763 | B5-W0716 | freeze-activation | partial | 决定消费独立当前通过的合成 KernelFreezeGate 结果与证据。 |
| O-05-0764 | B5-W0717 | freeze-activation | partial | 以选定空成员资格约束精确目标分支。 |
| O-05-0823 | B5-W0776 | fixtures | partial | 验证通过结果及其证据作为独立决定的合成消费输入。 |
| O-05-0824 | B5-W0777 | fixtures | partial | 验证输入缺失、未知、过期或错组合阻断。 |
| O-05-0826 | B5-W0779 | fixtures | partial | 零目标仍须消费全部结果及其适用义务。 |
| O-05-0833 | B5-W0786 | fixtures | partial | 检查 Kernel 引入已知未来 Gate 或候选决定身份的循环。 |

原父为 `open`，原案例为 `not_executed`。

## 验收

CPython 3.9.6 与 3.13.16 默认断言模式各通过 52 项相关测试，含 24 项本模块定向。
八条原义务与工作映射、八个白名单路径、七条新增链接及 Git 空白均核对。无实施偏差。

语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。已修正旧入口返回原因和到期夹具。
仓库现有用途负例一并改错九项，尚未固化逐项单错目的回归。独立补验确认九项任一
读取目的错误均阻断，第九项证据签名错误亦阻断。

首版和后继版均在显式零公开目标范围内通过九项合成输入比较。同一选定 Kernel、
八项原顺序、独立 Gate 结果与资格载体均需匹配。决定授权、持久写入与激活、正式 Gate
与目标环境证据仍待验收。原父为 `open`，原案例为 `not_executed`，全域 C2/C3 继续进行。
