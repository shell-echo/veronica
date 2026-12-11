# CT547 r36 Workspace 合并的 BP01 持久来源读取

`accepted`（有限 C3）。承接 CT546，将扩展 BP01 披露接到可重开的本地只读来源。
[CT546](CT546_R36_WORKSPACE_CONTEXT_DISCLOSURE.md)

## 范围与权威

按 accepted r36 member02 第 148–168、176–180、211–218、278–286 行，member07
第 19–27、92–112 行，member06 第 88–103、134–144 行及 member11 第 36、42 行，
从一个预置的 BP01 持久来源读取当次披露。在同一个 SQLite 查询快照中，按独立配置的
合并命令、环境和消费端点取得唯一当前披露切点及其记录。核已准入披露的精确原切点、
载荷摘要、记录顺序、源治理头、角色和优先级后交给 CT546 的读证据签名与消费。
每次请求从独立配置的本地数据库文件重开只读连接，避免继承其他 SQLite 游标的旧快照。
[原文与工作](CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md#原文与工作)

CT60 的 r27 查询限定于 Conversation 或 Memory。CT544 以 SQLite 管 Content Safety
决定，持有另一个 owner 的 key 和载荷。采用同一标准库 SQLite 快照能力，复用 CT546
字节编码和贡献验证，BP01 仅有独立的本地查询表面。换头、撤销、错位和损坏时停读。
测试使用真实本地文件与独立装载记录，原 BP01 写入服务、信任配置、外部合法读取、实际
合并和 fencing 依对应阶段验收。目标环境与依赖锁见 AP00 后继。
[收口顺序](contract_foundation/CONTRACT_CLOSEOUT.md#当前五项明确未决输入)

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-01-0195 | BR36-P-0195 | Workspace and results / Workspace contribution consumption | partial，读一组精确当前披露的有序切点。 |
| O-01-0196 | BR36-P-0196 | Workspace and results / Workspace contribution consumption | partial，从持久记录核同切点源治理头和贡献摘要。 |
| O-03R3-0006 | BT-W0006 | scope-authority | partial，扩展 BP01 响应的载荷取自配置的 Context 来源。 |
| O-05-0322 | B5-W0275 | workspace | partial，来源记录缺损或披露失效时阻止合并正向比较。 |
| O-05-0328 | B5-W0281 | workspace | partial，合并比较消费 BP01 当前披露，实际边界另验。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md`，以及
`spec/contract/source_inputs/workspace_writer_r36/` 下的
`context_source_store.py`、`test_context_source_store.py` 和 `README.md`。

CPython 3.13.16 默认断言模式执行 Workspace 定向及 approval-use 组合。核只读重开、
独立连接更换当前源、WAL 旧游标、撤销及历史回放、错误范围、重复或损坏记录、SQLite 失败闭合。
通过 CT546 合并入口验证当前来源成功、旧来源不可复用，并核原父、工作、矩阵、白名单、
相对链接及 `git diff --check`。两个独立只读 reviewer 审精确候选。权威输入漂移或 P1/P2
开放时暂停接受。回滚采用新显式提交，偏差和余项随验收记录。

## 验收

CPython 3.13.16 默认断言模式下，本片文件定向 8/8、Workspace 93/93、含 approval-use
的组合 219/219。五组原父和工作、八条白名单路径、八处新增相对链接和 Git 空白检查通过。
首审发现 WAL 中未读完的旧游标能保留旧快照。修订后每次查询自行建立只读连接，回归
确认另一个连接仍看到旧切点时，新查询已拒旧取新。语义与结构独立终审分别为
P1/P2/P3 0/0/1 和 0/0/2。

P3 余项为组合入口缺少固定有效准入和切点、单独破坏持久载荷的用例，以及 README
仍有一处将调用方提供的数据库路径写作连接。本片独立读用例已覆盖载荷损坏。

无实施偏差。五组原父和工作仍为 `open`，原矩阵为 `out`，原案例为 `not_executed`。
后继需验证不同 owner 的当前观察在实际合并边界如何复核，以及实际端点的信任和动作结果。
