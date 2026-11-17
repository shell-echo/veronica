# 当前 Contract 声明选择

本页与[逐资产处置](CANDIDATE_DISPOSITION.md)、[完整源输入](BLUEPRINT_INPUT_SCOPE.md)
共同固定C1设计选择，当前输入由[CT312计划](../CT312_R36_CONTRACT_INPUT_SELECTION.md)
管理；差异与旧证据范围见[输入差异](R36_INPUT_DELTA.md)。它是Repository可实施声明，不是已发行ContractRevision／Manifest、稳定版本或
GateResult。选中素材不表示其旧字节已满足r36；最终实现与内容闭包分别在C4、C5完成。

## 选定范围与明确排除

唯一架构输入是完整accepted r36的15成员／60ADR，精确信任见完整源输入。mandatory
Kernel／Platform Governance和对应Contract规则全部纳入；Post-freeze规则保留其阶段
约束与拒绝提前使用的反例，不把它们改为已实现功能。member01的四类Kernel分类原样
保留；Workspace assignment、资源清理、Gate等Platform Governance不升级Kernel Core。

依据member00及ADR-BP00-002-R2，首个声明选择供分别拥有的Veronica组件消费的
`internal_governed`跨组件协议、分别映射的`persistent_internal`耐久表示，以及
下面A01–A08的`application_facing_stable`规范应用协议。
下面的consumer是待实现角色，不是声称当前已有部署消费者。当前reference、fixtures、
Python私有对象均不是发行成员或被支持的历史Contract。

- `application_facing_stable`：选择A01–A08参数化规范表面。消费者是BusinessApplication
  通过每一个精确登记ClientApplication的调用方／观察方；每个消费绑定必须带不可变
  ClientApplication引用、其BusinessApplication lineage、精确Contract／surface版本与
  授权scope，不能以“任意Client”作运行时通配符。Fixture必须实例化两个独立Client／
  Tenant／Principal隔离边界。C5发行前完成这些绑定的编码与consumer fixtures；正式
  消费前由Lineage／授权角色验证实际登记与当前权限。这里选协议角色，不虚构已存在
  的产品注册、活跃消费者或通过的Application。未完成绑定不得发行／消费为稳定表面。
- `public_extension_stable`：精确零成员，直接消费r36 member09的Explicit initial
  public-target baseline；没有Port/Profile注册，也不发布第三方扩展兼容承诺。
- `experimental`：不选为本次发行表面；有限候选不因名称自动获得实验注册或权威。
- `adapter_private`：RuntimeSession、WorkflowHistory、框架ID、容器／Provider handle等
  保持私有。其受保护观察只能按规范化typed输入进入，不变为状态／授权／资源事实。

零公开target不豁免内部Capability身份／scope／admission／授权、Kernel多代理／恢复／
隔离／安全／usage／vendor-neutral观察、两个真实独立实现及适用Gate。ExtensionFreezeGate
仍需有效零成员结果；KernelFreezeGate八项精确前置与独立freeze决定保持。

## Application-facing规范表面与支持窗口

以下是面向BusinessApplication通过精确ClientApplication合同的操作语义选择，和组件
协议B00–B20分别命名、分别编码／校验／版本化；共享primitive只经显式映射。端点URL、
SDK、transport及最终surface version由C3/C5定义，不从Python对象或候选目录导出。
该应用面是member11/12要求的最终Contract输入，不能用内部子合同替代。

