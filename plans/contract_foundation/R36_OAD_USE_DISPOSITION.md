# r36 OAD／approval-use 当前处置

[CT315计划](../CT315_R36_OAD_USE_DISPOSITION.md)消费[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)，主源为member01的Operation Authorization行、
member04:759–864与有效BP03-002-R2；原R6及完整OAD/Approval语义仍适用。
这里只交付有限C2规范处置，C3全部open，全部原case和A1–A15未执行。

## 范围与精确读取

| 当前文件 | 内容与边界 |
|---|---|
| [逐父处置](traceability/r36_oad_use_disposition.csv) | CT292原11父，加Core的C-W16–19和全部九项AT工作直接父并集128，共139；原16列逐值保留，新列只解释当前OAD/use分支与工作/场景反边。 |
| [工作](traceability/r36_oad_use_work.csv) | 16组原职责当前迁移、12组r36新增规范及15组架构case要求，共43组；旧五类预期单列历史比较，当前delta覆盖原“writer/key未定”条件，不重标旧通过。 |
| [原文来源](traceability/r36_oad_use_sources.csv) | 107个精确r36文本区间，含原保留内容、重写owner行和member/ADR两处增量；逐字引文及source-work direct/context双向。不是107个已认证运行source。 |
| [Core工作清单](traceability/r36_oad_use_core_inventory.csv) | 全67组工作及原五类预期保留，13组迁直接子scope，54组明确保留/传递待核；不声称整个528父或所有OAD consumer迁完。 |

本片原父集合可由两个旧处置/工作表独立重建，不需Git或私有生成器。它不是全域
原子总量：Core有sharedcarrier、cleanup/Credential等其它分支，139父仍只本片的
直接子范围。原32CSV、CT292/300实质及其它机器不改；旧blocked/definition_gap和
旧owner列是历史输入。最新owner/key看当前列、K组及r36原文，不据旧列继续等待决定。

## 原职责迁移与非迁移分支

CT292的0404/0406是policy/currentgrant评价职责，不新增Evaluation fact；0405
原Approval input由Approval/Control发行，不让OAD writer代写grant。0407是唯一
三值OAD；0408–0413共同绑定完整不可变decision、actor、operation/target、payload、
所有适用current inputs及request幂等，不变成六个fact/commit；0414是actual消费重验。
这些旧字段、33条原预期文字及正常/失败/unknown/replay/phase任务均保留。

Core C-W16保七种fact不互推，C-W17保完整Decision/Grant字段与原outcomes，
C-W18保reservation七字段/CAS及重放冲突，C-W19保显式release/已consume不返还。
Core九项AT直接子工作分别沿用其原内容/角色/五预期，再应用当前delta；不是
把原四blocked项单独改名。sharedcarrier的其它Grant/Credential分支仍各原key，
不能把整个carrier因包含OAD字段迁到Operation Authorization事务。

Core的其它54组没有在此完成逐父迁移。清单明确标出GR原WO/Run域、OA原A/B
子覆盖、CredentialRevision/use producer缺项及cleanup/material-release/传播的
后继消费重核。它们有OAD/approval适用条件时须守本片guard，但其所有传递父未
因此闭合；不把“保留”解释为已证明不受影响。CT309恢复前仍须核这些传递边。

## 已明writer/key与独立信任边界

K01：唯一use writer是既有BP03 Authorization Authority的Operation Authorization
logical context，写reservation、reserved/released/consumed successor、immutable
grant-use state/watermarks和own current。Approval/Control继续独占ApprovalDecision、
ApprovalGrant及SafetyIntervention，不由use writer改grant或maximum use bound。
Lineage、BP01、BP04、Audit、同host/库名均不能取得use决定权。

K02：独立current BP03治理在请求评价前固定exact lineage/operation allocation。
grant发行者只消费该assignment，永久绑定一份exact authority identity/allocation，
不能创建或扩大assignment。请求、Lineage认证、local absence不能选择allocation；
missing/overlap/conflict/unknown阻positive。旧无绑定grant不当fresh，同一grant即使
在两个既有allocation各见空库，也只其独立已绑定allocation可能合法初始化。
本片不选择真实治理服务/认证/持久存储实现，不能以writer已明宣真实信任成立。

