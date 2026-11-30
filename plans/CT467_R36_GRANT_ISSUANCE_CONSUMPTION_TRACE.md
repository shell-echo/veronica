# CT467 r36 Grant 发行与实际消费原子追溯

`in_progress`（有限 C2）。以既有工作项追溯 WorkOrder 和 AgentRun 两级
CapabilityGrant 的发行、后继、计划目标以及实际消费。

## 范围与权威

采用 CT312 选定的 accepted r36，直接依据 member01 第 24、28、77–86 行
与 member04 第 512–655 行。适用的 r36 Grant ADR 与 member02 创建和
spawn 条款由原工作表的直接来源反查。接续 CT463 的写入权威，核该表行
要求的首次/后继比较、五个原子成员、计划目标、失败与限制发生时的适用性。

交付原文、阶段、writer/consumer、既有工作与行为预期。真实来源与认证、
合法读取、跨 owner 当前性和顺序、物理事务、fencing、运行 Gate 和后继
成熟度分别按其阶段验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 与
`plans/contract_foundation/R36_R30_GRANT_DISPOSITION.md`。

核直接来源原文、工作相符、去重双向边、链接、路径和 `git diff --check`。
两位独立 reviewer 审精确候选。输入漂移或 P1/P2 未闭时保留差异，停止
受影响验收。回滚用新显式提交。原父、案例状态按原表，偏差和余项随验收记录。

## 候选验证

14 行关联 186 个既有工作。核 39 个原文引文、486 条去重直接关系、
五路径、八链接与 `git diff --check`，原 C3 与案例保 `open` / `not_executed`。
