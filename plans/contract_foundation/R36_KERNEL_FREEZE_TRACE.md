# r36 Kernel 冻结前置、决定与公共激活追溯

本表逐条连接 accepted r36 member12 的主路径和相应一致性案例。前置结果
按本次 KernelBaselineRevision 内的对应引用验证，各 Gate 的 result authority
由该 Gate 定义。BP05 Kernel Freeze Authority 消费有效结果并签发独立决定。
字段与条件对应沿用原 BP05 来源和工作表，工作范围及状态以原表为准。
[member12 原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/12_EXTENSION_AND_KERNEL_FREEZE.md) ·
[来源表](traceability/r36_bp05_remaining_sources.csv) · [工作表](traceability/r36_bp05_remaining_work.csv) ·
[CT477 计划](../CT477_R36_KERNEL_FREEZE_TRACE.md)

| 要求 | member12 / 来源单元 | 既有工作 | 适用时点和失败条件 |
|---|---|---|---|
| 分开声明、资格、Gate 评估与冻结决定 | 5–9 / M12-U0003 | B5-W0688 | BP02 保目标声明、资格和候选；ExtensionFreezeGate 评估覆盖；KernelFreezeGate 评估完整 subject；独立冻结决定由 BP05 签发。 |
| 不可变 KernelBaselineRevision 完整内容 | 11–18 / M12-U0004 | B5-W0354–0362、B5-W0689–0691 | 先确认 accepted Blueprint/ADR 与 Application-facing Contract、锁、基线、集成、声明与候选、支持策略、Witness 及环境类别。未来 GateResult 和冻结决定从外部引用既有 subject。 |
| 同一 subject 的八个前置均必需 | 22–23 / M12-U0006 | B5-W0692 | 收齐八个 typed result 的准确对应关系。缺其中一个、重复占位或引用另一个 baseline 均阻正向决定。 |
| ContractArtifactGate | 27 / M12-U0009 | B5-W0693 | 对应所绑定的 Application-facing Contract 和 accepted Blueprint/ADR 闭包。 |
| ApplicationDependencyLockGate | 28 / M12-U0010 | B5-W0694 | 对应本依赖锁、Contract、工具链/平台及供应链范围。 |
| ApplicationBaselineGate | 29 / M12-U0011 | B5-W0695 | 对应本组件基线及同一依赖锁和 Contract。 |
| PlatformIntegrationGate | 30 / M12-U0012 | B5-W0696 | 对应本集成修订及其完整的精确组件和配置。 |
| ExtensionFreezeGate | 31 / M12-U0013 | B5-W0697 | 对应 BP02 精确声明及每个 qualified candidate/Profile。显式零目标仍需一个经验证的结果。 |
| ReliabilityGate | 32 / M12-U0014 | B5-W0698 | 对应同一 KernelBaselineRevision 及其 ReliabilityProfile、工作负载和故障域义务。 |
| SecurityGate | 33 / M12-U0015 | B5-W0699 | 对应同一 KernelBaselineRevision 及其安全、数据和授权范围。 |
| CompatibilityEvolutionGate | 34 / M12-U0016 | B5-W0700 | 对应同一 KernelBaselineRevision、精确前版关系或显式首版规则、支持/迁移/回滚策略。 |
| 结果与证据的精确性及失效 | 36–42 / M12-U0017 | B5-W0701–0708 | 消费时每槽核 authorized issuer、current/passed、有效精确 EvidenceManifest/Bundle 和所需义务。过期、撤回、擦除、不可读、错误 subject、矛盾及不完整分别阻断。 |
| 保留实际适用性及 Gate 证据来源 | 36–42 / M12-U0017 | B5-W0701、B5-W0709–0713 | 未知适用性保持阻断。TF00、Repository review、单独组件测试、仪表盘及产品分数不占用前置结果槽。 |
| 冻结决定绑定精确主题与完整前置 | 46–50 / M12-U0019 | B5-W0714–0718 | BP05 签发时按表序读取八结果、独立 passed KernelFreezeGate、精确 qualified target 及当前政策与权威输入。 |
| 冻结决定动作、载荷与读写前置 | 48–51 / M12-U0019 | B5-W0719–0725 | 核理由、actor、幂等身份、Digest、缺席或精确前驱、支持和到期。结果仅 `frozen`、`rejected`、`unresolved`。 |
| 公共激活的精确目标和基数 | 51–55 / M12-U0019 | B5-W0726、B5-W0804 | 仅唯一当前 `frozen` 决定逐命名 Port/Profile 生成一条不可变绑定。拒绝额外候选或扩大意义和窗口。显式空集合生成零条绑定。 |
| 决定、绑定和发布义务的原子性 | 57–63 / M12-U0020 | B5-W0727–0734、B5-W0804 | Kernel Freeze Authority 内原子写全部输出。BP04 维护受治理发布及应用，BP02 接收精确绑定。同载荷重复应用、冲突目标、过期 head 各按原规则处理。业务授权、Module 准入和生产批准各有独立 owner。 |
| 失效和重新冻结 | 65–72 / M12-U0021 | B5-W0735–0738、B5-W0804 | 撤销或输入失效阻新 admission/activation/use，依法缩小和对账在途工作。重冻结、升级和回滚各核新的精确授权链，历史记录与原副作用知识保留。 |
| 全部通过或只差一个结果 | 131–132 / M12-U0033、M12-U0034 | B5-W0776–0777 | 八个当前结果与独立 KernelFreezeGate 证明决策资格。七个通过时其余任一个未知、过期或错 subject 阻冻结。 |
| 有 ExtensionFreezeGate 结果但无决定 | 133 / M12-U0035 | B5-W0778 | 没有独立冻结决定就无 active public port。 |
| 空目标和额外目标 | 134–135 / M12-U0036、M12-U0037 | B5-W0779–0780 | 显式空目标仍有八前置及 Kernel portability；未列候选或目标触发集合不一致。 |
| 早期 Evaluation 和冻结阶段 | 136 / M12-U0038 | B5-W0781 | 冻结前产品 Evaluation 不进入八前置，结果也不改变 Kernel 正确性判断。部署就绪所需的后冻结 Evaluation 适用另一个消费阶段。 |
| 撤销后回滚与自引用 | 140–141 / M12-U0042、M12-U0043 | B5-W0785–0786 | 回滚仍须当时授权。Gate subject 带自己的未来结果或决定 Digest 时拒绝循环。 |

原工作与原案例保持 `open` 和 `not_executed`。各槽的实际 issuer、合法读取、
证据有效性、应用时序和失败闭环仍待 C3/C6/C7 及适用平台 Gate 验收。后续应逐槽
定义当前可验证的输入和证据关系，然后验证完整组装与独立决定的消费。