K03/K12：全部OAD发行、own restriction/current变化、use变化串行于同一个
Operation Authorization key domain的exact non-recycled authority identity＋allocation
identity。所有grant/operation及无finite approval OAD均受该key管辖；chain、
reservation、OAD仍各独立current slot，不是global head。Grant WO/AgentRun、BP01
和Approval/Control key不同；无finite approval不造reservation，也不豁免key/current。

K04：live chain/request/OAD不能转fresh allocation或per-grant/operation key绕过
已消费/幂等。restore保完整committed use/request history；authoritative absence、
history或continuity不明，不初始化empty chain。repartition须新accepted allocation
和continuity决定，非Application优化。R6保留的“Grant allocation未解决use”只限制
该Grant分配，不能据此抹除已接受R2的明确分配。

## 容量、claim与三种原子事务

K05：reservation来自exact authenticated grant revision/maximum bound。比较当前
use-state/watermark/capacity，committed consumed＋outstanding current reservations
不超过grant bound；首建须同key的authoritative absence和current lawful grant，
零counter或不可用storage都不证明absence。

K06：claim namespace包含exact allocation、governed request kind、declared lineage
namespace和complete declared request identity。grant/reservation/actor/operation/
target等完整选择是payload；同identity换payload必须冲突，不能另key路由。
reservation、OAD、release有不同claim空间和精确causal refs；新request不能绕容量、
重复consume或重建committed use。相同payload重放原disposition，不发新permission。

| 边界 | 同一个key内的完整成员／条件 |
|---|---|
| K05 reservation | 比current use-state/watermark与capacity，提交一份exact reservation、新immutable use-state、current slots、request disposition和durable publication intent。 |
| K07 finite authorized OAD | exact authorized OAD、恰一current reservation的consume、immutable consumed successor、对应immutable use-state/current slots、OAD/request idempotency disposition、durable publication和任何required expected-audit obligation，全部commit或全部不commit。 |
| K09 release | 比exact current reservation，并在同一serialized history证明从未对它commit authorized OAD；提交唯一immutable released successor、use-state/current slots、request disposition和publication。denied/unresolved不consume，consumed不可release。 |

K08：上述事务不写Approval/Control、Lineage、BP01、BP04、AuditRecord或外部source。
required expected-audit obligation不等跨context写AuditRecord。原grant、authorization、
policy/current条件仍在该边界成立，source protocol必须证明适用性/撤销排序；
unknown source或revocation ordering不commit authorized/use。自己的cut、内容匹配、
Digest、包接受或Repository双审都不是外source current/合法读/排序证明。

## 失败、恢复与actual consumer

K10：release只可能还未消费的capacity，不发行新grant/恢复grant authority；后来
reservation仍要独立current输入。expiry/revocation、timeout、crash、dispatch failure、
cancel、possibly-dispatched、Audit或手工改counter均不能恢复consumed capacity。
BP04传播/对账已决定事实，不能选择consume/release或改写历史。

K11：precommit即使已prepare任一成员，crash也无partial authorized/use结果；
postcommit丢reply/publication，只能查原key权威历史并重放一份完整结果/义务，不再
consume。unknown commit不猜失败，不以重试新身份绕行。历史authorized不等新permission，
每次actual dispatch重验全部适用current输入。local use事实不证明外部effect，
本片不给物理事务、真实source认证、真实execution或C6结果。

原A/B读取与ordinary side effect分开：A只既有封闭control、无新OAD；B需自身完整
Handling而无第二OAD，合法native denied/unresolved读取不等业务authorized。future
read response不能成为OAD自身发行前置，own cut不证cut后或跨owner当前/one-use/fence。
原全部Ref/actor/lineage/operation/target/purpose/Port/Profile/lifecycle/Handling等
required维度仍在原适用phase，无输入不作wildcard，不能借共同key减掉旧前置。

## CT443 BP00 原子追溯

