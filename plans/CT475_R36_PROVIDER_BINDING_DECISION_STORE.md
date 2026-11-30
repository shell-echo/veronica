# CT475 r36 Binding 生命周期决定的本地提交与读取

`accepted`（有限 C3）。记录已经独立选定的 BP02 使用或撤销决定，核适用
状态和待发布义务同提交，并提供单一只读当前切点。

## 范围与权威

采用 CT312 选定的 accepted r36。依据 member01 第 30–31、93、99–105、
111–116 行、member03 第 171–181、189–204 行以及 ADR-BP02-004-R2。承接
CT474、PV-W063、PV-W069–070、PV-W078、PV-W109–110。每个测试日志预先
选定一个不可变 Binding subject 和该日志的决定身份。接收两份独立提供的适用决定，
比较精确内容及 subject，以复用的 SQLite 日志同时记录不可变决定、唯一状态修订、
当前 slot 和待发布义务。测试使用日志的比较/请求关联机制验证回滚和历史恢复。
当前读取须独立选择决定 Ref 与本地 head，并核完整日志。旧决定只作历史恢复。

本片保留 CT471 的私有决定形状。日志 guard 与请求关联属于测试机制。普通 Binding
决定的正式请求字段、状态全集、策略、真实来源认证、合法读取、跨 owner 当前性、
实际发布、物理持久性、执行及 Gate 按各自权威验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下 `binding_use_check.py`、
`binding_decision_store.py`、`tests/test_binding_decision_store.py` 和 `README.md`。

用 CPython 3.13.16 跑 Provider 入口，核选定 subject、内容、事务成员失败、当前
决定和历史读取、撤销后拒旧决定，并用现有消费入口验证本地切点。核路径、链接、
既有工作、`git diff --check` 与独立双审。输入漂移、证据失效、兼容失败或 P1/P2
未闭时停止接受，保留差异。回滚用新显式提交，偏差和 P3 余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件通过 175/175，含五项本片
测试。九路径、五链接、六项既有工作与 `git diff --check` 通过。独立补测分别
注入撤销事务的四个写入点，确认整体回滚及原决定可读。撤销成功后历史重放保留
原回执，当前消费返回 `blocked / binding-use-revoked`。

独立语义和结构审查均为 P1/P2/P3 0/0/0。无偏差或 P3 余项。原父与案例为
`open` / `not_executed`。
