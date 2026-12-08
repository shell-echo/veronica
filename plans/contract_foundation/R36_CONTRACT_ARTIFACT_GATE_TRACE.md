# r36 ContractArtifactGate 输入、证据与消费追溯

以下逐项关联 accepted r36 的 Contract subject、Gate 和依赖锁。来源与工作沿用
CT367 的既有直接关系。具体阶段以项目收口板为准，Gate Definition、Applicability、
Evidence Trust 与 Result 各依 r36 独立验收。[member11 原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md) ·
[member12 原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/12_EXTENSION_AND_KERNEL_FREEZE.md) ·
[来源表](traceability/r36_bp05_remaining_sources.csv) · [工作表](traceability/r36_bp05_remaining_work.csv) ·
[CT479 计划](../CT479_R36_CONTRACT_ARTIFACT_GATE_TRACE.md)

| 要求 | r36 位置 / 来源单元 | 既有工作 | 适用阶段与拒绝条件 |
|---|---|---|---|
| 区分架构评审与机器验收 | member11 76–77 / M11-U0034 | B5-W0294 | 架构正负案例提供语义要求。Contract 以同版机器用例证明，物理效果另按实际执行证据。 |
| 先解析 typed subject，再核 canonical integrity，再判断适用性 | member11 103–110 / M11-U0057 | B5-W0314、B5-W0388、B5-W0799 | 按 ContractRevision 分支和该分支的规范字节求值。未知类型、Git ref、目录、任意字典或其它分支的 Digest 均无法取得有效 subject。 |
| ContractRevision 由本领域 authority 绑定完整内容 | member11 114 / M11-U0060 | B5-W0315–0321 | 解析完整 accepted Blueprint/ADR、Schema、Fixture、Conformance 成员闭包及兼容和编码版本。成员缺失、引用漂移或兼容版本错误使本主题无效。 |
| 支持闭合分支与精确有限输入 | member11 124–130 / M11-U0069 | B5-W0389–0398、B5-W0799 | 环境仅为适用的 typed 绑定输入。拒绝未定义分支、额外身份、错误分支字段、旧引用、布局替换或不完整闭包。 |
| GateDefinitionRevision 固定可执行范围、输入与证明规则 | member11 182–191 / M11-U0077 | B5-W0451–0455、B5-W0465–0466、B5-W0797、B5-W0802 | BP05 Gate Definition Authority 发行精确版本。绑定一项分支、Blueprint/Contract、适用义务和既定前置，按声明确定规则，runner 在看见结果后无权更改。 |
| GateDefinitionRevision 固定执行、有效性与结果 owner | member11 184–188 / M11-U0077 | B5-W0456–0464 | 锁 evaluator、Fixture、policy/profile、证据要求、有效性、撤回、timeout/unknown 行为和精确 Result authority。身份不明或未定阈值的运行不能形成有效通过。 |
| 适用性由专属 authority 对本 definition/subject 决定 | member11 193–201 / M11-U0078 | B5-W0467–0468 | 按 accepted 当前规则给 `required`、`not-applicable` 或 `unresolved`。排除须有正向排除谓词，未知字段、空查询或错误分支不产生豁免。ContractArtifactGate 为冻结所需八项之一。 |
| Contract 正向和负向语义覆盖及声明面兼容 | member11 327 / M11-U0089 | B5-W0532–0539 | 对完整 accepted 输入、全域 owner trace、机器编码、正负 Conformance 和声明面兼容逐项评估。只对所绑定 ContractRevision 签发。Application 就绪独立验收。 |
| GateResult 按精确定义、执行和完整证据绑定 | member11 203–209 / M11-U0079 | B5-W0469–0480、B5-W0802 | 指定的 Result authority 在结果中绑定精确 GateDefinitionRevision、subject、适用性、policy/current、评估执行、适用前置、完整 Manifest/Bundle、逐义务 verdict、理由及有效边界。Assessment 执行与产品 Evaluation 独立定位。 |
| GateResult 写入、后继和结果真值 | member11 203–209 / M11-U0079 | B5-W0481–0482 | immutable `passed`、`failed`、`unresolved`，首发核缺席，替换/撤回核当前，单 owner 和幂等键。同键冲突无第二个 head。 |
| 只有全部当前适用义务及 typed 前置通过才能签发 passed | member11 211–217 / M11-U0080 | B5-W0483–0485 | 同一 composition 核完整有效证据。确认违反记 `failed`，证明缺失、无效或含混记 `unresolved`。结果签发和每次下游决定均重验当前 authority、validity 及 composition。重评生成新结果标识，撤销和漂移使旧结果失去消费效力，历史事实保留。 |
| EvidenceManifest 保留逐项身份与精确来源 | member11 282–288 / M11-U0082 | B5-W0486–0504、B5-W0796、B5-W0803 | 枚举精确 artifact/revision/Digest，producer/execution、subject、义务、source/cut、collection/evaluator/Fixture、环境、依赖、分类/出口/保留、有效性和显式缺口。顺序或唯一性错误、缺项及内容变化均阻通过。 |
| EvidenceBundle 解析全部所需精确引用 | member11 289–292 / M11-U0082 | B5-W0505、B5-W0796、B5-W0803 | 对每项依据当前 BP03 handling/export 解析和验证真实证据或受保护引用。Digest 相等仍需各自主题、lineage、权威及作用域。 |
| 采集、验证、信任与域写权限独立 | member11 294–307 / M11-U0083 | B5-W0506–0526、B5-W0796、B5-W0802–0803 | collector 只写观察。核完整性、认证、subject、当前信任、适用性、闭包和有效性。Evidence Trust Authority 固定精确 artifact 类的 issuer、key/attestation、有效/撤回和受保护验证引用，按单一当前 head、幂等及当前输入规则更新。Contract 在 Gate 前编码获准机制。issuer 缺失或不可认证、未知 policy、撤回 key 和错上下文均 unresolved。 |
| 证据保留、访问和失败知识 | member11 309–316 / M11-U0084 | B5-W0527–0530、B5-W0803 | 按 BP03R2 处理保留、删除及 no-export。执行删除后仅可保留规则授权的最小证明。精确证据规则须允许删节投影，且全部所需证明仍可验证。擦除或不可读的必要证明阻止消费。失败、未知执行及禁止副作用按现行 policy 保留其处置。 |
| 依赖锁与冻结从精确有效的上游结果消费 | member11 320–323、328 / M11-U0086、M11-U0090；member12 27–28 / M12-U0009、M12-U0010 | B5-W0531、B5-W0540–0547、B5-W0693–0694 | ApplicationDependencyLockGate 评估自己的精确 ApplicationDependencyLockRevision，消费所绑定 Contract 的当前 passed ContractArtifactGate 及有效证据，再核锁自身的来源、许可、供应链、安全和升级闭包。组件行为另行验收。冻结各槽分别匹配对应 Contract/Blueprint 与依赖锁/工具链/平台。 |

