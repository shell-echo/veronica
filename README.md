# Veronica

> A governed execution platform for reliable, long-running AI agents.

Veronica 是面向多个 Business Application 的通用、多租户 Agent 执行与治理平台。它关注长任务的权威边界、隔离、授权、恢复、可观测性和可替换能力接入，不是单一 Agent、Agent Framework、模型 SDK、Workflow Engine、Sandbox Runtime 或产品 UI。

> <em>Veronica 取自《复仇者联盟 2：奥创纪元》中负责装载、投送、补充、维修和约束 Hulkbuster 的支援系统。本项目借用其作为 Agent 装备仓、控制中心和运行保障系统的寓意。Veronica 当前仅作为项目代号；未来公开开源或商业化前，需要单独评估名称及商标可用性。[来源][mcu-veronica]</em>

## 项目定位

```mermaid
flowchart TB
    business["Business Applications"]
    veronica["Veronica<br/>governed execution and platform authority"]
    capabilities["Governed capability implementations<br/>Runtime · Model · Tool · Skill · Sandbox"]

    business -->|"versioned intent and grant"| veronica
    veronica -->|"authorized and versioned boundaries"| capabilities
```

Business Application 保留用户、组织、产品、订单、支付、Entitlement 和商业结算等业务事实。Veronica 只拥有自身受治理的投影、决定、执行事实和技术用量边界；框架、Runtime、Provider 与基础设施的私有对象不能反向成为平台权威。

## 权威与当前边界

Veronica 遵守 Blueprint -> Contract -> Application 的单向权威顺序：Blueprint 决定架构和领域边界，Contract 只编码 accepted Blueprint 授权的语义，Application 只消费锁定且通过适用验收的上游输入。

BP00 的精确英文 [BlueprintRevision](spec/blueprint/README.md)、BP00R1 的 `veronica-blueprint-kernel-v1-revision-0003` 与 BP00R2 的 `veronica-blueprint-kernel-v1-revision-0004` 均已通过各自的 AcceptanceRecord 与 package-external trusted tuple 被接受；Repository BP00、BP00R1 与 BP00R2 状态均为 `accepted`。BP00R2 的 Blueprint Digest 为 `sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b`，AcceptanceRecord/trusted record identity 为 `9c196bdc-b60a-4f29-8a6e-525b55c76348`，record Digest 为 `sha256:6acf40218c7ff10ac06a2551306c4a8ad2e9f474d2c286afa17d83f66c23b4f7`。BP01 当前仍为 `blocked`，不可派发；其 Blueprint implementation 尚未开始，execution baseline 尚未锁定。只有另行授权的 E 完成 BP01 `blocked -> ready` reconciliation 后，BP01 才可能恢复 `ready`。Contract、Application、TF00、Gate/Evidence 和后继平台成熟度均未开始。当前进度和开放风险以 [STATUS.md](STATUS.md) 为准，可派发切片只以 [plans/README.md](plans/README.md) 为准。

根 README 只保留长期项目介绍和总体边界，不定义事实字段、状态机、CAS、Gate 输入或兼容承诺。Canonical 候选架构、事实所有权、Kernel Admission 与 ADR Decision Revision 均从 `spec/blueprint/README.md` 进入。

## 长期职责

- 维持 BusinessApplication、ClientApplication、Tenant 与 Principal 之间清晰且可审计的控制和隔离边界。
- 对进入平台的任务形成显式准入、授权、执行、终态与恢复边界，不把模型意图或框架状态当作权限。
- 通过受治理的能力身份、scope、eligibility 和 applicability 接入可替换实现，不提前承诺某个框架、模型、Sandbox、数据库或 Provider。
- 对跨边界派发、重复、超时、未知结果、晚到用量和资源清理形成可收敛知识，不以超时推断无副作用。
- 区分 Authoritative State、Audit、Recording 与 Telemetry，并让 Artifact 内容、交付资格和技术用量保持各自权威。

这些职责是项目定位摘要；精确规范只来自 accepted Blueprint 和后继 Contract。

## 设计与技术边界

Veronica 优先复用适用且成熟的框架能力，但第三方 RuntimeSession、Thread ID、Provider 文件/消息 ID、Checkpoint Handle、动态 Tool 列表或私有 Event 必须留在 Adapter 边界或经过受治理归一化。任何 package、源码、镜像、服务或 SDK 在引入前都必须锁定版本，并完成许可证、来源、安全、升级和供应链审查。

当前不锁定 PostgreSQL、Temporal、Redis、向量数据库、Agent Framework、模型、上下文窗口、UI 或部署拓扑。候选技术与参考项目只用于调研，不构成选型、依赖、兼容承诺或成熟度证据；完整入口见 [REFERENCES.md](docs/REFERENCES.md)。

## 文档导航

- [项目状态](STATUS.md)
- [实施切片计划](plans/README.md)
- [Blueprint Candidate](spec/blueprint/README.md)
- [项目级术语](docs/TERMINOLOGY.md)
- [路线图](docs/ROADMAP.md)
- [文档索引](docs/README.md)
- [候选技术与参考项目](docs/REFERENCES.md)

[mcu-veronica]: https://marvelcinematicuniverse.fandom.com/wiki/Veronica "Veronica | Marvel Cinematic Universe Wiki"
