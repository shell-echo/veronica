# CT156 独立 DataHandlingDecision 绑定与消费前置

## 状态、输入与所有权

`in_progress / data-handling-required-upstream-repair`。所有者授权上一建议的实现、验证、独立双审、
提交推送及同源核对。branch/HEAD及三棵树已核，execution baseline临时锁于可见
上下文；tracked/index干净，仅原checks保留。主会话唯一writer，独立reviewer只读/
不再委派，沿用已确认同preset观测限制，不改代理/模型/权限配置。

根AGENTS→STATUS→plans索引/本计划→C1 CONTRACT_DECLARATION、CANDIDATE_DISPOSITION、
BLUEPRINT_INPUT_SCOPE、SOURCE_INPUTS、CONTRACT_CLOSEOUT、ATOMIC_TRACE。架构唯一完整
accepted r29十五成员/六十ADR；直接核member00身份/actor、member01原owner、member04
最终授权、member06:9–102各authority与classification/handling、member07各content-safety
owner与依赖、member11:103–160/228–245 typed来源/当前合法读取及BP00-004-R2/
BP05-002-R1。C2只导航，不给新架构含义。原C1三文件/二十CSV保持。

## 可达缺口与本片边界

CT155已有显式读取上下文及已报告负面/未知前置，但尚无独立handling输入，缺必需
原owner读取响应仍可先解析内容；坏字节抢在缺失报告前解析已有复现。真实Contract/
handling issuer/受保护reader、分类/策略/registry与适用谓词的真实内容/current均无。
policy/class registry的精确issuer/current key待核，不能从决定owner推定policy issuer。

选单一同Tenant principal Contract原native cut读取：定义**未发行HandlingRequest、
独立预期HandlingBasis、DataHandlingDecision内容候选及其原owner当前读取候选**，
接入Env消费前置。完整只指字段和绑定，不能证明真实发行、策略顺序、分类注册或
实际覆盖。不同handling/最终authorization owner不合并；无最终授权或真实读取许可。

## 封闭候选与不变量

HandlingRequest同时带完整Environment Query与精确ContractReadQuery；校验完整
Query Digest、source/cut、actor/action/destination/representation，purpose/environment/
lineage/phase/admission均不能省略或投影。只覆盖已声明的Contract whole-content cut。

HandlingBasis独立输入固定request、policy引用/当前报告与policy cut、完整有序
classification绑定序列及privacy/lifecycle/export/content_safety四组谓词。未取得项
explicit gap，不猜N/A或policy issuer。Policy/registry/classifier-policy只保未解析
version reference candidates，不为其命名新fact/owner。分类项保精确原Classification
Authority决定Ref、source/representation、classifier policy/registry、classified或
unresolved及outputs、独立当前报告/cut。DataClassRef仍未注册候选，不把输出标签
当已知class。classified须非空、unresolved须空；重复身份/输出、错owner/type/版本拒。

四组谓词分别引用原已命名owner的决定，携自身当前/评估报告和同一完整classification
消费期望快照；该快照不属于原predicate fact字段，也不是原事实已覆盖它的证明。
另外保留原source_binding报告：仅classification-dependent privacy/lifecycle/export
要求原绑定完整序列；content_safety保适用upstream refs，不要求原fact有完整序列。
未知依赖或未证independent分支保未决，不补造序列/免除。可多项且保声明顺序。
不得改写成handling或最终授权事实。
顺序由真实policy决定，本片**不排序修复、不选JCS排序为领域规则**；只比较独立basis
与决定/消费者期望快照保留的精确顺序、输出及coverage；依赖分类的三类另核原绑定。
双方一致仍可能同源错报，真实policy
及完整适用性依然未证。任何组缺失/未知不N/A，实际不适用须另获accepted规则。

DataHandlingDecision固定type/Data Handling Authority/版本身份、完整basis、idempotency、
reason、expected predecessor及allowed/denied/unresolved。payload_digest绑定typed basis
字节；自身Ref只从完整typed canonical内容重算，无自Digest/签名/current/Gate字段。
只消费既有决定候选，不实现首次发行：前驱可原Handling Ref或explicit gap，不从
classification首发absence规则补造handling absence。相同逻辑key的前驱版本不能与自身
相同；真实CAS/唯一性/current链未实现。已知新引用在全部generic/header位置保原
owner/版本约束；未知policy reference仍不授领域fact资格。

HandlingReadQuery绑定独立basis Digest和精确handling Ref，响应固定原Data Handling
Authority、source/请求、reported_current/invalidated/unknown/unavailable、当前Handling
head与opaque cut；只报本handling logical key，不给Contract强造global head。current
head错绑/已报失效阻断，unknown/unavailable/无cut未决；token与header不能认证当前性。

