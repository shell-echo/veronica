# 原可信根供给与跨进程来源认证前置

[CT214 完整 r34 输入改选](../CT214_R34_CONTRACT_INPUT_SELECTION.md)已写入当前 C1
设计选择，精确实质独立双审已通过。新增有限安装的原职责／阶段及未执行要求
见 [r34 差异](R34_INPUT_DELTA.md)；原 29 CSV、机器输入和旧结果保各自范围。
C1 改选不供真实 commissioning／custody/current／身份／治理，不执行初始化，
也不把 r33 有限原供给追溯或旧模型升级成 r34 语义闭包。

[r34 正式接受切片](../CT213_R34_BLUEPRINT_ACCEPTANCE.md)已在原稿／独立预期
双审后单独发行同字节记录，实际接受包／无 Git 导出及发行后精确独立双审
各 0/0/0 通过。当前架构接受 r34，C1 已由 CT214 改选完整 r34（CT214 已核定）。有限首次安装 profile 的接受
不提供真实外部 commissioning 委任、原 Lineage 材料／治理／current 或运行资格；
下列来源缺口仍按各自原 scope 保留，后继输入／实现须独立核定。

[CT210单producer核定](LINEAGE_PRODUCER_INPUT_READINESS.md)已选Lineage既有
service-principal映射职责，具体source实例及原身份/认证/治理/current/合法原读
未提供；当前交付13维度恢复判据，真实接入仍blocked。两树内容/输入消费检查
通过，精确双审各0/0/0，有限核定交付accepted；最终组合/实际同步另核；下列原恢复要求不因Repository核定或工程委托被补齐。

[CT209有限原供给追溯](R33_ORIGINAL_PROVISIONING_TRACE.md)已将当前缺口分派到
精确原owner、阶段、谓词和未来case；精确双审各0/0/0，有限追溯交付accepted；最终组合/实际同步另核。r33规定的四先存输入/
五步可从原文反查，当前代码仍未提供这些真实输入。本页恢复条件不因追溯
表、原包接受或Repository检查而满足；后继仍先核单个原producer输入。

[r33正式接受切片](../CT207_R33_BLUEPRINT_ACCEPTANCE.md)在原稿双审后单独发行接受
记录，实际包/无Git导出已验证；[包外预期](R33_BLUEPRINT_ACCEPTANCE.md)与正式架构接受不提升真实来源
供给。下面原root/reader/current/治理和C3阻塞仍须独立输入和实现证明，C1不自动改选。

[发行程序修复新提案](CT206_ISSUANCE_RECOVERY_PROPOSAL.md)拟以r33/BP03 R5重新
遵守先审查后owner发行的次序；两审0/0/0后已获owner本人另行发行，后继
正式接受由CT207独立完成。C1改选、实际Contract消费及真实来源供给仍须独立
核定，原r32程序P1不追认、不改写，下面实现阻塞保持。

[CT206提案](ORIGINAL_PROVISIONING_BLUEPRINT_PROPOSAL.md)细化既有独立身份/治理根
前提下的原producer与bounded first-target trust顺序；对应r32候选按本片owner知情
委托的程序例外交付，仍未接受。§8发行程序差异保留，后继接受/Contract选入须
另行解决；不提供真实根或从零genesis。下面实现阻塞保持。

[CT205独立计划](../CT205_ROOT_SOURCE_PREREQUISITES.md)记录当前核查范围。
实现状态为`blocked / original-root-provisioning`；本页提供当前缺口/owner/恢复
条件，不定义Root类型、信任配置格式、服务拓扑或新平台Gate。

原 CT208 选择 r33 供比较，当前 [CT214](../CT214_R34_CONTRACT_INPUT_SELECTION.md)
改选完整 r34；新增有限安装差异见 [R34差异](R34_INPUT_DELTA.md)。旧代码／锁
和原 r33 原供给三表保持；架构接受／C1 选择都不供真实身份、trust/current。

## 实际可达入口

本节既有来源模型仍按其 r31 等显式机器锁核查；当前 C1
[完整 r34 设计输入](BLUEPRINT_INPUT_SCOPE.md)的新增义务须另作差异与实现核验。
以下为原代码核查结果，不能用目录、项目授权或外部工具能力补成来源 authority。

| 入口 | 实际能力 | 不能提供的原输入 |
|---|---|---|
| [MappingStorage/MappingStore](../../spec/contract/source_inputs/service_account_mapping/local.py) | caller给sqlite3连接，根内context分配、原子/current及显式本进程根/PID守卫 | 没有原owner配置/认证producer/运行中Lineage来源；实例化仅测试；原连接/根来源未知 |
| [候选launcher](../../spec/contract/source_inputs/service_account_mapping/run.py)与[锁](../../spec/contract/source_inputs/service_account_mapping/source_binding.json) | 锁完整r31/机械工具并运行离线suite | Blueprint接受记录/工具Digest不认证运行中的来源或reader |
| [Keycloak探针](../../tools/auth_probe/service_account_probe.py)与[实测范围](SERVICE_ACCOUNT_AUTHENTICATION.md) | 临时realm/合成service account，精确issuer/subject/client/aud和introspection机制 | loopback HTTP、sslRequired=none；没有正式provider准入、canonical映射、原根/治理/独立current供给 |
| [BP03 local source](../../spec/contract/source_inputs/oad_local_disposition/local.py) | r31 owner-local处置/current journal | 没有Lineage原身份发行、独立认证reader、真实跨边界披露准入 |
| [原工具](../../tools/contract/README.md)及[工具准入](TOOLCHAIN_ADMISSION.md) | CPython/OpenSSL/SQLite的固定工具闭包，下载与完整性校验 | 工具HTTPS/版本/目录不是运行时Lineage来源身份、原root trust或Application准入 |

