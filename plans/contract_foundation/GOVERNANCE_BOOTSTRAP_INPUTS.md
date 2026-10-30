# 单一上下文独立治理供给：方向、缺口与恢复要求

本说明是 [CT187](../CT187_GOVERNANCE_BOOTSTRAP_INPUTS.md) 的 Repository 评估交付，
不是 Blueprint、Contract、身份发行、授权策略、平台 Gate 或部署配置。
**真实认证与正面治理供给接入仍 blocked；技术方向已由主会话按所有者委托决定。**

[CT198](SERVICE_ACCOUNT_AUTHENTICATION.md)已证明独立临时realm/client的原生认证/
受保护introspection机制，实例和临时导入已停止/删除；这不提供真实原主体/治理。
[CT199](SERVICE_ACCOUNT_MAPPING.md)已验证单映射owner内部当前cut，不把provider
active转成Lineage身份或治理权限。下表真实输入缺口仍有效；局部组件不是恢复准入。

[CT189](../CT189_PROVIDER_LIFECYCLE.md)独立验证短时 loopback/内存 provider 生命周期，
实际就绪因未知启动监听受阻，不配置 operator 凭据或发证；当前[运行/验收边界](PROVIDER_LIFECYCLE.md)不把厂商
自动 master/内部材料作为原身份或治理来源，真实供给仍受阻。

[CT188](../CT188_AUTH_PROBE_TOOLCHAIN.md)已恢复原 exact 工具制品，实际字节/归档/
许可与展开权限核验及执行前双审通过；两[有限版本诊断](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)
均退出 0、内容/模式不变、组为空，实际结果独立双审各 0/0/0。未启动 provider 或补原身份/治理/current，真实接入仍 blocked；
不从 publisher 报告/摘要/版本推导领域合法性，原工具与机器锁不迁移。

## 当前决定与事实边界

先核一个 ClientApplicationServicePrincipal 对应的既有 actor 分支，只考虑单一
ClientApplication 上下文；不引入新的 actor 分支或 wire discriminator，不隐含
Tenant/Principal 权限。首选 Keycloak 的 OAuth2 service-account/client-credentials
与受保护 introspection 路径作后继接入候选，保留 SPIFFE/SPIRE 作为 workload
attestation 备选。工具精确版本/静态核验由 CT188 管理；provider 服务、SDK/Adapter
及正式依赖准入尚未选定，未采用到 Veronica 正式机器输入；没有 realm/client、
领域主体、密钥或服务。

所有者要求自行决定技术方向，主会话据此承担选型和后继非生产验证规划；这
不使仓库/GitHub/聊天身份成为某个 OperationActorRef。工程委托与原 authority
所发行的身份、授权、当前状态是不同输入，不能互相推导。

| 已确认 | 本片可访问输入中的缺口 | 仍未知 |
|---|---|---|
| r31 接受三种 actor alternatives，所选分支无隐式 Tenant | 无可依赖的具体 BusinessApplication/ClientApplication/service principal、当前映射或授权上下文 | 项目外是否已有 provider/治理材料；未探测未知后台、私人凭据或其它项目 |
| BP03 治理 trust/read policy，Lineage 写 canonical identity/mapping | 无原 credential issuer/verifier、当前撤销来源、治理操作授权和首次根供给 | 工具候选/静态核验见 CT188；provider 服务/SDK 与跨边界运行尚未准入 |
| CT184–185 只登记另行发行的 Ref 并读内部当前 cut；CT186 只核已声明依赖结构 | 无真实 OAD producer、合法 A/B reader/disclosure/Handling 闭包 | 外部部署、保护级别、运维和 production 资格均未评估 |

上述“无”只指本片可访问并核对的项目材料中没有可依赖输入，不是全局不存在声明。

## 唯一架构与原职责

