# CT460 r36 有限额度与安全干预原子追溯

`accepted`（有限 C2）。将同一 ADR 中的批准额度、执行控制和安全干预落实到
各自 writer、消费阶段及未执行场景。

## 范围与权威

使用 CT312 选定的 accepted r36 member04 第 708–757、981–987 行和
ADR-BP03-002-R2 第 1752–1812、1923–1926 行，接续 CT459。member04
759–864 与其 ADR 对应段提供同键、事务和架构案例的上下文。按原工作表反查 BP03 Approval/Control、
Operation Authorization、BP01 Execution 和 BP04 传播／对账。
完整 Credential、cleanup、C3 机器关系、真实来源和操作执行沿各自计划处理。

## 所有权、验证和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md` 及
`plans/contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md`。

对照原文、逐组核现有工作和直接来源、原正负例、适用阶段和受限效果。
核路径、链接和 `git diff --check`。两位新上下文独立 reviewer 审精确候选。
输入漂移或 P1/P2 未闭时保留差异并停止接受。回滚用新显式提交。
原父和架构案例状态按原表，偏差和余项在验收时记录。

## 验收

20 行关联 37 个既有工作。99 条工作与来源的直接关系逐条反查，
引文与 accepted r36 一致。六个路径、11 个本地链接及 `git diff --check` 通过。

首轮修正末额度竞争可零成功的上界，并补入 ADR 的单向接口和安全干预
权威追溯。独立语义及结构复审分别为 P1/P2/P3 0/0/2 和 0/0/1。
P3 余项为在处置表明确每个 granted 最多发行一份不可变 ApprovalGrant，
以及将表后“最后两行”明确为 member04 986–987 与 ADR 1811–1812。
无偏差。原 C3 父和案例仍为 `open` / `not_executed`。
