# r36 Memory 原父与 allocation 当前处置

[计划](../CT313_R36_MEMORY_DISPOSITION.md)限定为有限C2规范处置。
当前输入是[完整accepted r36 C1](BLUEPRINT_INPUT_SCOPE.md)及其
[包外独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)，不是私有提案或Git历史。
member02的Memory段与ADR-BP01-004-R2明确既有BP01 Context Authority为
MemoryRecordRevision/MemorySourceCut的唯一writer；不转移原source事实、
BP03 predicates或Audit Append。完整C2/C3仍in_progress，安装执行关闭。

## 精确范围与读取方式

[逐父表](traceability/r36_memory_disposition.csv)从原bp01_obligations中
source_units含M02-U0018或MD-U0476求并，精确15父O-01-0103..0117。
前六原status为blueprint_blocked，r36已明owner；后九为原BP03谓词消费。
原16列逐值保留，旧待定/预期仅说明原输入，不是当前缺少架构决定；追加列
给出当前owner、direct/context工作和剩余。该集合不是全部Memory、BP01或
传递父项，未选中的member06及其它BP01义务不获豁免。

[工作表](traceability/r36_memory_work.csv)有50个可分派规范工作组，
[来源表](traceability/r36_memory_sources.csv)保48处精确文字/行号及双向边。
149条direct-source边与415条context-source边分别反查；分组/计数不等
原子总数、平台类型或C2完成。新增事务工作对原六维父仅标context，不能
把新allocation当旧字段的直接实现。M1–M7各有正常要求、具体破坏、未知和
重放预期，全部not_executed；工作C3状态全部open。来源角色表示文字支持，
不认证真实issuer/current/合法读取。MS/AS保编号成员/ADR的重复出现，不
以同文删一处；表头/标题是导航，非另一个新义务。

## 两概念、事务与消费阶段

MM-W01–12逐单元保留两概念各六维：fact authority、scope、provenance、
execution/Context role、source-cut use、cross-session reuse。record保不回收
identity、精确lineage/subject/purpose/bounds与原refs/cuts、integrity、转换/
merge理由、omission/uncertainty；它不是instruction/control或外源真/current
断言。cut保精确有序selected revisions、完整refs/integrity、representation/
loss/omission，绑定确切attempt/Context/合法reuse request，不是live pointer
或execution state。每次新消费重验当前适用原source/BP03，不承袭旧许可。

MM-W13–23对应record本地事务：key=exact Context allocation+non-recycled
Memory identity，首次比authoritative absence，successor比exact current。
创建固定lineage和最大bounds，successor/merge不得扩大。claim（新建时）、
immutable revision、own current slot、request idempotency disposition、durable
publication intent同提交；merge另含immutable target disposition，只提交
target，不覆盖source或BP03。相同request/payload回原结果，变payload或stale
target冲突；回复/发布丢失不授权新fact或新use。durable是要求，尚无实现证明。

MM-W24–29对应cut自己的allocation/cut identity key，initial claim、immutable
ordered manifest、idempotency、publication同事务；无mutable head alias。
required identity/integrity/provenance/scope/lawful knowledge未知无usable cut。
record current slot选revision，不证明外源current或本次permission。

MM-W30–34保持private search/vector/cache为带exact source watermark的可重建
投影，store/retrieve/summarize/merge/reuse不造新writer。新增独立概念需新
六维Blueprint决定，不借Adapter或本工作ID提升Kernel Core。合法跨产品import
新建destination-owned identity+原provenance，不reparent；新read/selection/
merge/representation/reuse逐boundary重验，revoked/deleted/expired/unavailable/
unknown required input阻新use。创建record/cut不是dispatch、grant use、data
release或physical effect许可，各实际边界保原控制与合法读取链。

MM-W35–43分别保privacy、consent、retention、deletion、classification、retrieval
authorization、export、isolation、audit原predicate消费；BP03原owner发行，
Context只消费。audit predicate不是AuditRecord，不能将Audit Append写入权
移给Context。Handling及MemoryPrivacyUseDecision只在实际适用分支消费，
不能把同Tenant或框架store成功当合法读取，不能自报不适用。

MM-W44–50保M1–M7原case：合法首次bounded record、原结果/发布重试、payload/
stale/竞争冲突、target-only merge、拒投影替代、撤销/未知阻新use、合法import。
拒绝case的正常预期就是拒绝；它不是正向发行成功。未执行并非豁免要求。

## BP00 Memory 事实与事务的逐项追溯