member01 第 27 行委派 OAD、读取治理与 approval-use 的 owner，细化范围由
member04 和有效 ADR-BP03-002-R2 给出。以下 50 行关联 24 个现有工作。
来源列只引用对应子句，完整直接和上下文关系见原 CSV。member01 的
`OU36-S005` 直接关联 AT-W01–12，K01–K12 通过 member04 和 ADR 的直接来源
细化对应条件。 [member01 第 27 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L27) ·
[member04 原子边界](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L759) ·
[有效 ADR 原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L1814) ·
[来源表](traceability/r36_oad_use_sources.csv) · [工作表](traceability/r36_oad_use_work.csv)

### 职责、治理与共同 key

原政策、grant 与读取沿各自 owner。适用的 issuance 和本地 current 更新由 BP03 Operation Authorization 串行。

| 适用阶段 | 原子要求 | 单故障、未知或重放 | 工作 | 直接子句来源 |
|---|---|---|---|---|
| 请求评价 | 比较所选政策与授权输入 | 缺少适用政策时保留未知，评价本身不发行新的事实 | OU36-AT-W01 | OU36-S001 / OU36-S002 / OU36-S005 |
| Approval/Control 发行 | Approval/Control 独立发行 ApprovalDecision 及其适用的 ApprovalGrant | use writer 代写原 grant 或调整其额度时拒绝 | OU36-AT-W02 | OU36-S005 / OU36-S007 |
| 消费原 grant | 核原 owner 的 exact grant 与 current disposition | 历史 grant 无本次当前性时阻新授权 | OU36-AT-W03 | OU36-S005 / OU36-S012 / OU36-S013 |
| OAD 发行 | BP03 独占不可变 OAD 及三种既有 outcome | 缺失权威输入按原因 unresolved 或 denied | OU36-AT-W04 | OU36-S002 / OU36-S005 |
| 现有读取治理 | BP03 独立治理 versioned source trust 和 source-read policy | 保留各原 owner 的证明和披露责任，领取 OAD 内容不产生操作授权 | OU36-AT-W04 | OU36-S003 / OU36-S005 |
| 提交与恢复 | 同一结果保完整决策和本地可恢复知识 | 部分写入不得成为已提交结果 | OU36-AT-W05 | OU36-S005 / OU36-S028 |
| 正向评价 | 绑定 exact authenticated actor | 换 actor 拒绝新的正向结果 | OU36-AT-W06 | OU36-S005 / OU36-S029 |
| 正向评价 | 只选一组 exact operation 和 target 及适用阶段 | 跨操作或目标拒绝新的正向结果 | OU36-AT-W07 | OU36-S005 / OU36-S029 |
| 正向评价与幂等 | 绑定原操作 payload Digest | 变 payload 不沿用旧授权 | OU36-AT-W08 | OU36-S005 / OU36-S029 |
| 发行及适用的消费 | 绑定所有适用 current inputs | 缺失、过期或撤销阻正向路径 | OU36-AT-W09 | OU36-S005 / OU36-S013 |
| 请求恢复 | 用精确请求取原已提交结果 | 不同 payload 不得复用原幂等结果 | OU36-AT-W10 | OU36-S005 / OU36-S014 / OU36-S031 |
| use 状态所有权 | 仅 Operation Authorization 写 reservation、reserved/released/consumed successor、不可变 use-state、水位与独立 current slots。原 ApprovalDecision、ApprovalGrant、SystemSafetyInterventionDecision 仍由 Approval/Control 独占发行 | use writer 不改写原 grant 或额度，Approval/Control、Lineage、BP01、BP04 和 Audit 不代写 use 链 | OU36-K01 | OU36-S056 / OU36-S057 |
| 评价前置 | 当前 BP03 治理独立分配 exact lineage/operation 的 authority/allocation | 请求、Lineage 认证或空库均不能选 key。缺失、重叠、冲突或未知阻正向 | OU36-K02 | OU36-S058 / OU36-S059 |
| 原 grant 发行 | Approval/Control 将独立选定的 exact authority identity 和 allocation 永久绑定到 grant | 旧 grant 缺绑定不能初始化，两处局部 absence 不能让同一 grant 双初始化 | OU36-K02 | OU36-S058 / OU36-S059 |
| reservation 发行 | reservation 的 exact authority identity 和 allocation 与原 grant 的固定绑定及适用治理一致 | 单独替换任一标识，或匹配无法证明时，阻正向 reservation | OU36-K02 | OU36-S058 / OU36-S059 |
| 有限额度 OAD 发行 | OAD 自身的 exact authority identity 和 allocation 与原 grant 固定绑定、reservation 及适用治理一致 | 已有 exact reservation 时，OAD 单独错配或匹配未知仍阻正向提交 | OU36-K02 | OU36-S058 / OU36-S059 |
| 本地序列化 | 所有 OAD 发行、OAD restriction/current 变化及 approval-use 变化按同一 non-recycled authority 和 allocation key 串行 | 每 grant 或每 operation 另分 key 或借 WO/Run、BP01、Approval/Control key 均拒绝 | OU36-K03 | OU36-S060 / OU36-S061 |
| 本地 current 维护 | 每条 use chain、reservation 和 OAD 各有独立 slot | 无关操作不能以全局 head 覆盖已有结果 | OU36-K03 | OU36-S060 / OU36-S061 |
| 恢复与重分配 | 保留原 allocation 的完整已提交 use/request 历史 | 缺历史、权威 absence 或连续性无法证明时阻新用。重分配须有新 accepted 决策 | OU36-K04 | OU36-S062 / OU36-S063 |
| 无 finite approval 的 OAD | 仍串行同一 key，维护 own OAD current 和适用的原输入 | 无 finite 前置时不产生 reservation 或消费。后来的消费仍须复验 | OU36-K12 | OU36-S060 / OU36-S061 |

