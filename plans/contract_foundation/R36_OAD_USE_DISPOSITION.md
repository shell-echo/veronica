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
