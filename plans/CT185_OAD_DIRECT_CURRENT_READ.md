# CT185 OAD 精确 Ref 的内部当前读取

## 状态、范围与所有权

`accepted / oad-direct-current-read-local-subset`。所有者授权有限 C3 实现、验证、独立双审、
提交推送及 PR 合并。已核分支/HEAD、暂存/未暂存/未跟踪均干净；execution baseline
仅在任务上下文临时固定。主会话唯一 writer；只读取证与两名未参与实现的精确
Commit reviewer 不写文件、不递归委派。沿用已确认角色配置及 runtime metadata
不可见限制，不修改 AGENTS、权限、模型、工具或依赖环境。

## 适用权威输入与剩余缺口

唯一架构输入是 C1 选定的完整 accepted r31、独立包外接受预期，以及完整
BP03-001-R3/BP03R2-001-R2；重点 member01:26/33/64–70、member04:142–274、
member06:104–144 和 member11:340–368。CT183 追溯仅作导航，不增加权威。
CT184 的原 BP03 内部 SQLite adapter 已从真实提交状态生产/核验完整 cut，保存
有序 restriction/successor、幂等、未发送意图及指向原 Audit Append Authority
的待审计义务。登记只记录另行发行的 OAD Ref，不证明 OAD commitment/native 内容。

现有 `check_current` 要求调用者先持完整 journal，其中可能含其它 OAD、发布意图和
审计义务。直接当前查询尚缺；它可在原 owner 内部补齐，不需要新信任根。
真实跨边界 A/B 正面读取仍不可达：原治理 actor 的独立认证/授权 provisioning、
当前 trust/policy 和原 source mapping/disclosure、Lineage reader 认证、OAD 自身
Handling 与原谓词闭包、实际披露重验及 producer 接入均未完成。旧 Lineage fixture
断言、Grant/r30 reported bytes、Blueprint 接受 tuple 和摘要相等均不能填这些缺口。

## Scope、Non-goals 与设计取舍

只在现有 `LocalStore` 增加 `read_current(exact_ref)`：先固定并核精确 Ref，在同一
实际读事务内重放完整本地历史、检查 committed cut anchor，然后仅返回该目标的
既有 `LocalDisposition(disposition, cut_digest)`。调用者不传 full cut/expected Digest，
也不接收 full journal、其它 Ref、意图或待审计内容；不省略其它目标已提交历史的
完整性检查。未知目标保持 unknown，Digest 重绑/损坏/不安全连接失败关闭；读后
restriction 可令后续读取变化，先前结果不变成未来无撤销承诺。

这是原 owner 内部查询的最小返回形态，不是可对外披露的 A 表示、OAD commitment
证明或认证/授权结果；连 cut Digest 是否可披露也须未来准入决定。内部 Ref/unknown
结果也可能暴露存在性，不可将此方法直接接外部 endpoint。`snapshot`/历史纯验证及
`check_current` 保原内部用途；真实 A/B 仍需完整独立来源和合法表示，不靠 opaque 摘要。

比较：要求每个调用者先取得完整 journal 扩大内部数据流；另建 reader/Schema 或
reported/current wrapper 会重复已有验证。复用已准入 CPython/SQLite 的事务、现有
严格 Ref/完整 cut 验证与既有结果，无新依赖、数据库/网络服务、crypto/PKI 或公共
协议。真实认证方案比较待 provider/运行边界可验证后另片，不预选测试密钥为根。

Non-goals：不发行 OAD/治理政策/认证/Handling，不新增 actor/事实 owner，不跨 owner
事务，不发布/审计送达或结算，不授业务权限、one-use、lease/fence；不改 Blueprint、
C1/旧锁、原 26 CSV、旧 Grant/Environment 模型或未证七项。C2/U2/C3 整体、C4–C7、
正式 Contract/Gate/Application 仍开放。无历史兼容包装或冗余独立 reader 类。

## 路径、验证与交付

11 条 writer 白名单：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/CT185_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、
OAD_SOURCE_AUTHORITY_GAPS.md；spec/contract/source_inputs/oad_local_disposition/ 下
README.md、ENCODING.md、local.py、tests/test_read.py。scratch 只在忽略的
plans/contract_foundation/.checks/ct185-20261029/。其它代码/Schema/launcher/源锁及旧
26 项测试保持。测试只用自有内存连接/TemporaryDirectory，关闭后清理，不开用户数据库。

验证真实内部调用不需 full cut、精确 Ref/上下文、无关目标不泄漏、未知/重绑、
restriction/successor 重读、完整日志损坏仍拒绝、无写入/可用只读连接、固定请求
不随 alias 变化、双连接提交后的可见性及 cut 后边界。原 26 项受影响 source 的
回归与新增测试在当前及仅 r31/必要机械依赖的无 Git 导出运行，launcher 自带实际
accepted 输入/工具前后核；原 377+377/246 只按未变范围复用，不重跑无关全量。

至少 git diff/show --check、11 路径、UTF8/LF/链接、r31/r30 accepted 输入/工具及
116 旧保护输入、17 包文件、56 旧受测机器与原 26 CSV 保持。两路独立审查精确
实质 Commit，必要 finding 关闭后冻结四实质，只七状态/计划页收口并最终精确
复核。随后非强制推送/建 PR，核远端 head/base/检查/审查和预期合并树，再按授权
合入 main，核实际树与本地/远端 0/0、干净及自有命令结束，不绕过保护。

## 停止、Rollback、偏差与剩余风险

原 owner/输入或锁漂移、scope 变更、绕过完整历史、Ref/事务绑定不足、对外泄露、
把内部结果当认证/已发行 OAD/合法 A/B/业务许可、必要 finding 未闭即停受影响
写入；范围实变先更新计划。初次交付后最多两轮集中返修；达到验收即收口。
Rollback 用显式新提交或已索引后继，不改共享历史、不清理用户工作。当前无偏差。

本片只证明实际本地 cut 下的内部处置读取，不证明 source 服务真实归属、当前治理
非撤销、reader 合法性、原输入闭包、跨边界披露或效果 ordering。以后要接 A/B，
必须先具备独立治理/认证/current provider、原 owner 合法路径和完整表示验证；不以
更多 reported 层或局部功能数量宣称 C3 整体完成。

## 当前验证

新增 11 项先以原入口缺失失败、原 26 项保持通过；实现后当前及仅 r31/必要机械
依赖的 28 文件无 Git 导出各 37 项通过。r31/r30 当前及各独立包 accepted、工具
前后核通过；116 保护输入/17 包/56 旧受测机器/原 26 CSV 保持。11 路径/UTF8/LF/
934 本地链接锚点/Git 检查通过。两路未参与实现者精确双审各 P1/P2/P3 与
blocker/major/minor 均 0/0/0，无必要 finding，集中返修 0 轮；语义 reviewer 独立
新跑 37 项通过，权威 reviewer 复用未变测试。四实质冻结，只七状态/计划页收口，
最终精确复核与实际 Git 同步分别核对。接受只限内部局部子范围。未新跑真实认证/
服务、外部披露、掉电资格或旧 623 全量；旧测试只复用未变范围。
