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

CT559 在显式零公开目标和已有前版的合成 profile 核八项精确前置、各发行方的当次
head 和有效证据。各槽只接受选定的当前结果和同一组合的证据。后续补精确范围的
原件、首版排除、非空资格与独立决定。
[CT559](../CT559_R36_KERNEL_FREEZE_PREDECESSORS.md)


CT560 比较首版规则、当前合成排除证明及剩余义务。显式无前版时，CompatibilityEvolutionGate
继续占用相同的八项前置槽之一。 [CT560](../CT560_R36_FIRST_KERNEL_BASELINE.md)

CT561 独立比较冻结决定的合成 Gate 输入。KernelFreezeGate 的当前通过结果与原八项
前置都经决定消费目的复核，并绑定同一 Kernel 和空资格。 [CT561](../CT561_R36_KERNEL_FREEZE_DECISION_GATE_INPUTS.md)

CT562 核显式零目标的独立本地决定提交、同事务发布意图及受保护历史恢复。
[CT562](../CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md)

CT563（accepted，有限 C3）核本地当前决定消费与撤回的事务次序、历史版本一致性及新基线接续。
四条原父及工作仍为 `open`，原案例为 `not_executed`。 [CT563](../CT563_R36_KERNEL_FREEZE_REVOCATION.md)

CT569（accepted，有限 C3）核 BP05 冻结/撤回持久发布意图的受保护读取、BP04 独立发布流与 BP02 精确空目标消费、幂等重放、撤回失效及回滚恢复。
五条原父（`O-05-0777`–`O-05-0781`）及工作（`B5-W0730`–`B5-W0734`）仍为 `open`，原案例为 `not_executed`。 [CT569](../CT569_R36_KERNEL_FREEZE_PUBLICATION_AND_CONSUMPTION.md)

## CT478 支持承诺、正式部署与生产批准

以下要求继续使用同一 accepted r36 member12 和 CT367 的原关联。
[CT478 计划](../CT478_R36_KERNEL_SUPPORT_PRODUCTION_TRACE.md)

| 要求 | member12 / 来源单元 | 既有工作 | 适用时点和失败条件 |
|---|---|---|---|
| 精确稳定面支持范围与兼容承诺 | 76–82 / M12-U0023 | B5-W0739–0748、B5-W0798 | 稳定面声明支持修订及环境、方向、迁移、弃用窗口、错误行为、到期、升级和回滚前置。保留 Application-facing Stable 与 Public Extension Stable 两层。Provider、协议角色、依赖、模型条件或表示变化须按原承诺判定，私有持久化迁移和 Adapter 观察留在私有边界。 |
| 显式首版规则及后继兼容性 | 84–89 / M12-U0024 | B5-W0749、B5-W0798 | 精确 accepted 首版规则仅省没有对象的前版迁移。负向演进、完整性、隔离和替换义务仍适用。后继必须明列支持的前版集合及 break。未知阻提升，CompatibilityEvolutionGate 消费已声明承诺。 |
| 冻结后正式 Module 准入 | 93–96 / M12-U0026 | B5-W0750 | BP02 消费适用的 ModuleAdmissionGate 结果及精确冻结公共面。包存在时仍核正式准入，内部或实验面保原权限约束。正式目标由其实际声明选择。 |
| 各正式状态共用精确当前准入决定 | 98–99 / M12-U0027 | B5-W0751–0754 | 核安装、enabled、active configuration 及 Provider activation 各自引用同一当前 FormalModuleAdmissionDecision。错 revision、过期决定或借用测试激活均阻。 |
| 部署绑定完整正式激活集合 | 99–104 / M12-U0027 | B5-W0755–0756 | 每个所需激活须进入精确 FormalProviderActivationSetRevision。混用测试/正式权限或漏激活均拒绝。非 Module 依赖从 Application/Kernel 闭包验证。DeploymentQualificationGate 的证明限于本环境和本工作负载、资源、故障域及运维边界。 |
| 生产就绪消费适用的当前输入 | 106–111 / M12-U0028 | B5-W0647–0653、B5-W0655、B5-W0757、B5-W0805 | 核精确 passed DeploymentQualificationGate 结果、精确 passed 的冻结后 EvaluationGate 结果、当前 satisfied EvaluationDecision，另核正式激活、可靠性/安全、运维与回滚。EvaluationProfile 对应本部署和激活集合。EvaluationGate 未通过时，satisfied 决定不能代替该结果。 |
| 独立生产批准绑定部署、就绪结果及证据与正式激活 | 113–116 / M12-U0029 | B5-W0758–0761、B5-W0805 | BP05 下的 Production Approval Authority 发行不可变决定。核一个精确 DeploymentRevision、当前 passed ProductionReadinessGate 结果、该结果对应的有效证据及同一正式激活集合。若就绪结果失效，即使证据仍可读取也阻止批准。 |
| 批准内容和正负结果 | 116–119 / M12-U0029 | B5-W0762–0773 | 核 BusinessApplication、ClientApplication 和 Tenant 的 purpose/scope、有效期、获授权责任人、policy、流量和资源上限、回滚/事故 owner、幂等及预期缺席/当前前驱。保 `approved`、`denied`、`unresolved` 的结果区别。 |
| 实际作用关口的独立授权与收窄 | 119–125 / M12-U0029 | B5-W0774–0775、B5-W0805 | 每次操作核精确有效的平台批准、商业权限及 BP03 最终授权和其它适用域前置。到期、撤销、漂移或就绪未知时阻新用并启动获授权的 drain/对账。保留历史和未收敛实效的状态。只有明确当前 approved 后继授予自身流量范围。 |
| 同一部署的冻结后 Evaluation | 137 / M12-U0039 | B5-W0782 | 生产就绪核同一范围的当前 satisfied 决定和证据，缺或失效时阻该就绪。 |
| 测试权限用作正式资格 | 138 / M12-U0040 | B5-W0783 | 即使实现字节一致，正式激活仍须正式授权。 |
| 已就绪而批准缺席或过期 | 139 / M12-U0041 | B5-W0784 | 目标部署保持原就绪事实，新生产流量须有当前批准。 |

本节沿用原表 `open` 和 `not_executed`。后续 C3 逐阶段锁定原角色和输入，
再用同一版本的实际 Gate、授权和消费证据核验目标环境。
