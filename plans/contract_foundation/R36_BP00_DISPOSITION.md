# r36 BP00 剩余父语义处置

本页记录 CT357 对 BP00 原 1093 父中尚未有显式当前行的 876 父的 r36 当前处置。输入是
accepted r36 的 member00、member01、README.md 与 9 个 BP00 ADR。已由 CT143 处置的成员
与已由 `r36_oad_use`（11）/`r34_package`（206）处置的父不计入本片。本页只表示 C2 当前
处置和 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp00_obligations.csv](traceability/bp00_obligations.csv)，共 1093 行。本片处置表是
[r36_bp00_disposition.csv](traceability/r36_bp00_disposition.csv)，共 876 行，每行保留原 16 列
并追加 current owner、phase、source、work、guard 和状态。对应工作表是
[r36_bp00_work.csv](traceability/r36_bp00_work.csv)，source 表是
[r36_bp00_sources.csv](traceability/r36_bp00_sources.csv)，guard 表是
[r36_bp00_guards.csv](traceability/r36_bp00_guards.csv)。

796 个原 source unit 按 r36 重锚：778 个 literal_equal（189 同位、589 位移）、15 个
blueprint_revision_or_current_edit、3 个 superseded_or_removed。15 个 edit 中：M00-U0003、
M01-U0004、MR-U0043（revision identity 串）；M01-U0017（fact authority 表行新增 OAD/Provider）；
MD-U0027/0033/0089/0095（DECISIONS 本地声明 58→60/replacement）；MR-U0023/0041（README
metadata/local ADR declaration）；MD-U0077/0085/0090/0112/0116（5 个 R1 effective 行在 r36 变为
R2，R1 文本只保留在 inherited comparison 表）。3 个 superseded 是 MR-U0001/0002/0003（README
profile 由 Scoped Cleanup Executor 改为 Owner Allocation/Exact Scenario Source，原 cleanup 文本
在 r36 不存在）。309 个 ADR unit 全在 9 个 BP00 canonical block 内。`legacy_applicability` 是原
applicability 的逐字副本，不是 r36 重推导。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| concept-audit | 227 | member00 Project concept audit：admission set、consumer、authority responsibility、non-goal。 |
| admission-matrix | 145 | member01 Kernel Admission Matrix：Kernel Core、Platform Governance、Post-freeze、Adapter-private-or-removed 四类互斥，无跨 tier 提升。 |
| admission-execution-boundary | 17 | ADR-BP00-009：BP03 只发 admitted/rejected/unresolved；BP01 消费一个 exact current admitted decision 并 co-commit 自己的 WO/root 与 bounded inputs；无 hidden BP03/BP04 transaction/double consume。 |
| fact-authority-matrix | 128 | member01 Logical context and fact authority matrix：每 fact 一个 sole writer。 |
| contract-stability-tier | 54 | ADR-BP00-002 六 Contract Stability Tier：declared consumer、meaning owner、独立版本，无 undeclared consumer/borrow。 |
| failure-convergence | 51 | member01 failure convergence / cross-context consistency：durable knowledge、convergence owner、terminal behavior。 |
| canonical-rules | 46 | member00 Common canonical rules。 |
| case-requirements | 40 | `binding_role=case_requirement` 的 required fixtures/cases，保持 not_executed。 |
| kernel-boundaries | 45 | high-level IO、phase/writer boundaries、Witness boundary 与 ADR-BP00-005 feasibility/TF interface（11）。 |
| boundary-invariants | 47 | system/authority boundary、architectural invariants、revision/contract/snapshot/ownership 与 ADR-BP00-004 GateSubject（19）。 |
| eligibility-applicability | 24 | Discoverability/Resolvability/Dispatchability 与 applicability 独立 checkpoint。 |
| information-layers | 20 | Authoritative State、Audit、Recording、Telemetry 与 rebuildability/retention。 |
| identity-lineage | 16 | Identity spaces、lineage、scope、actor foundations 与 ADR-BP00-001 product isolation（6）。 |
| tf-hypothesis | 16 | ADR-BP00-005 BP04 hypothesis：exact identity、comparison basis、environment、observations、success/failure/inconclusive/veto/cleanup。 |

所有父项仍 `c3_status=open`、`case_status=not_executed`。current_owner 逐值取原
`authority_owner`；876 父的 direct source 全部 literal_equal，r36 新增行的 owner 不在本片，
需后继切片按新原子重推导。BP00 共同边界不被改写成单一 BP00 writer。

## Guard catalog

