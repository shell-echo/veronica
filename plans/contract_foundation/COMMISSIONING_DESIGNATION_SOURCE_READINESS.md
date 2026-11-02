# Commissioning authority 原 designation 的单来源准入前置

[CT219计划](../CT219_COMMISSIONING_DESIGNATION_SOURCE_READINESS.md)限定本核定。
唯一架构输入仍为[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)及
[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)；原文为
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
的Independent commissioning input、One claim和Retry章节，及同包完整BP03-001-R6。
[CT215追溯](R34_INITIAL_INSTALLATION_TRACE.md)只是导航，不替原source。

## 选定来源与当前结论

本片只选**部署组织独立指定commissioning authority的原designation来源**。
原职责是部署组织的独立designation；具体组织、source实例、记录/材料及
合法读取路径尚未供给，不能把repository owner、安装操作者或provider管理员
代入。后继commissioning authority发行精确mandate，material/current/disclosure
仍各归其原owner；不因本片核定产生一个汇总事实owner或新Kernel类型。

目前状态：`blocked / original-designation-inputs-missing`。可交付的是准入前置
核定，不能报告source authenticated/current/admitted。本结论限仓库声明的
资料与入口：没有可消费原designation实例、独立信任/验证材料、合法read
准入或当界current/revocation供给；项目外是否已有它们未知。未查看忽略的
旧实验秘密、私人凭据、其它项目或未知后台，也未启动服务去探测来源。

| 已核入口 | 实际能力与不能替代的内容 |
|---|---|
| [mandate/双seed组件](../../spec/contract/source_inputs/commissioning_mandate/README.md)及其测试fixtures | issuer.designation/principal/verifier、source/material/revocation_refs均为声明；只比typed bytes/独立预期，不获取或认证原designation；测试使用fixture.external |
| [mandate.compare](../../spec/contract/source_inputs/commissioning_mandate/mandate.py)与[bp03_seed.compare_writers](../../spec/contract/source_inputs/commissioning_mandate/bp03_seed.py) | 同字节/窗口匹配仍六未证，bool转换报错；没有source认证、current服务或授权成功分支 |
| [临时认证探针](../../tools/auth_probe/service_account_probe.py)与[说明](../../tools/auth_probe/README.md) | 自建合成loopback realm/client的token/introspection机制；不是部署组织原designation、其current或合法commissioning read，本片不运行它 |
| [r31 mapping](../../spec/contract/source_inputs/service_account_mapping/README.md)与[BP03 local OAD](../../spec/contract/source_inputs/oad_local_disposition/README.md) | 原本地受供根/身份映射/处置知识机制，不产生本来源的外部委任或首次独立根；不据SQLite/PID/自洽journal推合法供给 |
| tracked commissioning/config/provider路径盘点 | 未见该原source producer、真实材料连接或生产caller；目录名/路径/环境变量不是原owner选择或法律委任 |

## 证明链、缺失项与消费边界

以下是**同一个来源的输入核查**，不是新协议、Evidence schema或机器准入表；
不预先指定尚未选定的外部组织、服务、密钥、字段格式、版本或拓扑。每行
当前均未由原可消费材料证明，不能由fixture或文件存在补齐。

| 需要核实的输入/关系 | 原责任及合法供给要求 | 当前缺口与直接consumer |
|---|---|---|
| 原部署组织及designation的成立依据 | 原组织在初始化请求之前独立指定commissioning authority，保护在新Lineage/BP03/请求之外 | 缺原组织和designation；两owner不能从issuer.authority字符串自认合法 |
| 精确source实例和原内容 | 由该原source提供可核的精确内容/版本/完整性与来源，不从被求响应选择根 | 缺实例及原内容；issuer.designation只是Ref声明，不是producer读取 |
| commissioning authority与委任范围 | 原designation指明哪一外部authority以何范围发行委任；精确mandate继续绑定installation/allocation/environment、两owner、actor/policy等全部维度 | 缺designation与后继mandate的原关系；本来源不代发行后继mandate |
| designation/material的独立选择 | 对应原authority/material owner提供独立可信验证材料与适用关系；在消费请求前选定 | 缺材料与选择来源；自选key/JWKS/请求内证书或matching Digest不能供根 |
| reader身份及source认证 | 外部原路径先认证合法读取者及真实source/material；commissioning principal不是新OperationActorRef分支 | 缺真实主体/认证路径；不要求从尚未建立的Veronica身份/OAD递归证明首次read |
| 允许的读取/披露 | 原disclosure owner允许精确reader、source、动作、范围、表示、目的与环境，保实际privacy/lifecycle/Handling等限制 | 缺read准入/限制来源；身份或内部服务标签不授read，也不能借未来BP03 policy |
| designation自身当前有效性 | 原owner供当前有效/撤销/限制/替换知识，明确覆盖和缺口；旧签名字节不是现在有效 | 缺独立current/revocation及适用cut；两owner不得以token-active或caller时间填充 |
| 验证材料的当前可用性 | 原material/current责任分别证明当前资格/撤销/轮换关系，不能由旧key验证通过代证 | 缺该独立供给；材料新版本不能自授替换/恢复权 |
| 精确适用绑定 | 原来源与其委任关系对应所选authority、mandate及实际installation/state allocation/环境/owner/actor/payload等，不漏维度或跨安装借用 | 缺原适用性证明；已有完整内容比较只拦声明错绑，不补原authority |
| 获取时点与当界顺序 | 原source读只给其cut知识；Lineage/BP03在实际read/write/handoff各自独立重验当前原输入 | 缺可用服务及实际顺序；一次read不构成跨owner事务、lease或未来不撤销保证 |
| 历史、限制与恢复关系 | 原组织/authority的合法当前路径治理撤销、轮换及恢复，不让新材料授权自己 | 缺原生命周期/恢复路径；不以恢复本地store或新的空目录重开designation/初始化 |
| 同一原输入的各自消费 | Lineage和BP03分别消费同一精确mandate/原材料，保自己的reader/当前资格及named substep边界 | 缺真实owner caller与admission；一方读/签名/cut/receipt不能替另一方完成 |

