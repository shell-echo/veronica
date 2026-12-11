# r36 Scenario 精确来源与消费处置

[CT316计划](../CT316_R36_SCENARIO_DISPOSITION.md)消费[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)
和[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)，依据member10:12–137、
member01的Scenario/Audit边界及有效BP05-001-R2。旧WD-G28架构待答已解决；
所有具体C3仍open，原case及S1–S20未执行，不产生真实来源或运行准入。

## 范围与原内容保留

| 文件 | 当前范围 |
|---|---|
| [父项](traceability/r36_scenario_disposition.csv) | CT284全部53父，加CT285引用WD-G28的全部direct O-05-0847/context O-05-0249，共55；bp05原16列逐值保留，原逐父处置以完整JSON保存，当前direct/context和phase另列。 |
| [工作](traceability/r36_scenario_work.csv) | 39个WD及WC-G20/26/41/42/43的所选子scope，13组K规范和20项S要求，共77；44原工作完整保存原五类预期/角色/来源，当前delta独立，不重标旧pass。 |
| [精确原文](traceability/r36_scenario_sources.csv) | 104个r36精确区间，含原保留规范、重写owner行、全部新增Scenario规范和两处同一S1–S20；source/work direct/context双向。不是104个已认证运行source。 |
| [覆盖工作清单](traceability/r36_scenario_coverage_inventory.csv) | CT285完整74工作/原五预期、原direct/context集合逐值保留；22项在所选两父有实际direct/context子关系，其余关系保留。其余270父及传递影响待核，不宣完整325父或860父已迁。 |

原CT284/285是独立历史输入，旧32CSV/机器/Schema/锁不改。这里的original字段
不表达当前owner待答；current requirement/五预期、K组及accepted r36决定当前
迁移含义。原status为definition_gap/blocked的也保原值。无Git仍可由本地原表、
完整原工作、当前工作/原文和双向关系继续；私有检查器不提供唯一项目含义。

## 原工作与当前phase

WD-G01/02保独立issuer/namespace与完整Contract/native Definition闭包，
WD-G03–21保purpose/class/fixture/setup/ordering/lineage/义务/观察/正负故障/
evaluator/资源隔离/cleanup/rollback/stop各自原语义。设计字段不要求未来执行、
清理或测量已完成；实际取得源内容仍须合法。K13直接约束这些字段的设计阶段，
whole Scenario的注册事务在0001/0854，不能把每字段伪造成一份登记fact/commit。

WD-G22/23保实际execution/新repeat的身份、精确Scenario/subject/implementation/
environment/inputs与失败历史；设计身份不是实际实例。WD-G24–26保total有序
obligation-owner映射、三分类、accepted正排除predicate/reason；Kernel不因空target、
未知映射、不可用或设计到期变N/A。WD-G27仍需逐row/branch的真实观察、每effect
absence/cleanup和个别verdict，内容closure不能代执行。

WD-G28现在须编码exact immutable来源/注册/消费关系，不再等待架构选择。
WD-G29/30的EvaluationProfile/GateDefinition各自初发/selected/current规则仍单独
核定，不能因Scenario没有head取消它们的原规则。WD-G31–37保Evidence→Result、
test→qualification、独立formal/deployment、Baseline→八前序/KF Gate→freeze、
Profile→measurement/Decision→readiness→Approval及逐operation的既有阶段。
这些载体中实际依赖Scenario的新semantic use才受K06，不把后继结果倒置为字段
初发前置。WD-G38覆盖实际普通读，WD-G39保C4逐type实现选择，不采用旧CT46 head。

CT285的0249只绑定前定的exact Scenario字段，不等待measurement/cleanup/readiness；
required window、原source认证、metadata读取及后继assessment/消费各在实际phase核。
0847则保完整Scenario/target/原子owner map、原source/cut及合法observation。其条件
Memory原record/cut归Context、Provider三fact/两role归Provider Lifecycle、OAD/use归
Operation Authorization的架构分配已明；真实source/current/原子规范未因此关闭。
仅所选分支触发相应条件，不扩大成整域阻塞。全部OAD仍守共同allocation/key，
无finite不造reservation，finite分支另核独立assignment/Grant绑定和consume co-commit；
Credential-use缺项不借此关闭。本片没有替这三域完成全部父/传递/C3迁移。

## K01–K05：不可变选择、永久claim与完整注册

唯一issuer为BP05 Witness Scenario Authority；full version identity＋content Digest
是精确选择，两个版本可各自合法并存。revision数值/字典序、新路径/publication/run、
family/latest不代expected Ref；没有Scenario自身current/replacement/revocation/
availability-disposition。若产品确需作者撤销设计，先新accepted Blueprint决定，
不能在Contract自加journal/head或借别type store。

