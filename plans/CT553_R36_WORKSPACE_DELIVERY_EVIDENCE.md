# CT553 r36 Workspace 完成消息的发布与接收证据

`in_progress`（有限 C3）。把 Context 已提交的发布意图接到独立发布和 Inbox
尝试记录，再由 CT552 的原义务 owner 消费精确接收证据。
[CT552](CT552_R36_WORKSPACE_COMPLETION_SETTLEMENT.md)

## 范围与权威

使用 accepted r36 member02 第 294–313 行、member08 第 19–27 和 66–97 行、
member11 第 43–44 行及 ADR-BP04-001-R1。在一个选定消息的两条路由上，
通过 Context 保护读取从原发布意图取得完成事实，派生与目标端点和准入绑定的消息。
Publication Reliability 以独立供给的 transport 观察和技术 Lease 写入不可变尝试。
Inbox Reliability 以独立送达证据写入不可变接收尝试。已知未派发的尝试不能证明送达。
可能派发后的新尝试须复用同一消息并具备显式幂等路由。相同身份的载荷漂移拒绝。
启用此配置的 CT552 结算入口要求对应的原接收尝试，并将其摘要和消息身份与最终回执、
义务后继、水位及发布意图一起提交。结算前故障保留接收尝试，结算后重试从受保护历史恢复。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT550 的持久意图验证和 CT552 的结算事务。旧
[发布与 Inbox 候选](../spec/contract/candidates/publication_v1/README.md)
提供尝试、重试和原 owner 分工对照。选用本地 SQLite 及独立保护观察验证夹具。
独立的路由配置选定本地日志 URI 及原初始化身份。实际传输、确认接收后的发布回执、
目标环境凭据、原 owner 生命周期和 member08 第 407–413 行的备份恢复另行验收。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0329 | B5-W0282 | workspace | partial，持久尝试、精确结算与故障后历史恢复。 |
| O-05-0330 | B5-W0283 | workspace | partial，可能派发和未证送达各留其原状态，阻止过早结算。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 的 `completion_store.py`、
`completion_delivery.py`、`test_completion_delivery.py`、`README.md`。

用 CPython 3.13.16 默认断言模式核无原提交、错消息与路由、保护证据缺失、
尝试重放与冲突、未知重试、部分接收、结算回滚及历史恢复。运行 Workspace 与
approval-use 组合并核两组原映射、路径、链接和 Git 空白检查。两位独立只读
reviewer 审精确 Git 候选。权威漂移或 P1/P2 开放时暂停接受，回滚用新显式提交。
