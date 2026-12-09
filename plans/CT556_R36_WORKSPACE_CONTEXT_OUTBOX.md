# CT556 r36 Workspace Context 的事务 Outbox

`accepted`（有限 C3）。选定的一次 Workspace merge 在 Context 提交中写入一条
规范化 Outbox 记录。分别验证 Execution 和 Resource 路由的发布尝试消费边界。

## 范围与权威

采用 accepted r36 member02 第 294–313 行、member04 第 119–130 行、member08 第 17–28、
43–48、65–81 行，member11 第 43 行及 ADR-BP01-010-R1、ADR-BP04-001-R1。关联 `O-04-0055` 至
`O-04-0071` 的 Outbox 字段、同事务及精确发布尝试关系，以及 `O-05-0329` 的
丢响应与回放案例。双路同一来源的完整发布计划仍需明确可验证的记录和路由关系。
[原发布矩阵](contract_foundation/R36_BP04_PUBLICATION_C3.md) · [Workspace 追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT550 的 Context 本地事务及 CT553–CT555 的独立发布和收件边界。复用
现有规范化消息载荷。来源事务以本地 Context 合并命令和来源的确定性摘要标识。
每条记录由目的地、用途、来源及原准入、消息字节摘要与长度、局部排序键、
幂等标识和发布授权与 Handling 引用组成。发布授权和 Handling 通过选定路由的
独立精确模拟准入提供。原记录随 Context 合并原子提交。发布尝试的消息
身份绑定完整 Outbox，读取要求独立的当前 Context 读取准入。选定 Outbox 的
接收方结算要求原 Inbox 尝试，历史回执仍经独立历史准入读取。老配置保留原记录。

现有 SQLite 足以核本地原子提交边界，复用原事务和内置摘要实现。目标环境的
真实作者与读取授权、物理传输、跨 owner fencing、恢复、Profile 和正式验收留待后继。
本片不增加依赖或面向 Application 的公共格式。原 CSV、矩阵和案例状态保持现有值。

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
和 `spec/contract/source_inputs/workspace_writer_r36/` 的 `README.md`、`context_outbox.py`、
`context_merge_store.py`、`completion_delivery.py`、`completion_store.py` 和 `test_context_outbox.py`。

CPython 3.13.16 默认断言模式分别核两条路由的确切记录、独立前置、错路、原子回滚、读取准入、
旧格式及重启后重放。执行 Workspace 和 approval-use 组合、原映射、路径、链接与 Git 空白核对。
两位独立只读 reviewer 审精确候选。权威漂移或 P1/P2 开放时暂停验收，回滚使用新显式提交。

## 验收

CPython 3.13.16、SQLite 3.53.1 和默认断言模式下，CT556 通过 8/8，Workspace
通过 170/170，approval-use 通过 126/126，组合共 296/296。核对 18 组原映射、
11 条白名单路径、7 条相对链接和 Git 空白。语义和结构终审均为 P1/P2/P3 0/0/1。

Execution 与 Resource 分别验证精确 Outbox 原子提交、发布、Inbox 和接收方历史。
选定 Outbox 的配置拒绝无 Inbox 的冷读旧回执与新建结算，原配置仍可读取原回执。
发布日志初始化和重开均绑定精确合并命令。合并、发出、读取和确认各自消费适用授权，
已经识别的跨动作复用按授权身份拒绝，包括同身份下替换版本或摘要的反例。

P3 余项为 Outbox 配置中 Context 读取与历史日志授权身份变体的直接回归。结构复核
已独立检查日志比较的 26 条断言。无实施偏差。原父和工作为 `open`，原矩阵为 `out`，
原案例为 `not_executed`。后继补同一来源的双路发布约束与真实授权、传输及恢复证据。
