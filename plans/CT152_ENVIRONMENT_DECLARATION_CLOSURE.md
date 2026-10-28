# CT152 Environment 原声明候选与已声明来源闭包

## 状态、范围与所有权

`accepted / environment-declaration-closure-baseline`。所有者授权核剩余/可达范围、独立计划、
实现验证、精确独立双审、提交并推送。当前branch/HEAD及三棵树已核，execution baseline
固定于可见任务上下文；tracked/index干净，仅原checks保留。主会话唯一writer，负责
设计/实现/组合/验收，未参与写入的两名reviewer只读。沿用已接受preset观测边界，
agents.enabled=true、multi_agent未显式关闭，不改配置或递归委派。

进入本片时B19接口只比较Query/ReadCandidate，未解析Environment原声明；两者可以共同漏源。
五类App/Contract SupportingSourceRef与cut_token不覆盖BP02/03/04全部来源或typed cut。
本片选**原声明候选的封闭canonical内容、EnvironmentRef Digest绑定、完整已声明直接
source-ref/cut序列派生与消费**，不以自报required_sources作为闭包权威。实际应有/传递
来源是否齐全、字段所指原fact语义、真实发行/认证/current/授权、typed cut解码仍未证。

## 权威输入与有限编码

根AGENTS→STATUS→plans索引/本计划→C1三声明、SOURCE_INPUTS、CONTRACT_CLOSEOUT、
ATOMIC_TRACE。唯一架构输入完整accepted r29十五成员/六十ADR，精确信任见
BLUEPRINT_INPUT_SCOPE；直接规则member00身份/引用、member01原owner与当前消费、
member11 Assessment environment ownership and exact matching及ADR-BP05-002-R1/
BP00-004-R2。C2仅导航，不供新含义。旧r27 environment_v1不提供owner或原fact语义。

ENV只拥有声明及本scope current disposition，不成为底层source writer。Declaration
是未认证候选，固定EnvironmentRevision kind/ENV authority/规范身份、purpose/principal
scope及19个字段组，覆盖原文全部内容类别：platform/toolchain/build/dependencies/
components、适用configuration/activation、isolation/network/file/data policy、resource
limits/classes、topology/failure domain、clock/observation interface、operational owner、
validity；exact source fact/observation cuts独立列出。没有自身Digest/current/head/未来
结果字段；先辨type与closed内容，按已准入RFC8785 UTF-8/NFC规范字节求SHA-256，再
形成原EnvironmentRef。不能哈希任意dict、错误branch或投影作为原声明。

字段按本有限codec的identity/reference/description/validity binding承载，均绑定
精确候选source refs；unknown/未取得值须explicit gap，缺字段/默认值不接受。引用值
也是来源输入；逐所有字段派生source union，保同一精确fact/version身份与Digest一致，源序列
排序/唯一性检验但不排序修复。多处引用同一版本可共享；同身份异Digest冲突拒绝，
不同immutable修订不强造global head。source_cuts精确覆盖全部已声明source，不能缺/多
或过滤未支持type；每项保完整有序cut描述，未知encoding/locator明确null gap。

声明可保未解析SourceReferenceCandidate，要求规范fact/version身份与declared type一致，但
它不是已准入FactVersionRef或新fact type/issuer。只有CT151已选五类有引用codec，
三种carrier均强制这些已知type的精确原owner与版本身份，不能降为未支持候选；
BP02/03/04及其他未选source type保留且unresolved，不通过generic hash/空集合/N/A。
source cut的encoding/locator也只是声明元数据，本片未选任何原source cut codec，
不能把一个encoding字符串/locator命中当typed验证；全部实际cut解析仍unresolved。
字段真实语义、原owner/type/适用性及传递依赖闭包仍须分别核，声明自身也可能撒谎。

