# Veronica 文档索引

本目录集中项目级术语、路线图和非权威参考。目录位置不决定权威性；当前 BP00 的精确 BlueprintRevision 已通过独立 AcceptanceRecord 与 package-external trusted tuple 被接受，Repository BP00 状态为 `accepted`；BP00R1 为 `in_progress`，正在处理 revision packaging/evolution correctness/authority blocker。BP01 当前为 `blocked`，不可派发；BP01 Blueprint implementation 尚未开始，execution baseline 尚未锁定。BP02-BP05 仍为 `planned`。只有 BP00R1 完成 Candidate、独立架构审查、owner acceptance、AcceptanceRecord、closeout，并另行完成 BP01 `blocked -> ready` reconciliation 后，BP01 才可能恢复 `ready`。整个 Blueprint Candidate 阶段尚未完成；Contract、Application、TF00、Gate/Evidence 和后继平台成熟度均未开始。本文和本目录不能反向定义 Blueprint、Contract、GateResult 或平台成熟度。

| 文档 | 职责与权威边界 |
|---|---|
| [根 AGENTS.md](../AGENTS.md) | 仓库协作规则，独立于 Veronica Blueprint、Contract 和 Application |
| [根 README.md](../README.md) | 长期项目介绍、总体架构和边界 |
| [根 STATUS.md](../STATUS.md) | 当前已证明状态，不替代 GateResult 或 EvidenceBundle |
| [TERMINOLOGY.md](TERMINOLOGY.md) | 项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract |
| [ROADMAP.md](ROADMAP.md) | 阶段顺序与阶段边界，不可直接派发 |
| [REFERENCES.md](REFERENCES.md) | 候选依赖、参考项目和协议入口，不形成选型或兼容承诺 |
| [plans/README.md](../plans/README.md) | 唯一可派发的实施切片计划索引与执行记录 |

`plans/`、`spec/` 和 `modules/` 是顶层生命周期资产，不属于本目录；未来 Blueprint 与机器 Contract 的 canonical 根路径分别为 `spec/blueprint/` 和 `spec/contract/`。Application 仍是独立成熟度阶段、GateSubject 和实现交付概念，但不绑定固定同名目录；仓库根是未来实现 workspace，语言原生源码目录由后继 AP00 在锁定输入下决定。目录位置不形成权威、GateResult 或成熟度；具体边界只按根 `AGENTS.md` 和适用层权威文档形成。