[CT440](../CT440_R36_BP00_MEMORY_ATOMIC_TRACE.md) 分解 [member01 第 26 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)。
来源表中的 `S-fact` 是现有 Memory 工作的上下文。下表按该行的条款定位工作，
通过工作表的直接来源反查 member02 第 87–132 行和有效 ADR-BP01-004-R2。

| 条款 | 适用条件与责任 | 原阶段与消费关系 | 工作与 C3 缺口 |
|---|---|---|---|
| MemoryRecordRevision | 发行 record revision 时，唯一 writer 为既有 BP01 Context Authority。拒绝另立存储或检索组件为事实 writer。 | Context 发行，record 消费者核原 issuer 与 governing lineage。 | MM-W01、MM-W02、MM-W30。CT326 核私有内容，真实 issuer 及受治理 lineage 待验。 |
| immutable MemorySourceCut | 发行 cut 时，唯一 writer 为既有 BP01 Context Authority。拒绝让新 cut 覆盖原有 ordered manifest。 | Context 注册，attempt、Context 或合法 reuse 请求消费精确 cut。 | MM-W07、MM-W08、MM-W10、MM-W24–MM-W26。CT326 核内容与闭包，真实发行、完整持久性和合法取得待验。 |
| 新建 identity claim | 首次创建 record 时，在精确 allocation 和不回收 identity 下比较权威 absence，并与原提交成员一并写入 claim。拒绝已有 identity 再建。 | Context 创建，successor 与恢复消费者沿原 claim。 | MM-W13、MM-W14、MM-W17。局部 SQLite 关系已测，真实 absence 与 writer 排他待验。 |
| 新建 cut claim | 首次登记 cut 时，以其独立 allocation/cut identity 写入初始 claim。拒绝借 record slot 或另建同名 cut。 | Context 登记，后继按 immutable cut identity 读取。 | MM-W24、MM-W25。局部 SQLite 关系已测，独立权威分配与持久性待验。 |
| 精确不可变 revision | 创建、successor 或 merge 时提交该 record 的不可变 revision。拒绝旧 revision 被原位覆写。 | Context 写入，内容消费者绑定原 revision 和受保护内容。 | MM-W15、MM-W18、MM-W22。CT326、CT327 分别提供有限内容和本地事务关系，组合与真实来源待验。 |
| 精确不可变 cut | cut 登记时同提交明确有序的 record revisions、引用及相关表示。拒绝偏离本次明确选定的成员、顺序或表示。 | Context 登记，原消费边界核 cut 与表示。 | MM-W09、MM-W11、MM-W26。CT326 有精确内容闭包，真实 source、受限表示与读取待验。 |
| 适用时写 current slot | record 创建时建立自身 slot，successor 和 merge 比较精确当前目标后才推进 slot。拒绝用 stale predecessor 覆盖新 revision。 | Context 在目标事务写 slot，消费方按原规则选择 revision。 | MM-W14、MM-W15、MM-W19、MM-W22。局部 SQLite CAS 已测，权威 current 与物理写入边界待验。 |
| cut 适用性边界 | cut 有独立不可变 identity，其选择不依赖可变 cut head。拒绝把某次登记解释为 cut 自身的 latest 指针。 | Context 登记，后继按精确 cut 读取和重验。 | MM-W24、MM-W29。内容与 SQLite 组件仅验证有限模型，实际消费者验证待验。 |
| record 请求处置 | 每次 record 变更随事务记录原 request 和 payload 的幂等处置。拒绝同请求改 payload。 | Context 写入与恢复，精确重放返回历史结果。 | MM-W20、MM-W23。有限重放关系已测，未知提交的权威恢复与完整证据待验。 |
| cut 请求处置 | cut 的原请求处置与有序 manifest 等成员一并提交。拒绝用不同 manifest 复用请求身份。 | Context 写入与恢复，后继重放消费原 cut。 | MM-W26、MM-W27。局部 SQLite 已有绑定，实际恢复连续性待验。 |
| record 耐久发布 | record 变更随自身事实提交耐久发布意图。拒绝先写事实、后尝试补未记录的发布。 | Context 保留意图，发布消费者使用原已提交义务。 | MM-W21。进程级 SQLite 保留有限记录，完整 Outbox、实际投递和物理持久性待验。 |
| cut 耐久发布 | cut 初始 claim、manifest、请求处置与发布意图同成同败。拒绝 cut 登记只留下部分原子成员。 | Context 登记及恢复，发布消费者按原 cut 推进。 | MM-W25–MM-W28。SQLite 编码了同事务写入，已有测试核对 cut 登记及重放。cut 自身的待发布意图、发布写入失败时的整体回滚和完整 Outbox 恢复及实际投递仍待验。 |
| merge 只提交目标 | merge 在目标 key 内比较 target head，同提交目标 revision 及不可变 merge disposition。拒绝覆盖原 source cut 或 BP03 事实。 | Context 写目标，合并及后继消费者读精确来源引用。 | MM-W15、MM-W16、MM-W22。有限 SQLite 可保 target-only 关系，实际跨源获取、连续性和隔离待验。 |
| 保留两种概念及六维 | record 和 cut 分别遵守各自的 scope、provenance、execution/Context role、source-cut use、跨 session reuse 与 fact authority。拒绝用 cut 的作用域或历史权限代 record 判据。 | Context 发行，实际每类读、选择、merge、表示或复用按原阶段验证。 | MM-W01–MM-W12、MM-W33。局部内容和重验已有组件，真实源、适用性与合法读组合待验。 |
| 保留各自精确 key | record 按 Context allocation/Memory identity，cut 按 Context allocation/cut identity。拒绝由 revision、Digest 或宿主重新选择 writer key。 | Context 分别登记与恢复，内容消费者核相应原 key。 | MM-W13、MM-W24。有限 key 结构已编码，治理分配的真实性和排他性待验。 |
| 原来源独立 | record/cut 引用原事实时保留原 source owner 与 provenance。拒绝从 record、索引或恢复的 cut 推断原事实当前仍有效。 | 原事实 owner 提供各自受保护来源，Context 与实际消费方重验。 | MM-W03、MM-W09、MM-W29、MM-W30、MM-W33。候选验证有限绑定，真实来源、完整性和 current 待验。 |
| BP03 谓词独立 | 发生新 read、selection、merge、representation 或跨 session 消费时，按实际适用条件重验原 BP03 谓词与原来源。拒绝以 Context 写入或历史读取恢复已经撤销的权限。 | BP03 各原 owner 发行自身谓词，Context 和实际 consumer 只消费对应结果。 | MM-W33、MM-W35–MM-W43。CT343 核有限绑定，真实认证、各谓词适用性、合法读取与实际执行待验。 |