C2–C6 需形成同一完整 ContractRevision 的实际内容和验收输入。C7 由适用
authority 和获准执行取得当前 passed ContractArtifactGate 结果及有效证据后，
ApplicationDependencyLockGate 才有可验证前置。原工作和案例为 `open` 和
`not_executed`。[收口板](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)

[CT480](../CT480_R36_CONTRACT_SUBJECT_CONTENT.md)（`accepted`，有限 C3）核
ContractRevision 的精确 r36 输入、有序 ADR、主题选择、成员内容闭合及版本。本片的
成员为合成输入，实际 C4–C6 内容和 C7 结果仍按原阶段验收。

[CT481](../CT481_R36_CONTRACT_MEMBER_REFERENCES.md)（`accepted`，有限 C3）
复用下列工作行，核封装通过后的合成成员内部关系。各行仍为 `open` 和 `not_executed`。

| 原父 | 工作 | 阶段 | 本片可证明范围 |
|---|---|---|---|
| O-05-0364 | B5-W0317 | subject-branches | 合成 schema 由精确角色、名称和 Digest 关联，正式 schema 与闭包待验。 |
| O-05-0365 | B5-W0318 | subject-branches | 选定 fixture 指向 schema 且由 conformance 引用，正式 Fixture 集待验。 |
| O-05-0366 | B5-W0319 | subject-branches | 选定 conformance 声明指向精确 fixture 与 schema，正式套件及执行待验。 |
| O-05-0442 | B5-W0395 | subject-branches | 拒绝引用错角色、缺失目标、摘要或 schema 关系错配，外部 resolver 待验。 |
| O-05-0445 | B5-W0398 | subject-branches | 每个选定 schema 和 fixture 须能从选定 conformance 声明到达，实际全域闭包待验。 |
| O-05-0846 | B5-W0799 | subject-branches | 复用精确分支与字节前置，再核本 profile 的内部关系，来源权威和正式 resolver 待验。 |

[CT482](../CT482_R36_CONTRACT_FILE_RESOLUTION.md)（`accepted`，有限 C3）
将选定的本地文件读取接到 CT481。原工作和案例仍为 `open` 和 `not_executed`。

| 原父 | 工作 | 阶段 | 本片可证明范围 |
|---|---|---|---|
| O-05-0442 | B5-W0395 | subject-branches | 从选定名称读出的原字节仍须核内容完整性与精确成员引用。 |
| O-05-0443 | B5-W0396 | subject-branches | 描述符逐层走选定本地布局，拒绝根、祖先、角色目录及成员符号链接。 |
| O-05-0444 | B5-W0397 | subject-branches | 精确两层名称集合，阻断多余、错层、别名和非普通成员。 |
| O-05-0445 | B5-W0398 | subject-branches | 必需文件缺失时停止比较，成员齐全后核字节及内部可达性。 |
| O-05-0846 | B5-W0799 | subject-branches | 只限受控合成目录内容。原来源认证、合法读取及正式 resolver 待验。 |

