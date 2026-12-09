# CT554 r36 Workspace 发布确认与响应丢失恢复

`accepted`（有限 C3）。Publication Reliability 为已记录的发布尝试独立追加
确认回执。两条选定路由分别核消息字节、确认与重放。
[CT553](CT553_R36_WORKSPACE_DELIVERY_EVIDENCE.md)

## 范围与权威

采用 accepted r36 member02 第 294–313 行、member08 第 19–27、43–48、
66–97 行、member11 第 43–44 行及 ADR-BP04-001-R1。发布回执绑定原消息的精确
发布尝试、目标、载荷摘要、受保护确认和观察结果。确认使用 Publication 原写者的
独立当次授权。回执独立追加，精确重放无新写，改载荷的同一身份冲突。
丢失或缺失确认保留未知。冲突的确定结果保留两条事实并报告冲突。
确认成功后，Inbox 和结算仍分别核各自的证据与授权。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT553 选定日志、不可变记录和证据验证入口，并参照
[原发布候选](../spec/contract/candidates/publication_v1/README.md)的确认和知识归并。
用独立本地 SQLite 收件文件验证实际字节交付、丢失响应及重开后取得确认。
目标环境传输和凭据、真正原 owner 生命周期，以及同一日志的备份恢复留待对应验收。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0329 | B5-W0282 | workspace | partial，追加保护确认并核丢失响应后的独立恢复。 |
| O-05-0330 | B5-W0283 | workspace | partial，缺失或冲突的发布确认不推断为收到或结算。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
和 `spec/contract/source_inputs/workspace_writer_r36/` 的
`completion_delivery.py`、`test_publication_receipts.py`、`README.md`。

在 CPython 3.13.16 默认断言模式核实际本地字节、未提交来源、过早及错路由确认、
独立读写授权、冲突、写入故障、丢响应、重开和原 CT553 接收与结算。
运行 Workspace 与 approval-use 组合并核原映射、路径、链接和 Git 空白检查。
两位独立只读 reviewer 审精确候选。权威漂移或 P1/P2 开放时暂停接受。
回滚用新显式提交，验收时记录偏差和余项。

## 验收

CPython 3.13.16 默认断言模式通过 CT554 9/9、与 CT553 定向组合 19/19、
Workspace 154/154、含 approval-use 的组合 280/280。两组原映射、八条
白名单路径、八处相对链接和 Git 空白检查通过。语义终审 P1/P2/P3 为 0/0/1，
结构终审为 0/0/0。

两条路由的本地收件文件保存实际载荷、精确尝试摘要、确认身份和观察时间。丢失
响应后重读同一确认，替换确认身份或时间均拒绝。日志选择在追加、重放及知识返回前
重查。读写确认拒绝复用已绑定其他动作的授权，当前原确认写授权仅可精确回放。
独立授权后才报告载荷冲突。双路旧 CT553 持久记录经实跑仍支持原回放、Inbox 和
结算。缺少原 Context 读授权出处的旧记录在 CT554 入口停留待证。

P3 为选定日志全量核对的可用性限制。同一日志的无关损坏行会阻止完好尝试的确认
回放与知识读取。无实施偏差。两组原父与工作仍为 `open`，原矩阵为 `out`，
原案例为 `not_executed`。后继核真实传输、备份恢复和原 owner 生命周期。
