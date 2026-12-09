# CT558 r36 Workspace 传输和收件的受保护观察

`accepted`（有限 C3）。为 CT557 双路的传输、确认和收件证据补可执行匹配，
在本机验证独立进程收到并持久化精确消息字节后的回执恢复。

## 范围与权威

采用 accepted r36 member02 第 306–313 行、member08 第 43–48、75–93 行和
member11 第 43–44 行，以及 ADR-BP04-001-R1。每种观察核独立选定发行方、来源 cut、
规范化动作摘要和受保护载荷摘要。动作摘要绑定该路原消息、尝试、时间或结果。调用
原发布和 Inbox 写入入口，由选定读取方提供精确证据快照。单一来源结果的变化不能
伪造另一种观察。观察验证入口由现有 CT553/CT554 回调消费。

复用 SQLite 和 CPython 现有进程通信。单次测试用有界标准输入传输，收端用独立
SQLite 文件提交；一次子进程退出使响应丢失，后续独立读取恢复精确内容。与既有
同进程邮箱相比覆盖进程退出窗口，部署型 broker、网络和持久化方案留给 AP00 选型。
目标环境的信任服务、合法读取、恢复授权、实际端点 enforcement 和 Gate 仍待交付。
关联 O-04-0074、O-04-0081、O-04-0092、O-05-0329、O-05-0330。
[Workspace 追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md) · [CT557](CT557_R36_WORKSPACE_OUTBOX_DESTINATIONS.md)

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md` 和
`spec/contract/source_inputs/workspace_writer_r36/{README.md,delivery_observations.py,test_delivery_observations.py}`。

CPython 3.13.16 默认断言模式核独立进程、载荷变化、来源变化、尝试和路由替换、
丢响应后恢复、两方 Inbox 和独立结算。核 Workspace 与 approval-use 组合、原映射、
路径、链接、Git 空白。两位独立只读 reviewer 核精确候选，权威漂移或 P1/P2 开放
时暂停接受。临时文件经测试夹具清理，回滚用新显式提交。原工项和原案例继续开放。

## 验收

CPython 3.13.16、SQLite 3.53.1 默认断言模式下，Workspace 179/179，approval-use
126/126，组合 305/305。最终夹具改动定向复验 3/3。核对 5 组原映射、8 条白名单
路径、7 条新增相对链接和 Git 空白。语义与结构终审均为 P1/P2/P3 0/0/0。

实际本机子进程收到精确载荷后提交原字节、传输动作摘要、回执身份、观察时间与结果。
一次提交后退出丢失响应，独立读取从已提交记录重建确认和收件观察。更改载荷、来源 cut、
动作或同身份引用修订时，验证器拒绝失配。两路分别通过确认记录、确认精确重放、Inbox
写入和接收方结算。

无实施偏差。跨进程用例仍可补联合的发布与 Inbox 重放及结算唯一性断言。五组原工项
为 `open`，原矩阵为 `out`，原案例为 `not_executed`。目标环境的发行方认证、授权读取、
实际传输、恢复授权和原 owner 生命周期待相应验收。