[CT483 证据与信任政策原子追溯](R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)细分证据独立检查、
信任政策发行、装配与精确 Result Authority 消费的现行依据。

[CT492 Gate 定义与适用性原子追溯](R36_GATE_DEFINITION_APPLICABILITY_TRACE.md)
逐项核精确定义、适用性、执行前政策及实际 evaluator 和 Result Authority。

[CT494](../CT494_R36_CONTRACT_ARTIFACT_ASSESSMENT.md)（`accepted`，有限 C3）
比较一项已选择合成评估与六类逐项验证。涉及 B5-W0469–0481、B5-W0483–0485 和
B5-W0532–0539。原工作和案例仍为 `open` / `not_executed`，正式 Gate 单独验收。

[CT495](../CT495_R36_ARTIFACT_RESULT_COMPARISON.md)（`accepted`，有限 C3）
比较定义指定的 issuer、内容及当次合成证据。关联 B5-W0469–0481、B5-W0483–0485、
B5-W0539、B5-W0802。原工作和案例仍为 `open` / `not_executed`。

[CT514](../CT514_R36_GATE_RESULT_BINDING.md)（`accepted`，有限 C3）
对应 B5-W0469–0473，将目录定义、适用性与执行政策的四份原证明接入结果绑定比较。
各证明核同一主体和用途，五项原工作和案例分别为 `open`、`not_executed`。

[CT515](../CT515_R36_GATE_RESULT_CLOSURE.md)（`accepted`，有限 C3）
对应 B5-W0474–0476，按同一依赖锁、Contract、执行证据核精确本地前置及内联闭包。
三项原工作与案例仍分别为 `open`、`not_executed`。

[CT516](../CT516_R36_GATE_RESULT_VERDICTS.md)（`accepted`，有限 C3）
对应 B5-W0477–0481、B5-W0483–0484，核已选依赖锁义务的判定内容、整体理由及时间边界。
七项原工作与案例仍分别为 `open`、`not_executed`。

[CT517](../CT517_R36_DEPENDENCY_LOCK_RESULT_HISTORY.md)（`accepted`，有限 C3）
对应 B5-W0482、B5-W0485、B5-W0802，核一个依赖锁结果的本地历史、发行前复验与当前读取。
三项原工作和案例仍分别为 `open`、`not_executed`。

[CT518](../CT518_R36_DEPENDENCY_LOCK_RESULT_USE.md)（`accepted`，有限 C3）
对应 B5-W0485、B5-W0549，核 baseline 的精确 lock 结果前置和消费时原来源复验。
两项原工作和案例分别为 `open`、`not_executed`。

[CT519](../CT519_R36_BASELINE_PREDECESSORS.md)（`accepted`，有限 C3）
对应 B5-W0485、B5-W0549、B5-W0550。组合 baseline 的独立 Contract 与 lock 结果前置，
核同一精确内容、消费方及当次证明。原工作和案例仍分别为 `open`、`not_executed`。

[CT520](../CT520_R36_BASELINE_ASSESSMENT.md)（`accepted`，有限 C3）
聚合 B5-W0551–0556，核 baseline 的完整有界组件、五类选定判据及测量。
原工作和案例保持 `open`、`not_executed`。

[CT521](../CT521_R36_BASELINE_RESULT_USE.md)（`accepted`，有限 C3）
对应 B5-W0482、0485、0802、0557–0558。核 baseline 的本地历史及 integration 复验当次证据。
各原工作和案例保持 `open`、`not_executed`。

[CT522](../CT522_R36_INTEGRATION_ASSESSMENT.md)（`in_progress`，有限 C3）
对应 B5-W0559–0563。比较独立 Contract、lock 和 baseline 前置、14 组 Kernel 选定分支、
跨 owner 双侧事实引用及精确候选。各原工作和案例为 `open`、`not_executed`。

[CT496](../CT496_R36_ARTIFACT_RESULT_HISTORY.md)（`accepted`，有限 C3）
核选定结果的 SQLite 日志事务及历史读取，局部对应 B5-W0481–0485、B5-W0802。
原工作和案例仍为 `open` / `not_executed`。正式结果及其消费按原阶段验收。

[CT497](../CT497_R36_ARTIFACT_PREDECESSOR_USE.md)（`accepted`，有限 C3）
核依赖锁声明所选的精确 Contract 结果、同一证据及消费时的本地状态。
涉及 B5-W0485、B5-W0531、B5-W0540–0541。原工作和案例仍为 `open` / `not_executed`。