| 表面 | 应用consumer可请求／观察的规范能力 | 唯一权威映射及保留限制 |
|---|---|---|
| A01 lineage与工作准入 | 在精确登记ClientApplication／Tenant／Principal下提交商业Intent／Grant投影、请求admission并观察WorkOrder／root创建结果 | B01→B02 admission→B03计划WO/root Grant→B04一次性创建；派生Grant不是第二个create OAD，商业原件与各owner本地事务不合并 |
| A02 execution与control | 有授权的WorkOrder／Run查询、spawn／Handoff／取消／暂停／恢复与结果消费 | B03/B04→B18；全部矩阵与当前cut／ownership／fence生效，未知effects不因取消或查询变成功 |
| A03 Conversation／Memory／Context／Workspace | 授权读写／branch／share／source-cut与受限Workspace contribution／merge请求及决定观察 | B05/B06，独立消费B03/B13/B14/B15；公开请求不绕过assignment→work→use→实际受保护merge |
| A04 governed Capability交互 | 授权discover／resolve／selection请求与调用／attempt／normalized outcome观察 | B07/B08/B09；请求不是直接Provider／Runtime调用或公开扩展target激活，完整当前资格／路由与grant分别核验 |
| A05 Artifact与交付 | 不可变Artifact内容引用、资格／delivery决定与合法取得／转换请求 | B10与B07，独立消费B03/B13/B14；存储存在或扫描通过均不自动授权交付 |
| A06 数据治理请求 | 按各自权限提交／查询Consent投影、privacy／handling、retention／hold／deletion及redaction／export请求与结果 | B13/B03及原owner；调用方不能自发issuer决定，删除／导出完成须独立充分证明，证据失效停止消费 |
| A07 技术用量／预算／settlement证据 | 授权查询usage、调整、预算与settlement决定／watermark，提交被允许的源或请求 | B11决定／B12应用分别映射；不承诺商业账单或支付功能，不由操作结果推用量／账务终态 |
| A08 事件／客户端恢复观察 | 授权订阅／重连／按cut查询上述执行、结果、资源义务与允许暴露的运维事件投影 | B16/B17→B18保留来源与current／history区别；不可见字段经B03/B13过滤，ack不等于事实或cleanup结算 |

每个A表面只有BusinessApplication经精确ClientApplication的消费者；内部B消息不直接
暴露，耐久格式不透传。调用／读取／投递／结果等每个边界仍独立授权，历史可读不授
新操作。错误与领域outcome分开：编码不合法、wrong typed reference／lineage、stale／
失效、denied、未决／冲突及部分提交须可区分，具体closed编码由C3按源定义，不能用
统一成功／permit隐藏。C2逐项展开全部应用面consumer和正／负／unknown／故障fixtures。

C1选择的兼容政策为：C5发行不可变Contract revision与独立surface version；版本自
声明生效持续支持。破坏改动必须新revision／surface version、明确错误／迁移与恢复
路径；旧稳定版本从公告弃用至停止支持至少90个自然日，并且全部已登记consumer迁移
完成，两条件取较晚者。过渡期由明确版本协商与consumer清单验证；禁止就地重绑旧
身份／Digest。无历史发行的首版不造旧数据兼容分支，仍需编码负例与首次baseline规则。
选择90日最低窗口让外部consumer有明确迁移期限；全consumer完成条件避免期限到就
遗弃状态。它是待发行Contract的政策选择，不是当前已有对外服务或生产SLA承诺。

## 唯一声明边界与组件消费者

B00–B20只是本页路由标签，不是新平台类型、事实owner、API路径或封闭判别集合。每行是协议归组。行内已分列的authority按具体事实类型各自唯一写入；
这些authority继续独立写自己的事实；按accepted member01事实表与相应成员分区，
绝不由该行建立一个聚合writer。复用codec／validator不转移事实权。C2分解时必须将
每个具体字段和谓词挂到这些原owner，缺规范输入进入C3，不能借标签直接实施新事实。