issuance key是一owning authority＋exact logical Scenario identity，revision/Digest
不能产生竞争writer。每full version identity永久claim原immutable Digest，新version
不失效旧version。同version异内容拒绝，空库/新进程/新Digest不证明fresh authority。

注册必须原子提交：immutable Scenario fact、permanent version-content claim、
request idempotency disposition、durable publication obligations；适用Audit继续按
member01原本地/expected-audit规则。独立Audit Append owner写AuditRecord，Scenario
不能跨owner代写。漏一个required成员不完整；不把登记receipt/匹配内容当真实durability。

幂等namespace独立绑定authority key、issuance action、request identity；payload不是
另一namespace。同payload仅历史outcome，变payload或冲突version claim拒绝。恢复须
保全部claim、request dispositions及pending publication；commit未知查原权威历史，
不能猜失败重发或清空store。pre/postcommit及丢reply不得留下部分合法登记、重复claim
或遗失发布义务；具体耐久实现仍待C3/App，文本检查不提供物理原子性证明。

## K06–K11：时限、信任与实际使用

Scenario可声明不可变design validity window；selected Contract profile要求时，scope
与governed time在execution前绑定。每次新assessment、execution、repeat及依赖它的
downstream proof consumption须满足原声明window、全部原input current/policy；不是
只在第一次运行核时限。required time/window未知为unresolved，expired无新positive，
不豁免Kernel义务，也不能原位延长或覆盖evaluator/grant/data/Environment等原限制。
本片不无据规定所有profile都有window，不选新的clock/时间协议。

issuer/namespace认证、lawful acquisition/disclosure、native完整content/member closure、
applicability及原current是独立验证关系，须独立selected trusted inputs及approved机制。
header/response/Digest/self-signature/Blueprint AcceptanceRecord/Repository双审不授信；
新Scenario不恢复revoked原source。r36未发行Scenario专属trust root/key/wire protocol。
C3必须先编码验证关系，真实protected service属App；不能因服务未部署免规范责任。

bytes、refs、metadata本身均ordinary governed data operation。实际actor/lineage、
source/cut、action、purpose、representation、destination、environment必须满足原
classification/privacy/lifecycle/export/content-safety predicates、exact current DHD、
final OAD和原source披露；在actual边界重验。没有service/internal/public metadata特权。
A/B仅exact OAD/control：读到授权Scenario的OAD没有披露Scenario，OAD的Handling不能
代Scenario的Handling。循环未准入lookup不供自己初始trust/permission；missing/denied/
conflict/stale/unverifiable required input停affected读取或use，不抹原合法历史。

合法历史read/comparison有自己的当前普通读权，与新semantic use分开。过去execution
保exact Scenario/input/time/outcome；expiry/publication/其它input撤销不自动改写历史、
取消在途或恢复权限。late observation、stopping、cleanup/recovery按原domain controls
及bound Scenario停止规则；未知effect不捏造absence。缓存proof/旧receipt不refresh。
read、registration、applicability不授MinimumTestAdmission、operation/resource、verdict、
Gate、freeze、deployment或production。S20明确设计/读不等未来execution/result/cleanup
成功，planned设计和实际fact不能互作自举前置。

## BP00 所有权与现用边界的逐原子追溯

[CT438](../CT438_R36_BP00_SCENARIO_ATOMIC_TRACE.md)细化 member01 两处原文的 C2
处置。表中的行号同属 [accepted r36 member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)。
第 39 行为 `SC36-S037`，第 216–223 行为 `SC36-S038`。
[来源表](traceability/r36_scenario_sources.csv)及[工作表](traceability/r36_scenario_work.csv)
双向记录两条来源与 K01–K05 的上下文边。表中引用 K06–K11、K13 的行给出跨规则
关系。可按这些 K 编号到工作表定位 member10 和有效 ADR 的直接来源。

