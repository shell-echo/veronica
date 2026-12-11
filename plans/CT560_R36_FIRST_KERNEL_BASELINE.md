# CT560 r36 首个 Kernel 基线的迁移适用性

`accepted`（有限 C3）。在 CT559 八项前置比较中消费首版的正向排除证明。

## 范围与权威

采用 accepted r36 member11 第 182–217、320–335 行及 member12 第 22–42、75–89 行。
首个 Kernel baseline 用显式类型声明无前版，并绑定独立选定的 CompatibilityEvolutionGate
适用性规则。BP05 Gate Applicability Authority 在评估开始前确定前版迁移项的排除，
结果绑定不可变排除决定及实际通过的所有剩余义务。消费时另核独立选定的当次合成观察、
原发行方及保护证明，刷新观察后可继续消费同一有效结果。
八个 Gate 仍须有当前通过结果。保留原已有前版分支的编码和比较行为。

复用 CT511 的目录与义务约束、CT559 的证据及八项组合比较。通用 Schema 可限制对象形状，
首版排除还须对照独立定义选定、作用域、发行方及全部剩余义务。本片无新增依赖。
目标环境中规则与决定的实际来源、合法读取、完整 Support/迁移原件、正式 Gate 与独立
冻结决定留后继验收。
[CT559](CT559_R36_KERNEL_FREEZE_PREDECESSORS.md) · [冻结追溯](contract_foundation/R36_KERNEL_FREEZE_TRACE.md)

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_KERNEL_FREEZE_TRACE}.md` 和
`spec/contract/source_inputs/contract_subject_r36/{README.md,kernel_freeze_predecessors.py,test_kernel_freeze_predecessors.py}`。

本机 CPython 3.9 与 3.13 默认断言模式核首版完整八项、精确排除、其余必需义务、错发、
过期、撤回、错组合和已有前版兼容性。核工作表、原父处置、路径、链接和 Git 空白。
双独立审查精确候选。权威漂移、越界或 P1/P2 未关闭时停止接受，已提交内容用新提交回滚。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0644 | B5-W0597 | gate-catalog | partial | 比较独立选定的规则与首版的合成排除记录。 |
| O-05-0747 | B5-W0700 | freeze-input | partial | 在八项前置中消费同一首版 Kernel 的当前兼容结果与排除证明。 |
| O-05-0755 | B5-W0708 | freeze-input | partial | 排除覆盖及其余必需结论逐项核对。 |
| O-05-0796 | B5-W0749 | compatibility | partial | 显式无前版仅排除前版迁移项，保留其余义务。 |

原父为 `open`，原案例为 `not_executed`。

## 验收

初始 CPython 3.9.6 与 3.13.16 默认断言模式各通过 45 项相关回归。最终改动涉及
排除决定、当次观察与同模块夹具，两版最终定向各通过 18 项。核 4 条原工项映射、
8 条白名单路径、7 条新增链接与 Git 空白。无实施偏差。

语义与结构独立终审均为 P1/P2/P3 0/0/1。首轮 P2 已关闭。消费在两个时点可复用
同一仍有效结果和不可变排除决定，并独立认证各次读取的当前观察。P3 为仓内当前观察
证明异常及首版剩余成员证据的直接负例覆盖。独立补验已拒绝错选、陈旧、撤回、过期、
错发行者、缺证明、借用决定证明、错误签名和缺成员证据。

首版在显式零目标范围内只排除前版迁移，八项 Gate 及兼容性其余义务全部适用。原父
继续为 `open`，原案例为 `not_executed`。目标环境的原规则、当前读取、正式 Gate
和独立冻结决定仍待验收。全域 C2/C3 继续进行。