| 路由 | 所选协议范围 | 唯一事实写入边界 | 明确组件consumer | r36输入定位 |
|---|---|---|---|---|
| B00 | 身份／引用／scope编码与适用性 | 各事实owner保留其身份与引用解析权；共享codec无事实writer | 全部下列组件的边界校验 | 00、01／BP00 |
| B01 | Lineage投影、有限安装初始身份、既有actor/reader及原认证/current输入 | Lineage Authority；初始事实只按有限 commissioning route；不发行BP03 read policy或数据披露许可 | Admission、Authorization及所有scoped事实consumer；OAD源读只认证已独立认证的精确reader，不提供目录发现或由身份授读权限 | 01、04／BP00-001及BP03-001-R6 |
| B02 | 商业Intent／Grant投影与admission | BP03 Authorization Authority的admission角色；商业原件/issuer-current仍BusinessApplication所有；不以投影替代原current | B03派生计划目标Grant及BP01一次性创建，分别验证admission和商业源 | 01、04／BP00-009，Grant衔接见BP03-001-R6 |
| B03 | 两级CapabilityGrant派生/当前读取/限制、最终OAD及有限source-trust/read policy与own disposition、Approval、Credential | BP03 Authorization Authority独占两Grant及其grant-domain WorkOrder key下各WO/Run current slot、幂等和发布意图；既有policy责任内治理版本化source-trust/read policy，既有根下原供给只消费独立actor/source/current及原授权；有限初始治理另按下文 commissioning route，写自身trust/read policy；Operation Authorization context 按既有独立治理预定 allocation，在共同 authority identity/allocation key 下写 OAD 及自身有序限制/后继、ApprovalUseReservation/各后继、use-state/current slots、幂等与耐久发布/expected-audit；finite authorized OAD 与一份 reservation consume 全部局部同提交。Lineage/Handling/分类等仍归原owner；不从Grant WorkOrder key推断OAD/use key；Approval/Control独立写原grant/批准且绑定既定allocation，Credential仍写其原事实 | 各消费阶段均复核适用current Grant/ancestor链、商业及其他原source，缺失/失效/unknown不positive；初始create核planned proposal/当前admission/当前WO-root Grants及原create谓词，本事务建binding且无future绑定或第二OAD；spawn核existing parent、当前WO/parent祖先Grant链、当前parent-scoped OAD、精确当前planned child Grant及原spawn谓词，再在事务内建binding；已创建目标的业务use/read/release另核committed binding与独立最终当前授权。创建前受保护Grant/source读取仍需自身合法授权/current证明，不要求未来BP01 binding；只有下文精确A/B取得新有限源读规则，不把Grant派生角色当读权限 | 01/02/04／BP03-001-R6及BP03-002-R2；共同OAD/use key见下文 |
| B04 | WorkOrder／AgentRun／树结果与control | BP01 Execution Authority | Context、Dispatch、Accounting及B18观察投影 | 02／BP01，含009 |
| B05 | Context／History／Workspace与assignment | BP01选定Context Authority；不写Execution／Resource事实 | Execution、受保护merge端点及History／Context consumer | 02／BP01，含010 |
| B06 | Conversation／Memory执行投影 | Conversation／Context投影按BP01 Context Authority；MemoryRecordRevision／MemorySourceCut均由现有BP01 Context Authority唯一写入；record按allocation/Memory identity键，cut按allocation/cut identity键，原source与BP03事实分开；BP03隐私决策只引用B13 | 受授权Conversation／Memory／Context组件，各自消费相应原owner的typed事实／cut | 02、06／BP01及BP03R2 |
| B07 | Capability／Provider／Skill语义、选择与完成 | Capability Governance Authority写identity／scope／discoverability／resolution；Capability Operation Authority写operation／completion；Interoperability Mapping Authority写逐方向mapping；Offering Authority写Offering；Selection Authority写policy／selection；member03独立Transformation语义authority不合并，生命周期／Artifact只引用B08/B10 | Discovery／resolution／selection／dispatch及Context分别消费每类原owner决定 | 03、09／BP02：interop、Offerings and deterministic selection、Generic capability semantic completion |
| B08 | Module／Provider／Skill生命周期、测试／资格及正式准入 | BP02的Module／Provider／Skill Lifecycle Authority分别写各自生命周期；Provider Lifecycle Authority另唯一写Definition、ExternalService投影、Binding及两类配置，外部source/Lineage不转权；basis→binding→runtime configuration→decisions无环，inert basis不能active；Test Admission Authority写MinimumTestAdmissionDecision；Compatibility Qualification Authority写ExtensionPortQualificationDecision／QualifiedCandidate；Formal Module Admission Authority写FormalModuleAdmissionDecision／FormalProviderActivationSet。BP05仅提供适用Witness／Evidence／Gate结果输入，不代写上述BP02决定 | 安装／受限测试／选择／正式激活consumer逐type消费；零公开target没有positive per-Profile资格对象，formal只在freeze后 | 03、09／BP02及BP02R3：Restricted test admission, qualification and formal governance |
| B09 | Invocation／Attempt、Dispatch知识及受保护清理端点 | Dispatch Authority（Capability Dispatch）保留Invocation／Attempt身份与授权绑定；BP04 Dispatch Reliability Authority独立写dispatch disposition／outcome与cleanup attempt／knowledge；受保护实际端点独立序列化本地acceptance／effect／fence watermark，不写Resource或Dispatch事实 | Execution、Resource对账、Accounting与观察器分别消费原owner事实；端点消费精确Resource admission与Dispatch bounds | 01 Capability Dispatch；08 Authority boundary及cleanup独立序列点／BP04-011 |
| B10 | Artifact内容／资格／交付 | BP02选定Artifact Authority；扫描结论引用B14 | Execution、Context、交付consumer | 03、07／BP02 |
| B11 | Usage／Budget／Settlement决定 | BP03R1 Usage、Budget、Settlement Accounting各自authority | BP04账本应用、Execution／capacity与BusinessApplication证据Adapter | 05／BP03R1 |
| B12 | 技术账本应用／capacity | BP04选定技术账本及Capacity各自authority；不发行B11商业／语义决定 | B11决定所指定的技术应用者、资源／执行组件 | 05、08／BP04-002及006 |
| B13 | classification／handling／privacy／lifecycle／export及OAD源自身Handling完整闭包 | Data Classification、Data Handling、Consent Projection、Privacy Access、Data Lifecycle、Export Governance各自authority；不代写BP03 read policy、OAD disposition或其它原源current | 所有读写／处理／检索／删除／导出组件；A只含规范明确的DHA/DCA控制对象，B核OAD自身Handling与完整同序分类/输出/证据及独立原谓词，不以投影Handling替代 | 04、06／BP03及BP03R2-001-R2 |
| B14 | content／interpretation／Skill／Artifact安全 | Content Safety Authority、Content Interpretation Safety Authority、Skill Safety Authority、Artifact Scan Authority分别写各自决定；不替代B03授权或B13处理 | 解释／执行／加载／交付的精确consumer分别消费相应当前决定 | 07／BP03R3 |
| B15 | Resource／Lease／Binding／use／cleanup与Provider收敛引用 | Resource Lifecycle authority独立写Resource／Lease／holder Binding／use／cleanup准入及资源对账；Provider Convergence Authority独立写callback／poll／physical delivery与Provider migration，绝不写Resource、Dispatch outcome或BP02 completion | Execution、Context受保护端点、Dispatch与资源对账分别消费精确原owner来源 | 08 Authority boundary／Resource及Provider convergence；BP04-010、011 |
| B16 | Publication／Outbox／Inbox及ReliabilityProfile | 原领域owner提交事实＋Outbox／最终Inbox receipt＋本owner后继；Publication Reliability Authority只写publication attempts／receipts；Inbox Reliability Authority只写InboxProcessingAttempt；Reliability Profile Authority单独发行profile，不写传输或领域事实 | 各精确source→destination route与profile的适用可靠性评估consumer分别消费 | 01、08 Authority boundary及ReliabilityProfile／BP04 |
| B17 | Audit／Recording／PlatformEvent／可运维观察 | Audit Append、Recording Append各自写自身记录；Platform Event and Operability Authority写event envelope／append／sequence及operation程序；Observability Policy Authority写观测policy/profile，producer只写自身stream；源事实仍归源owner | 审计／debug／运维／Evidence collector分别按相应policy消费；无状态／授权回写 | 01；08 Platform events and operability、Observability policy／BP04 |
| B18 | 客户端执行观察／恢复 | BP01源事实及B16发布事实各自拥有；观察器只派生，不新增state writer | 首个内部Application的API／CLI观察组件 | 02、08／BP01 |
| B19 | Witness／subject／environment／Gate／Evidence | BP05 Witness Scenario Authority按logical Scenario authority/identity键原子注册精确不可变版本/永久content claim、幂等及发布/expected-audit；无Scenario own-current/replacement/revocation事实；其余Definition／Applicability／Execution／Evidence／Result authority分开，不由Repository review发行 | 适用Gate执行与结果消费组件 | 10、11／BP05 |
| B20 | compatibility／freeze／后继evaluation与production规则 | BP05适用决策owner；KernelFreezeAuthority与生产批准owner保持独立 | 后继Gate／freeze／Evaluation／部署批准consumer | 10、11、12／BP05 |

