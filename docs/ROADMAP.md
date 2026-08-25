# Veronica 路线图

> 最后更新：2026-08-25

本文件只描述阶段顺序、阶段边界和候选交付方向，不是可直接派发的实施计划，也不定义平台 Gate 状态机。可执行切片只以 [计划索引](../plans/README.md) 为准，当前进度和开放风险以 [项目状态](../STATUS.md) 为准。

BP00-BP04均已完成各自适用的Blueprint acceptance lifecycle。当前selected accepted BlueprintRevision是
`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest为
`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，record identity为
`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest为
`sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。r22及更早accepted revisions保持
immutable historical accepted history；r23及其他未接受Candidates保持immutable unaccepted history。TF00已
单独索引，当前只执行F0 readiness；Contract、Application、Gate/Evidence和后继平台成熟度均未开始。下述
后继阶段必须等待各自上游正式闭合，不能把路线图目标、Repository review或feasibility结果当作已实现事实。

## Blueprint Candidate 阶段

当前规划依赖为：

```text
BP00 -> BP01 -> BP02 -> BP03 -> BP04
  -> TF00 bounded technology feasibility
  -> BP05
```

TF00已在BP04 accepted后按独立计划索引；当前只有F0 readiness可派发，Harness、实验与report尚未开始。
TF00向BP05提交非权威feasibility report；它可以否决候选，但不能拥有Blueprint/Contract事实、形成
Application、平台Gate/Evidence、选型锁或成熟度。

| 切片 | 候选交付责任 | 明确不在该切片完成 |
|---|---|---|
| BP00 | 项目权威、概念审计、事实/逻辑上下文边界、Kernel Admission、Tenant lineage、identity/scope/eligibility/applicability、Contract Stability Tier、VCS-neutral Revision/GateSubject、Technology Feasibility Track 接口 | 执行细节、Provider/Module 生命周期、安全/可靠性细节、可执行 Witness、Contract 或实现 |
| BP01 | Agent 执行、Context Engineering、Conversation、Workspace、Recovery 与多 Agent | 能力/Provider 生命周期和安全数据治理的反向定义 |
| BP02 | 已接受 Capability Port/Profile identity、compatible evolution 与 classification/non-grant boundary 的 initial slice；其余 Capability、Provider、Module、Skill、Model、Artifact 与互操作角色仍须后续独立 revision | 商业/安全事实、可靠性结论或技术选型锁 |
| BP03 | Business 边界、安全、多租户、Credential、技术用量与数据治理 | 以策略修补上游执行/能力权威缺口 |
| BP04 | Control Plane 可靠性、恢复、容量、运维目标、高风险技术假设与候选技术 ADR | 执行 TF00 或以实验结果反向定义架构 |
| BP05 | WitnessScenarioRevision、Kernel obligation/extension obligation 分层、冻结输入闭包与后继 Evaluation 边界 | 创建实现、替代缺失 TF00 输入或声称生产成熟度 |

每个切片只消费精确 accepted 上游 BlueprintRevision 与适用 ADR Decision Revision。发现上游权威缺口、输入漂移或责任冲突时停止，由精确 owner 形成新 Revision，后继切片不能猜测或补写。

## 后继交付阶段

Blueprint Candidate 全部完成并被正式接受后，项目才依次进入以下交付层。正式名称、GateDefinition、输入、Evidence、Decision、适用性和顺序仍须由 accepted Blueprint 与 Contract 固定；本表不预先形成这些事实。

| 层级 | 目标边界 | 不能据此声称 |
|---|---|---|
| Contract | 把 accepted Blueprint 授权的语义编码为机器可执行 Schema、状态机、Fixture、Manifest 和 Conformance 资产，并证明双向 authority trace | Application 已实现或架构已冻结 |
| Application input lock | 锁定精确 Blueprint/Contract 与依赖输入，验证依赖来源和漂移 | Application 组件已运行 |
| Application baseline | 建立最小实现骨架并证明公共边界不依赖框架私有对象 | 跨进程集成、可靠性或安全已通过 |
| Platform integration | 验证锁定环境中的进程、网络、持久化和能力调用边界 | 真实实现可替换或 Kernel 已冻结 |
| Extension qualification | 对精确目标 Profile 验证独立真实实现、替换和 Conformance | 形成全部公共兼容承诺或正式 Module 准入 |
| Reliability, security, compatibility | 分别验证故障收敛、隔离/数据治理和版本演进 | 任一层可替代另外两层或产品质量评价 |
| Kernel freeze | 由获授权决定冻结精确 Kernel baseline 和列明兼容边界 | 产品/场景质量、部署或生产已批准 |
| Post-freeze Evaluation and Module paths | 按 accepted BP05 决定的精确消费点评价场景/产品，并独立准入 Module | Kernel 正确性可由分数替代 |
| Deployment qualification and production readiness | 验证精确环境、容量、运维责任和正式运行资格链 | 已形成生产批准 |
| Production approval | 获授权主体对精确版本、环境和范围作出限时批准 | 其他版本、环境或 Module 自动获批 |

Repository 计划接受、Git commit、独立审查或本地验证只证明对应 Repository 边界，不能成为上述任何平台 GateResult、EvidenceBundle、Decision 或成熟度。

## 长期演进原则

- 先收缩并验证稳定内核，再承诺公共扩展；一个实现、Mock、Replay 或设计说明不能证明可替换性。
- Kernel admission、Contract Stability Tier、Capability Port/Profile 分类和成熟度分别治理，不能互相推导。
- 场景/产品 Evaluation 不替代 Kernel 语义、Contract、Reliability、Security 或 Compatibility；其精确消费点由 accepted BP05 决定。
- A2A、ACP、AG-UI、A2UI、Browser、Desktop、RAG、Workbench、Marketplace 等保持后继 Module/场景候选；需要新公共扩展边界时进入新的 Blueprint/Contract/qualification 路径。
- Production 运行需要适用 Kernel、Contract、Application、Module、环境、运行资格、readiness 和独立 approval 全部闭合。