### Reservation 与请求幂等

适用的 finite grant 先由独立来源证明原版本和上限，Operation Authorization 按原 key 处理本地请求。

| 适用阶段 | 原子要求 | 单故障、未知或重放 | 工作 | 直接子句来源 |
|---|---|---|---|---|
| 首建 use-state | 同一 key 下比 authoritative absence 和 current lawful grant | 本地计数为零或无可用存储都不能证明 absence | OU36-K05 | OU36-S064 / OU36-S065 |
| 保留容量 | 比较 exact use-state、水位和额度 | consumed 加尚未结束的 current reservations 超上限时拒绝正向保留 | OU36-K05 | OU36-S064 / OU36-S065 |
| reservation 原子提交 | 写一份 exact reservation | 缺 reservation 则整体失败 | OU36-K05 | OU36-S064 / OU36-S065 |
| reservation 原子提交 | 写新的 immutable use-state | 缺 use-state 则整体失败 | OU36-K05 | OU36-S064 / OU36-S065 |
| reservation 原子提交 | 更新相应 current slots | 缺任一所需 slot 则整体失败 | OU36-K05 | OU36-S064 / OU36-S065 |
| reservation 原子提交 | 记录原请求 disposition | 缺请求 disposition 则整体失败 | OU36-K05 | OU36-S064 / OU36-S065 |
| reservation 原子提交 | 记录 durable publication intent | 缺意图则整体失败 | OU36-K05 | OU36-S064 / OU36-S065 |
| 请求认领 | claim 按 exact allocation、governed kind、lineage namespace 和完整 request identity，三种 kind 各有空间与 causal refs | 缺失或错用 claim 作用域拒绝认领 | OU36-K06 | OU36-S066 / OU36-S067 |
| payload 比较及重放 | 将 grant、reservation、actor、operation、target 等选择比较为 payload，并按同 identity 和 payload 取原 disposition | 变 payload 冲突。新 request 不得绕额度、二次 consume 或重建已提交 use | OU36-K06 | OU36-S066 / OU36-S067 |

### 有限额度 OAD 原子成员及 writer 边界

仅适用 finite approval 且正向授权前置完整时进入此事务。所有下列提交成员在原 key 内同时成立。