`G-bp00-admission-tier`（145 父）只约束 Kernel Admission Matrix 四类互斥；不得跨 tier 静默提升。
`G-bp00-admission-execution`（17 父）约束 BP03 admission 与 BP01 co-commit：一个 exact current admitted decision、一次消费、无 hidden BP03/BP04 transaction。
`G-bp00-contract-tier`（54 父）约束 Contract Stability Tier 的 declared consumer、meaning owner、独立版本与合规升降级。
`G-bp00-failure-convergence`（51 父）约束每个 failure point 的 durable knowledge、convergence owner 与 terminal behavior。
`G-bp00-case-requirement`（40 父）只登记 required fixture/case 的 normal/negative/unknown；不提升为 Gate/runtime。
`G-bp00-fact-authority`（128 父）约束每 fact 一个 sole writer，其他 authority 只引用不 co-write。
`G-bp00-identity-isolation`（16 父）约束 Tenant/Principal/ClientApplication/BusinessApplication 身份与 lineage 不跨租户合并。
`G-bp00-gate-subject`（19 父）约束 ADR-BP00-004 GateSubject 的 exact subject、Digest、self-contained locator、canonicalization/version 与 VCS-neutral 要求。

8 个 guard 是 8 类实际消费条件；其余 7 个 phase 的 406 父未建立跨域 guard（6 个零 guard phase 共 378 父 + boundary-invariants 中未挂 G-bp00-gate-subject 的 28 父），按来源条件保留。
guard 是条件索引，不是 phase 覆盖证明。

## 验证范围

CT357 验证 876 = 1093 − 11 `r36_oad_use` − 206 `r34_package`，原 16 列逐值保留，796 source
current_text 与 r36 字节一致（3 个 superseded 除外），309 个 ADR unit 落在 9 个 BP00 canonical
block 内，source/work/parent/guard direct 双向集合一致，40 个 case_requirement 保持
open/not_executed。`context_work_ids` 本片未建模（796 行空），不主张 source-context 双向。
CSV 使用 UTF-8/LF、固定列宽和 round-trip。所有结果只证明本片材料一致性，不证明 C3 case 执行
或真实运行前提。

## 剩余风险

原 876 父的 direct source 未纳入 member00:160–167。CT456 补该段的原子追溯。
其它未在本片核对的 r36 内容（member01:26/28/31/39/67-87/141-152/216-224、README:1-16、
DECISIONS 新增声明/replacement）在 CT357 的 876 父 direct source 范围之外，
各项追溯以对应后继切片为准。3 个 superseded README unit 的父（O-00-1035/O-00-0491/O-00-0978）
在 206 仅早期有行内，不在本片 876；本片只把 unit 标为 unknown/superseded，不机械复制。
真实 source/current、合法 ordinary read、持久事务、Module/Skill/Provider producer、物理端点、
runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。

## CT456 初始身份与委任边界

