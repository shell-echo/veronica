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

精确实质candidate经两名独立reviewer分别进行权威/架构、语义/包/验证器审查，
均接受，P1/P2/P3各0/0/0，无集中返修；只读且所有命令已结束。主会话完成原始
目标、源输入、关键创建/消费边界及所有实质改动复核。十六候选文件、审计页与
文档索引共十八产物已冻结，之后只有六状态页收口，最终精确提交再独立复核。
最终页未改已测包/依赖/测试输入，故沿用本次当前/无Git结果；不声称末次文档
提交重跑全部旧组件。实际Git推送及remote一致性分别核对。

`accepted / grant-authority-candidate-delivered`仅表示本片交付接受，r30仍是
standalone未正式接受候选。当前接受输入及Contract仍r29，C2/U2/C3整体、真实
Grant/actor/current/执行场景、Approval-use/Credential及其他来源缺口保持；未形成
Conformance或Gate。后继独立正式接受，再分别进行完整Contract输入选择与实现。
