# CT476 r36 Binding 使用时的当前决定读取

`accepted`（有限 C3）。将 CT475 决定日志的当前记录接入 CT473 的 Binding
和外部服务投影复核。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member01 第 30–31、93、99–105、116 行，
member03 第 171–185、197–221 行及 ADR-BP02-004-R2。承接 CT474 和 PV-W063、
PV-W069–070、PV-W075–076、PV-W078、PV-W109–110。调用方选择所需决定 Ref、
本地事件水位和切点。复核从所选独立决定日志读取正文和当前观察，核精确 Binding
与五组前置，并接独立投影日志的内容和读观察。旧决定、错误水位、正文或上下文
错配、撤销、所需投影缺失均阻新用。历史读取保留原回执。

三个日志为独立 SQLite 读切点。真实选择和决定授权、合法读取、跨 owner 时序、
实际发布、物理持久性、实际执行及 Gate 各按原规则验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `binding_decision_store.py`、
`tests/test_binding_decision_store.py` 和 `README.md`。

以 CPython 3.13.16 跑完整 Provider 套件，核三个只读日志、用后继替换旧决定、
同决定错水位/读上下文、撤销、投影缺失和原历史回执。核路径、工作、链接和
`git diff --check`，精确候选交独立双审。权威漂移、兼容失败、证据失效或 P1/P2
未闭时停止接受。回滚用新显式提交。偏差和 P3 余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件 178/178，含三项本片回归。
八路径、五链接、八项既有工作与 `git diff --check` 通过。独立补测以三个
只读连接验证各自事务、决定后继与撤销、错误当前水位与选定 Scope、连接拒读和历史恢复。

独立语义审查 P1/P2/P3 为 0/0/1，结构审查为 0/0/0。P3 余项是将正向状态
`revalidated` 和切点摘要格式的独立补测断言加入组合套件。无偏差。原父与案例为
`open` / `not_executed`。
