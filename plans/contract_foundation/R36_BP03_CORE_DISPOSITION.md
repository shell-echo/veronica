# r36 bp03_core 剩余父语义处置

本页记录 CT363 对 bp03_core（`bp03_core_obligations.csv`）中 **400 个仅早期父** 的 r36 当前处置。
bp03_core 的 128 个 r36 有行父已由 accepted **CT315**（`r36_oad_use_disposition.csv`）覆盖，本片
不重复处置；本页只补 400 个仅早期父。输入是 accepted r36 的 member04 与 4 个 ADR
（ADR-BP03-001-R6、002-R2、003-R1、004-R1）。本页只表示 C2 当前处置与 C3 缺口登记，不表示
C3 执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp03_core_obligations.csv](traceability/bp03_core_obligations.csv)，共 528 行、16 列；
本片只取 400 个不在 CT315 的父。处置表是 [r36_bp03_core_disposition.csv](traceability/r36_bp03_core_disposition.csv)，
400 行，保留原 16 列并追加 current owner、phase、phase rule、applicability、source、work、guard
和状态。工作表是 [r36_bp03_core_work.csv](traceability/r36_bp03_core_work.csv)，source 表是
[r36_bp03_core_sources.csv](traceability/r36_bp03_core_sources.csv)，guard 表是
[r36_bp03_core_guards.csv](traceability/r36_bp03_core_guards.csv)。

120 source：115 个原 unit 的 r36 重锚（114 literal/1 edit）+ **5 个 C-S221–C-S225 current-source
supplement**（从 r34 恢复，补 BP03 两 Grant issuer/current、namespace/key/slots）；69 个父挂
supplement，supplement 行有反向 obligation_ids。current_owner 取
authority_owner，并对 O-03C-0394/O-03C-0395 改为 BP03 Authorization Authority（ADR-001-R6:1537-1547
sole issuer；其 legacy predicate/notes 保留原值，C3 只剩 source/current proof）。approval 18 行保留其混合 owner（Approval/Control Authority 12、已认证 WorkOrder
control 请求 source 5、BP01 Execution Authority 1）；r36 只把 **ApprovalUseReservation 链** 的
sole writer 定为 BP03 Authorization Authority（该链的行在 CT315，不在本片）。本片的 128 个 r36
有行父以 CT315 为 current，CT363 不覆盖。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| credential | 127 | Credential identity/grant 绑定 exact current key/issuer/scope/finite-use limit 与 protected resolver release。 |
| cleanup | 69 | Scoped resource cleanup actor/authorization 使用 exact current actor/scope/authorization。 |
| commercial | 44 | Commercial source facts/projections 是 exact input，不是平台 writer authority。 |
| workorder | 43 | WorkOrder admission 使用 exact current admission decision/identity。 |
| authorization-lineage | 39 | Authorization lineage/contraction 保 exact parent/lineage/current 与 monotone restriction。 |
| fixtures | 38 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| approval | 18 | Approval/Control Authority 是 ApprovalDecision/ApprovalGrant/SystemSafetyInterventionDecision 的 sole issuer；WorkOrder control command 是 BP01 execution input；ApprovalUseReservation 链的 sole writer 是 BP03 Authorization Authority（在 CT315）。 |
| adr-normative | 10 | BP03 ADR-001/002/003 的 Decision/Consequences 与 ADR-004 cleanup Decision/Consequences 规范内容；not metadata-only。 |
| scope | 6 | Scope/authority 每 fact 一个 owner；无 aggregate writer。 |
| ownership | 6 | Ownership/deferred surface 显式；不静默扩 scope。 |

全部 400 行仍 `c3_status=open`、`case_status=not_executed`；38 个 case_requirement 保持
not_executed。

## Guard catalog

