# r36 Grant 与 OAD 架构案例追溯

[member11 原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md)的两组案例原文已定位。
此页沿 r36 来源表的 `case_ids`，核原案例表的 `source_ids` 和 `obligation_ids`，
再从原义务的 `case_ids` 反查，并通过 r36 disposition 的 `work_ids` 核到 work 的 `original_parent_id`。
按此路径可从原文查到当前工作或从当前工作返回案例。原来源单元的 `direct_work_ids` 保留原有记录。
所有引用的案例状态为 `not_executed`，对应工作和原父仍为 `open` / `not_executed`。

## WorkOrder 和 AgentRun Grant

来源与工作入口见 [Grant r36 处置](R36_R30_GRANT_DISPOSITION.md) 和 [原案例表](traceability/r30_grant_cases.csv)。
下表的区间均包含两端。父项从案例引用去重后计数，并可通过处置表定位当前工作。

| member11 行 | 来源单元 | 原案例 ID | 本行唯一原父 | 原要求的行为边界 |
|---:|---|---|---:|---|
| 227 | G30-S055 | G30-C001 | 21 | 所有适用输入和 planned 目标有效时，BP03 先发行两级 Grant，再由 BP01 原子创建 WorkOrder/root 并绑定精确引用。BP01 不发行 Grant。 |
| 228 | G30-S056 | G30-C002 | 3 | 主体准备可用已规划的身份。若发行等待同一 Grant 所前置的 BP01 实例，拒绝循环。 |
| 229 | G30-S057 | G30-C003–004 | 20 | 适用的 parent-scoped spawn 授权、当前 parent 链和精确 planned direct child 齐备时，BP03 先派生 child Grant。BP01 再核原 spawn 谓词、当前 parent/child 及来源后实施 spawn。parent OAD 不得消费未来 child Grant。 |
| 230 | G30-S058 | G30-C005–007 | 10 | planned、失败和 unknown 分别验，Grant 字节与当前槽匹配仍不授 activation、handoff、dispatch 或执行存在事实。孤儿处置各归原 owner。 |
| 231 | G30-S059 | G30-C008–009 | 4 | 同 WorkOrder 的兄弟各有独立 Run 槽，不互相替换、冒用或消费。 |
| 232 | G30-S060 | G30-C052–068、G30-C249–250 | 26 | 发行者、命名空间、lineage/root/parent/proposal、scope/purpose/Port/time/use 和身份复用分别核负例。来源标签与摘要匹配不修复错配。 |
| 233 | G30-S061 | G30-C069–076 | 12 | 精确幂等只恢复历史。竞争的期望缺席或当前、同键载荷变化、分叉和多 head 均不能新增 head 或权限。 |
| 234 | G30-S062 | G30-C077–080 | 7 | parent 限制先提交则拒派生。child 先提交时保留其历史，未来消费重验当前祖先及原来源。 |
| 235 | G30-S063 | G30-C081–089 | 13 | commercial issuer 已撤回、parent 已更替、期限或用量耗尽、证明未知时，旧 child/OAD 与本地 current 均不足以支持新消费。 |
| 236 | G30-S064 | G30-C090–097 | 9 | 读取与跨 owner 创建或效果竞争时，缺实际边界顺序证明保持 unresolved。历史读取不产生全局快照或物理 fence。 |
| 237 | G30-S065 | G30-C098–105、G30-C317–320 | 9 | 派生 Grant 不代替 approval-use、Credential、账务、BP01 执行创建或 Kernel/Gate 的独立 owner 和证据。 |
| 238 | G30-S066 | G30-C105、G30-C302–316 | 2 | 候选完整性、仓库审查、Grant 或 header 匹配只按各自范围评价。正式接受和真实权限分别核验。 |

## OAD 来源信任和合法读取

来源与工作入口见 [OAD r36 处置](R36_R31_OAD_DISPOSITION.md) 和 [原案例表](traceability/r31_oad_cases.csv)。
A 是受限控制元数据读取，B 是精确原生 OAD 表示披露。原案例编号与阶段沿原表。

