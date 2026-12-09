# CT544 r36 Workspace 内容安全决定的持久当前头

`accepted`（有限 C3）。承接 [CT543](CT543_R36_WORKSPACE_SAFETY_SOURCE_READS.md)。

## 范围与权威

采用 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36。按 member07
第 33–89、92–108 行、member02 第 278–286 行、member11 第 36、42 行及
`ADR-BP03R3-001-R1`，为一个精确 Workspace 合并命令的 Content Safety Authority 决定键
提交已选定的有限决定载荷。一次本地 SQLite 事务检查预期空位或精确前驱，同时写入不可变
记录、幂等身份和当前头。并发首发与后继各只能成功一次，已提交的重复请求只返回历史记录。
受保护读取通过原数据库快照取得决定头字节，局部事务失败不留下新当前头。

CT26 的内存候选直接锁 r27 及数字 revision，Provider 的 SQLite 发行绑定 BP04 的事实类型，
Evidence Trust 与 Gate 日志绑定各自决定及验证类型。本片复用 Workspace 的精确引用、有限
载荷摘要和受保护响应编码，使用标准库 SQLite 的单 owner 提交及恢复边界。当前仓库的
CT543 读入口使用注入式适配器。后继仍需独立验证真实写入前置、目标环境信任配置、原服务、
外部认证、完整原生载荷、正式 Conformance 和实际动作。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-03R3-0067 | BT-W0067 | decision-discipline | partial，比较预期空位并持久提交初始头。 |
| O-03R3-0068 | BT-W0068 | decision-discipline | partial，相同请求返回不刷新当前性的历史回执。 |
| O-03R3-0069 | BT-W0069 | decision-discipline | partial，拒同键同请求的不同载荷。 |
| O-03R3-0073 | BT-W0073 | decision-discipline | partial，核精确前驱并持久替换同一当前头。 |
| O-03R3-0079 | BT-W0079 | decision-discipline | partial，不同连接竞争同一前驱仅一项提交。 |
| O-03R3-0080 | BT-W0080 | decision-discipline | partial，拒绝后继阻止旧正向头的当次读取。 |
| O-05-0322 | B5-W0275 | workspace | partial，比较持久来源中的精确许可或拒绝。 |
| O-05-0328 | B5-W0281 | workspace | partial，受保护来源读取消费本地决定快照。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下 `C2_C3_COMPLETION_PATH.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下 `handling_coverage.py`、
`safety_source_access.py`、`content_safety_store.py`、`test_content_safety_store.py`、`README.md`。

用 CPython 3.13.16 默认断言模式运行定向和 approval-use 组合。核精确回放、旧头拒绝、
首发和后继竞争、故障回滚、损坏检测、关闭连接后的读取及从已授权读取入口消费。
核原表、白名单、相对链接及 `git diff --check`。两位独立 reviewer 审精确候选。
权威漂移或 P1/P2 未关闭时暂停接受。回滚采用新显式提交，偏差及余项随验收记录。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 74/74，含 approval-use 的组合 200/200。
主会话验证文件重开和文件连接竞争。独立语义复核通过 72 项内存定向，结构复核通过
4 项受影响内存定向，并从正常入口注入 SQLite 读取故障。十条白名单路径、八组原父与
工作映射、九处相对链接及 Git 空白检查通过。

首审 P2 已关闭。SQLite 查询故障经受保护读取入口返回 `unresolved`，临时故障解除后可重试。
终审语义 P1/P2/P3 为 0/0/1，结构为 0/0/0。记录容量 P3 并补 README。单键最多 128 条
事件，单条最多 131,072 字节。达到上限后保留历史回放及有效当前头读取，后继写入受限。
实际动作须在其边界重新验证当前决定。

无实施偏差。八组原父及工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