`G-bp03c-credential`（127 父）约束 credential identity/grant。
`G-bp03c-cleanup`（69 父）约束 scoped resource cleanup。
`G-bp03c-commercial`（44 父）约束 commercial source facts/projections。
`G-bp03c-workorder`（43 父）约束 WorkOrder admission。
`G-bp03c-authorization-lineage`（39 父）约束 authorization lineage/contraction。
`G-bp03c-fixtures`（38 父）约束 required fixtures/cases。
`G-bp03c-approval`（18 父，owner 为 Approval/Control / WorkOrder control source / BP01 混合）约束 approval/control boundary；ApprovalUseReservation 链的 sole writer 是 BP03 Authorization Authority（该链在 CT315）。
`G-bp03c-adr-normative`（10 父）约束 ADR Decision/Consequences。
`G-bp03c-scope`（6 父）约束 scope/authority。
`G-bp03c-ownership`（6 父）约束 ownership/deferred surface。

10 个 guard 覆盖 400 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。guard owner 对
混合 family 写“各type原语义owner分别约束”，不冒充单一 writer。

## 验证范围

CT363 验证 400 父集合、原 16 列逐值保留、120 source current_text 与 r36 字节一致（114 literal/
1 edit/5 supplement）、4 个 ADR block canonical 边界、source/work/parent/guard direct 列对（含
supplement 反向 obligation_ids）、
38 case not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只
证明本片材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

current_owner 392/400 从 authority_owner 继承；8 行例外为 O-03C-0394/0395（sole issuer）与
O-03C-0194–0199（BP02 CapabilityPort/Provider Binding owner）。work 的 requirement/title/
normal/single_fault/unknown 逐字沿用原父；guard 是 phase 级条件索引。因此本片只做 r36 锚点
重定位 + phase/guard 标注，不记作重新推导的 current 语义。C-S221–C-S225 是 supplement。真实 source/current、合法 ordinary read、持久事务、物理 fencing、
runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。

## CT526 职责分派与 F5 跨阶段授权

member04 第 927–950、1002–1010 行。以下原父均为 `open`，案例均为
`not_executed`。职责行沿用 `ownership` 阶段。F5 案例由 C6 按同版
Contract 和各自的消费边界验证。第 1007 行由 OAD/use 表承接，其余使用 core 表。

