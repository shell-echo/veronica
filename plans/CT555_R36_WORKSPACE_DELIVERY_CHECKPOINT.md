# CT555 r36 Workspace 发布日志的独立恢复检查点

`in_progress`（有限 C3）。为单路 Workspace 发布日志核对独立维护的持久检查点。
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
