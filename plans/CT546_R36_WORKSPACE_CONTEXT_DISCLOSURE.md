# CT546 r36 Workspace 合并的 Context 贡献披露

`accepted`（有限 C3）。承接 CT545 的查询和组合反例要求。
[CT545](CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md)

## 范围与权威

核一个适用内容安全的 AgentRun 单次合并。为该配置要求 BP01 的同一受保护响应携带实际
查询取得的贡献切点、源治理头、声明角色和优先级。在合并入口，以 assignment 已绑定的
贡献切点和独立选定的 Context 前置为基线，同时核切点摘要及 CT543 的角色与优先级。
对照 member02 第 148–168、176–180、211–218、278–286 行，member07 第 19–27、
92–112 行及 ADR-BP03R3-001-R1，member06 第 88–103、134–144 行和 member11
第 36、42 行。member04 第 480–487 行提供认证参考。
[C1 输入选择](CT312_R36_CONTRACT_INPUT_SELECTION.md) ·
[原文与工作](CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md#原文与工作)

CT60 的 r27 入口复用 Conversation 或 Memory 读取。当前 Workspace 需要同一贡献切点
绑定源治理头，且原输入含多项有序贡献。复用 CT543 的普通读准入、检查点、签名和回读，
复用 CT538 的贡献摘要。新增查询表示专用于该 Workspace 配置，旧读取表示及决定仓继续
兼容。单独验收目标环境的 BP01 服务接线、信任根、原持久状态和实际动作，随后纳入同版
Conformance。测试使用独立提供的本地 BP01 数据和测试签名材料。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-01-0195 | BR36-P-0195 | Workspace and results / Workspace contribution consumption | partial，签名响应绑定选定的有序贡献切点。 |
| O-01-0196 | BR36-P-0196 | Workspace and results / Workspace contribution consumption | partial，同时核该切点实际披露的治理头及其摘要。 |
| O-03R3-0435 | BT-W0435 | content-safety | partial，响应中的原角色与既有决定绑定逐项比较。 |
| O-03R3-0436 | BT-W0436 | content-safety | partial，响应中的原优先级与既有决定绑定比较。 |
| O-05-0322 | B5-W0275 | workspace | partial，准入或任一原贡献比较未满足时停止正向比较。 |
| O-05-0328 | B5-W0281 | workspace | partial，组合入口要求该披露，实际动作及物理约束另行验收。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`，
以及 `spec/contract/source_inputs/workspace_writer_r36/` 下的
`safety_source_access.py`、`handling_coverage.py`、`merge_preconditions.py`、
`test_context_disclosure.py`、`README.md`。

在 CPython 3.13.16 默认断言模式运行 Workspace 定向和 approval-use 组合。核独立 BP01
数据的完整查询、保持角色和优先级有效而单独替换治理头、切点和角色／优先级漂移、
读取拒绝、缺来源、当次 trust 漂移及历史回放。核原父、工作和处置、白名单、链接及
`git diff --check`。两位独立只读 reviewer 审精确候选。权威输入漂移或 P1/P2 开放时
暂停验收。用新显式提交回滚，记录执行偏差和剩余风险。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 85/85，含 approval-use 的组合 211/211。
新的 11 项测试包括治理头单故障、拒绝与未知、原响应回放、旧表示拒绝，以及与 SQLite
已提交决定头的组合和替换后旧头拒绝。六组原父与工作、十条白名单路径、八处新增相对
链接和 Git 空白检查通过。语义与结构独立复核均为 P1/P2/P3 0/0/1。

P3 回归余项是单独替换旧响应签名，以及添加源治理头不同于目标头的正向场景。
独立复核的内存补测分别确认旧签名被拒，以及跨 Workspace 时合法的不同治理头可通过。

无实施偏差。六项原父及工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
后继需验证目标 BP01 服务的查询、约束与当前来源，并在实际合并边界复验。
