# CT557 r36 同一次 Workspace 合并的双路发布

`accepted`（有限 C3）。Context 在一次 SQLite 事务中提交合并和一条包含
Execution、Resource 两个精确目的地的 Outbox。两路各自获准读取、发布及结算。

## 范围与权威

采用 accepted r36 member02 第 294–313 行、member04 第 119–130 行、member08 第 17–28、
43–48、65–97 行、member11 第 31、43–44 行，及 ADR-BP01-010-R1、ADR-BP04-001-R1。
member02 要求两位原 owner 独立收敛同次合并的精确准入，member08 要求一条不可变
Outbox 随源提交。候选把按 owner 固定顺序的两路规范化载荷和各自的准入置于同一
Outbox。路由消息身份绑定整个记录和该路精确内容，独立选择的读取验证器核完整
发布读取准入及其精确消息身份。
每路独立保存尝试、确认、Inbox 及结算。无跨库事务。复用 CT556 的路由字段、
SQLite 事务及 CT553–CT555 的日志与接收机制。既有单路格式按原入口读取。

对 O-04-0059、O-04-0061、O-04-0067 至 O-04-0071、O-05-0317、O-05-0329 与
O-05-0330 核有限关系。原工项与案例保持 `open` 和 `not_executed`。真实来源、
权威读、实际传输、跨 owner fencing、端点故障域、正式同版 Conformance 和 Gate 继续取证。
[发布矩阵](contract_foundation/R36_BP04_PUBLICATION_C3.md) · [Workspace 追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
以及 `spec/contract/source_inputs/workspace_writer_r36/` 下的 `README.md`、
`context_outbox.py`、`context_merge_store.py`、`completion_delivery.py`、
`completion_store.py` 与 `test_outbox_destinations.py`。

CPython 3.13.16 默认断言模式核两路同源提交、缺路及错路、同一授权身份复用、
独立发布准入、一路丢失或回滚时另一方结算、恢复和旧配置。运行 Workspace、
approval-use 组合并核原映射、路径、链接和 Git 空白。两位独立只读 reviewer 核
精确候选。权威漂移或 P1/P2 开放时暂停接受，回滚用新显式提交。

## 验收

CPython 3.13.16、SQLite 3.53.1 默认断言模式下，定向 6/6、Workspace 176/176、
approval-use 126/126，组合 302/302。核 10 组原映射、11 条白名单路径、7 条新增
相对链接和 Git 空白。语义和结构终审均为 P1/P2/P3 0/0/1。

两路的来源事务相同，分别绑定原准入、消息、排序键和幂等标识。读准入验证器核
完整证明，拒绝跨路改绑。发布日志绑定完整 Outbox，更改另一条路由时原日志拒绝
重开。缺一条准入时整个提交待证，Context 写入故障时原行和当前头保持。Resource
日志在持久写入后离线时，Execution 可以结算，Resource 恢复原日志后可以结算。
接收方独立准入可以在来源和投递日志离线时冷读已提交回执。旧单路精确重放通过。

P3 余项为撤回发布读取准入后的重放、Context 回滚后两路入口的直接拒绝、以及一方
接收事务回滚时另一方结算的组合断言。无实施偏差。10 组原工项均为 `open`，原矩阵
为 `out`，原案例为 `not_executed`。后继核目标环境的真实传输、故障恢复和原 owner 生命周期。
