# CT492 r36 Gate 定义与适用性原子追溯

`accepted`（有限 C2）。从原文逐项核 GateDefinitionRevision、独立适用性及执行前固定的权威输入。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 182–217、297–307 行，member10 第
201–208、224–232 行及 `ADR-BP05-002-R1` 第 3779 行。承接
[CT479 原文追溯](contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md) 和
[CT483](CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)。逐项核 B5-W0451–0468、B5-W0797
及 B5-W0802 的定义输入、适用性、执行前 policy、issuer 和失败条件。ContractArtifactGate
为下一机器工作入口，Witness 和 Evaluation 的评估范围各随原定义。

本片范围限文档追溯。正式规则、选定 evaluator 与受信来源具备各自验收才执行 Gate。
主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`R36_CONTRACT_ARTIFACT_GATE_TRACE.md`
和 `R36_GATE_DEFINITION_APPLICABILITY_TRACE.md`。最后两文件位于 `plans/contract_foundation/`。

## 验证、停止与回滚

核 20 个工作和对应原父、7 个逐字来源、38 条双向关系、路径、链接和 `git diff --check`。
独立双审精确候选。遇原文漂移、权威未明或 P1/P2 未闭停止接受受影响范围。回滚采用
新显式提交。验收记录偏差与 P3 余项。

## 验收

核 20 个工作及原父、7 个逐字来源单元、38 条双向关系、6 个白名单路径、链接及
`git diff --check`。首审后补 ExtensionFreezeGate 的精确 accepted 空声明与普通
required-Gate 结果。独立语义和结构复审各 P1/P2/P3 0/0/1。P3 为 W0466 与 W0797
对权威版本和执行前固定时点的表述。无实施偏差。原工作与案例为 `open` 和 `not_executed`。