assess必须取得精确声明候选；missing为unresolved。Query的EnvironmentRef/scope/purpose
须匹配该声明，required_sources须等于由声明派生集合；ReadCandidate再绑定请求与同源
集合。共同漏掉已声明项必须阻断。声明gap、unsupported source、不可解typed cut均
unresolved；原ENV head/source invalidation等守卫保持。不得将原声明的immutable cut
与消费时fresh read cut盲目等同。测试准入与执行仍分阶段，非Witness同规，不预存未来
admission/execution，不新增issuer/操作许可/Gate。结果恒为未认证候选与未证义务；本片
不再提供绕过声明的旧条件匹配路径，也不保留未上线私有接口兼容分支。

## 取舍、非目标与白名单

复用已准入JSON Schema 2020-12/$defs、CT01严格JSON/JCS、标准hashlib/datetime；
标准工具负责形状/编码/摘要/静态时间边界，不能决定source owner/真实性或闭包含义，
故只补本seam派生/绑定规则。复用编译后的固定自有schema validator；只缓存不可变
定义，不缓存Declaration/Query/Read/source/current或授权。无新依赖/crypto/通用框架，
不复制parser/旧状态机。
不改Blueprint/C1/九域原子表、旧candidate/tools锁，不实现source发行/CAS/current服务、
认证签名/typed cut后端、物理资源/测试、publication、Gate或生产；C4选择/C5发行另立。

十三路径唯一writer主会话：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT152_REVIEW.md；
spec/contract/source_inputs/assessment_environment/下README.md、contract.py、
protocol.schema.json、source_binding.json、run.py、tests/test_contract.py、
tests/test_declaration.py。run/source_binding预期不必改，仍为允许检查必要调整边界。
C1三声明与二十CSV共二十三文件、STATUS从CT139起历史tail保持。scratch仅
plans/contract_foundation/.checks/ct152-20261026/，不清理原checks。

## 验证、接受与剩余风险

主会话核原文/全部改动/单fault与完整调用链。定向测试覆盖：19字段组及gap、unknown
kind/owner/身份、canonical/Digest/scope/purpose、任一字段变化导致新Ref、声明cut精确
覆盖/重复/冲突/顺序、共享ref不重复、Query/Read共同漏已声明源、未支持source不丢弃、
missing声明/unknown typed cut不positive；同时保CT151 phase/nonWitness/drift/unknown/
untrusted wire全边界，不削弱原必需断言。当前与独立无Git均在launcher精确r29/工具
字节前后验证下运行完整相关接口测试；不跑未受影响约53分钟旧组件。无真实source
认证、原fact current、平台Witness/Conformance/Gate或性能结论。

检查十三路径/真实路径/symlink/UTF-8/LF/链接、保留文件/历史tail及git diff/show --check。
精确实质candidate独立双审；必要修正后冻结七接口文件，只六Markdown状态收口并
审精确最终提交，再非强推送并核HEAD/tracking/FETCH_HEAD/实际remote为0/0，结束
自有命令/SSH。源码/环境改变仅重跑实际受影响范围，不以旧结果覆盖新状态。

停止条件：未明原owner/新架构含义、baseline/source漂移、越界/并发写、将声明一致性
或cut元数据当真实typed proof、漏真实required来源却称完整、缺失/unsupported变N/A/
授权/Gate通过、必要审查未关闭。输入/Scope/验证实变先改计划，停受影响部分。
Rollback以新显式提交或独立切片，不改共享历史。

只接受本片声明候选内容/内部已声明闭包编码，不接受完整实际source closure或typed
cut/auth/current证明。三组Memory6/Provider3/approval-use原writer须返Blueprint；C2/U2、
C3整体、C4–C7及Application输入锁保持开放，实际偏差/验证/审查结果交付时记录。

全字段explicit gap时，已知已声明source集合可为空；Query/Read允许显式空序列承载
这种未决状态，仍须绑定该声明并返回unresolved，不能为了形状捏造一个source。
非空声明的双方共同清空必须阻断，不把空已知集合视为真实required为空或N/A。

## 首轮审查后的集中修正