下表按 member00 第 160–167 行定位，第 158 行提供普通 actor 的上下文。
两处在 r34 同位置已有，
CT215 的义务和案例保留原锚点，以下逐行指向这些既有记录。其它成员的引用只
限定对应条件。工作与案例的短编号按表头所列前缀解释。
[CT456 计划](../CT456_R36_BP00_INITIAL_IDENTITY_TRACE.md) ·
[r36 member00](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/00_ARCHITECTURE_BASELINE.md#L158) ·
[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L141) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L179) ·
[member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md#L244) ·
[ADR-BP03-001-R6](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L1592) ·
[CT215 义务表](traceability/r34_installation_obligations.csv) ·
[CT215 案例表](traceability/r34_installation_cases.csv)

| r36 直接原文 | 原子要求 | 原责任及消费边界 | 拒绝条件 | 既有工作（IN34- 前缀除 BW） | 案例（IN34- 前缀） |
|---|---|---|---|---|---|
| member00 160；member04 241–248、275–278 | 初始身份写入与认证原有 actor 为不同操作 | Lineage 独占初始身份发行，写入绑定原认证来源。普通认证核既有身份 | 以登录结果代初始发行，或 staged 身份直接取得普通资格 | O080 / O081 / O095；BW-W0303（member00 158 上下文） | C080 / C081 / C095 / N02 |
| member00 161–162；member04 181–186、190–197；R6 1594–1597 | 一个明确选定的 fresh installation 要求独立有效外部委任 | 部署组织先指定委任与验证路径；Lineage、BP03 在各自写入前消费 | 仅靠空库、仓库身份、安装权限或自选委任时停止 seed | O001 / O003 / O005 | C001 / C003 / C005 / N01 |
| member00 161–162；member01 143–151；R6 1604–1611 | 初始写入由 Lineage 和 BP03 分别进行，仅限各自事实 | Lineage 发行初始身份。BP03 写有限 governance/trust/read policy。两者各自本地提交 | 一个 writer 同时登记另一方的事实，或将另一方回执当作本地提交 | O080 / O087 / O096 | C080 / C087 / C096 / N02 / N03 |
| member00 162；member04 246–248、264–268；R6 1606–1608 | 普通操作等待相应初始化及交接完成 | 实际 consumer 核两侧结果及关闭、terminal claim、发布和适用审计收敛 | staged 状态或任一必需交接输入未知时保留当前不可用状态 | O095 / O142 / O143 / O144 / O145 / O146 / O147 / O148 | C095 / C142 / C143 / C144 / C145 / C146 / C147 / C148 / N02 / N06 |
| member04 269–272 | 交接最终读取遵守委任选定的只读范围 | 各原 owner 在实际读取时核准精确 recipient、representation 和本方当前准入，写关闭后仍维持该窄读路径 | 错接收方、错表示或当前准入已撤销即停止读取。写关闭时切断合规最终读，或用最终读越权写入和一般读，也应拒绝 | O149 / O150 / O151 / O152 / O153 | C149 / C150 / C151 / C152 / C153 / N04 / N05 |
| member04 272–278；R6 1610–1611 | 完成交接后切换至普通认证、授权与读取 | 原 owner 停用 commissioning-only read。Lineage、BP03 和普通 reader 依原 actor 与精确当前规则执行 | 旧 commissioning reader 继续取数，或普通供应和 A/B 缺当前原输入时，停止受影响操作 | O154 / O155 / O156 / O157 | C154 / C155 / C156 / C157 / N06 |
| member00 163；R6 1597–1598 | 外部 commissioning principal 不增设 actor 分支 | Lineage 仍核 accepted 的 OperationActorRef 分支；外部主体只在委任路径中出现 | 外部主体作为请求中的普通 canonical actor 时拒绝 | O052；BW-W0303（member00 158 上下文） | C052 / N11 |
| member00 163–164；member01 143–149 | 外部委任或 custody 不取得领域写入权 | 委任和 claim 是原外部输入；Lineage、BP03、Audit 各持原写入权 | 以 custody 的 claim 代 owner 决定时拒绝 | O052 / O096 | C052 / C096 / N11 |
| member00 163–164；member04 224–227；R6 1601–1602 | 本委任仅适用于精确初始化动作 | 普通操作 consumer 核普通身份、policy 及其它适用前置 | 由委任直接执行普通操作或商业效果时拒绝 | O066 / O067 / O068 | C066 / C067 / C068 / N11 |
| member00 164–165；member01 143–145；member04 210–216 | Lineage 单独发行既有分支的初始 governed Veronica service actor | Lineage 在本地事务发行精确初始身份 | 由 Provider 或 BP03 发身份，或选产品服务主体作为初始 actor | O051 / O053 / O080 | C051 / C053 / C080 / N02 / N11 |
| member04 199–208、249–251 | 两 writer 分别核 exact 初始 actor | Lineage、BP03 在各自入口比较同一 mandate 的 actor，BP03 准备本地治理写入时再核 Lineage 已提交结果中的 actor 输入 | 任一 writer 接受空缺或错配 actor，或 BP03 以另一个 actor 代原 Lineage 输入时停止该子步 | O016 / O036 / O101 | C016 / C036 / C101 / N01 / N03 / N11 |
| member00 165–166；member04 241–248 | 外部或 Provider identity 只进入原输入关系 | Lineage 比较委任的 namespace authority、外部认证来源与所选 canonical actor | 别名或未经合法原 owner 提供的标识直接进入 canonical identity | O053 / O081 / O093 | C053 / C081 / C093 / N02 / N11 |
| member00 166–167；member04 213–216；R6 1600–1602 | commissioning access 不产生 Tenant、Principal、ClientApplication 或 BusinessApplication 投影 | 各独立原 producer 保留产品身份或投影建立边界；Lineage 拒绝超范围 seed | 从安装访问推任一产品或租户投影时停止发行 | O055 | C055 / N11 |

表内初始发行、委任、写入及交接条件适用于明确选定的受限初始安装。原有 actor
认证和普通操作遵循原有边界，既有 original provisioning 仍核独立先存根，
实际普通操作核原 actor、scope 和每项授权输入。member11 246–260 为
验收来源，表中的具名正例和逐叶单故障目前都是待执行要求。上下文工作 BW-W0303 保原
`open` / `not_executed`，IN34 义务保 `not_proven_here`，案例保
`not_executed`。先前拟 Lineage seed 校验提供有限内容入口，当前委任、身份
原来源、合法披露和实际写入各有独立前置。
[拟 Lineage seed 入口](LINEAGE_INITIAL_SEED_INPUT.md)

## CT463 OAD 读取与 Grant 写入权威

member01 第 67–73 行规定受保护 OAD 读取的各原 owner。第 77–86 行规定
CapabilityGrant 与 BP01 执行隔离。第 75 行为章节标题。member04 的
Operation Authorization allocation 单独规定 OAD 和 approval-use 的共同 key。
[CT463 计划](../CT463_R36_BP00_OAD_READ_GRANT_OWNERSHIP_TRACE.md) ·
[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L67) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) ·
[member06](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)

