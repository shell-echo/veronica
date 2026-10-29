# CT186 来源获取计划的已知依赖结构守卫

## 状态、Scope 与所有权

`accepted / oad-source-acquisition-structure-subset`。所有者授权有限 C3 实现、验证、独立双审、
提交推送及 PR 合并。已核干净分支/HEAD 与暂存/未暂存/未跟踪；execution baseline
仅在任务上下文临时固定。主会话唯一 writer，先只读取证，后两名未参与实现者
独立审查精确 Commit，不写文件或递归委派。沿用已确认角色及实际 runtime 型号
metadata 不可见限制，不改 AGENTS、配置、权限、依赖环境或其它 checkout。

## 适用权威、实际可达范围与剩余缺口

唯一架构输入是 C1 选定完整 accepted r31、独立包外接受预期及完整
BP03-001-R3/BP03R2-001-R2，重点 member01:64–70、member04:155–177/183–216/
218–274、member06:104–144 和 member11:340–368。CT183 追溯只作导航，不增加权威。
BP03 保持 trust/read policy 与 own OAD disposition writer，Lineage 认证 reader，
其它原 owner 保持各自事实和披露限制，不能由共同 host 或聚合标记替代。

CT185 可在原 BP03 SQLite 事务内直接查询精确 Ref，但只登记另行发行引用，不证
OAD issuance/commitment，也没有治理 actor 独立认证/授权 provisioning、当前
trust/read policy、Lineage reader 认证、原 mapping/disclosure 或完整 Handling 原源。
真实 A/B 正面读取仍不可达。旧 Lineage authenticated_actors 是 fixture；Grant 的
直接 declared-source/cut 清单和 reported read 只核局部内容，不验证获取路径的
传递依赖。旧 Grant 父链循环检查也不是未准入 read 的依赖闭包。

本片仅实现内部获取 worklist 的已知结构预检：在显式有限记录中拒绝直接/间接
循环、缺失节点、已知 blocked 输出依赖、重复/多余节点和预算错误；完整 declared
closure 可排序时返回确定性获取顺序。记录由未来可信 composition 按一个查询组织，
不是 caller 响应提供的证明；本片没有那个独立 producer。即使无环，缺失/隐藏边、
错误别名、被省略的真实必需源和 scope/owner/查询不匹配仍不能由此发现或排除。

## 设计取舍与 Non-goals

复用已准入 CPython 的 `graphlib.TopologicalSorter`，不用自写拓扑排序/递归图引擎。
现有直接 Ref 清单不具备此功能，旧内存 Grant 父链也不能替代；另加 reported-current
wrapper 无助独立获取。薄适配层只核显式节点、完整 declared closure、blocked 输出、
稳定顺序和有限资源。不新增 package、网络/数据库/认证服务、crypto/PKI 或费用。

内部 API `acquisition_order(dependencies, required=..., blocked=...)` 使用普通 dict
和 tuple；节点名是有限 ASCII 私有调度标签，不是 Kernel Ref、fact type、owner、
policy epoch 或可信来源身份。`blocked` 标识本次未准入 A/B 输出等不可依赖节点，
调用者须独立完整供给；图不能从 OAD/响应/同一未准入请求自举这个配置。排序
只处理依赖与同层标签的确定性，不解释 opaque revision 或授权先后。

返回 tuple 只用于内部 worklist，绝不返回 independent/authenticated/current/allowed
或 read-admitted 结论，也不调用 reader/网络/callback、不释放数据。不把结构正例
当真实来源正例；graphlib 不验证边的原 provenance/完整性或合法取得路径。
64 节点、256 边及有限标签是本候选预算，不是平台限制/兼容承诺。

Non-goals：不将守卫作为 A/B 的新 DHD/OAD 前置、不要求 B 必须先调用 A、不扩大
A 的 BP03/Lineage/DHA/DCA 闭集。Privacy/Lifecycle/Export 等原 proof 仍走独立合法
路径，DCA/DHA 不代其证明。不接外部 endpoint、认证/治理 producer、OAD 发行或
效果调用；不改 CT185 内部 reader/事务、原 Schema/launcher/源锁、Blueprint、C1、
旧 26 CSV/Grant/Environment/七项 UNPROVEN。C2/U2/C3 整体及后继成熟度仍开放。

## 路径、验证与交付

11 条 writer 白名单：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/CT186_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、
OAD_SOURCE_AUTHORITY_GAPS.md；spec/contract/source_inputs/oad_local_disposition/ 下
README.md、ENCODING.md、source_plan.py、tests/test_source_plan.py。scratch 仅忽略的
plans/contract_foundation/.checks/ct186-20261029/。无其它 writer、共享服务或测试数据库。

先核缺少此入口，随后验证直接/传递循环、blocked 输出直接/间接依赖、缺根/缺
传递节点、重复边/必需项、无关节点、别名/输入不变、确定性顺序、共享依赖、
预算与坏类型；合法结构可达但不能作为认证/准入。覆盖独立根/reader/外部原源
路径的示例，不将标签变成 owner 分配。原 37 项保持，组合在当前与只含 r31/
必要机械依赖的无 Git 导出运行，launcher 核实际 accepted 输入与工具前后。

至少 git diff/show --check、11 路径、UTF8/LF/链接、r31/r30 当前/单包 accepted、
118 旧保护输入/17 包/56 旧受测机器/原 26 CSV 保持；旧 377+377/246 仅在未变范围
复用，不重跑无关全量。两路独立精确双审必要 finding 关闭后冻结四实质，只七
状态/计划页收口并最终精确复核；非强制推送/建 PR/核检查与实际 head/base/结果
树后按授权合入 main，核本地远端 0/0、干净及自有命令结束，不绕过保护。

## 停止、Rollback、偏差与风险

权威/输入漂移、scope 变更、把自述图/无环 worklist 当认证或完整合法来源、给
A/B 加递归前置、扩大闭集、代码副作用/资源无界、必要 finding 未闭即停止受影响
后继；范围实变先改计划。初次交付后最多两轮集中返修，满足验收即收口。
Rollback 用显式新提交或已索引后继，不重写共享历史或清理用户工作。当前无偏差。

剩余：独立治理及原 source producer、真实 actor/reader 认证、当前策略/撤销材料、
完整声明获取图的独立来源/查询适用性、合法最小表示及披露/效果重验均未完成。
本片接受只指已知依赖结构的有限守卫，不关闭 C3 整体或解除任何真实读阻塞。

## 当前验证

新测试先以模块缺失失败，原 37 项保持通过；实现后当前及仅 r31/必要机械依赖的
30 文件无 Git 导出各 51 项通过（37 原 + 14 新）。r31/r30 当前及独立单包 accepted、
工具前后通过；118 保护输入/17 包/56 旧受测机器/原 26 CSV 保持。11 路径/UTF8/LF/
940 本地链接锚点/Git 检查通过。两路未参与实现者精确双审各 P1/P2/P3 与
blocker/major/minor 均 0/0/0，无必要 finding，集中返修 0 轮；语义 reviewer 独立
新跑 51 项通过，权威 reviewer 复用未变测试。四实质冻结，只七状态/计划页收口，
最终精确复核与实际 Git 同步分别核对。接受只限已知结构子范围。无真实来源
获取/治理/认证/合法披露/效果或旧 623 全量；旧证据只复用未变范围。
