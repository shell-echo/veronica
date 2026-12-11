# CT473 r36 Binding 使用时的外部投影复核

`accepted`（有限 C3）。将 CT472 核出的投影与原源检查点接入 CT471 的
Binding 使用路径。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member03 第 157–178、189–227 行、
member09 第 15–31、123–131 行与 ADR-BP02-004-R2。关联 PV-W070、PV-W071–078、
PV-W080。有限 profile 下，要求两个独立本地日志选定相同的精确投影引用和
本次来源读切点，完整 scope 与 lineage 相符。显式使用决定须已经绑定该投影
切点及其它适用前置。撤销仍优先阻断新用，原历史回执仍在各自日志可查。两个
只读事务各有自己的切点。跨 owner 顺序与可信当前性、合法读取、真实 BP02 决定
来源或执行、持久化、激活、派发、fencing 与正式 Gate 各按原前置验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下 `binding_use_check.py`、
`tests/test_binding_use_check.py` 和 `README.md`。

CPython 3.13.16 默认模式运行 Provider 入口。核两库只读、精确投影及切点、
替换、后继和原源撤回、撤销优先和原回执。核白名单、链接、原工作、
`git diff --check` 及独立双审。输入漂移、证据失效、既有调用不兼容或 P1/P2
未闭时停止接受。回滚采用新显式提交。偏差及 P3 余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件 170/170，含五项组合回归。
八路径、五链接、十项既有工作和 `git diff --check` 通过。独立补测确认两个
只读事务各自结束、旧决定不接受新投影切点、精确新决定匹配切点，以及历史回执恢复。

独立语义审查 P1/P2/P3 为 0/0/0，结构审查为 0/0/1。P3 余项是把仅改变
lineage 的跨日志反例放入组合套件，独立补测已确认当前实现拒绝四个 lineage
维度的错配。无实施偏差。原父与案例为 `open` / `not_executed`。