| member01 原行 | 当前责任与消费阶段 | 单独拒绝或保持结果 | 既有工作 |
|---|---|---|---|
| 67–68 | BP03 在既有 scope 内治理版本化 source-trust/read policy。BP03 独占 OAD 的 committed identity 和本地 restriction/currentness。A/B 分别消费两类当前输入 | OAD 决定不能自选 read policy，已获准读取也不改变原决定 | OR-W0001 / OR-W0002 / OR-W0005 |
| 68–69 | Lineage 在 A/B 准入前独立认证既有 reader 及其精确 lineage 和当前身份 | BP03、reader 自述或已有 Handling 不能认证身份，身份单独不授读权 | OR-W0008 / OR-W0042 |
| 69–70 | 各原 owner 认证自己的事实与 proof，按实际披露检查本方当前限制。BP03 当前 policy 与原 owner 披露约束各核 reader、lineage、目标、动作、purpose、representation、destination、environment 和 request | 任一适用输入缺失、失效或错配，停止受影响披露。BP03 不代写 Lineage、分类或 Handling | OR-W0003 / OR-W0065–OR-W0082 |
| 70–71 | A/B 依独立根。first trust、source mapping、policy、rotation 和 revocation 均有各自的治理授权与原边界 | 所求 OAD 或未准入读取的结果不能成为自身治理根，待验证输出不能补前置 | OR-W0026–OR-W0034 |
| 70–73 | A 保留封闭控制读取，B 核原生 OAD 表示的完整 Handling 和 current。普通 operation 沿原 predicate→Handling→final OAD→executor | 同 host 不能合并 owner，正向 Handling 不能代另一原输入。该 profile 不新增 Kernel type、公开面、业务 grant 或真实 source service | OR-W0004–OR-W0007 / OR-W0152 |
| 77–79 | BP03 grant key 包含 grant domain、适用产品 lineage 和 exact WorkOrder identity。BP01 执行用自身 key | 即便 WorkOrder identity 相同，仍拒绝跨域 key 互换 | RG-W0020–RG-W0023 |
| 79–81 | 同一 BP03 key 下一个 WorkOrder grant 和每个 AgentRun grant 有独立 current slot | 不用一个 WorkOrder 全局头替代兄弟 Run grant 的当前状态 | RG-W0024 / RG-W0025 |
| 81–84 | BP01 独占执行身份 claim，创建 WorkOrder/root 或 child 时在同一事务提交对应已发行的精确 Grant revision 引用。BP03 独占 Grant 事实写入 | 缺少创建分支对应的精确 Grant 引用时不得提交创建。每个 owner 只写自己的事实，共享进程或存储不合并事务 | RG-W0003 / RG-W0004 / RG-W0138（WorkOrder/root 引用。child 依据 member01 第 82 行） |
| 84–86 | planned-target 按 member04 的顺序与原 source 条件处理。Grant key 与 Operation Authorization allocation key 分开。后者承载本地 OAD/current 与 approval-use 串行 | 不从原 grant key 或共址推 use writer，不把未来目标或授权作为自己的前置 | RG-W0236 / OU36-K01 / OU36-K03 |

OR-W0001–0008 与 OR-W0042 等从 [OAD 工作表](traceability/r36_r31_oad_work.csv)
反查 [原来源](traceability/r36_r31_oad_sources.csv) 和各自阶段。原授权与读取
相互独立。Grant 及 OAD/use 通过各自工作表定位，保持原适用分支、原 C3
`open` 与案例 `not_executed`。真实来源、A/B 合法披露和实际消费仍待各自验证。
[Grant 工作表](traceability/r36_r30_grant_work.csv) ·
[Grant 来源表](traceability/r36_r30_grant_sources.csv) ·
[OAD/use 工作表](traceability/r36_oad_use_work.csv) ·
[OAD/use 来源表](traceability/r36_oad_use_sources.csv)
