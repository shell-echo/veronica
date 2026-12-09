# CT542 r36 Workspace 内容安全的内容角色与当次有效性

`accepted`（有限 C3）。承接 [CT541](CT541_R36_WORKSPACE_CONTENT_SAFETY.md)。

## 范围与权威

按 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36，核 member02
第 146–159、278–286 行、member07 第 19–23、33–89、92–125 行、member11 第 36、42 行及
`ADR-BP03R3-001-R1`。在同一次待执行 Workspace 合并中，独立比较 BP01 各贡献 cut 的
声明角色、指令优先级引用以及 Content Safety Authority 的当前决定观察。决定摘要同时
绑定 BP01 输入和签发/到期界限。有限样例使用同一尺度的非负整数 tick，核 `issued_at <= now < expires_at`。
原决定观察须在原选定 cut 解析为一个精确当前头。缺失、漂移、未生效、到期和多头均阻止
正向比较。已有 Handling 与最终 OAD 顺序继续独立核验。

采用 Context 候选对来源角色和先后规则分开引用的边界，复用 Workspace 的合成来源与动作
形状。真实时钟、认证和合法读取、原角色与优先级的计算、唯一当前头的签发及存储、完整
原生载荷和实际动作由对应阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，核适用内容安全决定的原角色、优先级及当前处置。 |
| O-05-0328 | B5-W0281 | workspace | partial，同次待执行动作核一份精确且有效的当前内容安全决定。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下的 `handling_coverage.py`、
`merge_preconditions.py`、`test_merge_preconditions.py`、`README.md`。

CPython 3.13.16 默认断言模式执行 Workspace 定向与 approval-use 组合。核当次角色和独立优先级、
重排或漂移、误用已执行动作、时间边界、无头或多头、被替换版本和不适用分支。
核两组来源、原父、工作与矩阵、白名单、链接和 `git diff --check`。两位独立只读 reviewer
审精确候选。权威漂移或 P1/P2 开放时暂停接受。用新显式提交回滚，偏差和余项随验收记录。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 57/57，含 approval-use 的组合 183/183。
语义和结构独立审查均复核定向 57/57，另分别通过 80 项和 32 项独立入口断言。九条路径、
两组来源与工作映射、14 处相对链接及 Git 空白检查通过。

语义审查 P1/P2/P3 为 0/0/1，结构审查为 0/0/2。共同 P3 为极大整数时间在摘要序列化时
可抛 `ValueError`，待明确时间编码范围或归入 `unresolved`。结构 P3 另记录仓内缺少真正
`committed` 动作及不适用分支仅携带多余证据的回归。独立检查已验证两者为 `unresolved`。

无实施偏差。两组原父与工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