首轮authority与semantic各0/2/0，均未接受；共通漏项反证不相互抵消或简单加总。
同一完整r29新增直接核member08 Immutable append and versioned-current discipline：
SourceReferenceCandidate分辨无revision的append observation与有revision的版本引用，
不得合成revision/current槽。只扩未认证引用候选的表示，不命名新fact/issuer或实现原cut。
Query/Read改为承载与Declaration同形的候选引用集合，先比较完整已声明集合及全部
请求/回执绑定，再对未支持codec判unresolved；共同漏未知项也blocked，unknown不能
掩盖已知遗漏。所有直接来源carrier容量统一64，声明内字段集合总量由同一source_cuts
上限约束，增加17与64项联合链、未支持来源present/omitted、append来源跨字段保留等
单fault；保原五类Environment/支持ref的version字段约束及unverified七义务。
实际写边界仍十三路径，无架构/Scope扩展。引用结构与容量影响全链，全部相关当前/
无Git接口测试重跑；首轮51项仅是前版证据，不覆盖新输入/组合。

## 第二次必要修正

第一修正版authority为0/1/0、semantic为0/0/0；原反证闭合，但已知五类source不能
因通用候选引用而丢其原owner/VersionIdentity字段约束。第二修正共用KnownSourceFields，
只对已选type强制精确owner/版本身份；未知其他type仍保append/version候选，未准入
为fact。增加五type×缺revision/错owner×Declaration/Query/Read的独立编码反例，
全处一致替换以免被闭包错绑掩盖；不修改源语义/写边界或增加原cut codec。相关全部
接口测试重跑，57项只作为前版修正版证据，仍不得关闭真实认证/current/typed cut证明。

## 当前组合验证与接受

第二必要修正版精确实质独立authority/semantic双审均0/0/0，先前finding已关闭，
主会话核原文/全部组合/断言；只接受本有限声明候选及直接已声明闭包编码。七接口
文件与两端受测快照冻结一致；之后仅六Markdown状态收口，最终精确只读复核与
非强推送/实际Git同源同步另核。十三路径检查、二十三保留文件和历史tail均保持。
未执行真实来源/typed cut/current/授权、物理测试或平台Conformance/Gate；这些义务
及C2/U2/C3整体/C4–C7保持。无输入/架构Scope/工具依赖漂移。

## 验证范围与修正记录

第二修正版58/58、独立无Git58/58通过；两端精确r29/工具字节前后核验通过，
导出二十七文件与当前源码逐字匹配。新增已知五类三carrier结构反例；更早拒绝导致
旧冲突位置断言失败后已区分字段对应拒绝位置，调试失败未计通过。双审接受见上。

第一修正版57/57、独立无Git57/57通过，launcher两端精确r29/工具字节前后核验通过。
新增6项append候选/冲突、未知source遗漏优先、已知版本引用约束、17/64/65容量边界
反例；原51相关场景保持。未知owner单fault修改后重排以隔离集合绑定断言，调试失败
未计通过。十三路径/二十三原文件/历史tail/UTF-8与Git检查通过。
实际source真实性、typed cut、当前/授权证明与C2/U2/C3整体仍未关闭。

## 首轮验证记录

首轮51/51、独立无Git51/51相关接口测试通过；两端launcher消费完整精确r29，并在
前后校验admitted runtime/八包字节，源码与导出快照逐字匹配。原31边界保留并适配
必须原声明的前置，新增20声明/闭包/gap/cut反例；共同漏已声明项断言增强为blocked，
未弱化为条件通过。初始冲突测试同时改变排序而失败，隔离该单fault后通过；失败
不计通过。全gap空已知集合补测后51项为当前证据，前版50项不表述为当前全量。
十三路径/真实路径/链接/UTF-8/LF、二十三原文件/历史tail及Git空白检查通过。
主会话核全部source/代码/调用链/断言；未执行真实source proof、平台case/Conformance/
Gate/物理测试或旧组件全量。无原输入/Scope漂移，修正后的最终接受边界见上。