[CT526 计划](../CT526_R36_BP03_AUTHORITY_BOUNDARY_TRACE.md) ·
[r36 member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#ownership-and-deferred-surface) ·
[OAD/use 来源](traceability/r36_oad_use_sources.csv) ·
[OAD/use 工作](traceability/r36_oad_use_work.csv) ·
[OAD/use 处置](traceability/r36_oad_use_disposition.csv)

| 原文行 | 直接来源 | 原父 | 直接工作 | 职责及消费边界 |
|---|---|---|---|---|
| 929–933 | R8S-M04-U0066 | O-03C-0388 | BC-W0388 | BP03 管 admission、authorization、approval/control 和 Credential 语义。商业原事实由 BusinessApplication 提供，BP01 负责执行与 Context 应用，BP02 负责 capability、Provider、Artifact、transformation 及 Skill 内容生命周期，BP04 负责容量、派发、可靠应用、重试、fencing、对账。消费者按事实种类取各自权威的输入。 |
| 937–938 | R8S-M04-U0068 | O-03C-0389 | BC-W0389 | BP03R1 定义技术用量、预算账本、调整、结算、关闭、重开、最终化及无用量。用量与预算消费者据其原语义验收。[BP03R1](R36_BP03R1_DISPOSITION.md) |
| 939–940 | R8S-M04-U0069 | O-03C-0390 | BC-W0390 | BP03R2 定义数据分类、Conversation/Memory 共享、同意、保留、删除、审计访问、删节和 no-export。读取、披露和清理消费者核适用的数据判定。[BP03R2](R36_BP03R2_DISPOSITION.md) |
| 941–943 | R8S-M04-U0070 | O-03C-0391 | BC-W0391 | BP03R3 定义间接提示注入、多媒体与主动内容处理、opaque pass-through、含可执行内容的 Skill、转换安全及 ArtifactScanDecision。各内容消费者核其适用输入。[BP03R3](R36_BP03R3_DISPOSITION.md) |
| 944–946 | R8S-M04-U0071 | O-03C-0392 | BC-W0392 | 持久化事务拓扑、Lease、容量、派发不确定性、对账、secret store/KMS 机制及运维清理，按事项交由 BP04 或后继 Contract/Application 的适用 owner。[BP04](R36_BP04_DISPOSITION.md) |
| 948–950 | R8S-M04-U0072 | O-03C-0393 | BC-W0393 | IAM、policy engine、KMS、secret store、数据库、workflow engine、Gateway、Provider SDK、线格式与部署拓扑均留待后继选定，保持原契约及选型前置。 |
| 1006 | R8S-M04-U0117 | O-03C-0454 | BC-W0454 | `admitted` 只提供准入结论。分别核容量、派发、执行结果、用量、数据访问和成熟度的独立前置。 |
| 1007 | OU36-S041 | O-03C-0455 | OU36-C-W16 | `granted` 由 Approval/Control 发行。操作授权、Credential 使用和 BP01 执行转换各由原消费者核本阶段条件。OU36-K01 将批准决定、Grant 和安全干预的发行交给 Approval/Control，将 reservation、后继、额度状态、水位和当前槽的唯一写入交给 BP03 Authorization Authority 的 Operation Authorization 上下文。仅在操作规则要求有限批准时，独立认证 Grant 及其当前处置，核 reservation 与 use 链。必需来源或撤回顺序未知时阻止授权与消费提交。全部 OAD 均遵守共同分配 key、幂等性及当前输入规则。无有限批准依赖时，OAD 可按本身前置验收。 |
| 1008 | R8S-M04-U0119 | O-03C-0456 | BC-W0456 | 当前 CredentialGrant 限于其作用域，能力资格、操作成功和内容安全分别取原权威证据。 |
| 1009 | R8S-M04-U0120 | O-03C-0457 | BC-W0457 | BP04 的 reservation 或 Credential 交付对账只提供可靠性输入。历史 BP03 决定保留原内容，后继决定仍由原 writer 按其条件发行。 |
| 1010 | R8S-M04-U0121 | O-03C-0458 | BC-W0458 | 适用的 BP03R1/R2/R3 predicate 缺失或未知时，依赖它的操作须失败闭合。实际适用性及输入由对应 owner 提供。 |

第 927、935、1002、1004–1005 行分别引入职责段、后继职责清单和 F5 表格。
原子义务定位使用上表正文。F5 验收逐项替换被误当成授权的输入，
并分别验证必需输入缺失、未知时的结果。已接受的有限模型及追溯可按
各自范围复用。真实跨阶段消费与完整案例执行仍待验收。
[Credential 关系](../CT349_R36_CREDENTIAL_GRANT_USE_COMPOSITION.md) ·
[容量关系](../CT352_R36_CAPACITY_ADMISSION_COMPOSITION.md) ·
[OAD 消费](../CT464_R36_OAD_DISPATCH_BOUNDARY_TRACE.md)

[CT527](../CT527_R36_OAD_REQUIRED_CURRENT_INPUTS.md) 将 O-03C-0458 的一条
Handling 前置关系接入本地 OAD 复核和派发准备。检查调用方独立选择的完整 Ref
及当次已绑定的观察。其余适用 predicate 和原 F5 案例沿同版 Conformance 验收。

[CT528](../CT528_R36_OAD_HANDLING_OUTCOME.md) 为同一原父补当次 Handling 判定。
本地 OAD 消费与 BP04 派发准备核对同一操作的完整引用、当前观察和 `allowed` 判定。
原案例仍为 `not_executed`。

[CT529](../CT529_R36_OAD_HANDLING_APPLICABILITY.md) 为同一原父补普通派发的
适用性前置，核独立选定的当前授权政策及该政策要求的 Handling 引用。

[CT530](../CT530_R36_DISPATCH_SOURCE_PROOFS.md) 对同一原父的政策适用性与
Handling 观察分别验证合成证明，绑定一次派发请求，并复读本地 OAD cut。

[CT531](../CT531_R36_DISPATCH_SOURCE_TRUST.md) 为同一原父核两条独立选定的
签发者信任绑定、有效期、验证材料和当次 cut，并在登记前分别复读。

[CT532](../CT532_R36_DISPATCH_SOURCE_READ_ADMISSION.md) 对同一原父补政策及
Handling 的普通读取前置，分别核读方、读取决策和原 owner 披露观察。

[CT533](../CT533_R36_DISPATCH_READ_ATTESTATIONS.md) 对同一原父分别认证两条
读取链的四项合成观察，使用独立选择的材料和当前信任 cut。

[CT534](../CT534_R36_DISPATCH_SOURCE_DISCLOSURE.md) 对同一原父接入两个合成
读取适配器调用，核读取前置、返回上下文及证据字节。

## CT460 有限额度、控制与干预

member04 与 ADR-BP03-002-R2 共同约束下面的发行及消费关系。ADR Context
第 1752–1756 行将 BP01 执行状态转换、Approval/Control 审批和干预、Operation
Authorization 有限额度分到各自边界。可变计数、Audit、超时和重试都不形成额度恢复。
共同 allocation 下的完整同提交成员与 A1–A15 继续使用原 OAD/use 处置。
[CT460 计划](../CT460_R36_APPROVAL_CONTROL_ATOMIC_TRACE.md) ·
[r36 member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L708) ·
[有效 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L1744) ·
[OAD/use 处置](R36_OAD_USE_DISPOSITION.md)

每行的工作号可在两张工作表反查直接来源，再用 [核心来源表](traceability/r36_bp03_core_sources.csv)
或 [OAD/use 来源表](traceability/r36_oad_use_sources.csv) 回到以下及各自保留的原文。
[核心工作表](traceability/r36_bp03_core_work.csv) · [OAD/use 工作表](traceability/r36_oad_use_work.csv)

| member04 / ADR 行 | 本阶段要求及责任 | 单独拒绝或保持的结果 | 既有工作 |
|---|---|---|---|
| 710–715 / 1760–1763 | 各原 owner 分别发行请求、审批、grant、reservation/use 后继、控制命令与干预事实 | 从资格、请求或观察直接推出批准，或把已批准决定当成 reservation、消费或 release 时拒绝 | OU36-C-W16 |
| 717–722 / 1762–1767 | Approval/Control 写不可变三值 ApprovalDecision。仅 granted 可发行含原约束及 expected-current 或 expected-absence 的 grant | denied、unresolved 或缺精确原 scope/current 时无新 grant | OU36-C-W17 |
| 724–730 / 1769–1775 | Operation Authorization 比 exact grant revision、operation、actor、幂等身份、payload Digest、剩余额度水位和前驱 | 改载荷、跨操作、过期、撤销、旧水位及末额度竞争按各自条件拒绝。同请求同载荷只返回原结果 | OU36-C-W18 / OU36-K05 / OU36-K06 |
| 732–737 / 1777–1781 | 有限批准适用时，Operation Authorization 在 authorized OAD 发行同事务消费恰一当前 reservation 并写 consumed successor | dispatch 或外部结果无从选择消费，重放保历史 | OU36-AT-W12 / OU36-K07 |
| 739–741 / 1783–1785 | 非正向 OAD 保原 reservation。Operation Authorization 在同键比较确认没有 authorized 提交后，才可写唯一显式 release | 自动释放、重复释放、已消费释放均拒绝 | OU36-C-W19 / OU36-K09 |
| 741–745 / 1785–1789 | 保已消费额度。BP04 只传播和对账已决定事实 | 失败、超时、取消、未知、对账、Audit、重试或手改计数均不能返还额度 | OU36-C-W19 / OU36-K10 |
| 747–749 / 1791–1793 | BP01 实际应用检查 current ControlAuthority | 其它 authority 或历史权限不能代当界授权 | BC-W0261 |
| 747–749 / 1791–1793 | 控制命令绑定 final operation authorization | 缺失或替换最终授权时停止应用 | BC-W0262 |
| 747–749 / 1791–1793 | 控制命令绑定 sequence | 不匹配本次控制顺序时拒绝 | BC-W0263 |
| 747–749 / 1791–1793 | 控制命令绑定 target execution revision | 目标版本漂移时拒绝 | BC-W0264 |
| 747–749 / 1791–1793 | 控制命令绑定 idempotency identity | 同一身份重放不得重复应用，载荷漂移时不得重放原处置 | BC-W0265 |
| 747–749 / 1791–1793 | BP01 Execution 独占实际状态转换 | BP03 决定不能写 execution current | BC-W0266 |
| 751–753 / 1795–1797 | BP03 Approval/Control 独占签发安全干预。核 accepted reduction rule 与当前目标，才可评价 reduce、pause、isolate、quarantine 或 revoke | 未知规则、目标失效或其它 writer 不得签发正向干预 | BC-W0267 |
| 753–757 / 1797–1800 | 干预消费方各按原职责限制其效果 | 分别拒绝造 ApprovalGrant、扩大 grant、scope、capability、Credential、data visibility、execution responsibility 或 business authority，以及替代普通授权、改写历史成功或给 service actor 加 Tenant authority | BC-W0268–BC-W0278 |
| 981–982 / 1806–1807 | 末额度竞争和同载荷重试分别保存在原案例中 | 比较当前水位后至多一份预留成功，双方均不满足条件时可零成功。同身份及载荷重放不重复消费 | OU36-C-W18。OU36-A01 / OU36-A02 提供 r36 同键案例 |
| 983–985 / 1808–1810 | 非正向后显式 release、已消费后 dispatch 失败、Audit 声称返还分别核 | 待释放和已消费的分界保持，Audit 或超时不改原链 | OU36-C-W19。OU36-A07 / OU36-A09 提供 r36 同键案例 |
| 986 / 1811 | 对当前已授权边界收窄或暂停，由 BP03 按 accepted 规则评价 | 正例保留干预可达性，实际执行权仍由适用原 owner 判定 | BC-W0444 / BC-W0469 |
| 987 / 1812 | 按原两张案例表核加 capability、Credential、Tenant scope、执行控制及一般 grant 或 scope 扩大 | 对每种变体单独拒绝，保原决定和历史 | BC-W0445 / BC-W0470 |
| — / 1923–1924 | 批准资格、执行转换和可靠跨上下文应用沿单向接口，各自保留决定权 | 执行或传播结果不能倒写额度，可变计数不能替代不可变链 | OU36-C-W16 / OU36-C-W18 |
| — / 1925–1926 | 原安全响应可在接受的规则下关闭受影响操作 | 安全响应只限原作用域，通用授权和实际执行仍由各自权威边界判断 | BC-W0405 |

最后两行保留 member04 F3 与 ADR 原案例各自的失败变体和原来源。四项
Core 案例仍为 `not_executed`。基础额度案例仍按 OU36 的原来源和 r36
适用条件核对。当前缺口是完整干预发行与受约束消费、其它原输入和真实跨
owner 顺序。CT448–CT458 的本地事务与复核只证明各自有界关系。

## CT461 Credential 发行与使用

member04 和 ADR-BP03-003-R1 分别约束 Credential 原载体、grant 发行和实际
受保护解析。ADR Context 第 1936–1940 行给出前置关系。BP00 的身份、scope
和授权各自核验，BP02 提供精确 Provider、external-service 和 Binding。
配置、Provider handle 和可解析引用不能证明短期 grant。原 CredentialRevision
来源、use chain writer/key 和实际释放观察仍按各自缺口核定。
[CT461 计划](../CT461_R36_CREDENTIAL_ATOMIC_TRACE.md) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L866) ·
[有效 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L1928) ·
[既有有限机器关系](../CT349_R36_CREDENTIAL_GRANT_USE_COMPOSITION.md)

