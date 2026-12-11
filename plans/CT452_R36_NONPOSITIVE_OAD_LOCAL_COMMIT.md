# CT452 r36 非正向 OAD 本地记录

`accepted`（有限 C3）。为已选定 reservation 的 denied 或 unresolved OAD
记录不可变决定、自己独立的 current、请求处置和 pending publication。原
reservation 及 grant use-state 水位可供后继显式 release 精确比较。

## 范围与权威

以 CT312 的 accepted r36 member04 第 119–140、781–789、807–814、
828–844 行及有效 ADR-BP03-002-R2 为准，承接 CT448–451，关联
OU36-K03/K06/K09/K11 与 A7。私有 profile 以 independently selected
exact reservation 的有限额度关口为输入，核两份原决定、reason 观察和 exact
原命令。与 authorized OAD 共用原 OAD request kind、claim 空间及 OAD identity
去重。可只读恢复原非正向回执和义务。保持 committed reservation、release、
消费的旧字节表示，并补跨用例的实际顺序。

非有限额度的发行、没有 exact 原 reservation 的其它拒绝分支、需额外
expected-audit 的非正向结果、完整授权策略、真实来源/合法读取、实际投递、物理
事务和运行 Gate 待后继验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 及
`spec/contract/source_inputs/approval_use_r36/` 下的 `nonpositive.py`、
`reservation_store.py`、`tests/test_nonpositive.py`、`README.md`。

用本机 CPython 3.13.16 / SQLite 3.53.1 验证两个 outcome、保持水位、
OAD claim 同域、显式 release 后继、差异拒绝、故障回滚和只读重开恢复。
核工作引用、链接、路径和 `git diff --check`，候选交两位独立 reviewer。
输入或历史漂移、P1/P2 未闭时停止受影响接受，保留差异。回滚用新显式提交。
原父、工作和 A1–A15 按原状态。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 定向套件 58/58，含 8 项本片测试。
两种非正向结果保原水位，随后显式 release 仍能比较原 reservation。
实测共用 OAD claim、拒绝未知审计适用性和错配输入、发布失败回滚及只读恢复。

独立语义审查 P1/P2/P3 为 0/0/1，结构为 0/0/0。P3 为 release 后新 OAD
遭拒并同时恢复旧 denied 结果的顺序断言。九路径、链接、工作引用和
`git diff --check` 通过。无偏差。原 139 父、43 工作及 A1–A15 保持
`open` / `not_executed`。完整其它分支、真实来源、读取、投递与物理持久性
待独立验收。
