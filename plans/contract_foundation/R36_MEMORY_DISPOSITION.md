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
