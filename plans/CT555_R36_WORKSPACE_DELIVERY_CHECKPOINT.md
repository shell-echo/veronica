# CT555 r36 Workspace 发布日志的独立恢复检查点

`accepted`（有限 C3）。为单路 Workspace 发布日志核对独立维护的持久检查点。
用 SQLite 原生备份和恢复复现同身份旧快照及两库提交中断。
[CT553](CT553_R36_WORKSPACE_DELIVERY_EVIDENCE.md) · [CT554](CT554_R36_WORKSPACE_PUBLICATION_RECEIPTS.md)

## 范围与权威

采用 accepted r36 member08 第 43–58、75–97、410–416 行、member11 第 43–44 行
和 ADR-BP04-007-R1。独立检查点库绑定原路由消息、选定日志 URI 和原初始化身份。
启用配置的日志以行数及明确排序的记录身份与摘要表示当前内容。各追加在原日志
写锁下验证当前检查点，再以预期当前值递增检查点。日志提交失败时，状态不一致
会阻止后续受影响操作。原日志被同身份旧快照替换时，新增发布、确认、
接收和日志读取均要求重新匹配该检查点。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT550 的 SQLite 事务和 CT553/CT554 的持久日志。备份与恢复的定向实验
使用 SQLite 原生 backup API 和独立临时文件。各 owner 的最终回执仍经原独立
授权恢复。原日志能否复用取决于检查点完全匹配。缺少任何一方的可验证状态
保持待恢复。实际恢复授权、完整恢复操作记录、目标环境故障域、双库同时
回滚和原 owner 正式验收留待后继。CT553/CT554 原配置与数据保持兼容。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-04-0612 | R4W-0612 | event append / pre-read parameters / post-read item / affected-authority operability | partial，验证一个发布日志的恢复字节必须匹配独立检查点。 |
| O-05-0330 | B5-W0283 | workspace | partial，失去已知可能派发记录或提交状态不一致时阻止受影响复用。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
和 `spec/contract/source_inputs/workspace_writer_r36/` 的 `completion_delivery.py`、
`delivery_checkpoint.py`、`test_delivery_checkpoint.py` 与 `README.md`。

CPython 3.13.16 默认断言模式执行旧和精确快照恢复、检查点缺失与替换、等行数
内容偏移、提交间故障和正常追加重放。核 Workspace 和 approval-use 组合、两个
原映射、路径、链接及 Git 空白。两位独立只读 reviewer 审精确候选，权威漂移或
P1/P2 开放时暂停验收。回滚用新显式提交。

## 验收

CPython 3.13.16、SQLite 3.53.1 和默认断言模式下，CT555 通过 8/8，
Workspace 通过 162/162，approval-use 通过 126/126，组合共 288/288。
核对两组原映射、九条白名单路径、八条相对链接和 Git 空白。语义和结构终审均为
P1/P2/P3 0/0/1。发布与 Inbox 精确重放在外部观察验证后重查选定检查点。
追加时排除新行复核既有记录，避免追加过程中对前驱的改写进入检查点。回归覆盖
两种重放中的检查点丢失以及带新摘要的前驱改写，并验证旧发布记录仍阻止不安全重试。

检查点先提交而日志提交失败时，后续复用保持待证，直到两边恢复到精确匹配的状态。
检查点写入失败时，本地日志追加回滚。接收方已提交的最终回执仍可按其独立准入冷读。
本片验证在调用前完成的 SQLite 文件恢复。外部观察首次持久化、运行中换库、双库同时
回滚及目标环境的恢复授权和各原权威收敛仍待验证。

P3 余项为含有效 Inbox 行的旧快照拒读，以及确认重放和知识读取在检查点故障及恢复后的
直接回归。无实施偏差。两组原父与工作仍为 `open`，原矩阵为 `out`，原案例为
`not_executed`。后继核目标环境传输、恢复及接收方原生命周期。
