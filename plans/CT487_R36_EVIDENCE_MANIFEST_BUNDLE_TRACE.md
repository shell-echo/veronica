# CT487 r36 EvidenceManifest 与 EvidenceBundle 原子追溯

`in_progress`（有限 C2）。逐项核一个结果使用的证据标识、内容、来源、解析与保留边界。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 282–292、309–316 行，并核
第 294–307 行的装配及信任边界。member01 第 38 行、member06 第 226–270 行
及 `ADR-BP05-002-R1` 第 3779 行用于核权威与下游消费的上下文。承接
[CT483](CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md) 的实际装配证明与
[CT486](CT486_R36_EVIDENCE_TRUST_CURRENT_CONSUMPTION.md) 的单次验证。
对 B5-W0486–0505、B5-W0527–0530、B5-W0796、B5-W0803 逐项对应现有原父和
直接原文，说明正常消费、拒绝、未知或需后继确定的证据。

范围限追溯与后继需求。正式顺序、签发者来源、合法读取、现行策略、目标环境及 C3–C7
分别验收。主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_TRUST_ATOMIC_TRACE.md` 与
`plans/contract_foundation/R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md`。

## 验证、停止与回滚

核 26 个工作项及原父与精确区间、三张表的双向来源关系、链接、路径和 `git diff --check`。
独立语义和结构审查精确候选。若当前来源漂移、需要新增语义或 P1/P2 未闭，停止接受
受影响范围并记录恢复条件。回滚采用新显式提交。验收记录偏差与 P3 余项。