现有r29 Environment/r30 Grant仍消费各自原锁的候选来源，不能自动迁到r31或
供给原根。未见可以用一处局部守卫关闭的真实跨进程来源正面绕过；没有实际
跨进程消费者/端点可在本片挂接。此前52项均为合成原输入下的本地机制测试。

## 原职责与恢复所需输入

r34 member00分离身份、存储副本和逻辑authority；member01只分配Lineage唯一
writer与原子义务，未规定数据库拓扑；member04要求首次trust/source mapping/
policy由既有独立认证actor在原authority边界授权供给，Lineage先认证reader，
当前trust/policy和原owner披露同时适用；member08保留当前比较及跨owner发布。
完整包/60ADR不能由这些摘要替代，也不能由下游计划创设新的bootstrap授权。

| 缺失输入 | 原职责 | 恢复接入前至少可核什么 |
|---|---|---|
| 原owner与根选择来源 | 原Lineage owner；部署/物理存储选择属私有实现 | 谁合法供给该来源、owner/精确产品lineage与所选根/服务的绑定如何独立取得；不要求新Kernel Root ID或Blueprint规定路径 |
| canonical主体/reader | Lineage Authority及原认证来源 | 原身份/namespace/parent/mapping可读内容、适用性/当前性与合法认证；外部subject/client/aud不能直接代替OperationActorRef |
| 首次trust及验证材料 | BP03现有治理责任和原source owner，各不越权 | 独立于所读响应的授权供给、精确authority/范围、验证材料、policy revision/epoch与当前处置；原owner保留自身事实认证 |
| 当前撤销/期限/轮换 | 对应trust/policy/身份/映射原owner | 当前非撤销/有效性与不可用处理；同一材料的自签、缓存年龄或本次响应不能自证当前 |
| 原owner披露和read policy | 原owner及BP03分别供给 | 认证reader、产品lineage、一个target/action/purpose/representation/destination/environment/request的精确允许条件，缺维度不是wildcard |
| 实际跨进程消费边界 | 后继实现选择的Client/Server/Adapter | 从已准入材料到peer/source owner，再到完整请求/原内容/当前证明的闭包；协议、SDK、实现Revision分锁，失败不泄露受保护内容 |

上表是工作前置/owner路由，不是新Schema/正式Contract、身份记录或验证证据。
资料可以是明确授权的非生产来源；合成fixture只能单列为机制验证。原owner/
验证材料及current/read-policy缺失时，创建本地凭据、证书或原始记录不能变成
真实信任。既有根下供给不创建原身份／治理根；r34 的另一有限安装 route
明确要求原外部 commissioning 委任／custody/current，而非由绝对零信任建根。
真实材料未提供仍阻止接入；Contract／Repository 计划不授领域身份或权限。

## 有限切片选择与成熟机制

SQLite/JCS与显式根/PID规则继续有效，解决本地状态和误用，不解决原供给。
原Keycloak认证试验可供后继机制比较，但当前无TLS和平台身份/治理接入。
已准入Python/OpenSSL为标准TLS提供工具基础；其peer材料、scope与原owner的
合法绑定及current/read policy仍需上表输入。通用TLS或provider服务不能自行
决定谁是Lineage Authority。自行HMAC/签名/Root标记也不能关闭这些前置。

因此当前交付为可审查的阻塞/恢复记录，runtime/tests/SQL/schema/锁不变，不加
拒绝式stub或新的旁路守卫。后继先选定一个原供给producer/owner和可消费输入
边界；输入已可核时再立单来源typed接入/标准跨进程机制片，合成机制与真实
来源声明分别验收。尚未做技术选型/新增依赖/正式provider或Application准入。

## 当前验证与状态

本片只读核当前工具闭包/完整r31独立预期，检查7路径编码/本地链接与
Git diff --check；12项受测字节及39保护输入与前片一致。原CT204当前及独立
28文件源树各52项证据按未变代码复用；本片没有重新运行52项、native、TLS/
Keycloak或其它服务。两路独立原目标/权威/代码入口/证据审查各P1/P2/P3及
blocker/major/minor均0/0/0，无必要finding，集中返修0轮；仅接受当前阻塞与恢复
前置记录，不将记录完成写成认证实现/通过。

原身份/parent/namespace/mapping、可信根原始供给/合法认证/current/期限非撤销、
跨进程来源协议、完整发布审计/治理与C3整体仍开放。恢复条件是原输入可消费、
权威/适用范围和认证/当前性可核，并建立独立实施片；文档/合并不关闭阻塞。