| member04 / ADR 行 | 应用阶段与原要求 | 失败或边界 | 既有工作 |
|---|---|---|---|
| 868–873 / 1936–1940、1944–1948 | 分开材料、身份、不可变 revision、受保护 CredentialRef 或 SecretRef、短期 grant。在本次 use 核独立授权 | 材料存在、Provider binding、环境配置、历史成功和可解析引用都不能独自满足当前使用条件 | BC-W0279–BC-W0288 |
| 875–880 / 1950–1954 | 原 CredentialRevision 绑定非回收身份、版本、原 issuer/source、purpose、resource/action、lineage applicability、轮换／替代和受保护完整性信息 | 相同标签或材料字节分别保留原身份、lineage、purpose、撤销、保留与审计责任。记录不携带长效明文。具体原 producer 仍待定位 | BC-W0289–BC-W0298 / BC-W0396 |
| 882–886 / 1956–1959 | BP03 Credential Authority 签发不可变三值决定。决定自身精确绑定 current inputs、reason、idempotency、payload Digest 和 expected-current。仅 granted 可产生一份可用 grant | 拒绝由其它 owner 发行，denied/unresolved 无 grant | BC-W0299–BC-W0306 |
| 888–889 / 1959–1960 | 发行绑定 exact actor、ClientApplication、适用的 Tenant 和 Principal、WorkOrder、AgentRun、operation | 身份、用域或执行对象错配时停止该 grant | BC-W0307–BC-W0313 |
| 890–892 / 1960–1962 | 发行绑定适用 Port/Profile 及 Provider definition、external-service 和 Binding，分别绑定 CredentialRevision 与受保护 Credential/Secret Ref | 缺少适用引用或引用改变时拒绝，每种引用在实际使用时还需自己的当前证明 | BC-W0314–BC-W0319 / BC-W0518 / BC-W0521 / BC-W0525–BC-W0528 |
| 893–897 / 1962–1966 | 发行绑定 purpose、resource、action、protocol/operation class、direction、validity 或 governed deadline、use limit、current OAD、适用 approval、revocation watermark、idempotency、payload Digest、reason 和 expected-current | 各维度保持收缩关系。实际使用分别核授权、适用审批、水位和有效期，已随 OAD 消耗的批准额度不重复扣减 | BC-W0320–BC-W0334 / BC-W0516–BC-W0517 / BC-W0519–BC-W0520 |
| 899–903 / 1965–1971 | 各角色分别核原输入的适用性和可解析性。purpose、resource、action、Provider binding 或 operation 改变要求新决定 | 对缺失、未知、陈旧、撤销、轮换、替代、过期、耗尽、冲突、跨 lineage、跨 operation、跨 Binding、扩大或不可解析逐项关闭受影响路径 | BC-W0334–BC-W0353 |
| 905–908 / 1973–1976 | 不可变 reservation 自身绑定 exact grant、operation、protected resolution purpose、幂等身份、payload Digest、剩余额度水位及 expected-current 前驱。提交时比较当前水位和前驱 | 水位或前驱竞争失败不创建可用预留。相同身份改载荷冲突。末额度至多一项预留和物料释放可成功 | BC-W0354–BC-W0361 / BC-W0510–BC-W0511 / BC-W0514 |
| 908–912 / 1976–1980 | 实际释放前重验 exact current grant 和全部适用原输入、唯一有效 reservation 以及剩余可用额度。成功的获授权物料释放触发该有限 use 的消耗 | 调用尝试或回执无法证明成功释放。原 use writer 凭受保护事实确认一次消费。同身份同载荷只能返回原处置 | BC-W0362–BC-W0366 / BC-W0515–BC-W0528 |
| 913–917 / 1980–1984 | 确证失败发生于物料释放前，才可提交一次显式 release successor。释放状态不明时保持 reservation 不可用，等待 BP04 对账 | 超时、缓存、时钟和 resolver 观察不成为 grant 的更新、撤销或恢复。结果未知时停止再次解析 | BC-W0367–BC-W0368 |
| 919–921 / 1986–1988 | 禁止长效明文进入 model、Module、Skill、Sandbox 持久状态、Context、log、telemetry、Audit payload、公共 Application 面及 Blueprint/Contract 事实 | 每个明文出口分别作为必须拒绝的暴露 | BC-W0369–BC-W0378 |
| 921–925 / 1988–1992 | Adapter/Gateway 可在最小已授权边界执行受保护解析，材料短驻，防诊断导出，执行撤销及清理 | 解析实施者不得发行、扩权、续期或恢复 grant | BC-W0379–BC-W0387 |
| — / 2009–2012 | Provider 与 secret-store 实现应能在项目自己的授权边界内替换。BP03R3 可加适用 Skill/content 安全谓词 | 实现替换不能移交原授权。分类不能授予 Credential grant 或改写其身份 | BC-W0406–BC-W0407 |

