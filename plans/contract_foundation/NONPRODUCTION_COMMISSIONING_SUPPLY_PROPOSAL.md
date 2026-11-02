# 非生产 commissioning 原材料供给实施提案

[CT220计划](../CT220_NONPRODUCTION_COMMISSIONING_SUPPLY_PROPOSAL.md)限定本提案。
领域依据仅[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)与
[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，特别member04的独立commissioning
input、各owner当界重验及恢复边界；[原designation核定](COMMISSIONING_DESIGNATION_SOURCE_READINESS.md)
列明仍缺的原资料。外部产品/协议资料只供机制比较，不成为Veronica事实或
架构权威。没有新增Blueprint候选、Kernel类型、公共Port或已准入source。

## 当前决定与范围

选OpenBao KVv2为**下一步合成机制诊断的优先候选**，用于评估原组织的受保护
材料交付。若原组织已经有合法治理且满足要求的Vault/其它源，先核其真实
输入与退出条件，不为本提案自动迁移。没有实际部署组织、designation发行者、
commissioning authority、reader、server地址、mount/key、材料或current来源
被指定；用户工程推进授权未被改写成原委任。真实接入仍blocked。

本片仅形成可审阅实施方案与固定发布元数据引用，不安装/导入/执行OpenBao，
不生成root token/realm/key，不启动源服务或写任何真实组织配置。KV是材料
交付机制；原资料成立、合法披露及designation/material的current仍由各原owner
证明。未提供的证明不会被一个同源“trusted/current”字段替换。

## 候选机制与依赖边界

| 机制 | 适用能力及本片取舍 | 不由它补齐的原事实 |
|---|---|---|
| [OpenBao KVv2](https://openbao.org/docs/secrets/kv/kv-v2/) | 有版本数据、CAS与分别控制data/metadata读取，优先做有界机制诊断；复用存储/访问控制而非自造provider | org designation/原material合法性/当界current/独立连续性 |
| [已有Vault KVv2](https://developer.hashicorp.com/vault/docs/secrets/kv/kv-v2) | 同类版本化材料交付候选；若实际组织已治理该源，先核原实例/版本/授权及相应供应链 | 相同KV模型不等于相同authority，不能拿另一实例自洽数据换根 |
| [已锁Keycloak探针](../../tools/auth_probe/README.md) | 当前仅合成client-credential/introspection机制，可按实际组织原配置评估认证复用 | 既有实验没有本原designation、原材料版本/完整知识和合法current供给 |
| [JWS key trust](https://www.rfc-editor.org/rfc/rfc7515.html#appendix-D) / [SPIFFE身份](https://spiffe.io/docs/latest/spiffe-about/overview/) | 可按原组织已有合法选型复用内容完整性/工作负载认证；本片不另选suite、SDK或部署它们 | 持钥/认证不供原委任，旧真实性不等于现在合法有效 |
| 自制JSON trust服务或SQLite/JWS组合 | 不采用：原材料未备不是通用机制不满足，复制存储/鉴权还会引入自证根 | 没有原source时，新增wrapper/默认authority不会解决真实性 |

[固定release](https://github.com/openbao/openbao/releases/tag/v2.7.2)候选为OpenBao
**v2.7.2**，不是运行依赖锁；KV接口为v2，未来不预设SDK。仅针对本机后继
诊断引用`openbao_2.7.2_darwin_arm64.tar.gz`，发布API声明74,010,244 bytes、
`sha256:2b4fc131910f4b075b2e1c9a9de67c461489491a8f03fbdc73387294d67d9547`。
[发布API](https://api.github.com/repos/openbao/openbao/releases/tags/v2.7.2)、同release
的归档`.gpgsig`/`.sigstore.json`及`.sbom.json`是未来核验入口；不是本片已完成
下载、字节校验或签名者信任证明。SBOM发布摘要为
`sha256:444dfcfd06985085a86b2f280347a22faa6e440d2cd1bfc2cb521386f9a6d06b`。

[同tag主许可证](https://raw.githubusercontent.com/openbao/openbao/v2.7.2/LICENSE)为
MPL-2.0；发布说明含安全修复，不代表无漏洞或供应链已准入。未来下载/解包/
执行之前，须独立验证归档与签名来源/identity、SBOM/所有实际组件许可证和
来源、安全通告、升级/退出及工具隔离；原生平台不符也先重选，不复用此本机
候选冒充部署平台。本文不引入包、SDK、容器、服务或Application兼容承诺。

发布制品校验、source服务TLS/reader认证、原组织designation/material/current
是三个独立层次。可信发布签名不能认证某台server，server可认证也不能凭
其admin身份造org designation。Git只保存本提案和provenance，不供领域委任。

## 原角色与需落地的交付

这些是r34原责任的操作分工，不新增逻辑fact owner或要求固定人数；同一现实
主体兼任职责也不能省略各原关系。

| 原责任 | 需由真实供给落成的内容 | 候选KV角色/边界 |
|---|---|---|
| 部署组织 | 原designation成立依据、所指定authority及其范围、原source/合法reader/current路径 | 原记录由组织既有合法写路径交付；本提案不填写实际组织或发行记录 |
| commissioning authority | 与designation关系成立的精确当前mandate，覆盖r34全部安装/owner/actor/policy/claim等维度 | mandate与designation不同；存入provider不会使前者自行成立 |
| material/current/disclosure原owner | 独立材料与其当前资格、允许的读取/表示及实际适用限制 | 需要分别可核的原输入，不把provider metadata变成它们的事实 |
| 设施维护者 | 受保护源实例/transport、独立来源的连接/验证配置、连续性和实际恢复说明 | admin/root token用于设施不等于domain authority；不作为Veronica读取凭据 |
| commissioning reader | 源外先认证的合法主体、精确input/handoff所需read范围 | 仅已批准固定data/metadata路径的read，无list或写/删/undelete/sudo，不用通配目录发现 |
| Lineage/BP03及Audit | 各自当界原输入/准入、本地结果与原义务 | 源receipt、provider audit或一方完成不提交另一方事实，不代AuditRecord |

实际接入准备应交付四组**原资料位置和获取说明**，不建立新manifest或证据
schema：组织designation/精确mandate关系；source实例和独立transport/material
选择；合法reader与披露限制；designation及material各自current/撤销/轮换/
连续性路径及实际边界要求。实际命名、格式及protected内容由原供给确定，
未知项仍未指定；token、私钥、unseal材料不写进仓库或日志。

## 拟只读Adapter次序与停止点

1. 先核原组织资料及独立source/material选择，固定合法endpoint/peer验证、
   source/mount/key/表示/reader；不从被求mandate或响应中的URL、key id、token
   反选根。未具备则不发源请求。本文没有给出可直接连接的真实地址或凭据。
2. 原路径认证reader并核实际披露资格，包含敏感metadata/存在性信息。不能
   递归要求未来Lineage/BP03目标的普通OAD，亦不免除原owner的合法限制。
3. 若候选KV被合法选定，按固定metadata路径读取其head/版本状态，在准许范围
   内选择明确版本，再读对应data与版本metadata；不做LIST/枚举或任意locator
   解引用。API路径模型为`<mount>/metadata/<key>`和`<mount>/data/<key>?version=v`，
   依据[同tagclient源码](https://raw.githubusercontent.com/openbao/openbao/v2.7.2/api/kv_v2.go)，
   只是私有transport模型，provider counter不直接成为原Ref/revision/cut。
4. 缺data、soft-delete/destroy状态、版本/内容错绑、读取被拒或无法取得所需
   metadata即停；不向旧版本回退找“有效”结果。同tagclient的Get/GetVersion
   允许deleted版本返回nil Data，因此HTTP/SDK没有报错也不能当内容存在。
5. 再读受准许的head/状态，若读间变化即停。前后相等只表示未观察到漂移，
   **不证明**ABA/restore/删除重建不存在、原designation/material当前有效、
   读后不撤销或跨owner当界顺序；metadata查询也必须合法，不能默许探查。
6. 另外消费原owner的designation/material/current/覆盖/限制和连续性证明，
   绑定精确source/材料/请求。若这组原路径仍不可用，即使KV字节/版本/两次head
   都匹配也保持blocked。无需也不得补一个reported-current旗标来放权。
7. 两owner独立校同一原mandate/材料和实际payload，继续用[现有内容入口](../../spec/contract/source_inputs/commissioning_mandate/README.md)
   捕获错绑；实际read/write/handoff各自重验当前输入。源观察不是lease、
   一次性claim或物理fence，读后竞态/顺序未知停止新消费。
8. 后继完成两owner的真实admission/本地提交/closure/terminal claim/Audit
   后才能普通消费。本文不实现这些步骤或产生可用actor/policy；源机制成功
   仅供本有限Adapter验证，不改变固定六项未证。

这里的“另外/独立证明”是原责任和信任依据的区别，不要求另一个服务或
物理实例。若同一合法认证的原服务供给完整current/限制知识，仍须核其原
依据、适用范围、覆盖和cut；不能仅从KV metadata或一个响应旗标推定已满足。

KV的soft-delete/undelete、metadata删除重建或snapshot restore可能使旧材料
重新可读；它们不是原组织的撤销/恢复决定。原owner必须提供独立连续性及
合法恢复路径，不从新空KV、版本号重置或旧snapshot推fresh state。无法证明
时停止源current结论及后继初始化；本片不设计自制恢复协议。

## 后续执行顺序和失败验证

先独立完成候选制品/工具准入，再在新有界计划下做一次合成、隔离、限时、
仅自有资源的KV机制诊断；真实source接入则另外等待上述四组原资料。机制
诊断可用显式合成输入，不需要制造真实组织，但必须保留“非真实委任”的
分类与日志脱敏，不能将其token/配置拿去作真实委任材料。无任何诊断已执行。

| 后继诊断/接入场景 | 应核结果（非本片已执行报告） |
|---|---|
| 明确版本读取/写入CAS竞争 | 校存储版本/原子比较机制；CAS不等于领域claim或跨owner事务 |
| nil data/soft-delete/destroy与旧版本仍可读 | 拒绝该次源内容消费，不自动回退历史 |
| 无read/metadata权限或metadata泄露范围过大 | 停止请求/缩小表示，不以root/admin/list绕过 |
| metadata→data→metadata间head变化 | 拒绝观察组合；前后相等仍不供领域current |
| 删除metadata后重建、undelete或restore | 检查重新可读/版本复用机制，保原连续性缺口，不恢复designation或fresh claim |
| token-active/签名有效/KV匹配但原designation/current缺失 | 保持blocked，无授权；认证与领域供给分开 |
| 错source/材料/安装/reader/owner或轮换/撤销/过期 | 拒绝或未证，不借另一来源/旧材料放权 |
| current不可用、限制覆盖不全或读后撤销/时序未知 | 停止新消费，历史不抹除，重试不能续权 |

诊断成功后仍须证明实际原供给/合法当前读取，再独立接入领域Adapter/owner
准入；不把“v2.7.2已下载/服务可用”写成source admitted。当前原资料仍缺，
真实接入blocked，机器/三Schema/32CSV/C1/CT215/上游保持，C2/U2/C3–C7/Gate/
Application与原226领域要求均未退出。本提案accepted仅表示方案交付完成。