| member11 行 | 来源单元 | 原案例 ID | 本行唯一原父 | 原要求的行为边界 |
|---:|---|---|---:|---|
| 386 | OR31-S056 | OR31-C380 | 140 | 独立供给的当前信任与策略、精确 reader 的认证、原披露准入、完整 OAD 专属 Handling 及各适用谓词、精确本方当前性证明均具备时，B 只披露该表示。原操作仍在实际边界核本身 outcome 和当前输入。 |
| 387 | OR31-S057 | OR31-C381 | 2 | 合法披露的 denied 或 unresolved 原生 OAD 保留原处置与历史，不增加商业权利或效果权限。 |
| 388 | OR31-S058 | OR31-C382 | 7 | A 后 B 前的策略、reader、Handling 或本地处置变化必须在实际披露切点重验。发现限制、漂移或未知就停止释放。 |
| 389 | OR31-S059 | OR31-C383 | 11 | 调用方及服务标签、OAD/响应载荷、摘要和 Blueprint 接受元组均不能自举信任根或读取资格。 |
| 390 | OR31-S060 | OR31-C384 | 9 | 拒绝以尚未获准的同一 A/B 请求获取其首个许可，包括间接依赖。 |
| 391 | OR31-S061 | OR31-C385 | 14 | 旧根可校验历史字节。当前信任 epoch、旋转或撤回未知时保持 unresolved。缓存、时钟和新自签根不恢复资格。 |
| 392 | OR31-S062 | OR31-C386 | 33 | 拒绝 reader、lineage、目标、用途、表示、目的地/环境、query 或消费请求的错配、重放和跨作用域复用。 |
| 393 | OR31-S063 | OR31-C387 | 34 | A 的封闭控制集不披露其它 owner/object、枚举、普通目录、secret、商业/Grant 内容或原生 OAD payload。 |
| 394 | OR31-S064 | OR31-C388 | 2 | 需实际受治理能力或端点时，BP02/BP04 谓词失败阻断 A/B 传输。元数据资格不授权 Tool、文件、网络或进程。 |
| 395 | OR31-S065 | OR31-C389 | 13 | 元数据敏感、存在性披露未授权或最小表示缺必需绑定均阻断泄漏及正向证明，保留 unresolved。 |
| 396 | OR31-S066 | OR31-C390 | 3 | A 的自验证不能递归要求另一 Handling/OAD，B 不能要求另一 OAD 来授权自身。独立供给是根。 |
| 397 | OR31-S067 | OR31-C391 | 3 | 拒用投影的 Handling 充当原生 OAD 来源及其表示的 Handling。 |
| 398 | OR31-S068 | OR31-C392 | 102 | DCD 证据、覆盖、顺序、输出、registry/classifier、隐私、生命周期、出口和内容安全分别核验。所需任一失效阻止 allowed Handling 及 B 披露。 |
| 399 | OR31-S069 | OR31-C393 | 3 | DHA/DCA 自报 current 无法证明另一 owner 的事实，需完整逐源核验。 |
| 400 | OR31-S070 | OR31-C394 | 3 | 原生字节真实但遗漏切点内限制或 successor 时，拒绝不完整的本方处置。历史授权不覆盖限制。 |
| 401 | OR31-S071 | OR31-C395 | 8 | 本地处置可用但原 issuer、Grant、执行、生命周期、Handling、时间或用量所需来源无效或未知时，阻断实际消费。 |
| 402 | OR31-S072 | OR31-C396 | 8 | 读取后撤回或读与作用的顺序无法证明时，在实际边界重验并阻断新消费。该条件不授 lease、单次使用或物理 fence。 |
| 403 | OR31-S073 | OR31-C397 | 2 | 初次 WorkOrder/root 创建不得新增第二 OAD 或未来 Grant/实例的循环前置。 |
| 404 | OR31-S074 | OR31-C398 | 1 | 包、辅助检查或仓库审查成功只证明各自范围。真实供给、合法读、服务认证、Conformance、正式接受及 Gate 各有自己的输入。 |

按两组源表、案例表、义务表、处置表和工作表的 ID 集核对，在这 31 行内得到
104 条原文至案例关系、103 个唯一案例、637 条案例至原父关系，以及
401 个唯一原父及各自的当前工作。同一个 Grant 案例出现在两行。范围以表中 ID 为准。
后继沿这些关系逐叶核精确语义覆盖、单错/未知变体和机器消费者。真实 source/current、
读授权、动态顺序、物理事务和实际 Gate 按对应阶段验收。