assess显式收独立basis/决定/读取bytes tuple，逐条核全部source/request/basis/Digest/
原owner/coverage/顺序/当前读取绑定，拒重复/多余/错绑。已知拒绝、输入失效优先于
未知；缺basis、handling决定、handling current read或必需Contract原owner响应，
denied/unresolved、gap、已报未知/失效均在_source_contents/native成员解析前返回。
reference-only也不能默认免handling；只在完整候选前置匹配后返回其原未决范围。
局部allowed/current报告只允许继续调用方所给未认证candidate bytes的完整性校验，
无外部fetch、材料释放或真实操作。最终恒unverified/unresolved与原七proof；真实
classification/policy/order/owner认证/current/合法处理/最终BP03授权及actual closure
始终未证，不能据候选allowed开启受保护来源。

## 方案、写范围与验证

复用admitted JSON Schema 2020-12、referencing离线registry、CT01 strict JSON/JCS与
hashlib；标准机制能验字节/形状/绑定，不能供给真实策略/owner/current，故只补此
seam。handling独立自有Schema与原协议互引，只注册固定本地资源，不按payload载入
任意Schema/代码，不加package/crypto/服务/SDK或重复状态机。旧r27只是有据改编素材，
不当r29权威；本片不改其byte或复制owner。新native分类/策略/谓词codec、真实发行/
服务、首次handling发行、最终操作授权、C4/C5闭包及Conformance/Witness/Gate/物理
和生产非目标。Memory6/Provider3/approval-use及C2/U2/C3整体/C4–C7保持开放。

十九路径唯一writer主会话：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/的CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT156_REVIEW.md；
spec/contract/source_inputs/assessment_environment/的README.md、contract.py、
protocol.schema.json、handling.schema.json、source_binding.json、run.py、
tests/test_contract.py、tests/test_declaration.py、tests/test_source_cut.py、
tests/test_source_read.py、tests/test_read_context.py、tests/handling_fixtures.py、
tests/test_handling.py。run/source_binding预期保持，原58方法字节保持；原105场景按
新增必要输入适配显式synthetic fixture，保同等或更强断言，不补默认权限/兼容旁路。
原二十三文件/STATUS CT139 tail保持；scratch仅本仓库
plans/contract_foundation/.checks/ct156-20261026/，保原checks。

主会话核原文、全部改动/调用链和单fault。验证所有Context/source/Env/purpose/
phase/admission错绑、typed自身Digest、原owner/前驱、独立basis的policy/classification
顺序/输出/coverage与predicate一致性，duplicate/extra/Gap/未知不N/A。用parser sentinel
证明缺必需报告/决定、拒绝/未知/失效/漂移均不解析原文；完整matching仍未认证且
不代最终授权。当前与独立无Git完整相关接口、精确r29与admitted工具前后核验；
不重跑未受影响旧53分钟组件，不称真实source/handling/授权/Conformance或Gate测试。
git diff/show --check、十九真实路径/symlink/UTF-8/LF/链接、保留字节/历史tail检查。
精确实质candidate独立双审，必要修正后冻结十三接口，仅六Markdown收口再审精确
最终提交；非强推送并核HEAD/tracking/FETCH_HEAD/实际remote及ahead/behind0/0，结束
自有命令/SSH。当前无Scope偏差，实际验证和审查结果交付时记录。

## 停止、Rollback与剩余风险

输入/baseline漂移、并发/越界writer、未明原owner/新增fact/架构含义、假定policy
issuer/首发absence/N/A、候选顺序/allowed/current当真实proof、合并handling/最终授权
或必要审查未关闭即停受影响写入；范围/输入/验证实变先改计划。Rollback用新显式
提交或独立切片，不改共享历史。真实分类/策略/registry/order与issuer/current、独立
最终授权/受保护reader/完整closure未关闭，停止受影响后继正向准入。

## 当前验证结果

最终修正组合当前142/142、独立无Git142/142通过，原105场景按显式synthetic handling输入
适配，原58方法字节不变，新增37方法；十三接口与33文件导出受测内容逐字一致。
完整精确r29/有序ADR/独立接受记录与admitted runtime/八包字节前后核验通过。
十九路径/真实路径/链接/UTF-8/LF、二十三保留文件、历史tail及git diff --check通过。
主会话核原文、全部改动/调用链/单fault及parser sentinel；精确实质复审仍有必要finding。

首轮105有一夹具错误：Query故意漏源时fixture提前构造已漏来源的请求，已改fixture
仅为Query已列来源构造，不改变声明集合错绑断言，错误不计通过。随后127/129相关
版本通过只属前版证据；主会话补全只带current read包的声明cut前置及反例后，130
为首轮双审组合结果。重复验证只由新反例/代码变化触发；不重跑未受影响旧组件。
无Scope/权威输入/依赖漂移，无真实source/handling/策略/注册/认证/最终授权/Gate通过。