| 适用阶段 | 原子要求 | 单故障、未知或重放 | 工作 | 直接子句来源 |
|---|---|---|---|---|
| 提交前置 | 适用 finite approval 才进入该 use 链，保留原 conditional 谓词 | 缺精确 current reservation 或原条件则阻 authorized/use 提交 | OU36-AT-W12 | OU36-S005 / OU36-S009 |
| 授权原子提交 | 提交一份 exact authorized OAD | 缺 OAD 则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 消耗恰一个 exact current reservation | 零个、多个或过期 reservation 均拒绝 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 写对应 immutable consumed successor | 缺 successor 则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 推进对应 immutable use-state | 缺 use-state 则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 更新对应 current slots | 缺任一适用 slot 则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 记录 OAD/request idempotency disposition | 缺 disposition 则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 记录 durable publication | 缺发布义务则整体失败 | OU36-K07 | OU36-S068 / OU36-S069 |
| 授权原子提交 | 有适用审计要求时记录 expected-audit obligation | 缺适用义务则整体失败。AuditRecord 仍由原 Audit owner 写入 | OU36-K07 | OU36-S068 / OU36-S069 |
| 权威与撤销边界 | 原 grant、authorization、policy 与 currentness 由各 owner 提供可验证输入，证明提交关口的适用性与撤销排序 | source 或顺序未知阻 authorized/use。事务不写 Approval/Control、Lineage、BP01、BP04、AuditRecord 或独立源 | OU36-K08 | OU36-S070 / OU36-S071 |

### Release、恢复与实际消费

Operation Authorization 决定本地 release 和恢复。后续 dispatch、读取及发布对账分别服从原有边界。

| 适用阶段 | 原子要求 | 单故障、未知或重放 | 工作 | 直接子句来源 |
|---|---|---|---|---|
| denied/unresolved 发行 | 保留 reservation，当前 OAD 结果不消耗它 | 非正向结果若改变所用额度则拒绝该变更 | OU36-K09 | OU36-S072 / OU36-S073 |
| release 比较 | 比 exact current reservation，并以同一串行历史证明该 reservation 未对应已提交的 authorized OAD | 已 consume、前驱不符或历史不明时拒绝 release | OU36-K09 | OU36-S072 / OU36-S073 |
| release 原子提交 | 写唯一 immutable released successor | 缺 released successor 则整体失败 | OU36-K09 | OU36-S072 / OU36-S073 |
| release 原子提交 | 写对应 use-state | 缺 use-state 则整体失败 | OU36-K09 | OU36-S072 / OU36-S073 |
| release 原子提交 | 更新相应 current slots | 缺任一适用 slot 则整体失败 | OU36-K09 | OU36-S072 / OU36-S073 |
| release 原子提交 | 记录原 request disposition | 缺 disposition 则整体失败 | OU36-K09 | OU36-S072 / OU36-S073 |
| release 原子提交 | 记录 durable publication intent | 缺发布意图则整体失败 | OU36-K09 | OU36-S072 / OU36-S073 |
| 后续容量及副作用 | 仅按原边界释放尚未消耗的 reservation，后续请求独立重验当前 grant | expiry、revocation、timeout、crash、dispatch failure、cancel、possibly-dispatched、Audit 或手工编辑不能恢复 consumed capacity | OU36-K10 | OU36-S074 / OU36-S075 |
| 提交故障 | 提交前故障保完整旧状态，提交后丢响应或发布从同 key 历史恢复原结果及义务 | 结果未知不得以新身份补写，恢复不得重复 consume | OU36-K11 | OU36-S076 / OU36-S077 |
| 传播对账 | BP04 传播和对账已决定事实及 effects | 不得根据物理观测替代 consume/release 决定 | OU36-K11 | OU36-S076 / OU36-S077 |
| 实际副作用消费 | 在实际边界核精确 authorized OAD、当前 disposition 和全部适用原输入。撤销只收窄未来消费 | 缺失、过期、撤销、漂移及未证明的顺序阻新消费，历史结果仍可核查 | OU36-AT-W11 | OU36-S005 / OU36-S032 / OU36-S033 / OU36-S034 / OU36-S035 |

### 已有实现与待验证关系

O-00-0414 的 ordinary-effect 关口要求 exact OAD、各适用原输入与拒绝原因。
A/B 是独立的受保护读取路径。A 使用既有封闭控制，B 要求自身完整 Handling 且无第二 OAD。
own cut 只表示
该 cut 内本地 knowledge。后续消费、跨 owner 的当前性和合法读取须分别验证。
[CT434](../CT434_BP00_OAD_USE_C3.md) · [原父处置](traceability/r36_oad_use_disposition.csv)

