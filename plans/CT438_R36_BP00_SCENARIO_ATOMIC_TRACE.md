# CT438 r36 BP00 Witness Scenario 原子追溯

`in_progress`（有限 C2）。逐原子核对 accepted r36 member01 第 39 行及第 216–223
行。两处分别规定 Scenario 的事实所有权和现用边界，已由 CT316 定位为
`SC36-S037`、`SC36-S038`。本片对两处原文中的每项义务分别确定适用条件、原 owner、
消费阶段、现有工作及验证缺口。

## 输入与范围

以 CT312 选定的 [完整 r36](contract_foundation/BLUEPRINT_INPUT_SCOPE.md) 为权威。
member10 第 25–99 行及有效 ADR-BP05-001-R2 用于确定 member01 明示引用的具体语义。
沿用 [CT316 Scenario 处置](contract_foundation/R36_SCENARIO_DISPOSITION.md) 中的
source/work 关系和 [CT357 BP00 处置](contract_foundation/R36_BP00_DISPOSITION.md)
记载的源范围。追溯结果收入既有 Scenario 处置页。

主会话唯一 writer。可写路径为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_SCENARIO_DISPOSITION.md` 和
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。

## 验收与停止

- 从原文独立拆分两处规范。不同原事实、原子成员或消费判据分别记录，
  两处共同要求使用同一行并保留双向定位。每行给出可区分的单故障和对应 C3 缺口。
- 校对两处锚点、每项工作引用、父关系和 status，核对受影响文档、实际路径和
  `git diff --check`。两位独立只读 reviewer 审查精确候选。
- 缺少权威定位、适用条件或已知工作归属时保持未决。P1/P2 未闭合时停止接受，
  保留可审查差异。需要撤销时使用新提交。

本片范围止于两处 member01 规范的 C2 追溯。保留原父与原场景的开放状态。
整包原子穷尽、跨域消费闭包、真实 source/current、合法读取、物理事务和运行 Gate
均待对应工作验收。
