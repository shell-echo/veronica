# 完整 r34→r36 的 C1 输入差异与后继路由

[CT312](../CT312_R36_CONTRACT_INPUT_SELECTION.md)选择完整 accepted r36，不把
架构接受、C1 设计选择、C2 逐原子追溯、C3 规范编码或真实运行互相替代。
唯一新架构输入/五项独立预期见[完整源表](BLUEPRINT_INPUT_SCOPE.md)和
[预先固定接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。比较旧包不参与新包消费，
新包的全部内容/接受只需本地17文件和包外固定tuple，不需Git或任何旧包。

## 完整比较与身份层

下表覆盖全部15 canonical members；只有精确旧/新revision路径可在比较时
规范化，不去掉领域文字、ADR身份或Digest。表中“保持”不代表传递依赖已验。

| 成员 | 逐内容比较结论 | 增量路由 |
|---|---|---|
| 00_ARCHITECTURE_BASELINE.md | 仅精确revision引用变化 | 原全部基础义务保留 |
| 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md | fact表新增Memory/Provider/Scenario行、替换OAD行；Scenario边界补充 | E01–E02 |
| 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md | 新增Memory allocation及M1–M7 | E03–E08 |
| 03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md | 新增Provider原事实allocation及P1–P7 | E09–E13 |
| 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md | 新增approval-use/OAD allocation及A1–A15 | E14–E22 |
| 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md | 仅精确revision引用变化 | 原全部账务义务保留 |
| 06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md | 字节保持 | 原Memory隐私/治理不转权 |
| 07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md | 仅精确revision引用变化 | 原安全义务保留 |
| 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md | 仅精确revision引用变化 | 原物理/可靠性权威保留 |
| 09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md | 原配置段改为两role；新增无环roles及同一P1–P7 | E23–E27 |
| 10_KERNEL_WITNESS_AND_EVALUATION.md | 新增Scenario精确不可变source/use及S1–S20 | E28–E35 |
| 11_ARCHITECTURE_ACCEPTANCE.md | 仅精确revision引用变化 | 完整原验收义务保留 |
| 12_EXTENSION_AND_KERNEL_FREEZE.md | 字节保持 | 原freeze全部义务保留 |
| DECISIONS.md | 五个R1→R2原位替换，无append；55 identity/Digest/payload/相对顺序保持 | E36，完整有效集仍60 |
| README.md | revision/path/Digest、介绍、五replacement声明更新；15成员及接受协议保持 | E37 |

五个replacement是 BP01-004、BP02-004、BP03-002、BP02R3-001、BP05-001 的
R1→R2；五旧R1仅作为继承比较target，不是当前effective payload。
每个R2保留旧R1全文语义，只改自身identity并加入对应allocation；BP02R3
增量与member09一致，其他四个与对应member02/03/04/10一致。既有
BP03-001-R6、BP03R2各R2及其余55条均保留，不能从“五替换”缩成五条输入。

helper只定向适配精确revision、继承比较表和五replacement元组，验证协议
无新增语义；noncanonical ACCEPTANCE_RECORD/包外tuple由CT311独立发行接受，
身份/摘要随r36改变。完整当前消费不得将r34 record/tuple与r36混用。
这不发行领域trust、wire、key、SDK或新公共Port。

## 全部规范 hunk 的责任分派

E编号是Repository比较分组，不是Contract类型、原子义务数或新closed enum。
以下均为r36原文范围；行号用于阅读，语义仍由原文决定。全部case见下一表，
本片没有实际执行。C2须继续逐原子/传递影响分解，C3须定义全部验证关系。

| 分组与r36原源 | 原owner、predicate/phase、consumer与保留边界 |
|---|---|
| E01 member01 fact表24–41 | B06 Context唯一Memory writer、B08 Provider Lifecycle原三fact、B03 OAD/use及B19 Scenario分别保自身原子成员；Audit仍独立，不形成聚合writer。 |
| E02 member01:216–224 | B19消费member10/BP05-001-R2；无Scenario own-current/revocation，其他类型current不受免除，publication不恢复权利。 |
| E03 member02:85–96 Memory表 | B06 Context独占MemoryRecordRevision/MemorySourceCut；两概念逐一固定scope/provenance/execution-context role/source-cut use/cross-session reuse和fact authority六维。原source/B13 predicates不转权。 |
| E04 member02:98–108 | record key=Context allocation+不回收Memory identity；create比authoritative absence、successor比精确current，固定lineage/最大bounds；target-only merge局部提交claim/revision/current/idempotency/publication/merge disposition，不覆盖源或BP03。B05/B06及A03消费。 |
| E05 member02:110–115 | cut独立allocation/cut-identity key，claim/immutable ordered manifest/idempotency/publication同提交，无可变head别名；未知identity/integrity/provenance/scope/lawful knowledge不能出usable cut。B04/B05/B06按exact表示消费。 |
| E06 member02:117–123 | store/retrieve/summarize/merge/reuse不另造writer；search/vector/cache只按watermark重建投影；新概念须完整六维Blueprint决定，非Kernel提升。B06实现/Adapter及C4选择消费。 |
| E07 member02:125–132 | lineage不可变，合法跨产品import另建identity/provenance，不reparent；每次read/selection/merge/reuse重验原source及B03/B13；撤销/删除/expiry/unknown阻新use，无dispatch/data/effect许可。 |
| E08 member02:134–144 | M1–M7要求进入B06/C2/C3及未来C6：正常、重试、冲突/竞争、merge、索引冒源、复用失权、跨产品import。 |
| E09 member03:187–204 | B08 Provider Lifecycle独占Definition/ExternalService projection/Binding，每fact独立identity/key/current；claim/revision/current/idempotency/publication同提交，successor精确CAS，不从发行推出activation/Lease/资格。B07/B08/B09消费。 |
| E10 member03:206–213 | 外部issuer保原service facts/current；B08投影完整绑定独立source issuer/identity/revision/content或protected integrity/lineage/验证/current，unknown不出positive usable binding；名称/Digest不是认证。 |
| E11 member03:215–221 | Lineage只写canonical identity/mapping，非Provider writer；B03/B13/B14与B15原物理/dispatch输入独立，缺根不推N/A。B08发行/使用和B09实际consumer逐边核。 |
| E12 member03:223–227 | binding发行先有exact definition/projection/profiles/scope/definition-bound basis及current，不依未来binding/activation/runtime configuration；B08发行及B07/B09消费守无环。 |
| E13 member03:229–239 | P1–P7与member09同一七case要求，两个规范出现均保留，不累加成14个独立case。 |
| E14 member04:759–767 | B03 Operation Authorization context唯一写reservation/保留释放消费后继、immutable use-state/watermarks/current；Approval/Control独立原grant/decision/intervention发行者，不能由usewriter改bound或grant。 |
| E15 member04:769–779 | 独立当前BP03治理先固定lineage/operation allocation，grant永久绑定一个exact authority/allocation；grant issuer消费此assignment不能扩大。请求/Lineage/空库不选allocation；旧无绑定grant不当fresh，两空库不能双初始化。 |
| E16 member04:781–796 | 所有OAD/own restriction/current/use（含无finite approval）同authority identity+allocation、Operation Authorization key域序列化；每grant-chain/reservation/OAD独立slot，无global head。Grant WO、BP01、Approval/Control key均不同，禁止live reroute；restore保history，未知absence/continuity阻positive，重分区须新accepted决定。 |
| E17 member04:798–805 | reservation原子比current watermark/capacity、写reservation/use-state/current/request/publication，consumed+outstanding≤grant bound；首建须authoritative absence和current合法grant，零counter不代absence。B03及未来耐久实现核。 |
| E18 member04:807–815 | claim namespace按allocation/request kind/lineage namespace/complete request identity，grant/reservation/actor/operation/target等是payload，不作另路由；同payload重放、变payload冲突，三request-kind空间独立且因果精确，新request不绕容量。 |
| E19 member04:817–826 | finite authorized OAD/一份consume/consumed successor/use-state/current/request-idempotency/publication/expected-audit全部同事务；不写其它owner/Audit。原grant/policy/current/原source ordering须在此边界成立，unknown无authorized/use commit。B03→B04/B09使用重验。 |
| E20 member04:828–836 | denied/unresolved不consume；release同历史证明无authorized OAD并精确比current，一次released successor/use-state/current/request/publication同提交；consumed不可release，expiry/revoke/timeout/crash/dispatch/Audit不恢复grant或消费额度。 |
| E21 member04:838–844 | precommit无partial，postcommit丢回复只重放事实/发布、不再consume、不授新permission；B04/B09每次actual dispatch仍核current，B15/B16不选consume/release，无真实事务/认证证明。 |
| E22 member04:846–864 | A1–A15全部路由B03及B04/B09/B16/原治理源；实际normal/race/crash/restore/无approval与双allocation反例须C3/C6独立实现执行。 |
| E23 member09:72–80 | 配置字段改为role-specific definition/binding/basis，保profiles/protected endpoints/transport/Credential/purpose/scope/Digest；不能泛化成缺binding也可runtime。 |
| E24 member09:99–104 | B08 Provider Lifecycle写两不交role；non-recycled identity固定role、改role须新identity；各自current与原governed rule。 |
| E25 member09:106–112 | inert definition-bound basis有definition/projection/profiles/scope/解释配置；无binding/activation/instance依赖，不能active或单独支持activation；binding发行前核basis当前。 |
| E26 member09:114–131 | runtime绑定已发行binding及其exact basis/definition，全内容/scope一致；仅runtime可收既有四outcome，在既有install/external integration/BP03前置下。明确creation order，无future cycle；superseded/withdrawn/mismatch/unknown阻新下游，变解释需新exact refs/decisions；B15独占Lease/fence/effect。 |
| E27 member09:133–143 | 完整P1–P7的第二规范出现，路由B08及B07/B09/B15，保配置active≠activation/dispatchability/final authorization。 |
| E28 member10:23–33 | B19 Witness Scenario Authority唯一issuer/coverage design，精确version+Digest选择，无own-current/replacement/revocation/availability disposition；两个版本可并存，alias/新publication/成功run不替换。 |
| E29 member10:35–49 | logical Scenario authority+identity是key，version/Digest不分writer；永久version-content claim，fact/claim/issuance-idempotency/publication及适用expected-audit同注册；同payload历史重放，变payload冲突；recover保全部claim/obligation，空库不fresh。 |
| E30 member10:51–61 | profile要求时设计validity window/governed time须在execution前绑定；新assessment/execution/repetition/下游proof消费均核window和原current/policy，unknown/expired不positive，不将Kernel required改N/A；issuer不能原位延长或覆盖其他owner限制。 |
| E31 member10:63–72 | 原issuer/namespace认证、合法取得、native完整成员/closure、applicability/current独立验证；header/self-signature/Blueprint接受/仓库审查不授信；Contract须先编码验证关系，受保护服务实现仍属App，不以未部署免规范。 |
| E32 member10:74–86 | bytes/refs/metadata均ordinary data：exact actor/lineage/source-cut/action/purpose/representation/destination/environment，原classification/privacy/lifecycle/export/content-safety、当前DHD/final OAD及原披露逐边界核；无service/metadata特权。A/B只取OAD/control，不释放Scenario或借OAD自身Handling。循环未准入源不能自举。 |
| E33 member10:88–99 | lawful历史read≠新semantic use；保过去Scenario/input/time/outcome，不自动取消/恢复in-flight；late observation/stop/cleanup/recovery按原domain/Scenario stop规则，缓存/replay不refresh，read/register/applicability不授test/resource/verdict/Gate/生产。 |
| E34 member10:101–125 S1–S20 | 所有20场景路由B19/B20及B03/B13/原source/time/Execution/Resource consumer；无own-revoke能力，若产品确需则先新accepted Blueprint，不用Contract自补。 |
| E35 member10全新增段的保留依赖 | 旧Applicability/coverage、两个真实独立实现、逐branch verdict、Evidence/Gate/current/零public target与freeze义务全部保留；S19不豁免Kernel，S20禁止等未来execution/result/cleanup才准design/read。 |
| E36 DECISIONS五完整R2 | 五旧payload逐字保留（自身identity除外），新allocation分别等同上述member段；全部旧Context、Provider三Ref/F4、finite approval/reduction-only、Module/Skill生命周期、Witness独立性仍必需，不能用新增case替代原case。 |
| E37 README规范metadata/接受协议及noncanonical helper/record | B00/C1完整15/60和独立tuple、B19/C5后续完整输入验收；保持c14n/接受协议，生命周期中性candidate内容不独自构成accepted；实际record/tuple单独消费，无来源或Gate提升。 |

## 新增49场景的精确后继分派

以下直接引用上述规范表的case identity；M/P/A/S不是新Contract closed enum。
全部状态 **not_executed**，这里只登记原expected result及责任，不声称有机器测试。
原父/旧场景仍另保；同一P表在两个member和两个R2出现，只计同一七要求。

| 原规范case | 后继consumer与必须保持的结果 | 状态 |
|---|---|---|
| M1 | B06一份有界record提交/发布，原source/privacy不变 | not_executed |
| M2 | B06同payload重试原record/cut及publication，不生新permission | not_executed |
| M3 | B06变payload/stale/竞争最多一target successor | not_executed |
| M4 | B06 merge仅target/disposition，不跨源写 | not_executed |
| M5 | B04/B05/B06拒search/vector替record/cut/provenance | not_executed |
| M6 | B03/B13/B06复用遇revocation/unknown阻新读/选择 | not_executed |
| M7 | B01/B06合法跨产品import新identity/provenance，不reparent | not_executed |
| P1 | B08各自发行，source issuer/Lineage保自身事实 | not_executed |
| P2 | B08不从claim/Digest/Adapter取得source trust/current | not_executed |
| P3 | B08 basis→binding→runtime顺序，保exact Ref不授activation | not_executed |
| P4 | B08拒future依赖cycle/原位role变更/私有对象替Ref | not_executed |
| P5 | B08拒inert basis收active runtime决定 | not_executed |
| P6 | B07/B08/B09原basis/source/binding受限或unknown阻新use，保历史/reconciliation | not_executed |
| P7 | B03/B08/B09/B15拒binding/config-active替授权/Lease/formal | not_executed |
| A1 | B03同allocation最后额度竞争最多一个reservation | not_executed |
| A2 | B03同reservation/OAD/payload重放不双reserve/consume | not_executed |
| A3 | B03同request/OAD身份换grant/actor/operation等冲突，不另路由 | not_executed |
| A4 | B03 authorized finite OAD/use全成员同commit | not_executed |
| A5 | B03 precommit任一prepare后crash无partial授权/use | not_executed |
| A6 | B03/B16 postcommit丢reply/publication重放，use仍consumed | not_executed |
| A7 | B03 denied/unresolved后合法release只还capacity不还grant权 | not_executed |
| A8 | B03 release/consume序列竞争，consumed永不release | not_executed |
| A9 | B04/B09/B15 dispatch失败/timeout/cancel/unknown不undo use | not_executed |
| A10 | B03及原source无revocation ordering证明不commit authorized/use | not_executed |
| A11 | B03 restore/新allocation缺continuity不得reset use | not_executed |
| A12 | B03换grant/新request不绕grant bound/已消费reservation | not_executed |
| A13 | B03无finite approval仍同OAD key/idempotency，不造reservation | not_executed |
| A14 | B03拒WorkOrder grant key/Approval-Control/shared host/Audit代use authority | not_executed |
| A15 | 原治理/Approval-Control/B03仅grant已绑定allocation可初始化，两空库不双用 | not_executed |
| S1 | B19精确注册fact/claim/idempotency/publication，无head/执行权 | not_executed |
| S2 | B19/B20两个exact版本各满足独立条件可并存 | not_executed |
| S3 | B19拒revision大小/path/latest别名替expected Ref | not_executed |
| S4 | B19同version身份不同Digest冲突 | not_executed |
| S5 | B19拒Digest/revision加入路由绕logical key | not_executed |
| S6 | B19重试仅历史，变payload拒，均不refresh permission | not_executed |
| S7 | B19/B16恢复原claim/request/publication，无fresh authority | not_executed |
| S8 | B19合法读/有效window/完整current只准bounded selection，不授Gate/runtime | not_executed |
| S9 | B19/B20 expired阻新positive，不将required Kernel免除 | not_executed |
| S10 | B19及原time/current源unknown保持unresolved | not_executed |
| S11 | B03/B13/B19原Handling/OAD/source/policy失效独立停披露/use | not_executed |
| S12 | B03/B13/B19旧/expired历史comparison只按独立历史读条件，不新semantic use | not_executed |
| S13 | B03/B13拒Scenario Ref/metadata/service actor内部读豁免 | not_executed |
| S14 | B03/B13/B19 A/B成功仅披露OAD，Scenario仍自己ordinary链 | not_executed |
| S15 | B19不以typed Ref/header/self-signature/接受tuple/审查作source认证 | not_executed |
| S16 | B04/B15/B19保历史，in-flight/late按原stop/cleanup，不自动取消/restore | not_executed |
| S17 | B03/B13/B19新Scenario/window不复活独立受限source/grant | not_executed |
| S18 | B19不发own-current/revoke；需此控制先新Blueprint | not_executed |
| S19 | B19/B20零target/Scenario expired不造target、不免Kernel | not_executed |
| S20 | B19/B04/B15拒design/read等待未来execution/result/cleanup的phase cycle | not_executed |

## 原父义务、现有实现与当前剩余

原32 CSV及后继有限处置仍按原锚点/范围保留，不能改行号/输入名或旧pass
冒充新证明。当前C1还保A8/B21、六Tier/四Kernel、零public target及90日且
全consumer迁完取较晚的支持政策；110素材55/46/7/2及唯一主目标不变。

- Memory：原member02/06父、Context/Memory组件/CT65等仅按实际子覆盖复用。
  E03–E08解决原六维/writer的架构缺口；新record/cut原事务、独立原source/
  lawful current验证与actual consumer尚须C2/C3。Context旧current不可直接
  当Memory共槽；语义属于同writer不证明真实durability/并发。
- Provider：原member03/09、[生命周期素材](PROVIDER_LIFECYCLE.md)及原父全部保留。
  E09–E13/E23–E27明定三fact writer及解环；旧配置载荷含binding的模型不能
  原位变basis，旧Fixture/Provider安装资格不证明新source。后继C3定义两role
  精确Ref及验证关系；external source/Lineage mapping/current另核。
- Approval：原[11父处置](R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md)及
  [Core 528父](R34_AUTHORIZATION_CORE_DISPOSITION.md)的use缺口需按E14–E22迁移。
  原Grant WorkOrder key、本地OAD/own-cut机制保原有限范围，不借来满足共同
  allocation key。原Credential/source/current及全部finite/reduction-only义务保留。
- Scenario：原[设计处置](WITNESS_DESIGN_DISPOSITION.md)、CT281/282内容组件及
  Witness/Evaluation/Gate父保留。E28–E35决定自身source含义，未授新trust root。
  原CT46 head/revoke不能消费为本profile；C3要完整编码exact issuer/claim/
  内容/合法读/window/time/原current/phase关系，不只添加reported Boolean。
- [CT309](../CT309_R34_EXECUTION_DISPOSITION.md)297原父尚未实体处置。恢复前按
  r36比较其82主source及本片Memory/OAD传递边，保另808原BP01父和全部执行
  矩阵；不以来源文字相同、同owner或本片37组数代全域closure。

下一片先按原父及本页新增源形成明确C2迁移/缺项责任，再实现所需C3规范边；
真实服务未部署不免已明规范的编码，也不能用本地合成事实冒充真实source。
完整C2/C3仍in_progress；独立信任、真实source/current/合法读、物理原子性/
continuity、OS/kernel/资源硬界、运行及平台Gate前置未闭，安装与执行关闭。
