# CT187 单一上下文治理供给的输入与技术方向

## 状态、Scope 与所有权

`blocked / governance-bootstrap-inputs-unavailable`。真实认证/正面治理供给接入因
原身份、凭证验证与治理授权输入缺失而阻塞。本片继续完成可独立交付的 Repository
输入核查、成熟方案比较、技术方向选择及恢复计划；评估完成不等于 C3 接入完成。
所有者委托自行决定技术方向，无需其提供既有材料；这不把聊天/Git 身份变成领域
OperationActorRef 或治理授权。本片不以新 fixture/测试钥匙补原始权威输入。

已核干净分支/HEAD 及暂存/未暂存/未跟踪；execution baseline 只临时固定在任务
上下文。主会话唯一 writer，未参与写入者只读取证/精确双审，不递归委派。沿用已
确认角色及 runtime 型号 metadata 观测限制，不改权限、模型、AGENTS 或其它 checkout。

## 适用权威与实际范围

唯一架构输入仍是 C1 选定的完整 accepted r31、独立包外接受预期和完整
BP03-001-R3/BP03R2-001-R2。重点 member00:66–82/144–158、member01:22/26/64–70、
member04:142–274、member06:104–144 和 member11:340–368。旧候选只作为现有实现
能力证据，不是新输入：CT02 明示 authentication/governed_services 是 fixture，
CT15 是旧 r27 离线 oracle；CT184–186 只提供内部日志/读取/已知图结构。

选既有 ClientApplicationServicePrincipal 对应 actor 分支作本片候选边界，不选定
wire discriminator，局限一个 ClientApplication，不添加 Tenant/Principal 权限。现有可访问材料未给出可依赖的
具体 BusinessApplication/ClientApplication/service principal 实例、上下文、凭证
issuer/verifier、原当前身份映射、治理操作授权或首次信任供给。未探测未知部署、
私有凭据或个人账户；外部是否已有服务仍未知，不以本片搜索证明全局不存在。

Lineage 写 canonical identity/mapping 并认证 A/B reader；治理 provisioner 的原
credential verifier/治理授权路径须在对应原 authority 边界核定，不能从 reader
规则推出所有 provisioner 由 Lineage 认证。BP03 写 trust/read policy；外部 IdP、
OAuth client、SPIFFE ID、管理员标签、repo owner 或工具登录均不替代这些职责。

## 自主技术决定与 Non-goals

首选下一步评估接入 Keycloak 的 OAuth2 service-account/client-credentials 和受保护
introspection 路径；SPIFFE/SPIRE 保留为 workload attestation 候选。比较与缺口见
[输入及恢复说明](contract_foundation/GOVERNANCE_BOOTSTRAP_INPUTS.md)。采用成熟组件
的方向已决定；具体发行版本、JDK/runtime、SDK/Adapter、许可/来源/安全/升级与
供应链准入尚未锁定，未安装/下载可执行依赖、创建 realm/client/身份或启动服务。
不能把没有供给输入当成成熟方案的功能缺陷，也不据此自写 PKI/JWT/撤销框架。

外部协议和框架私有对象只允许在未来 Adapter 内归一化，不进入公共 Contract，
不反向定义 BP03/Lineage 语义。签名或 introspection active 只涉及其原协议的状态，
不能单独证明 BP03 当前政策/治理授权/原 owner 披露合法性。技术说明来自公开
官方文档，只是非权威选型参考，不是 Veronica 架构来源或可执行输入。

Non-goals：不伪造真实 actor/授权/当前性，不增加 helper、reported 层、Schema、
crypto、源服务或实验认证正例；不改 Blueprint、Contract/tools、C1/旧锁/26 CSV/
七项 UNPROVEN。不将 OAD 内容/回应或本次未准入读取当根；不增加 A 的 DHD/OAD、
B 第二 OAD 或强制 A 前置，不扩 A 闭集。C2/U2/C3 整体及后继成熟度仍开放。

## 路径、验证与交付

8 条 writer 白名单：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/CT187_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、
OAD_SOURCE_AUTHORITY_GAPS.md、GOVERNANCE_BOOTSTRAP_INPUTS.md。scratch 只在忽略的
plans/contract_foundation/.checks/ct187-20261029/。不操作真实后台、共享服务或凭据。

亲自核原 actor/owner 矩阵、fixture 边界、可达来源与成熟方案，并将 unknown 与
已知缺口分开；核相应官方页面并保留访问日期/链接。验证 git diff/show --check、
8 路径/UTF8/LF/链接、122 保护输入/17 包/56 旧受测机器/原 26 CSV 及全部
spec/contract/tools 不变。r31/r30 accepted 输入/工具前后做针对核验；旧 51 项当前/
无 Git、377+377/246 仅在代码/测试/依赖未变范围复用，无需为文档重跑。

两路未参与写入者独立审查精确候选的权威/角色与恢复条件、技术取舍/状态/证据。
必要 finding 关闭后冻结一份输入说明，只七状态/计划页收口再精确复核。提交推送/
建 PR，核实际 head/base/检查/结果树后按授权合入 main，核本地远端 0/0、干净和
自有命令结束，不绕过保护。Git 只交付评估；实施状态仍 blocked。

## 停止、Rollback 与恢复条件

原输入/Scope 漂移、为凑正例发明主体/授权、强行选择具体 credential issuer 或
把框架权限当平台事实、必要 finding 未闭即停受影响写入。真实接入继续受阻，
不会因自行决定技术方向或评估通过而恢复。初次交付后最多两轮集中返修。
Rollback 用显式新提交/已索引后继，不重写共享历史、不清理用户工作。当前无偏差。

恢复需相应原 authority 的身份/上下文与当前映射、独立凭证验证和撤销来源、原
治理操作授权、首次 trust/source mapping/read policy 与 current epoch/非撤销
材料，以及可验证的非生产运行边界；先由主会话自行完成 provider/runtime/版本
与供应链准入计划，再建立真实集成切片。仓库所有者可委托这些工程选择，但其
Git/聊天授权本身不充当上述领域事实。详细分工和验收条件保留在输入说明中。

## 当前验证

当前与各独立单包无 Git 的 r31/r30 accepted 输入、admitted 工具前后通过；122 保护
输入/17 包/56 旧受测机器/原 26 CSV 保持，全部 spec/contract/tools 无 diff。8 路径/
UTF8/LF/949 本地链接锚点/Git 检查通过。旧组件 51 项当前/无 Git 及 377+377/246 按
未变代码/测试/依赖复用，本轮无新 source test 或真实 provider/治理正例。公开官方
材料只读核对，不引入依赖。两路未参与写入者精确双审各 P1/P2/P3 和
blocker/major/minor 均 0/0/0，无必要 finding，集中返修 0 轮；未新跑 source tests。
一份输入说明冻结，只七状态/计划页收口，最终精确复核与实际 Git 同步分别核对。
评估交付通过；真实实现仍 blocked，不因评估或 Git 合并提升。
