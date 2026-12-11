# CT438 r36 BP00 Witness Scenario 原子追溯

`accepted`（有限 C2）。逐原子核对 accepted r36 member01 第 39 行及第 216–223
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

## 验收与剩余风险

- 两处来源逐字核对，24 行处置覆盖所选条款，15 个工作 ID 均可定位。CSV 的上下文和直接来源
  按各自关系反查，原 55 父、77 项工作及 S1–S20 状态以既有表为准。路径、链接及
  `git diff --check` 均通过。
- 首轮发现同 context 与跨 context 审计分支未区分，且新适用性评估的输入条件过宽。
  修正后分别记录两种审计义务，明确新评估的精确 Scenario、映射及适用窗口，并校正来源
  反查与发布锚点。两个独立只读复审的 P1/P2/P3 均为 0/0/0，片内无未解决偏差。
- 验证范围为文档及追溯关系。实际审计追加、发布、适用性决定、原输入当前性与全域 C2/C3
  保持开放。