| member04 F4 / ADR 案例原行 | 单独验证的行为 | 既有案例工作 |
|---|---|---|
| 993 / 1998 | 精确操作需要指定 CredentialRevision 和资源动作时，可签发保持收缩关系的当前 grant | BC-W0446 |
| 994 / 1999 | 只有受保护引用时拒绝使用 | BC-W0447 / BC-W0471 |
| 995 / 2000 | purpose、operation、Binding、resource、action、lineage、version 或撤销水位变化分别要求新决定 | BC-W0448 / BC-W0472 |
| 996 / 2001 | 历史 Provider 成功只保留观察，尚无当前授权 | BC-W0449 / BC-W0473 |
| 997 / 2002 | 末额度竞争至多一次成功，双方条件不足时均可失败 | BC-W0450 |
| 998 / 2003 | 释放状态未知时保持不可用并禁止重复解析 | BC-W0451 |
| 999 / 2004 | 逐原面核长效明文暴露。拒绝允许该暴露的设计，并将已发生的暴露判为安全失败 | BC-W0452 / BC-W0474 |
| 1000 / 2005 | 允许 Adapter 在 exact current grant 内实施已准操作，grant 发行仍由原 owner 负责 | BC-W0453 / BC-W0475 |

字段及案例工作可从原工作表反查来源单元。共享案例保两处规范出现及各自
工作号。原案例均为 `not_executed`，C3 仍为 `open`。CT349 的无材料
合成关系可复用到相应检查。具体 CredentialRevision 发行者、用链 writer/key、
原合法解析、真实物料释放与结果对账仍需建设和验证。
[原工作表](traceability/r36_bp03_core_work.csv) ·
[原来源表](traceability/r36_bp03_core_sources.csv)

