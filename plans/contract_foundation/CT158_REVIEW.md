# CT158 Grant authority候选复核

[独立计划](../CT158_GRANT_AUTHORITY_BLUEPRINT_CANDIDATE.md)限制24路径，主会话唯一
writer、两名独立reviewer只读。[原文核对/方案边界](GRANT_AUTHORITY.md)显示r29未
唯一定位两级Grant producer，BP01创建前需要Grant引用，故新候选包含planned
issuance、精确创建绑定及失败/未知/撤销边界，不能只改Grant issuer标签。

## 已完成验证与边界

当前目录和仅含r30、无Git及旧包的副本：candidate integrity及完整self-test均exit0；
缺ACCEPTANCE_RECORD的require-accepted均按预期exit1。新增缺失/重复replacement、
错target/双Digest/自循环/旧新混合等反例均包含外层Digest重算；正例同时刷新新ADR
与替换声明。修改非成员helper不改包Digest。十五成员/六十有效ADR/一显式原位替换
通过，另59份ADR payload逐字节及顺序/身份保持。59保留输入、历史STATUS tail、
24实际路径/UTF-8/LF/链接/非symlink、diff检查通过；完整accepted r29及工具字节
前后核验通过，所有Contract/tool锁无修改。

主会话已逐项核对原create/spawn要求、两Grant独立BP03 key及每Run slot、计划target
与实际实例、父级CAS/商业撤销/current source/孤儿与跨owner时态边界、12项具名
验收要求及新ADR一致性。没有运行真实Grant发行/撤销/竞态场景、Conformance或Gate，
也未重跑未改的旧组件全量。上述检查只证明有限内容/验证器性质。

## 审查与交付状态

实质精确candidate的独立权威审查和语义/验证器审查待提交后执行；最终六状态页
另需精确复核。当前仍in_progress，不宣称已推送。r30是standalone候选，本片不正式
接受或生成真实Grant/Contract权限；当前接受输入及Contract仍r29，C2/U2/C3整体、
Approval-use/Credential及其他来源缺口保持。正式接受须后继独立生命周期切片。