唯一架构输入仍为 [完整 accepted r31](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
及 C1 既有独立包外接受预期。完整 BP03-001-R3/BP03R2-001-R2 继续适用，不能由下列
摘要或外部框架反向改义。

- [member00 actor foundation](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/00_ARCHITECTURE_BASELINE.md#lineage-scope-and-actor-foundation)：身份/Scope 不授权限；所选 service principal 不能借 Tenant/Principal 身份。
- [member01 authority matrix](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#logical-context-and-fact-authority-matrix)：Lineage 写 identity/mapping，BP03 写 trust/read policy；共同 host 不合并事实 owner。
- [member04 independent trust](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-trust-and-reader-admission)：first trust、mapping、policy、rotation/revocation 由既有独立认证且获授权的 actor 在原 authority 边界供给；old root 验历史不证当前非撤销。
- [member06 bounded read](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md#bounded-oad-source-read-handling-boundary)：A/B 的独立准入、原 source/Handling 闭包和实际披露重验保留；A 无另一 DHD/OAD，B 无第二 OAD。

Lineage 认证 A/B 的 reader 是明确规则；治理 provisioner 的具体原 credential
verifier 和治理授权路径仍须核定，不能把 reader 规则扩成“所有 provisioner 都由
Lineage 认证”。外部 issuer 的凭证经验证后，还需独立 canonical identity/current
mapping 和治理操作授权；证书/令牌/private framework role 不是 Veronica 平台事实。

现有 [Lineage 编码](../../spec/contract/candidates/lineage_v1/ENCODING.md#context-inputs)
明确 authenticated_actors/governed_services 是 fixture 输入；[Authorization 说明](../../spec/contract/candidates/authorization_v1/README.md)
为旧 r27 离线合成 oracle。二者不提供 r31 的真实 credential verifier、治理授权
或 current provider。旧 source-binding 锁和七项 UNPROVEN 保持，不以新比较迁移。

## 成熟候选与自定义方案比较

以下只归纳于 2026-10-29 核对的公开官方文档；外部技术资料非 Veronica 架构权威，
网页 latest 也不是依赖版本锁。比较本身不安装/执行；实际工具获取/诊断由
CT188 独立管理，未运行 provider 服务/协议或引入 SDK。

| 候选 | 可复用机制 | 本项目仍须独立供给／验证 | 处置与 Adapter 边界 |
|---|---|---|---|
| [Keycloak service accounts](https://www.keycloak.org/docs/latest/server_admin/index.html#_service_accounts)、[OAuth2 client credentials](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.4) | 已注册 confidential client 的凭证流程，避免自写认证服务器；service account 是外部实现概念 | issuer/realm/client 绑定、可信材料、精确用途/受众、当前凭证状态、独立 canonical 身份与治理授权；不能当 end-user ID Token 使用 | 首选后继候选；token/client/role 留在 Adapter 内，不把外部 client_id 或 admin role 直接当 Ref/Scope/平台权限 |
| [Keycloak introspection](https://www.keycloak.org/securing-apps/oidc-layers#_introspection_endpoint)、[RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html#section-2) | 受保护的 token 状态查询；协议要求端点受保护且查询者获准，缓存可能保留过时状态 | 原端点/信任根与查询授权独立配置；active 只涉及所查询 token，不能替 BP03 当前政策、trust epoch、原 owner 非撤销或披露准入 | 配合首选路径评估；禁用 unadmitted response 动态提供根/端点来授权自身；协议状态归一化不得升格为平台许可 |
| [SPIFFE/SPIRE](https://spiffe.io/docs/latest/spire-about/spire-concepts/)、[workload registration](https://spiffe.io/docs/latest/deploying/registering/) | 节点/workload attestation、SVID 与 registration/selectors，适于受治理 workload 身份 | 原 bootstrap bundle/trust domain、attestor、registration 与独立 canonical 映射/治理授权；新自签根本身不证明真实身份/权限 | 保留备选；SVID/SPIFFE ID 只作 Adapter 输入，不新增 actor 分支，不自动产生 Tenant 或 BP03 权利 |
| 自写 JWT/HMAC、私有信任文件与 SQLite current 表组合 | 可组合通用密码和存储原语，但需另行承担认证/轮换/撤销/错误处理与升级责任 | 同样不能生成缺失的原身份、治理授权和 current 来源；没有证明成熟候选在明确要求上不可用 | 不采用；无以新增自定义安全框架替代上游输入的理由。既有 SQLite 只继续其原内部日志职责 |

对适配边界的结论是本评估基于 r31 的工程判断，不是外部文档赋予的权限。
后继若切换候选或引入依赖，须先更新独立计划和具体版本/供应链准入；不执行
在线 discovery 后静默信任新 issuer，不使用未经治理的 public root 或测试钥匙自举。
受独立治理的自签材料并非一律被禁止，问题是它是否有原授权和当前性依据。

## 恢复所需输入与分工

以下是恢复要求，不是新 Schema、治理事务协议或事实 writer 分配。相应原 authority
供给领域事实；仓库所有者委托工程选择及运行范围，不由 Git 身份推导领域权限。

| 输入 | 原责任与必须可核内容 | 当前状态 |
|---|---|---|
| 一个既有主体及上下文 | Lineage canonical identity/mapping 的原来源：一个 BusinessApplication/ClientApplication 及其 service principal，当前有效性/同源 lineage；不得补 Tenant/Principal 或借同名外部主体合并 | 未具备，不编造实例/UUID/Ref |
| 原 credential 验证路径 | 在对应原 authority 边界确定 issuer/verifier、可信材料/端点、受众/用途、凭证交付保护和失效/撤销来源；独立于所求 OAD/response/未准入读 | 未具备；CT188 工具候选不代真实 issuer、凭证路径或治理授权 |
| 身份与认证分离 | 已验证外部主体到 canonical identity 的独立映射/当前依据；read 阶段另需 Lineage reader 认证，不把 provider role 当 Scope | 未具备，旧 fixture 不供真实性 |
| 治理操作授权 | 原 BP03 治理边界可检验的 actor/操作/目标上下文/材料/权限依据；认证或 realm 管理员身份本身不授权 first trust/rotation/recovery | 未具备；不自行规定必须另一 OAD 或用 A/B 读反向授权 |
| 首次及当前治理供给 | 既有独立授权的 first trust、精确 scope/lineage、verification material、source mapping、read-policy revision/epoch/current disposition 与 rotation/revocation 材料 | 未具备；不选择新 Grant key/per-Run head 或捏造 current 服务 |
| 原 source 合法供给 | 每个原 owner 的当前 mapping/disclosure/适用限制；真实 A/B 还须各自完整前置、Handling/原谓词与披露重验 | 未具备；first credential 集成也不关闭 A/B |
| 可验证非生产运行边界 | 自有 namespace/数据/端口/进程/凭据寿命与清理，明确环境；新服务或 fixture 只能证明其试验范围，不成为真实平台事实 | 待独立接入计划确定；本片不启动服务或接触共享后台 |
| 具体依赖与退出方案 | 精确 Keycloak/JDK/Adapter 或备选实现版本、来源/许可证/安全/升级/供应链与替换边界，框架私有值不进入平台事实 | CT188 工具静态核验/两版本诊断及实际结果双审通过；provider 服务/SDK 与正式依赖仍未准入 |

资料可由后继工程计划逐项生成/接入；其中涉及真实领域身份/授权的部分仍须有
相应原 authority 的可验证依据。隔离实验 realm 和新测试主体有助验证机制，但
不能冒称已接入真实原 Lineage/BP03 治理。不能仅为测试过关把这些前提写成常量。

## 后继验收与停止条件

未来仅在输入就绪后，先验证一条有真实组件行为、明确证据范围的“独立供给 →
credential 验证 → canonical identity/current → 治理操作授权 → 当前绑定读取”链路；
模拟 provider/fixture 的通过必须与真实非生产 provider 实测分别报告。

必须反证：错误 issuer/受众/主体或跨 lineage，已认证但未授权的治理写，过期/
撤销/未知当前性，旧 root 验历史却无当前 epoch，根/政策来自同一未准入读取，
rotation/recovery 自授权，错误 idempotency/payload，以及 reader/Handling/原披露
漂移和未授权回复的存在性泄漏。这些目前均未执行，不以本页文字当测试结果。

缺原身份/授权/当前材料、依赖未准入、scope 漂移、未知外部副作用或必要 finding
未闭，就停止受影响真实集成；只读评估和后继准入规划可继续。评估通过不自动
恢复实现，也不关闭 C2/U2/C3、正式 Contract/Gate/Application 或 production 资格。