现有 r31 BP03-local OAD journal 记录已发行引用，其本地 role 是 restriction/current
与历史恢复。r36 Provider OAD 子片编码有界消费内容及比较关系。共同 key 上的原 OAD
发行与 reservation/use 的并发竞争、事务完整性和未知结果恢复还需可执行关系。具体
验收需验证 K02 原 grant 的唯一分配及 reservation 和 OAD 各自的分配错配、
K05 最后额度竞争、K07 与 K09 的 consume/release
竞争、K08 的合法输入及撤销排序，以及 K11 残缺历史拒绝和原发布义务重放。真实源、
物理 durability、实际发布、运行 Gate 的证明各有原验收条件。
[现有 journal](../../spec/contract/source_inputs/oad_local_disposition/README.md) ·
[Provider OAD 子片](../CT337_R36_PROVIDER_OPERATION_AUTHORIZATION_CONTENT.md)

原 139 父、43 工作和 A1–A15 仍为 `open` / `not_executed`。其余 Core 传递父与全部
强制 C3 缺口依各自依据继续核定。

[CT448](../CT448_R36_OAD_APPROVAL_USE_ALLOCATION_BINDING.md)（有限 C3）用 exact
lineage/operation 选择一份独立治理观察，分别比较原 grant、reservation 和 OAD。
涵盖 OU36-K01–K04、K07、K08 和 K12 的本地分配条件。定向验证不同 allocation
的 grant 初始化、reservation 与 OAD 单独错配、以及无 finite approval 仍用共同
key。数值额度、真实治理/grant 认证、当前性和提交仍待后继验收。

[CT449](../CT449_R36_APPROVAL_RESERVATION_LOCAL_COMMIT.md)（有限 C3）在 owner-local
SQLite 验证 OU36-K03–K06 的 reservation 路径。以独立选择的本地 history checkpoint
和原 grant 为前置，比较额度、记录五成员及历史发布义务。实际原 grant 及其 current、
consume/release、真实持久性和传输分别待验收。

[CT450](../CT450_R36_FINITE_OAD_LOCAL_CONSUMPTION.md)（有限 C3）接续
OU36-K07/K08/K11。限定本地 SQLite 和独立选定的合成顺序观察。提交 exact
authorized OAD、consumed successor、独立状态及义务，历史恢复保原结果。
实际 grant/current、撤销排序、release、合法读取、AuditRecord 和物理持久性待验。

[CT451](../CT451_R36_APPROVAL_RELEASE_LOCAL_COMMIT.md)（有限 C3）验证 OU36-K09–K11
的显式 release、原水位、与消费竞争及发布义务的本地恢复。已 consumed 的额度继续计入
use-state。真实来源、完整非正向 OAD、物理持久性和外部消费另验。

[CT452](../CT452_R36_NONPOSITIVE_OAD_LOCAL_COMMIT.md)（有限 C3）接续 OU36-K03/
K06/K09/K11 与 A7，记录私有 denied/unresolved OAD及其待发布义务。与正向
发行共享同一 OAD claim，保持 reservation 和 grant 原水位，后续显式 release
仍独立比较原状态。

[CT453](../CT453_R36_OAD_WITHOUT_FINITE_APPROVAL.md)（accepted，有限 C3）接续
OU36-K03/K06/K11/K12 与 A13。独立选定无需有限额度的正向分支，验证同键
OAD claim、自己的 current 引用、待发布与适用审计义务。空库及含 reservation
历史均保持原 use 槽位。CT454 接续无需额外审计的非正向分支。

[CT454](../CT454_R36_STANDALONE_NONPOSITIVE_OAD.md)（accepted，有限 C3）接续
OU36-AT-W04、OU36-K03/K06/K11/K12 与 A13。记录选定分配中明确无需有限
额度且无需额外审计的 denied/unresolved OAD。共用 OAD claim、独立 current 引用
和原发布义务恢复，保留原 use 水位。CT455 接续同键本地限制。

[CT455](../CT455_R36_OAD_LOCAL_RESTRICTION.md)（accepted，有限 C3）接续
OU36-K03/K11 与 OA-G39/G40。以发行 allocation 同键记录 exact OAD 的限制、
独立水位、发布及 expected-audit。只读查询核完整本地日志。CT457 接续
后继关系，真实原来源、合法读取及实际消费各按原条件验收。