B12的consumer是B11决定所指定的应用组件。B07中的
Provider／Skill／Transformation定义、B08生命周期、B10 Artifact事实分别保持其原owner，
不因一个函数或文件可处理多种对象而合并。B18只能重建带原来源的观察，不发布新的
权威Run／WorkOrder current。B19/B20的规范类型不等于真实Gate已执行或获得批准。

B06按member02/BP01-004-R2核定两个Memory概念及全部六维；同一现有Context
writer不等于共享current槽或跨原source事务。record的absence/predecessor比较、
immutable lineage/最大bounds、target-only merge与cut独立不可变manifest必须逐边
编码；跨产品合法import建新identity、不reparent，search/vector只为私有投影。
每次read/selection/merge/reuse重验原source及BP03谓词，不因record/current/cut存在授信。

B03普通及finite-approval OAD均用同一allocation key，逐grant/reservation/OAD保独立
current槽；不是每grant/operation另开序列键或全局head。授权finite-use时OAD、consume、
consumed successor、use-state/current、幂等、发布/expected-audit全提交或全不提交。
denied/unresolved不consume；release须同一历史证明无authorized OAD，consumed不能
release；dispatch失败/timeout/Audit不退use。allocation/absence/continuity和原grant
current独立供给，旧无allocation绑定grant不默认为fresh，新request也不绕过容量。