此表保持原 15 父及 M1–M7 的处置状态。各行的未决输入与验证责任仍由既有工作项承接。

## 已有子覆盖与仍需完成的 C3

[CT07 Context候选](../../spec/contract/candidates/context_v1/README.md)消费r27，
已有immutable cuts/provenance、append-preserving Context merge/CAS与合成谓词；
其自身明确Memory owning records尚待，不能视作Memory原事实/原源认证。
[CT94 History-backed Context](../../spec/contract/candidates/context_revision_issuance_v1/README.md)
只证serial in-memory Context/current/non-durable publication，非r36 Memory
record/cut的durable事务、真实source/current或跨session准入。证据保原范围，
未因新owner决定而重跑或重标旧pass。

后继必须在独立计划中定义而非只交给Application：两概念typed完整内容、
canonical integrity及独立选择；原source ref/cut/provenance/representation与
record/cut对应；各原BP03 predicate的适用性/可信原issuer/current/合法普通读取；
record absence/CAS、固定bounds、merge disposition、cut ordered manifest、两key
的全部原子成员、payload conflict与unknown commit恢复/幂等/发布关系；新消费
边界的重验/撤销与历史比较分离；M1–M7独立fixtures和拒绝/未知/竞争/重放断言。
现有工作表不是这些机器协议或真实producer，不以未部署代替缺规范，也不
擅选存储引擎、wire enum、source服务或独立信任根。C4持久实现、C6实际case与
后续适用Gate另验，文档核查不能代替Conformance。

## 后继与剩余边界

先迁Provider三fact/两配置角色、approval-use共同OAD key与Scenario exact
selection；四方向的全部强制C3规范边和原父迁移仍需完成。再核Memory/OAD
对执行权威/控制/Recovery的传递影响，独立更新CT309原r34输入计划后恢复其
297原父，保其它808原BP01父。当前新增Memory规范处置不证明该传递闭包，
不重复请求r36已明owner决定，不恢复原r34 blocked项为pass。
独立信任、真实source/current/合法读、持久事务、OS/kernel/资源硬界及运行/
平台Gate前置未闭，安装执行保持关闭。
