# CT551 r36 Workspace 端点安装与本地写入顺序

`accepted`（有限 C3）。在 CT550 单动作 Context 事务上验证一个选定端点的
持久 fencing 水位与合并提交在同一 SQLite 写顺序中生效。
[CT550](CT550_R36_WORKSPACE_CONTEXT_MERGE_COMMIT.md)

## 范围与权威

使用 accepted r36 member02 第 273–313 行、member08 第 209–241 行、member11
第 41–43 行与 ADR-BP04-010-R1。选定已知 SQLite 文件、固定 Workspace、Resource
use key、端点及顺序切点。复用 CT537 的选定安装形状，以及 CT548/CT549 两路来源
披露和动作认证。端点安装在 CT550 写事务边界走精确前驱比较，后继 generation
和本地序号须递增，token 须替换。在同一写事务读取持久水位后，旧 generation
的动作被阻止，合并提交要求证明中精确到该端点当前安装的原引用和序号，同时满足
CT537 的全选定端点比较。提交先行的结果由原独立读取准入恢复。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

沿用 CT550 的 SQLite 串行提交和 CT537 比较逻辑。旧 r28 Workspace boundary 提供
单 scope 安装和先后次序的参考。CT551 用新文件显式启用本地水位，现有 CT550 文件
可继续按其证据范围读取和比较。安装授权、原代际信息、其他端点证明与作用域由夹具
供给。实际来源、原生合并、物理端点与全作用域 fencing、发布结算留待对应验收。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0327 | B5-W0280 | workspace | partial，对一个端点在本地排序安装与写入，并保留先提交的历史。 |
| O-05-0328 | B5-W0281 | workspace | partial，本地提交消费锁内的精确当前水位及 CT549 证明。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`、
及 `spec/contract/source_inputs/workspace_writer_r36/` 的
`context_merge_store.py`、`test_context_merge_store.py`、`README.md`。

用 CPython 3.13.16 默认断言模式核缺失或错配安装、过时前驱及非递增后继、
两个实际事务次序、失败回滚、并发和重开，另核 CT550 文件及历史恢复。
运行 Workspace 与 approval-use 组合，校验工作映射、原状态、白名单、本地链接及
Git 空白检查。两位独立只读 reviewer 审精确候选，权威输入漂移或 P1/P2 开放时
暂停接受。用新提交回滚，接受时记录偏差和余项。

## 验收

CPython 3.13.16 默认断言模式定向 15/15、Workspace 126/126、含 approval-use
的组合 252/252。两组原父与工作、八条白名单路径、七处相对链接和 Git 空白
检查通过。语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。

首轮 P2 已关闭。浮点数、布尔值或错误来源等不能作为持久整数水位的前驱。
独立验证包括安装先行阻断、合并先行后的授权回放、安装遇 SQLite 提交锁的回滚，
以及原 CT550 文件兼容性。P3 余项为回归用例的线程信号早于安装连接实际请求写锁。
独立无等待写事务确认合并持锁，另外用反向竞态确认安装先行时旧动作受阻。

无实施偏差。两组原父和工作为 `open`，原矩阵为 `out`，原案例为
`not_executed`。后续补真实安装授权、跨端点物理顺序，以及 Context 发布与
Execution、Resource 两方结算。