B19精确Scenario并存、不按版本大小取latest；永久version claim和request disposition
必须恢复。设计window（profile要求时）/governed time、ordinary合法读、原source/current、
applicability/实际执行分phase，过期不豁免Kernel义务，不重写历史或自动取消in-flight。
没有Scenario自身撤销能力；需要此控制必须先新accepted Blueprint决定。

OAD来源读取按member04/06分开映射，不是新增B路由或普遍内部读取豁免。独立治理
预先供给可信来源材料、精确scope/lineage、policy revision/epoch及当前处置，轮换/
撤销也须独立授权/认证；所求OAD/response、同一未准入请求取回的policy、服务名、
Blueprint接受tuple或历史验签不能自举trust/current。既有Lineage先认证reader，
BP03当前read policy与原owner当前disclosure各自准许精确请求全部维度，缺失不作
wildcard；不合法回复不泄露存在性/分类等元数据。

A只核一个精确OAD读取的BP03 commitment/本地限制及已独立可信的policy绑定、
已认证reader的Lineage/current、OAD源表示的DHA Handling/current及其精确DCA决策/
完整证据覆盖/输出/current。A自身不需另一个Handling或OAD；仍需独立当前policy
和每个原owner的合法披露/隐私/lifecycle/export等适用约束，只披露最小可验证表示。
它不释放native OAD、业务/Grant/WO/Run/secret内容，不枚举目录、不授Tool/file/
network/process权限；真实transport仍核BP02/BP04原前置。其它原谓词由原owner合法
独立取得，不扩入A，不由DHA/DCA代证；直接/间接循环或缺合法路径保持unresolved。

B释放native OAD表示前，需独立当前trust/read policy、已认证reader、原owner准入、
该OAD自身精确当前allowed Handling及完整同序分类/registry/classifier-policy/
privacy/lifecycle/export/适用content-safety原谓词闭包、BP03精确own-cut可消费性
证明；不要求另一OAD。实际披露重验A/B各自前置，A到B的drift阻断释放；完整
own-cut须覆盖cut内所有限制/后继并证明未漏后续限制，不宣称cut后的全局current。
合法读取不把native denied/unresolved改为authorized；普通投影/业务操作仍按原
谓词→Handling→最终OAD→执行，并在实际效果边界重验所有适用原输入/本地处置。
源cut不证明跨owner事务、one-use、审批use或物理fence，也不增加初始创建第二OAD。

B07的interop／offering／selection／operation，B08的test／qualification／formal和三类
Lifecycle，及B09/B15/B16/B17内的多种owner必须在C2逐事实／consumer分行；目录复用／同
组件部署不合并writer。Capability语义完成、普通Invocation、BP04 dispatch knowledge、
cleanup Dispatch及端点本地接受各按源顺序独立；Provider迁移／Resource生命周期／
ReliabilityProfile／event／observability policy也各自保留唯一current与claim命名空间。

## Tier、版本与持久映射承诺