| member01 行 | 适用条件与单项义务 | 原 owner、阶段与消费 | 现有工作及待验边界 |
|---|---|---|---|
| 39、216–220 | 发行 Scenario 设计时，唯一 issuer 为 BP05 Witness Scenario Authority。拒绝设计由外部来源或另一领域 owner 代发。 | BP05 发行，Scenario 原生内容与选择消费者核 issuer 和 namespace。 | K01、K07。原生内容检查可核声明，独立 issuer 认证仍待验。 |
| 39、216–219 | 注册的 Scenario revision 与绑定的 coverage design 形成不可变设计。拒绝同一版本已发行内容被原位替换。 | BP05 注册，完整内容与逐行 coverage 的消费者核原版本绑定。 | K01–K03。CT319/CT321 覆盖有限原生闭包及本地注册，真实来源与完整适用 coverage 待验。 |
| 39、219 | 同一逻辑 Scenario key 序列化注册。拒绝以版本或 Digest 创建第二个 writer key。 | BP05 注册与恢复，writer 先消费独立选定逻辑 key。 | K02、K05。CT321 绑定本地 key，权威分配和实际 writer 排他待验。 |
| 39、219 | 新版本的 identity/content claim 永久绑定原 Digest。拒绝同版本换摘要，即使另发请求。 | BP05 在注册与恢复验证 claim，选择方按精确版本核绑定。 | K02、K05。CT321 验证本地 claim，实际持久及外部恢复连续性待验。 |
| 39、219 | 原请求的幂等处置随注册提交且可恢复。拒绝变更 payload 冒充原请求。 | BP05 注册及历史恢复，重放消费者只取得原结果。 | K03–K05。CT321/CT437 验证本地关系，权威检查点与生产持久性待验。 |
| 39 | 注册、永久 claim、请求处置与耐久发布义务在同一 key 下原子提交，适用审计时按下列 context 分支一并处理。拒绝仅提交其中一部分。 | BP05 注册本地事务，恢复方查同一已提交历史。 | K03、K05。CT321 核 SQLite 合成事务及回滚，实际事务与外部锚定待验。 |
| 39 | 注册当次记录耐久发布义务。提交后丢回复不得遗失原发布义务。 | BP05 记录发布意图，发布消费者按原义务继续处理。 | K03、K05。CT321 留存本地 pending 关系，实际发布、重试与交付待验。 |
| 39 | 适用审计且审计与动作同属一个 context 时，动作或决定引用与 AuditRecord 同提交。拒绝只写待办后延迟同 context 的审计追加。 | Audit Append Authority 写 AuditRecord，BP05 写自身注册成员，按原同 context 边界提交。 | K03。此适用分支的机器关系与实际同提交待验。 |
| 39 | 适用审计且跨 context 时，Scenario 注册同提交耐久 expected-audit 义务。缺少原 AuditRecord 时须对账并告警。拒绝用注册回执充当 AuditRecord。 | BP05 记录 expected-audit。Audit Append Authority 在自身 context 追加 AuditRecord。 | K03。CT321 核 pending 义务，实际审计追加、对账和告警待验。 |
| 39、216–218 | 选择一个设计时用预先独立选定的完整版本身份与内容 Digest。拒绝更新路径或隐式 latest 替代。 | BP05/B19 设计来源及实际消费边界。 | K01、K07。CT317/CT319 核 exact 内容比较，独立选择来源及其合法取得待验。 |
| 39、217 | 此 profile 中没有 Scenario 自属可变 current/head 槽。拒绝以新注册自动推进本类 head。 | BP05 写模型与下游选择消费者。 | K01。CT317/CT321 保留有限 immutable 模型，完整消费面的无 head 核验待验。 |
| 39、217、222 | 此 profile 中没有 Scenario replacement 事实。拒绝将另一个 revision 视为对旧版本的替换。 | BP05 注册和 B19 精确版本消费。 | K01、K02。CT321 支持两个 opaque 版本共存，各版本实际消费条件分别待验。 |
| 217–218 | 此 profile 中没有 Scenario 自属 revocation 事实。拒绝由 Scenario 作者以本 profile 发行撤销。 | BP05 发行边界，实际 consumer 继续核原类撤销与限缩。 | K01、K10。既有有限选择保留此边界，实际原 type 控制及每个消费端待验。 |
| 217–218 | 此 profile 中没有 Scenario 自属 availability-disposition 事实。拒绝由缓存或邻近服务状态构成这种事实。 | BP05 事实边界，实际 consumer 仍处理源不可用的未知或失败。 | K01、K07。有限当前验证任务不发行该事实，实际来源与消费边待验。 |
| 39、220–221 | 适用的各原输入 current 槽仍由定义它的原 owner 维护和验证。拒绝匹配 Scenario 后跳过一个已失效的原输入。 | 各原 owner 供原事实，实际读取或新用的 consumer 重验。 | K06、K07、K10。CT323 覆盖有限 DHD/OAD 验证任务，其余原输入、可信来源和真实 current 待验。 |
| 220 | Scenario 发行只写自身注册事实。拒绝把其他源的原事实吸收到注册事务。 | BP05 注册，原事实留原 owner，场景通过引用消费。 | K03、K07。CT321 本地写集合有限，真实跨 owner 接入及隔离待验。 |
| 39、220 | 成功发行或精确选择仅允许后继按各自条件评估。拒绝以登记回执代执行许可。 | BP05 写设计，执行、授权与资源各原 owner 在自身边界裁决。 | K01、K11。CT321/CT437 的 flags 保留未决，实际权限验证待验。 |
| 39、223 | 有声明或 profile 要求有效期时，在每次新语义使用核该设计有效期。拒绝用过期设计生成新 positive。 | BP05 写设计约束，B19/B20 实际用途消费者核窗口与受治理时间。 | K06。CT318/CT319/CT323 有窗口关系，实际时间与完整消费边界待验。 |
| 39、223 | 读取或处理 Scenario 字节、引用或元数据时，按实际边界核合法数据、精确当前授权和原源披露。拒绝给予引用或元数据读取豁免。 | 原数据治理、授权、披露 owner 各出其输入，读取者在实际边界验证。 | K07–K09。CT322/CT323 提供有限绑定，实际认证、ordinary read 与披露待验。 |
| 39、223 | 新的适用性评估依赖该设计时，须核精确 Scenario、完整义务映射和适用窗口。缺映射保持 unresolved，过期设计阻断新 positive，已经 required 的 Kernel 义务继续适用。 | BP05 Witness Applicability Authority 出具适用结论，评估或执行消费者核对精确所选设计。 | K06、K11，另见 WD-G24–WD-G26 的适用性要求。CT318 提供有限窗口关系，实际发行、消费及逐义务完整性待验。 |
| 39 | 执行有独立实际执行输入与阶段。拒绝把前置的设计登记或读取当作已执行。 | BP05 保存设计，实际执行与结果的原 owner 各自记录。 | K11、K13。设计与验证任务已有有限候选，实际执行和结果待验。 |
| 222–223 | Scenario 发布不能恢复原 owner 撤销的权限或绕过现用与合法数据条件。拒绝把发布事件用作权限恢复凭据。 | 发布消费者记录原发布，实际新用的消费者另核原 owner 的权限。 | K06、K10、K11。实际发布和独立当前权限组合待验。 |
| 39、222–223 | 选择另一个版本仍须满足当前原输入与合法数据条件。拒绝通过更换版本绕过既有撤销。 | 新版本的用途消费者按原决定重验。 | K06、K10、K11。CT317/CT321 证明有限共存，真实现用拒绝组合待验。 |
| 222–223 | 历史比较有自身合法读取条件，结果不会刷新为新用权限。拒绝利用历史读取绕过当前限制。 | 历史读取与实际用途消费者各核适用条件，保原事实。 | K08、K10。CT322/CT323/CT437 提供有限绑定或回执恢复，真实披露与新用途验证待验。 |