## 首轮双审后的必要修正

authority/semantic各0/1/0，均未接受。修正一：policy/classifier-policy/class-registry
不得接受已知下游决定，增明确role排斥；未知真正policy/registry引用仍未证，不
借修正选issuer。修正二：原predicate上游绑定报告与consumer classification_snapshot
分开。源绑定用full_sequence/applicable_refs/explicit gap，另报分类依赖知识；只有
已报告依赖分类的privacy/lifecycle/export要求原完整序列。content_safety可只有其适用
refs，consumer快照不能从原fact自动“证明”；原native predicate codec未实现。
reported_independent/unknown依赖当前没有accepted免除依据，保持unresolved，不N/A。
同源快照一致仍只是一致性，无独立真实性/覆盖证明。同步测试/文档并补无原序列的
合法source Ref载体、错误策略角色及source_binding漂移反例；旧130仅前版证据。
移除已被前置覆盖的两处末端重复检查，最终修正组合两端135/135通过。原报告与
期望快照、unknown snapshot gap等五项新方法保失败关闭；精确修正提交待独立双审。
Scope与验证按本节收紧，十九路径/原owner保持。

## 第二轮集中修正边界

修正版复审authority为0/2/0、semantic为0/1/0，仍未接受。原决定角色反例与原字段
过约束已关闭；剩余是同一引用角色边界：policy/classifier-policy/class-registry仍可
混入已知异角色源事实/隐私政策，applicable_refs仍可混入原谓词下游决定。
本轮仅收紧这些候选引用：三策略槽排斥本片已知源事实及已明确属于其他政策角色
的引用，未知真正issuer/key保持未选；不定义真实策略/registry类型或发行者。
内容安全按member07各原决定分别核其明确列出的上游谓词类型，拒自依赖/已知下游；
privacy/lifecycle/export拒Handling、最终授权及下游Safety决定，未证独立分支仍未决。
未知原来源可显式gap，不据候选类型通过证明实际适用性、真实current或无循环。
补仅改单个引用的反例、各原Safety上游正例与gap失败关闭，再跑当前/无Git相关接口。
十九路径、原owner及不新增事实/架构/真实授权的边界保持；这是最后一轮集中返修，
若仍有必要finding则保留可审现场，不宣称接受或推送未验收组合。
最终组合两端140/140通过，新增五项角色/方向方法；确定性测试夹具仅建一次后
逐例deepcopy，不增加运行时cache或削弱断言。调试中两处测试访问不存在的私有
validator入口报错，已改用公开Query载体验证原引用形状，失败不计通过；当前与
无Git均重验最终字节。原输入/工具锁、二十三保留文件及历史tail保持。

## 当前停止原因与恢复条件

最后修正版authority复审0/0/0、semantic为0/1/0，必要审查未关闭。r29 member07的
ArtifactScanDecision明确要求exact ContentSafetyDecision与ContentInterpretationSafetyDecision
上游引用；当前applicable_refs仅核类型/方向，未核这两项必需存在，空列表或只含
其一仍进入未认证native候选解析。主会话分别复现三种情况，均不代表真实释放或
平台授权；但违反本片已知缺项前置边界，不能据140项通过接受该组合。
依个人协作约定及本计划两轮集中返修停止条件，保留可审代码和本地提交，不推送
未验收组合。恢复需所有者决定是否授权额外一轮：仅补该原kind两个必需上游的
缺失守卫/单项反例与两项正例，重验受影响接口并完成精确独立双审；通过后才收口
提交推送及实际remote一致性核对。其他Scope与原未证义务保持，不自行扩展返修。

## 所有者授权的额外一轮

所有者已明确授权“额外一轮修复，通过后提交推送”。恢复原十九路径内唯一writer，
仅为ArtifactScan候选补两个已明确必需上游引用的存在性守卫及对应单项反例/正例。
applicable_refs缺任一项、空列表或仅完整分类序列均不能替代这两个引用；显式gap
仍未决，不强造原fact字段或source proof。原引用版本/owner/唯一性及方向守卫复用，
不新增事实、native谓词codec或实际current/适用性/无环证明。重验当前/无Git相关
接口，精确实质双审通过后冻结十三接口；仅六Markdown收口并双审最终精确提交，
再非强推送及核实际remote一致。若仍有必要finding，保留现场并再次停止，不扩大本轮。
该有限修正已完成：空列表、分别缺任一项及classification-only full_sequence在
native parser前拒绝；两项齐全仍未认证/unresolved，显式gap也不解析。当前与无Git
最终各142/142通过；调试中守卫顺序曾改变原自依赖拒绝优先级，已恢复原顺序且
不改旧断言，失败不计通过。受测33文件一致、原锁/保留字节保持，精确复审待完成。