| 声明对象 | Tier／权威和校验 | 版本／兼容与迁移承诺 | consumer边界 |
|---|---|---|---|
| A01–A08规范应用请求／响应／事件 | application_facing_stable；与内部消息／存储分开的显式字段映射，意义仍归原owner | 上节90日最低弃用窗口、全consumer迁移、新不可变revision／surface version与精确版本协商 | BusinessApplication经每个精确登记ClientApplication；C5实例化隔离及consumer fixtures |
| B00共享身份／引用codec | internal_governed；现存／planned分支、scope与类型按原owner解析 | C5发行不可变internal Contract及编码版本；任何字节／意义变化须新版本和全部引用consumer定向反例 | B01–B20；不形成全局事实注册writer |
| B01–B20的组件命令、决定、事实引用与观察信封 | internal_governed；各owner验证自己事实，consumer独立验证精确输入及当前性 | 协调升级全部声明consumer；不兼容改动先迁移引用／错误处理再移除旧版本；无第三方支持窗口承诺 | 仅上表角色；新跨组件consumer必须显式登记复核 |
| 每个B01–B20内原owner的耐久事实／claim／current／pending obligation表示 | persistent_internal；每个owner独立schema，不共用跨owner事务；这是消息到存储的显式映射，不是同一类型双Tier | C5锁定不可变state-format/schema版本；C4/C5定义可确定迁移、恢复／回滚及混合版本读写策略；无reader遗留才移除 | 该owner当前／未来持久reader、recovery／迁移器；外部仅消费受控引用与B16消息 |
| Runtime／Adapter私有缓存与对象 | 不选为Contract成员，adapter_private | 私有实现自理；不得被其他组件直接消费或声称平台兼容 | 单一Adapter边界；需共享时先设计规范映射 |

两Grant的persistent_internal映射只在BP03 grant key内提交其identity/slot claim、
absence或predecessor/parent比较、immutable revision、各自current、幂等disposition和
durable intent。BP01的proposal/创建/parent绑定仍由BP01独立持久化；消息/存储分别
编码，不借B03归组选择Approval-use原子key，也不把Grant read cut当跨owner原子证明。

耐久表示必须将身份、generation、内容Digest、claim和current条件映射回同一owner的
规范事实；发布意图与Inbox消费分开映射，不复制对方current、不把原始内容永久复制
当必需方案。原始证据可用受保护引用，但须有typed载荷／解析／真实性／完整性／
授权／current／失效及失败义务；只存Digest或permit不满足C3。

C4迁移针对当前未发行私有模型；它不豁免上方将来正式发行的应用面支持政策：不保留r26/r27/r28运行兼容分支或累积wrapper；逐项
复用有据素材并删除当前实现冗余需在C4另索引范围后做。旧不可变Blueprint包／接受记录
保持原样。尚无平台持久数据的事实也不能豁免未来schema的迁移／恢复和错误反例。
本页没有先行确定最终版本字符串或成员文件；这些由C5按最终机器内容发行。

## 原供给与首次目标 trust 的 C1 映射

B01/Lineage只提供自己的既有canonical身份、parent/namespace/mapping及当前性；
每个原source owner只供自身source/material归属、current/撤销/披露约束，不能
合并为B13或一个bootstrap writer。B03/BP03治理consumer在先存独立身份/认证根
和原治理授权下，对精确proposal及absence/当前前驱实施自己的trust/read policy
提交。部署/transport只交付或保护保存原输入，不因角色标签获得领域权限。

原治理需要own OAD时，在原BP03已提交决定/current和先存根下本地验证，不
先经待创建的目标A/B来源读取；不自动产生OAD，不免grant/approval/Handling/
原披露，不把未知适用性当排除。提交前重验actor/source/material/policy全部
原current，仅BP03本地CAS/幂等/耐久publication/audit原子提交，其它owner的
部分工作/未发送/未知效果义务仍各自保持。后继A/B披露重新核各原前置，历史
重试/回执不恢复受限/撤销trust；轮换不能由替代根自证。该既有根下 route
不创建首根；另有下述有限初始建立，不是无外部 trust 的 genesis。原十八场景
和 CT209 追溯保持 r33 锚点，新差异见[当前差异](R36_INPUT_DELTA.md)。

