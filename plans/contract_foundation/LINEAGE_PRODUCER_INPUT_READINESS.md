# 单一 Lineage service-principal producer：原输入与合法路径核定

[CT210独立计划](../CT210_SINGLE_LINEAGE_PRODUCER_READINESS.md)限定本片。当前交付是
Repository输入核定，真实接入状态为**blocked / original-lineage-inputs-missing**。
本页不是来源证明、Contract/Schema、原权限记录、平台Gate或新root/actor定义。

## 所选原producer与依据

唯一所选producer责任边界是 **Lineage Authority**：一个既有ClientApplication
上下文中，一个既有ClientApplicationServicePrincipal的canonical身份、namespace/
parent/product lineage、适用原mapping及current。已选的是原职责和现有actor
分支；具体原source实例、主体、服务、验证材料和原治理路径尚未核定，本文
不创建任何实例/UUID/Ref，不把SQLite连接、私有context或Git身份选作原issuer。

架构只取[C1完整accepted r33](BLUEPRINT_INPUT_SCOPE.md)及[独立接受预期](R33_BLUEPRINT_ACCEPTANCE.md)。
[member00](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/00_ARCHITECTURE_BASELINE.md#lineage-scope-and-actor-foundation)
固定现有actor/lineage与身份非授权；canonical tuple遵守同文身份规则。
[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#logical-context-and-fact-authority-matrix)
分配Lineage事实writer及本地原子发布，BP03与Audit各保自己的事实。
[member04原供给节](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#original-provisioning-producers-and-bounded-first-trust-ordering)
要求既有独立根、原producer/合法输入、精确操作授权和当前性；
[member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/11_ARCHITECTURE_ACCEPTANCE.md#original-provisioning-boundary-acceptance-obligations)
区分fixture假设、真实来源和后继成熟度。完整有效BP03-001-R5及完整包优先于
这些摘要；[CT209三表](R33_ORIGINAL_PROVISIONING_TRACE.md)只供原文反查。

选择理由：Lineage是所选actor的直接原producer，已有单mapping局部组件可核
实际边界。BP03 target trust/read-policy producer仍要先消费这个独立actor；
“任意原source owner”则尚未选具体type/实例。扩大到全部producer或先建一个
新统一root并不能补此输入。r33已分配该职责，不需为本次核查另建Blueprint
候选或新身份；从零发行原identity/governance root仍在此有限profile之外。

## 当前实际入口与核查范围

| 已读入口 | 实际可证明的范围 | 不能提供的输入 |
|---|---|---|
| [MappingStorage/MappingStore](../../spec/contract/source_inputs/service_account_mapping/local.py) | caller选择SQLite连接；根内context分配/打开、局部幂等/限制/current、精确预期Binding/根引用及PID生命周期 | 不发行canonical身份/namespace，不认证所选根/actor，不证明原mapping合法性或原治理授权 |
| [私有schema](../../spec/contract/source_inputs/service_account_mapping/local.schema.json)与[source lock](../../spec/contract/source_inputs/service_account_mapping/source_binding.json) | r31内部codec的BusinessApplication投影/ClientApplication/service-principal三tuple及外部selector；record/restrict最多两事件 | namespace literals/selector不是原注册事实，schema/锁不认证运行中Lineage；不是当前r33完整实现 |
| [launcher](../../spec/contract/source_inputs/service_account_mapping/run.py)与[调用方](../../spec/contract/source_inputs/service_account_mapping/tests/test_mapping.py) | launcher只执行离线suite；已查候选/工具Python中的MappingStorage构造仅在其测试，current读取只有local方法与测试 | 无可接入的真实producer调用/consumer，未见由原owner供给的根、材料或原current获取路径 |
| [旧Lineage snapshot](../../spec/contract/candidates/lineage_v1/ENCODING.md#context-inputs) | r26 fixture声明authenticated_actors/governed_services等，有限结构/角色检查 | 不是真实Lineage认证、原mapping发行/current；不能直接重标r33 |
| [临时provider探针](../../tools/auth_probe/service_account_probe.py)与[旧实测边界](SERVICE_ACCOUNT_AUTHENTICATION.md) | 临时loopback realm、合成外部subject、token/introspection/过期机制；原运行已按旧范围清理 | 不供canonical身份、Lineage原根/映射/current或领域治理许可；此片不重启服务、不取旧临时材料作新根 |

本次只核当前仓库，文件名盘点排除Git、旧`.checks`、依赖制品/venv/cache；
不读取秘密值。配置候选仅见旧T7配置来源metadata和旧Lineage fixture，相关
VERONICA/KEYCLOAK/LINEAGE/OIDC前缀环境键未见配置；未找到所选producer可依赖
原材料。文件名/键名盘点不是全仓语义证明；同时按上述明确入口和现有来源
说明反查。旧T7 metadata、fixture、工具包、旧loopback日志不作为原材料供给。
owner已委托自行处理，未提供新资料位置。项目外是否存在部署/原材料保持
unknown，未探测未知后台、私人凭据或其它项目，不能报告为全局不存在。

真实来源可以是原owner内合法组件或受控服务，本页不强制网络endpoint、TLS
拓扑、Root ID或物理数据库形式。当前无已证明合法的进程内原producer路径，
也无已供给的跨进程路径；本地对象引用/路径/PID同样不提供来源认证。

## 单producer输入与恢复判据

L编号仅为本页核查导航，非新wire字段/closed enum/Gate checklist。每个原输入
保各自writer；“未提供”只指上述可读范围。下游条件行不被提升为所有Lineage
读取的无条件前置；unknown不自动作N/A，也不能从缺材料推出新的权限。

| 输入 | 原来源与适用边界 | 当前可读材料及缺口 | 恢复时须能独立核什么 | CT209叶导航 |
|---|---|---|---|---|
| L01 原producer实例/先存来源 | Lineage原source owner及原identity/authentication authority；使用任何真实来源前 | 只有组件类/工具/测试连接，原实例与其独立信任供给未提供 | 所选原owner、精确source/范围、既有根与其合法供给；不能由响应/新target自行选owner或根 | O004/O011/O032/O080/O085 |
| L02 既有canonical身份 | Lineage；本片只选既有service-principal分支 | 私有schema/test有三tuple，实际原身份/namespace注册未提供 | 已发行、非回收的精确identity tuple及适用revision；外部subject/client/证书名不作identity | O004/O005/O029–O033 |
| L03 parent/product lineage | Lineage；验证原身份/mapping及其consumer context | 测试供给BA投影/ClientApplication/SP，实际parent/产品归属未提供 | 一个精确ClientApplication及其原parent/product lineage，同selector跨产品不合并，不补Tenant/Principal权 | O006/O007/O034/O096 |
| L04 原mapping内容与范围 | Lineage作为本mapping事实owner；读取/消费其原内容 | record仅保存另行给定Binding，实际映射原件/不可变Ref-revision-content关联未提供 | 原mapping身份、绑定内容与适用scope可核；source_digest/selector匹配不认证原件或赋权 | O008/O011–O014/O045–O048/O188/O189 |
| L05 合法credential验证路径 | 原credential issuer/verifier及Lineage认证边界，各保原事实；所选认证方式适用时 | 只有合成provider机制，无真实issuer/verifier/查询授权和受保护交付材料 | 原验证来源/预选配置、用途/受众/主体及失效边界，已验证外部身份到canonical映射独立成立 | O031/O032/O094/O095 |
| L06 producer来源/material归属 | Lineage作为本source原owner与相应原验证材料authority；接受原source输入时 | 无该实例的独立验证材料/合法供给，锁摘要只验候选文件 | 原source/namespace/scope与材料归属、origin/integrity及合法供给，不能从key占有、同一未准入响应或受控路径推trust | O011/O014/O045–O048/O080 |
| L07 Lineage原发行/管理合法路径 | Lineage原authority边界及其合法原治理输入；证明原事实合法性/实际执行管理操作时 | 局部apply无actor/许可参数，假设caller有权；实际原发行/限制授权和适用规则未提供 | 既有发行/管理路径的原合法依据及本操作资格；sole writer不等于许可，本页不指定新授权API或无条件BP03 OAD | O008/O054/O080/O081/O097 |
| L08 identity/mapping current | Lineage；准备/消费及适用实际边界 | 局部事务只能核本日志record/restrict，原identity/mapping有效期/撤销/current来源未提供 | 精确原identity/mapping当前有效性、撤销/冲突/unknown处理及实际比较时序，不用token active/旧cut/缓存年龄替代 | O009/O110/O116 |
| L09 source/material current | 本Lineage source/material各自原owner；认证与适用消费边界 | 本地root引用/PID/旧校验无材料期限、撤销或轮换current证明 | source validity、material validity及各自revocation独立核；旧材料能验历史不证明当前非撤销 | O015/O016/O049–O052/O112/O113/O116 |
| L10 原输入合法读取/披露 | Lineage及该读取实际适用原规则/输入owner；原输入获取时 | current API仅内部，LocalMatch状态若公开会泄露存在性；真实reader/原准入/允许表示路径未提供 | 原owner为该精确请求提供合法获取路径，核适用原限制；不把有限OAD A/B扩大为identity目录/初次注册，也不静默豁免或新增第二OAD | O017/O018/O053/O054/O097 |
| L11 实际consumer绑定/时序 | Lineage原事实与原consumer分别；只有合法输入到齐才进入原边界 | read_current只返回LocalMatch(disposition,cut_digest)，没有actor或governance proof；无实际consumer | 具体请求/原context/独立预期及原current来源，返回原事实与证明的合法边界明确；local-binding-match不得cast为authenticated/authorized | O008/O009/O096/O110/O116 |
| L12 下游target供给授权 | BP03；仅后继准备/提交目标trust/read-policy时，不是所有Lineage原读取的前置 | 实际actor/原治理/current policy未提供，MappingStore不发行此许可 | exact actor/operation/target的既有当前原授权独立于新target；required own OAD在BP03原本地路径核，不先经待建A/B，不免适用grant/approval/Handling/披露 | O039–O044/O098–O101/O111/O114/O115/O190 |
| L13 原本地提交与跨边界义务 | Lineage只写自身；Audit Append Authority保原AuditRecord，BP03保自己的状态；各治理变更适用时 | 局部组件只有未发送intent，没有真实发行/发布/Audit/外部收敛consumer | 按该原操作适用边界核唯一writer/比较/幂等/发布及audit义务；不合并Lineage/BP03/Audit事务，历史回执不代current，也不凭本页新增读取前置 | O004–O010；member01 Lineage/Audit原矩阵 |

本表对应CT209的OP33-O编号，只导航本片依赖，不是190叶或全部C2的退出声明。
L07与L12不可合并：本片选Lineage原producer，没有把其原发行治理移交BP03。
r33的BP03原供给操作授权不能反过来创造所缺的Lineage身份/根；Lineage已认证
actor也不自动具有BP03写许可。若原Lineage认证流程在既有根下内部解析mapping，
应按其原合法规则核定，不由本页发internal-service豁免或强制经未来target读取。

至少四类current独立：credential状态、Lineage identity/mapping状态、source/
verification-material状态、BP03 target治理状态。局部SQLite current是已选私有
日志观察，不合并这四类，实际consumer边界仍须按原适用规则重验。A的封闭
控制读集只涉及已有精确reader/control对象，不授初次身份发现；B仍需自身
完整Handling/原predicate/own cut，无第二OAD。此处不复制或改写原A/B规则。

## 已有机制、选择与实施断点

| 路线 | 可复用与本片决定 |
|---|---|
| 原MappingStore/SQLite | 继续复用局部约束/current/隔离/显式根纪律；没有实际原source输入，不迁r31锁或把其返回值包装成新的positive actor |
| 已验证外部service-account机制 | 原工具锁为Keycloak 26.8.1；旧临时运行只证其既定范围。当前不新选/升级/部署provider，不从该工具锁推出正式source/服务准入 |
| 取得原合法输入后复用成熟认证/传输框架 | 是可恢复真实接入的方向；原issuer/owner/current/合法读取仍独立供给。协议/SDK/实现分别锁，具体配置、依赖安全/许可证和运维退出另在实施片核定 |
| 直接填fixture/自签材料或新增reported helper | 无法提供上述独立原输入，不作为真实来源；本片没有生成这种替代物 |

只作机制范围参考：[RFC6749 §4.4](https://www.rfc-editor.org/rfc/rfc6749#section-4.4)
描述client-credentials取得token的条件，[Keycloak服务账户说明](https://www.keycloak.org/docs/latest/server_admin/index.html#_service_accounts)
描述产品内service account获取token；[RFC7662 §2.2](https://www.rfc-editor.org/rfc/rfc7662#section-2.2)
的active表示所查询token的状态。本页据r33作工程判断：这些机制不自带Veronica
canonical映射、Lineage合法发行或BP03治理权。这些公开资料不是本项目架构
输入、依赖锁、安全资格或新选型，未据latest网页改变既有工具/实现版本。

实施断点在“已提供内部组件”与“独立可验证的原输入”之间，不是单个缺少的
字符串比较。本片没有可挂接的真实producer/consumer调用方，也没有原材料
可验证；增加总是unresolved的运行helper或新状态字段不会补此断点。已完成
的是精确选择/缺口/合法路径核定，**未完成的是真实Lineage producer接入**。

## 恢复后的有限验收与当前停止位置

只在原输入可独立核、实际reader/consumer和运行/清理边界明确后另立实施片。
正常路径须在原owner边界取得一个已存在且合法/当前的精确映射；它只提供
该Lineage事实，不自动发BP03 policy、初始化根或授权业务操作。未来需反证
provider-only身份、跨parent/产品/namespace、原认证成功但无适用治理许可、
source/material/current在准备后变化、旧root/旧cut/回执替current、同context
另一self-consistent root、目标A/B循环及未准入存在性披露。可反查CT209的
F03/F04/F05/F06/F07/F08/F09/F10/F14/F16和相应逐叶要求；本片未执行这些case。

缺原source实例/身份/认证/原治理/current/合法获取时，真实接入保持blocked，
不把unknown判N/A或改成positive。无需为当前核查发行新Blueprint或新身份；
若实际目标要求从empty authority set建first identity/governance root，则停止
本路线并另立原架构决策，不能把Repository owner委托当该领域授权。

核定文本/实际入口/独立r33接受消费/无Git检查及必要审查分别报告。C1四实质、
CT209四实质与29CSV、所有Blueprint/Contract/tools保持；旧局部52+52及旧provider
证据按未变范围复用，不重跑或改标成r33真实接入。核定accepted只指Repository
交付，不关闭真实来源、C2/U2/C3–C7、Contract Gate、Application或生产资格。