## CT462 cleanup 执行者与授权

本片核受治理的资源 cleanup。该路径沿原授权链收缩，依据精确的当前
角色和原输入。BP03 Authorization Authority 负责授权，BP04 负责技术
Binding 和原接入职责，受保护 endpoint 执行其适用的验收。当前缺口包括各原
producer 的独立认证、合法读取、当前输入与实际效果顺序。
[CT462 计划](../CT462_R36_CLEANUP_AUTHORIZATION_TRACE.md) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L664) ·
[member08](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md#L246) ·
[ADR-BP03-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L4049)

| member04 / ADR 原行 | 适用阶段与责任 | 独立失败条件 | 既有工作 |
|---|---|---|---|
| 666–672 / 4049–4053、4057–4059 | BP03 核实际执行者属于现有受治理 service actor 或另一允许的 OperationActorRef 分支，逐项检查认证、产品 lineage、资源及目标 scope、purpose、适用 CredentialGrant 与 handling/safety。实际效果关口分别认证执行者和 endpoint | 服务名、旧执行者及旧技术 Binding 无从证明当前执行者或权限。伪造 Tenant/Principal、借旧 Run grant、扩 allocation 或使用未经认证的 endpoint 均拒绝 | BC-W0165–BC-W0174 / BC-W0408–BC-W0409 / BC-W0480 |
| 674–678 / 4060–4063 | BP03 独占最终 OAD。绑定稳定 resource-use key、不可变 attempt、完整命令、当前 lifecycle 与 Lease 代际及 token、执行者和已发行 Binding、受保护 endpoint identity/scope、各适用 current source/authority/policy 和 use boundary | 任一适用输入缺失、陈旧、漂移或错配，停止受影响授权 | BC-W0175–BC-W0188 / BC-W0412 |
| 679–684 / 4049–4053、4064–4067 | 原授权链与收缩继续约束 cleanup。BP03 按原原因保留 denied 或 unresolved | 资源回收的必要性、负向 Lease、已撤销 grant、reduction decision、intent 或只读 dispatch basis 均不能替代精确授权。禁止业务撤销例外、新服务授权根和行政 grant | BC-W0189–BC-W0193 / BC-W0414–BC-W0415 / BC-W0480 |
| 686–691 / 4063–4064 | 各 BP02 原 owner 提供 exact CapabilityPortProfileRef、当前适用性和资格、Provider Binding 和配置，依次由 proposal、技术 Binding、最终授权、admission 及 dispatch knowledge 核验 | 同 endpoint 名、缺失或陈旧引用、错误声称不适用时拒绝。私有直连不进入本 profile | BC-W0194–BC-W0199 / BC-W0413 |
| 693–694 / 4059–4060 | BP03 独立核 Binding 创建授权，绑定所提议执行者、endpoint、attempt、命令和当前资源范围 | 任一字段不同即停止创建路径。未来 Binding 不可以作为自身创建前置 | BC-W0200–BC-W0204 / BC-W0410 |
| 694–697 / 4060–4063 | BP04 发行技术 Binding，BP03 最终 OAD 再绑定该精确已发行版本 | 只拿提案或者创建授权执行效果，引用另一个 Binding 或形成循环时拒绝 | BC-W0205 / BC-W0411–BC-W0412 |
| 699–702 / 4069–4072 | 原身份／来源认证、当前授权、BP04 提交和技术接入、实际 effect、endpoint 约束分别核验 | 正向 OAD 不代提交、接入、执行，不能恢复 Lease、重启 Run、修改 Workspace 或证明物理 fencing | BC-W0206–BC-W0213 / BC-W0416 / BC-W0420 |
| member08 310–320 / 4057–4059、4069–4072 | 实际效果关口以已发行 Binding 分别认证提交方与 endpoint，复核 admission identity、完整命令、资源 key/scope、当前 BP03 授权及 lifecycle/Lease 代际和 token。按单调且有作用域的 fencing watermark 排序，保留尚未确认应用的 in-flight 状态 | endpoint 未认证、仅协调器检查、过时命令或 fencing 覆盖不全时阻 affected effect。既有提交效果保原事实 | R4W-0411–R4W-0420 / R4W-0747 / R4W-0755 |
| 703–706 / 4070–4072 | 迟到结果按原 owner 重新核当前合法采集、读取与 handling | 原授权过期保实际历史。过去成功、摘要、相同 issuer 标签或原效果许可不能授历史读取权或证明 current | BC-W0214–BC-W0217 / BC-W0417–BC-W0419 |
| — / 4076–4079 | Contract 后继须明确实际 producer、认证与阶段，验证 source 到 Binding 再到最终授权的单向关系 | 输入漂移和替代须被拒绝，只读 basis 的效果权限为零。保留物理 endpoint 和实施选型的独立验收 | BC-W0421–BC-W0425 |

| ADR 案例原行 | 单独验证的预期 | 既有案例 |
|---|---|---|
| 4085 | 合法当前 actor 和 exact 创建授权允许 BP04 评价 Binding，实际效果尚需最终授权 | BC-W0476 |
| 4086 | 仅提供旧持有人或者服务名时拒绝或保持 unresolved | BC-W0477 |
| 4087 | 必需 grant 已撤销或当前 policy 无法建立时无 cleanup 授权 | BC-W0478 |
| 4088 | 把创建授权用于效果，或拿同一授权创建另一 endpoint 的 Binding，均按错 operation/target 拒绝 | BC-W0479 |

原案例仍为 `not_executed`，工作 C3 为 `open`。实际运行继续核原来源、
合法读取、独立技术接入和受保护 endpoint 的实际执行证据。
[原工作表](traceability/r36_bp03_core_work.csv) ·
[原来源表](traceability/r36_bp03_core_sources.csv) ·
[BP04 工作表](traceability/r36_bp04_work.csv) ·
[BP04 来源表](traceability/r36_bp04_sources.csv)