表中每项都沿用既有工作 ID。K01–K05 的来源关系由 `SC36-S037`、`SC36-S038`
双向核对。K06–K11、K13 的规则展开见[工作表](traceability/r36_scenario_work.csv)
各自的直接来源和原角色。原 55 父、两处同一 S1–S20、各工作状态仍按 CSV。
当前没有以这两处追溯为依据关闭任何 C3 义务。

## S1–S20、已有证据与后继

工作表保member10:105–124和BP05-001-R2:3730–3749逐条原文及同20要求，
不是40个独立case，也不是已执行测试。涵盖正常/并存/alias、永久claim/错key、
exact/change payload重试、恢复、window/time、deny/历史/metadata/A-B/伪source、
在途/撤销、不发head、zero-target及phase循环；各自K源/父上下文可反查。

CT281/282仍只提供已证branch/whole native内容和逐row关系，原20/21项测试按未变
范围复用，不全量重跑。CT46 r27自设Scenario current/revoke与owner摘要不准入当前
profile；CT48旧Profile素材不证明当前native来源或测量。C2分派不冒C3编码、C4选择、
C6领域执行或平台Gate。

本片定向文档验证通过，精确修正candidate独立语义/边界双审各0/0/0，原P2已闭，无新增finding，接受有限C2，见[审查](CT316_REVIEW.md)。
后继须实际实现本片全部强制C3规范关系及独立正常/拒绝/unknown/replay/phase测试；
CT285其余270父/各工作剩余direct/context和传递影响仍保清单，不能称已证明不受影响。
其它r36迁移、CT309先更新输入/传递再恢复297父、其它808 BP01父和全域C2/C3仍待。
真实独立信任/source/current/合法读、OS/kernel/资源硬界、耐久与运行/Gate未闭，安装执行关闭。

首审发现架构case到父表的807条反向引用缺失，已补显式context反边；原检查器
跳过case统一反查的不足已修正，新增缺单条case反边拒绝，全部6项文档损坏拒绝。
受影响关系及完整定向文档检查通过，精确修正candidate独立复核各0/0/0，原P2已闭；仅有限C2接受。
