# CT185 内部精确当前读取的验证与审查

`accepted / oad-direct-current-read-local-subset`。按[独立计划](../CT185_OAD_DIRECT_CURRENT_READ.md)
只验收 BP03 owner 内部的直接读取子范围；不发行 Contract 或授 Gate/Application 准入。

## 来源、范围与实现

完整 accepted r31 仍是唯一架构输入，BP03 保持本地处置 writer，Audit Append
Authority 保持 AuditRecord writer；Lineage 与原 source owners 不被本地 adapter
替代。CT184 只能登记另行发行的 Ref/本地 restriction/successor，未证明 OAD
commitment 或 native 内容。旧 Lineage authenticated_actors 只是 fixture，不是真实
认证。当前独立 provisioning、trust/read policy、reader 认证、原披露及 Handling
闭包尚缺，因此真实 A/B 跨边界正例不可达。

[实现](../../spec/contract/source_inputs/oad_local_disposition/local.py)的 `read_current`
固定并核精确 Ref，再在实际 SQLite 读事务内核完整日志/锚点，复用既有完整 cut
验证和 LocalDisposition。调用者无需完整日志，返回只有局部状态与 cut Digest；
无关 Ref、unsent intent 和 pending expected-audit 不经此入口传出。仍检查整个历史，
不把其它目标损坏过滤掉。无新 Schema/类型/服务、认证 wrapper、crypto 或依赖。

此内部结果也可能暴露存在性或受保护知识，不能直接成为 A 响应；opaque cut Digest
不能替代完整合法可验证表示。内部原接口保持用途，无新的公开读取权限。未知目标
保持 unknown，局部无限制不是 native authorized 或已发行证明，cut 后仍需重读。
七项 UNPROVEN、Grant/r30、Environment/r29、C2/U2/C3 整体及后继成熟度保持开放。

## 验证与证据边界

先新增 11 项读取测试：原实现缺入口，37 项中原 26 项通过、新 11 项以缺方法失败；
现场保留。实现后当前 37 项全部通过。新增覆盖：最小内部返回/无写入、未知目标/
精确 Ref、非法输入在 SQL 前拒绝、别名变化、restriction/successor 重读、无关目标
损坏、独立只读文件连接、实际 WAL 双连接中途提交后的单一快照及后续重读、
不安全隔离和读取故障后的事务退出。SQLite trace hook 只协调测试时序；并发写入
是另一真实连接的提交，不是 reported-current 输入或生产 ordering 证明。

仅含 r31、本片与必要机械依赖的 28 文件无 Git 导出亦 37 项通过；r31/r30 当前/
各单包无 Git accepted 输入与工具前后通过，116 旧保护输入/17 包/56 旧受测机器和
26 CSV 保持，11 路径/UTF8/LF/934 本地链接锚点/Git 检查通过。集中返修 0 轮。原 26 项文件不改并在
受影响 source 上重跑；旧 377+377/246 仅按未变范围复用，无新 623 全量、真实服务、
掉电资格、认证供给、合法披露或外部效果验证。

## 审查与交付

主会话唯一 writer，先只读取证，后两名未参与实现者对精确候选做权威/来源和
语义/事务双审；沿用已确认的实际模型 metadata 观测限制，不改角色配置。最多两轮
集中返修，必要 finding 未闭停止后继交付。两路精确实质审查各 P1/P2/P3 与
blocker/major/minor 均 0/0/0，无必要 finding；语义 reviewer 独立新跑 37 项通过，
权威 reviewer 复用未变测试。四实质已冻结，仅七状态/计划页收口并最终精确复核，
再推送/建 PR/核检查/按明确授权合并，核实际合并树和本地远端一致。最终精确
复核与实际 Git 同步分别核对。此局部接受不关闭 C3 整体或赋予任何读权限。
