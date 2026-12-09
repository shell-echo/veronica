# CT550 r36 Workspace 合并的 Context 本地提交

`accepted`（有限 C3）。在 CT549 的完整复验入口之后，核一个已选
AgentRun 合并在 Context 自有 SQLite 夹具中的提交、同键撤回和历史恢复。
[CT549](CT549_R36_WORKSPACE_ENDPOINT_AUTHORITY_CHECKS.md)

## 范围与权威

以 accepted r36 member02 第 273–312 行、member08 第 209–234 行、member11
第 40–43 行和 ADR-BP01-010-R1、ADR-BP04-010-R1 为输入。
固定一个已选动作、一个 active assignment 和 Workspace 原 head。新合并在
Context 写事务内核 exact head 和 assignment，执行完整 CT548/CT549 比较，
共同持久化所选合并 revision、当前 head、assignment 消耗、请求幂等 claim、
原 Execution/Resource 准入及向两方发布的原意图。该事务与同键撤回串行。
回放走独立历史读取准入并恢复同一回执。预选 revision 和初始化状态由夹具提供。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT536 历史读取、CT549 复验及现有 Content Safety SQLite 的本地事务纪律。
旧 r28 Workspace boundary 参考本地撤回、消耗和故障语义。此次限制为新 r36
类型的单动作持久夹具。原 Context merge reducer、真实授权来源及发行、
端点侧安装与写入的物理顺序、跨 owner 的当前性和发布后实际结算另行验收。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0326 | B5-W0279 | workspace | partial，Context 同键撤回和消耗在本地事务中有序。 |
| O-05-0329 | B5-W0282 | workspace | partial，保留提交成员和发布意图，精确回放受独立读夹具约束。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
和 `spec/contract/source_inputs/workspace_writer_r36/` 下的
`context_merge_store.py`、`test_context_merge_store.py`、`README.md`。

用 CPython 3.13.16 默认断言模式核单独替换 head、缺失或否定来源、两侧序列、
并发提交、写入故障回滚、重开后的保护读取及精确历史回放。执行 Workspace 和
approval-use 组合测试，核对原父与工作、白名单、链接与 Git 空白检查。两位独立
只读 reviewer 复核精确候选。输入漂移或 P1/P2 开放时暂停接受。回滚用新显式提交。
验收时记录偏差和余项，以及原父与案例状态。

## 验收

CPython 3.13.16 默认断言模式通过定向 9/9、Workspace 120/120、含
approval-use 的组合 246/246。两组原父与工作、八条白名单路径、七处
新增相对链接及 Git 空白检查通过。语义和结构终审 P1/P2/P3 均为 0/0/0。

首轮 P2 已关闭。缺失的证据字段返回 `unresolved`。仓内回归分别省略
fencing、Context 观察和端点证明，两路终审逐一省略全部 14 个关键字证据，
确认无提交。独立探针另核实际 SQLite 提交遇锁回滚、同键回调重入及
提交前的读隔离，并核历史读取拒绝不匹配的准入或不完整的提交成员。

无实施偏差及开放 P3。两组原父及工作为 `open`，原矩阵为
`out`，原案例为 `not_executed`。后继核端点安装与实际作用域写入的顺序，
并补原生合并、真实来源及发布结算。
