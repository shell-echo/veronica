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

当前 [r34 正式接受切片](plans/CT213_R34_BLUEPRINT_ACCEPTANCE.md)正在准备独立
接受原稿与包外预期，尚未发行记录；以下现行 accepted 架构与 C1 仍为 r33。

Veronica 遵守 Blueprint -> Contract -> Application 的单向权威顺序：Blueprint 决定架构和领域边界，Contract 只编码 accepted Blueprint 授权的语义，Application 只消费锁定且通过适用验收的上游输入。

当前已接受架构入口是 [r33 standalone package](spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/README.md)，
覆盖 BP00-BP05，明确原供给producer、既有独立根下的首次目标trust顺序，保留
OAD合法reader/Handling/current及披露消费重验、Grant、BP01创建和Workspace归属。
完整 canonical members、verifier 与
revision-scoped `ACCEPTANCE_RECORD` 从该 package 路径解析；显式选择与包外独立信任
绑定以 [STATUS.md](STATUS.md) 为准。架构接受不证明真实来源、认证、合法当前读取、
消费排序或物理 fencing 已实现。**C1 已核定完整 r33 设计输入**，差异与后继见
[输入核定](plans/contract_foundation/R33_INPUT_DELTA.md)；原 C2 二十份 CSV 和 Environment 机器接口仍保 r29，
另有[两级 Grant 的有限 r30 追溯](plans/contract_foundation/GRANT_DELTA_TRACE.md)；其他候选保原
r27／r28 等输入，Grant 来源模型仍锁 r30。C1 设计选择不升级机器锁，不改标旧通过；
真实来源治理、认证和合法当前读取仍须独立实现验证。
r33接受的独立包外预期与验证边界见[接受说明](plans/contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md)，
发行后Repository交付复核见[审查记录](plans/contract_foundation/CT207_REVIEW.md)。
当前C1核定的验收范围见[设计选择审查](plans/contract_foundation/CT208_REVIEW.md)，后继仍须逐叶证明来源和consumer。
r33 的[独立正式接受切片](plans/CT207_R33_BLUEPRINT_ACCEPTANCE.md)保持原16文件不变，
接受与 C1 输入改选分别治理；C1 已由[CT208](plans/CT208_R33_CONTRACT_INPUT_SELECTION.md)独立核定，机器消费锁保持。

根 README 只保留项目介绍、导航和总体边界，不定义事实字段、状态机、CAS、Gate 输入或兼容承诺。
架构接受不代表 Contract、Application、Kernel freeze 或生产验收通过。当前进度和开放风险以
[STATUS.md](STATUS.md) 为准，可派发切片只以 [plans/README.md](plans/README.md) 为准。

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
- [当前 selected accepted Blueprint package](spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/README.md)
- [项目级术语](docs/TERMINOLOGY.md)
- [路线图](docs/ROADMAP.md)
- [文档索引](docs/README.md)
- [候选技术与参考项目](docs/REFERENCES.md)

[mcu-veronica]: https://marvelcinematicuniverse.fandom.com/wiki/Veronica "Veronica | Marvel Cinematic Universe Wiki"
