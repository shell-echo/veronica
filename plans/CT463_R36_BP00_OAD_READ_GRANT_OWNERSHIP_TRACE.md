# CT463 r36 BP00 OAD 读取与 Grant 写入权威

`accepted`（有限 C2）。核 OAD 读取中的原 source 责任，以及两级
CapabilityGrant、BP01 执行和 approval-use 的写入边界。

## 范围与权威

采用 CT312 选定的 accepted r36。直接输入为 member01 第 67–86 行，以及
member04 第 144–177、414–478、512–545、559–570、759–789 行中
对应的角色、读取和 key 条款。member06 的 ordinary read 规则用于核
前置方向。使用现有 r30 Grant、r31 OAD 及 r36 OAD/use 的处置和工作表。
完整 A/B 验证、保护源实现及 BP04 实际消费沿各自计划验收。

## 所有权、验证与回滚

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`plans/contract_foundation/R36_BP00_DISPOSITION.md`。

核逐行原文、既有工作号、直接及上下文边和原 owner／适用阶段。检查路径、
链接、计数及 `git diff --check`，交两位新上下文 reviewer 审精确候选。
输入漂移或 P1/P2 未闭时保留差异并停止接受。回滚用新显式提交。
原父和案例状态按原表，偏差与余项随验收记录。

## 验收

9 行关联 49 个既有工作，151 条直接工作与 28 个来源的关系可双向反查，来源
区间和引文逐字匹配 r36。五路径、13 个链接及 `git diff --check` 通过。

首轮独立语义、结构审查各发现一项 P2，均为 BP01 创建事务漏列 Grant 引用。
补齐 WorkOrder/root 和 child 的精确引用后，两位独立 reviewer 复审均为
P1/P2/P3 0/0/1。P3 余项为第 67–68 行对应处置中 A/B 当前输入的措辞，以及
普通读取顺序的上下文工作号 OR-W0334–0336 尚未就地列出。
无偏差。原 C3 父及架构案例仍为 `open` / `not_executed`。
