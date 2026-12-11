# CT553 r36 Workspace 完成消息的发布与接收证据

`accepted`（有限 C3）。把 Context 已提交的发布意图接到独立发布和 Inbox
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
目标环境凭据、原 owner 生命周期和 member08 第 410–416 行的备份恢复另行验收。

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

## 验收

CPython 3.13.16 默认断言模式通过 CT553 10/10、CT552 与 CT553 定向组合
19/19、Workspace 145/145、含 approval-use 的组合 271/271。两组原映射、九条
白名单路径、八处相对链接及 Git 空白检查通过。语义和结构终审的范围内
P1/P2/P3 均为 0/0/1。

已关闭同消息新日志绕过重试、两类写入授权、旧 Lease 回放和新 Lease 当前性
及日志离线时的冷启动历史恢复问题。两类追加及只读接收证据均检查独立选定的
日志。结算后可从原 owner 的持久记录独立恢复回执，CT552 旧格式经复验兼容。

结构 P3 为仓内回归尚缺操作中途变更日志选择的情况，终审在两个路由独立复验通过。
语义终审复现同一日志的旧快照仍可沿用初始身份，使恢复前被拦截的非幂等尝试在
恢复后可记录。备份恢复仍须依 member08 第 410–416 行接入权威检查点，并阻止
状态未知时的复用。原最终回执在该实验中仍能独立恢复。

无实施偏差。两组原父与工作仍为 `open`，原矩阵为 `out`，原案例为
`not_executed`。后继取得传输与确认回执并核原 owner 生命周期。