## 有限首次安装的 C1 映射

Member00/01/04/11 与 BP03-001-R6 另行定义一个精确新安装的初始 Lineage／BP03
建立。外部 commissioning authority 的合法委任、验证材料／current、安装／
authority-state allocation、精确 payload／一次性 claim 和允许读取范围须独立
供给；外部委任者不是 OperationActorRef、Kernel 类型或事实 writer。

仅 Lineage 写初始既有分支中的 governed Veronica service actor／认证来源，
仅 BP03 写精确有限管理 policy，Audit 只写自身记录。不能据此生成 Tenant／
Principal／ClientApplication／商业原件或 CT210 所缺 service-principal mapping。
初始化动作的执行 Grant 链不适用来自源的明确规则，不从缺输入推 N/A，
也不免实际适用 Handling／approval／原披露，更不授业务 OAD 或 CredentialGrant。

两个 owner 消费同一独立 mandate 和 claim 的各自命名子步，各自局部比较／
提交／publication／expected-audit，不形成联合事务。staged 不得作普通消费；
最终需两个 current 结果／耐久写入关闭／外部 terminal claim／审计收敛。
写入口关闭仍容纳精确只读 final-handoff 验证，结束后 commissioning-only
读凭据也失效，后续回普通 Lineage/BP03／原供给／A/B。当前性须在各实际边界
独立重验；旧 token-active／cut／回执不证明现在可用。

同 payload 重试只完成同 claim 尚未提交步骤或返回历史，变 payload 冲突；
撤销／expiry／unknown 阻断新 use，partial 不满足交接。轮换走普通当前治理，
改变 partial 输入须另有独立合法 recovery mandate，绑定原 claim 及两真实
owner state，不冒充 absence／重开首发。外部 custody continuity 独立于本地
restore／clone／删除；不可证明或不可用即停止，无离线 positive／万能恢复。
此 route 不选 crypto/store/transport 或新公共 Port，真实供给和初始化未执行。

## 依赖方向与实际准入顺序

规范源是完整accepted r36 → 本声明／C2义务 → C3机器边界与C4当前实现 → C5同输入内容闭包 → C6
完整Conformance → C7实际ContractArtifactGate。下游不得反向修改上游的定义。

业务事实流允许引用而不允许源码／pin循环：B01/B03/B13/B14提供精确源与独立决定；
B02 admission先于B03计划WO/root Grant，B04一次创建绑定两Grant并消费admission；
已有parent chain支持spawn OAD，B03先派生planned child Grant，B04再创建child，
不得把future child Grant/实例作自身授权前提；B04/B05与B15遵循pending→allocation→active→work→use→
merge的分阶段协议；B09内Dispatch Reliability知识不修改B15 Resource结算，实际端点不改Dispatch知识。completion经B16分别送B04/B15独立
消费；结果／fence／checkpoint不凭传输ack闭合。cleanup授权创建、技术Binding、最终
执行授权、Resource准入、Dispatch与端点接受按r36各自序列点串接，负面Lease不复活。
B11/B12独立识别／应用用量，B18只观察，B19/B20只按适用owner／证据作决定。

这些是消息依赖，非单向总拓扑的全局事务；跨owner来回传播必须通过typed引用／
Outbox／Inbox协议，不能靠互相import完整owner或回锁下游源码达成原子性。C4须将当前
冗长fixture重放链与产品依赖区分；无法去掉重复writer／source-pin环就停止受影响迁移。

## C1完成边界及下一交付

C1 固定完整 r36 设计输入与 110 素材处置，不把旧字节选为 passed。原32 CSV（r29二十、r30 Grant三、r31 OAD三、r33供给三、r34安装三）
保持各自锚点；原r34父义务及全部有限处置不自动升级为r36证明。五R2需独立
source→owner→predicate→consumer→case迁移；55未改ADR仍须核传递影响。
四项架构方向已明，不表示U2全部实现/原source闭合，C2/C3–C7仍开放。
Environment r29、Grant r30、本地 OAD／映射 r31 和其它机器锁不变，真实
commissioning／原身份／治理／认证／current／合法读取未由本选择提供。
[R36差异](R36_INPUT_DELTA.md)分派后继；需改变架构含义返回原 Blueprint owner。