[CT457](../CT457_R36_OAD_LOCAL_SUCCESSOR.md)（accepted，有限 C3）接续
OU36-K03/K11 与 OA-G39/G40。在同一 Operation Authorization allocation
追加已发行 exact OAD 的后继关系，保留原限制、原回执和 use 状态。
实际授权评价、合法读取、原来源及 actual consumer 待验。

[CT458](../CT458_R36_OAD_LOCAL_CONSUMER_CHECK.md)（accepted，有限 C3）接续
OU36-AT-W09/W11、OU36-K11 与 OA-G42。以一次只读事务核有界的 exact OAD
和已绑定的输入角色，拒绝已受限、被替代、非正向或不匹配的本地决定。
真实原输入、合法读取及 BP04 实际消费继续按原条件验收。

## CT464 普通操作的实际消费

适用范围为需要 Handling 和最终 OAD 的普通读取或业务操作。执行方依动作
分别为 BP01、BP02 或 BP04。下表把原阶段顺序、正向适用条件和单故障预期
连到既有工作，供实际 BP04 consumer 的后继机器关系核对。
[CT464 计划](../CT464_R36_OAD_DISPATCH_BOUNDARY_TRACE.md) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L119) ·
[member06](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md#L88) ·
[member08](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md#L60) ·
[ADR-BP03-002-R2](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L1893)

| 原条款 | 适用阶段和正常前置 | 单故障、未知或历史条件 | 既有工作 |
|---|---|---|---|
| member06 88–96 | 各适用原 predicate 的当前结果进入 Data Handling Authority 的精确 Handling | 缺适用原 predicate、顺序或绑定时保持拒绝或未决。未知适用性不能视为豁免 | OR-W0334 |
| member06 93–99 | BP03 消费精确当前 Handling，再发行最终 OAD。该 OAD 的范围只可进一步收缩 | 单独 Handling、较旧 Handling 或扩大 scope 的 OAD 均无法形成正向授权 | OR-W0335 / OR-W0337 / OR-W0338 |
| member06 98–103 | privacy、lifecycle、export 各自先判定。classification、consent、visibility、authorization、retention、content safety 和 export eligibility 各有原前置 | 用最终 OAD 自证原 predicate，或用一个已通过的 predicate 替代另一项或不同 purpose 时拒绝 | OR-W0340–OR-W0349 |
| member04 469–478；member06 134–141 | B 的合法披露按它自己的 Handling 和独立读取条件验收，普通操作使用自己的 Handling 和最终 OAD | 已经合法读取的 native denied 或 unresolved 决定保持原结果。普通消费仍核原结果和每项当前输入 | OR-W0351 / OR-W0352 / OU36-AT-W11 |
| member04 119–140；member06 94–102；member08 60–64 | 每次实际副作用派发由执行方在本次动作关口核唯一当前 authorized OAD、精确目标与操作边界、自己的 Handling 和全部适用当前原输入 | 缺失、过期、撤销、被替代、冲突、越权或错 lineage/工作/Run/操作/目标时，依原原因阻新消费 | OR-W0336 / OR-W0339 / OR-W0353 / OU36-AT-W09 |
| member04 489–505 | BP03 自身的完整 committed cut 支持核该 OAD 当时的本地限制和后继。原 grant、执行、Provider、Handling、policy/time/use 等分别向原 owner 复核 | 本地 cut 之后可能有新限制。任一原输入撤销、漂移或顺序不可证时阻新消费 | OR-W0327–OR-W0329 / OU36-AT-W11 |
| member04 500–508；member06 137–142 | 在各自实际披露或消费点验证适用事实和顺序，跨 owner 的声明凭各自原依据 | 读取 cut 无法证明跨 owner 事务、Lease、one-use admission 或物理 fence；初始 WorkOrder/root 保原 admission 路径 | OR-W0330–OR-W0333 / OR-W0354 / OR-W0355 |
| member04 817–826、838–844、855、859；R2 1893–1899、1910、1914 | finite-use 与已授权 OAD 在 BP03 分配关口同提交。已提交后丢回复时重放原处置和义务，每次实际派发仍重验 | 发行关口无法证明原 grant/source 撤销的顺序时保 denied 或 unresolved。重放不重复 consume 或授予新的派发权限 | OU36-K07 / OU36-K08 / OU36-K11 / OU36-A06 / OU36-A10 |
| member04 832–844、858；member08 115–141；R2 1893–1899、1913 | BP04 传播、归并实际观察并写自己的派发知识。原 approval-use 状态由 BP03 保有 | 派发失败、超时、取消或仍未知时保留已消耗用量。普通重试须满足适用条件之一：可验证前次未发出、外部幂等契约绑定同一精确操作及 payload，或显式对账后继确定重试为安全的下一动作。新派发仍独立核当前授权 | OU36-K10 / OU36-K11 / OU36-A09 / R4W-0163–R4W-0167 |

CT458 能从同一 SQLite 读取快照重验 exact OAD Ref、actor、操作边界、
payload Digest、被绑定原输入的选择及本地限制。CT350 用各自的私有限定
类型记录 attempt/observation/reconciliation，当前 `oad_ref` 是文本，
`oad_status` 是受保护前置值。后续组合须证明 BP04 的独立消费选择与 BP03
精确 Ref（issuer、identity、revision、Digest）、lineage、actor 和 payload
的一致性，并于每次实际动作关口复核 OAD 处置及全部适用原输入的当前性与顺序。
成功的本地检查和 BP04
attempt 记录仅供各自范围内使用。B 的实际披露、跨 owner 顺序、物理 fencing
及作用、真实 source/current 和运行 Gate 继续按各自条件验收。
[CT350](../CT350_R36_DISPATCH_KNOWLEDGE_COMPOSITION.md) ·
[CT458](../CT458_R36_OAD_LOCAL_CONSUMER_CHECK.md) ·
[r31 OAD 工作](traceability/r36_r31_oad_work.csv) ·
[r31 OAD 来源](traceability/r36_r31_oad_sources.csv) ·
[r36 OAD/use 工作](traceability/r36_oad_use_work.csv) ·
[r36 OAD/use 来源](traceability/r36_oad_use_sources.csv) ·
[BP04 工作](traceability/r36_bp04_work.csv) ·
[BP04 来源](traceability/r36_bp04_sources.csv)

[CT465](../CT465_R36_BP04_LOCAL_OAD_PREPARATION.md)（accepted，有限 C3）接续
OU36-AT-W11、OU36-K11、OR-W0339、OR-W0353 与 R4W-0153。
有限派发准备对同一 OAD、operation、actor、lineage 及 payload Digest
作 exact 比较，普通 Capability 的新尝试使用 BP03 当次本地复核。
原 Dispatch 历史知识和重试判定仍守各自边界。真实动作和合法读取尚待验收。

## A1–A15与旧证据

work表逐条保留member04:850–864与BP03-002-R2:1905–1919的同一15要求，各自
精确来源及K组context边可反查。两处不是30个独立case，更不是已跑测试。
最后额度竞争、same/changed payload、全原子/pre-post crash、release race、失败不还、
revocation排序、restore不reset、新request/grant不绕bound、无finite同key、错误
writer/key及双allocation first-use均单列，不能只测正常路径。

CT16旧r27 staged/serial模型只有其已证局部机制，不证明当前allocation、真正
durability/并发或完整事务。CT183/r31 LocalStore的journal/cut/幂等/intent/audit
只原own-current知识；CT293–296完整内容/projection关系只其原内容边。原GR/OA
工作也只真实子scope。复用既有证据而不重跑未变suite，不称“没有实现”，也不
累计旧局部pass当r36通过。C3还须编码完整输入/关系/失败/consumer，并逐接口
定义可信proof与App责任，不能用部署未完成免除规范工作。

## 当前验证与后继

定向文档验证通过、五项文档损坏拒绝；精确candidate独立语义/边界双审各0/0/0、
无finding，接受有限C2，见[审查](CT315_REVIEW.md)。不预称
139父/43工作/107来源或清单计数证明全域穷尽。原表不改、所有C3 open/case未执行。
后继为本片全部强制规范的C3、Scenario迁移、Memory/Provider强制C3、Core其余
传递父核查，以及先更新输入再恢复CT309。完整C2/C3和C4–C7/Gate均未完成。
来源/current/合法读、独立信任、持久事务、OS/kernel/资源及运行前置未闭，安装执行关闭。