r34允许在尚无Veronica actor/governance事实时走独立外部commissioning profile，
没有豁免原委任、合法披露或当前性；不能误套r33原供给route而要求先有未来
目标OAD，也不能用这一区别推导零信任genesis。原designation不是mandate本身，
指定authority也不等于该authority已合法发行某一精确当前mandate。

## 成熟机制比较与Adapter边界

以下只是非权威技术参考，无实现/库/协议选型或新依赖引入。

| 方式 | 可以复用的机制 | 本来源仍需独立供给 |
|---|---|---|
| [JWS RFC7515及key trust](https://www.rfc-editor.org/rfc/rfc7515.html#appendix-D) | 已经合法选定材料下的签名/MAC完整性与校验；其key trust仍由应用选择 | 原部署组织designation、独立材料来源/当前性与合法范围；验签不能自举这些关系 |
| [OAuth introspection RFC7662](https://www.rfc-editor.org/rfc/rfc7662.html#section-2.2)及[缓存限制](https://www.rfc-editor.org/rfc/rfc7662.html#section-4) | 对所选授权服务的token状态读取；缓存可能丢失撤销新知识 | token的active不能单独证明该组织的designation或两owner当界原材料current；旧loopback实验不充当原服务 |
| [SPIFFE/SVID](https://spiffe.io/docs/latest/spiffe-about/overview/) | 工作负载身份及相互认证机制，可在合法选定的实际source路径上复用 | deployment designation及其领域委任/披露/current关系仍由原owner提供，SVID不是Veronica权限 |
| 自建trust旗标、默认根或先发行本地designation | 不能解决原供给缺口，还复制通用机制/制造循环 | 不采用，不新增reported-trusted类型、空provider或自签“根” |

机制能力来自上述原技术资料；“不能替代本来源”的判断依r34。后继若原组织
已经选择成熟provider/签名/受保护交付路径，先消费其合法原材料，再按独立
切片锁实现版本、许可证/来源/安全/升级与退出、Adapter边界及实际失败场景。
本片不把provider私有对象/证书/令牌转换为Kernel事实或公共兼容承诺。

## 必须保留的正常、边界与失败预期

- 即使内容、namespace和seed Digest完全匹配且caller自供同预期，原来源/
  current未证明时仍未证；当前内容比较值不能truthy授权。
- 即使token-active、验签或工作负载认证成功，没有原designation及合法read/
  current关系也不能授权；不是要求每个实现必须同时使用三种机制。
- 原designation缺失、来源不可解析、reader不合法、披露受限或current服务
  不可用时停止依赖它的新消费；不以缓存、历史receipt或provider-admin兜底。
- 跨组织/authority/installation/owner、材料错配、撤销/过期/替换、覆盖不全或
  不能证明当界顺序时不产生授权，不抹除已提交历史。
- 请求自带材料、未来Lineage/BP03目标、所求响应或新材料补自身原依据时，
  不能成立独立来源；不得递归要求尚不存在的目标普通OAD。
- 将来本单来源所有项得到真实材料证明，也只关闭这一前置；完整mandate/
  claim/两个owner admission与本地提交/closure/handoff/Audit仍须各自核验。

这些是原规则下的验收预期，不是本片已执行真实来源/撤销/故障实验的报告。

## 恢复条件与当前交付

真实接入前，需在可读位置取得：原部署组织及精确designation资料；对应
commissioning authority/mandate关系；独立source/material选择与合法reader/
披露路径；designation和验证材料各自的current/撤销/轮换及实际边界约束。
只交付非秘密标识、资料位置和合法获取说明；不把私钥、密码、token或旧实验
secret写入仓库/审查记录。资料格式由真实原供给确定，本页不发明权威记录。

材料到达后先更新独立计划、核原身份/合法供给/current并比较适用成熟Adapter；
不能直接接入seed writer。不能取得时保留blocked，不靠另一个自报“可信”
对象或重复typed wrapper推进。当前[既有双seed边界](BP03_INITIAL_SEED_INPUT.md)
只实现声明关系；claim/owner写入/closure/handoff/全域C2/U2/C3–C7/Gate/Application
仍开放，原32CSV/机器/C1/CT215/上游不变。核定accepted只表示本有限资料交付。
