# CT483 r36 Evidence Trust 原子追溯

`accepted`（有限 C2）。逐项追溯证据检查、信任政策发行与消费的权威和失败条件。

## 范围与权威

采用 CT312 的 accepted r36。以 member11 第 294–307 行为主，复核其在第 182–191、
203–209、282–292、309–316 行的定义、结果、内容及合法读取边界，同时核有效
`ADR-BP05-002-R1` 第 3779 行。承接 CT479 和 CT482，复用
`r36_bp05_remaining_{sources,work,disposition}.csv`。对 21 个直接工作和 3 个原
proof 缺口分别登记原父、阶段、确切规范、consumer 和后继证据。CT52 的旧包
只提供候选编码的复用入口，机制选定、源码迁移和真实证明按后继阶段实施。

范围限文档追溯。正式机制选定、实际 Gate、真实来源和合法读取由后继各自验收。
主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`R36_CONTRACT_ARTIFACT_GATE_TRACE.md`
和 `R36_EVIDENCE_TRUST_ATOMIC_TRACE.md`。最后两文件位于 `plans/contract_foundation/`。

## 验证、停止与回滚

核 24 行的原父、阶段、工作状态和来源双向关系。逐字比较六个原来源单元，
检查每项精确行区间、链接、白名单和 `git diff --check`。独立语义和结构双审。
遇当前源漂移、owner 或阶段冲突、白名单外修改或 P1/P2 未闭时保留差异并停止接受。
回滚采用新显式提交。验收登记偏差与 P3 余项。

## 验收

24 个原父及工作、6 个逐字来源单元、35 条工作与来源双向关系一致。
6 个白名单路径、11 个新增链接及 `git diff --check` 通过。首审后明确
Manifest 和 Bundle 自身的装配来源、实际 producer 和授权缺失时阻断消费。
独立语义和结构复审均为 P1/P2/P3 0/0/1。两路共享的 P3 是 B5-W0511 的
Gate 适用性上下文引文。无实施偏差。原工作与案例为 `open` 和 `not_executed`。
