# Veronica 文档索引

本目录集中项目级术语、路线图和非权威参考。目录位置不决定权威性；当前已证明状态、selected accepted BlueprintRevision、开放风险和后继计划分别只以根 [STATUS.md](../STATUS.md) 与 [plans/README.md](../plans/README.md) 为准，本索引不复制易漂移的 revision、Digest、AcceptanceRecord 或阶段状态。本目录不能反向定义 Blueprint、Contract、GateResult 或平台成熟度。

| 文档 | 职责与权威边界 |
|---|---|
| [根 AGENTS.md](../AGENTS.md) | 仓库协作规则，独立于 Veronica Blueprint、Contract 和 Application |
| [根 README.md](../README.md) | 长期项目介绍、总体架构和边界 |
| [根 STATUS.md](../STATUS.md) | 当前已证明状态，不替代 GateResult 或 EvidenceBundle |
| [TERMINOLOGY.md](TERMINOLOGY.md) | 项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract |
| [ROADMAP.md](ROADMAP.md) | 阶段顺序与阶段边界，不可直接派发 |
| [REFERENCES.md](REFERENCES.md) | 候选依赖、参考项目和协议入口，不形成选型或兼容承诺 |
| [DEPLOYMENT_PROTOTYPE.md](DEPLOYMENT_PROTOTYPE.md) | AP00 原型打包、本地/5 进程/5 容器运行与移交证据包操作手册，不构成正式 Gate、部署资格或生产批准 |
| [plans/README.md](../plans/README.md) | 唯一可派发的实施切片计划索引与执行记录 |
| [Grant归属候选审计](../plans/contract_foundation/GRANT_AUTHORITY.md) | 来源缺口/候选方案导航，不替代规范包或正式接受，不改变当前Contract输入 |
| [OAD来源读取架构内容](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md) | 独立信任/窄治理读取的完整内容入口；接受与Contract输入选择的当前状态见STATUS和plans，不以本文判定生命周期 |
| [r33独立接受预期](../plans/contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md) | 包外接受预期、消费边界与验证说明；当前接受阶段见STATUS/plans，不提供真实来源认证或C1升级 |
| [r34独立接受预期](../plans/contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md) | 包外接受预期、完整记录与消费边界；当前阶段见STATUS/plans，不授真实初始化或自动C1升级 |
| [发行程序修复提案](../plans/contract_foundation/CT206_ISSUANCE_RECOVERY_PROPOSAL.md) | 非权威r33/BP03 R5精确提案与发行范围；两审后owner本人另行发行，当前接受阶段见STATUS/plans，原r32 P1不追认 |
| [原供给与首次信任路径内容](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0032/README.md) | 原producer职责和先存独立根下的首次目标trust顺序；本片候选交付有owner知情委托的程序偏差，未正式接受；当前边界见STATUS/plans，不作为真实供给证明 |

`plans/`、`spec/` 和 `modules/` 是顶层生命周期资产，不属于本目录；未来 Blueprint 与机器 Contract 的 canonical 根路径分别为 `spec/blueprint/` 和 `spec/contract/`。Application 仍是独立成熟度阶段、GateSubject 和实现交付概念，但不绑定固定同名目录；仓库根是未来实现 workspace，语言原生源码目录由后继 AP00 在锁定输入下决定。目录位置不形成权威、GateResult 或成熟度；具体边界只按根 `AGENTS.md` 和适用层权威文档形成。
