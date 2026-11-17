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
