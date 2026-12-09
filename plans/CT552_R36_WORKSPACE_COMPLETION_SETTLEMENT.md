# CT552 r36 Workspace 合并发布与两方本地结算

`accepted`（有限 C3）。Execution 与 Resource Lifecycle 各通过自己的读取
准入取得 Context 已持久化的合并完成意图，只结算自己的一项在途义务。
[CT551](CT551_R36_WORKSPACE_LOCAL_FENCE_ORDER.md)

## 范围与权威

采用 accepted r36 member02 第 294–313 行、member08 第 19–26 行与 member11
第 43–45 行。保留 Context、Execution、Resource Lifecycle 三个独立事务。
Context 继续在合并事务内写入提交事实和发布意图。两个消费者从原 Context 持久快照
经各自选定的历史读取准入拉取完成信息，分别匹配原工作准入和 Lease-use 准入。
本地结算要求独立当次操作授权。各 owner 原子更新其义务当前状态、最终 Inbox 回执、
来源水位和后继发布意图。重复投递无第二次写入。恢复回执需独立的当前读取准入。
缺失、不可读或不匹配的提交依据保留原在途义务，单路完成后另一方可重开重试。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT550/CT551 的 SQLite 持久状态与 CT536 精确保护读取。旧
[completion publication](../spec/contract/candidates/completion_publication_v1/README.md)、
[Execution settlement](../spec/contract/candidates/execution_completion_v1/README.md)
和 [Resource settlement](../spec/contract/candidates/resource_completion_v1/README.md)
提供路由、原义务和原子写入对照。此片选择本地拉取夹具，原义务、受信库及准入观察
由配置提供。独立网络投递、生产者凭据与验证、真实生命周期、孤儿清理及暂停完成另行验收。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0329 | B5-W0282 | workspace | partial，两方各自接收原持久完成信息并幂等结算。 |
| O-05-0330 | B5-W0283 | workspace | partial，提交依据不可证时原在途义务保留。 |

## 所有权、验证、停止和回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`
和 `spec/contract/source_inputs/workspace_writer_r36/` 下的
`context_merge_store.py`、`completion_store.py`、`test_completion_store.py`、`README.md`。

用 CPython 3.13.16 默认断言模式核真实 SQLite 提交与读取、双路互换、
独立读和写准入、缺证、局部与并发重试、回滚、历史恢复及原 Context 行不变。
执行 Workspace 与 approval-use 组合，核两组原映射、白名单、相对链接和 Git 空白。
两位独立只读 reviewer 审精确候选，上游漂移或 P1/P2 开放时暂停接受。
回滚使用新显式提交，验收时记录偏差和余项。

## 验收

CPython 3.13.16 默认断言模式定向 9/9，Workspace 135/135，含 approval-use
的组合 261/261。两组原父与工作、九条白名单路径、十处相对链接及 Git 空白检查
通过。语义终审 P1/P2/P3 为 0/0/1，结构终审为 0/0/0。

独立持久的原义务和原准入约束结算，两方分别绑定读取主体。持久作用域允许重新
选定 Context 读和结算决定，并保留实际入账所用决定。最终回执通过另一次独立读准入
恢复。重复投递也核 Context 读准入，已结算的一方无第二次写入。

P3 余项为仓内用例在 Resource 同时更新三份证明，两方分别单换每项已由终审用
六个独立 SQLite 场景复核。范围段的 member08 引文应连读第 27 行以覆盖来源水位
和后继 Outbox。无实施偏差。

两组原父与工作为 `open`，原矩阵为 `out`，原案例为 `not_executed`。
后继核实际发布尝试和受保护接收证据，并以原 owner 当前生命周期验证结算。
