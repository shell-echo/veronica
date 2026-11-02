# Lineage 初始 seed 的内容、原来源与实际写入边界

[CT217 独立计划](../CT217_LINEAGE_INITIAL_SEED_CONTENT.md)限定本片。唯一架构
输入是 [C1 完整 accepted r34](BLUEPRINT_INPUT_SCOPE.md)与[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，
15成员/60有效ADR；[CT215追溯](R34_INITIAL_INSTALLATION_TRACE.md)仅供反查。

## 缺口与有限交付

[CT216](COMMISSIONING_MANDATE_INPUT.md)只把两份 seed 当 opaque bytes 比 Digest。
实际 Lineage producer、原 delegation/material/current、合法读取、custody 和
种子写入准入仍缺；当前没有可消费真实 writer 的调用链。本片不造这些来源。
核查仍限声明入口，未探测私人凭据、其它项目或未知后台；项目外材料未知。

可达交付是 [LineageSeed 私有内容](../../spec/contract/source_inputs/commissioning_mandate/README.md#planned-initial-lineage-seed-content)：
它与独立预期选定的完整 mandate 及实际字节相连，补拟 Lineage payload 的
内部字段和直接来源声明关系。真实接入仍 blocked，匹配不发行身份或授权。

| r34 原源／既有要求 | 新校验与原责任边界 |
|---|---|
| member00:160–167；member04:210–216 | operation 仅拟建立既有 governed Veronica service actor；不允许产品 SP/Tenant/Principal、商业源或新 actor 分支 |
| member01:140–148；member04:241–248 | writer 固定 Lineage，精确 boundary 和 initial_actor 与 mandate 同；payload 不包含 BP03 policy／AuditRecord，不写本地或他方事实 |
| member04:199–208 | mandate identity/revision、installation/allocation/environment/Blueprint 一致，完整独立 expectation 与两个实际 seed Digest 继续由 CT216 比较；缺项不 wildcard |
| member04:231–245 | 同 claim/custody/idempotency/Lineage named substep；namespace/authentication source 及所指原 material/scope 声明从原 mandate 选择，不自生 provenance |
| member04:244–248、289–295 | 直接声明闭包覆盖 namespace/authentication 两角色全部已列 source/material 绑定；已知自身身份/未来BP03 target直接依赖不构成独立源；实际来源认证/current/合法path仍未证 |
| member04:246–278 | seed 是拟内容，不是 committed result、current、closure 或普通eligibility；不执行后续BP03/交接，只保原限制 |
| member04:299–321；member11:246–260 | 重放不续权；没有一用/恢复/连续性服务，不据fixture、Digest或内容匹配宣称真实安装/Conformance/Gate |

source_inputs 是本有限 profile 的**直接声明闭包**：按原 mandate.sources 顺序，
选 initial_actor.namespace_source/authentication_source 所指全部 source/material
绑定，两个角色都须有声明，不能漏材料或附其它无关源。相同 source 可被声明
用于两角色，不据此认为真实适用；原 source/material owner 和合法原 disclosure
仍各自供证明。不是任意来源图 producer，也不关闭原 typed source/current 缺口。

## 单向内容绑定与比较

mandate 的 seed_payloads 绑定实际 seed bytes Digest；seed 只带 mandate 的原
identity/revision、共享精确声明与本 owner 子步，不带完整 mandate Digest 或
自身Digest，避免内容自引用固定点。独立消费者仍明确选择完整 mandate
Digest/全部字段；同 identity/revision 的全球不回收／不可变性不由此比较证明。

相等预期不能替原供给，seed 也不能改预期来证明自己。测试可构造“外层完整
Digest 已重新计算但内部 actor/边界/子步/源材料错误”的一致 envelope，比较
仍须报告 Lineage 语义 mismatch。原 namespace、issuer、材料和 source/cut 的
真实性／权限不从这些字符串、原root工具校验或架构接受tuple推导。

已知直接环的检查仅针对 mandate 明列的未来初始 BP03 policy Ref 或未发行
actor 自身 identity；不猜空间标签含义，不声称证明所有隐含来源无环。完整
来源获取／当前合法读取还须原独立路径。原源码只提取引用一致性 helper，
parser/JCS/Schema/ContentComparison 与其未证事项复用，不新建 reported trust wrapper。

## 后继与未证事项

本片没有真实签名、认证/current、namespace admission、合法披露或一用claim
证明，也没有 Lineage 原子存储／immutable结果/current slot／Outbox/expected-audit。
BP03 seed 内部仍 opaque，只校其原 bytes Digest；当前 C3 不是双 owner 完整
初始化。未知来源/current不会产生授权，返回原未证比较值且不能 truthy准入。

后继先核原合法供给/current及明确 owner 的真实 admission，再谈提交；独立
可实现的 BP03 拟内容语义也须另建有限计划，不能在本片顺带扩大。原32CSV、
C1/CT215、上游包和旧域保持，C2/U2/C3–C7／Gate/Application均未退出。
