# r36 三域有限C2的当前同树读取

[接入计划](../CT324_R36_C2_INTEGRATION.md)只消费三份此前独立accepted的Repository
文档资产，不做PR合并，不宣称main已消费，不产生新的Blueprint或Contract authority。
唯一领域输入仍为[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)与
[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。原文件同字节保留，原验证与独立双审
只按其原范围复用；接入检查不重演领域case或将原文档损坏拒绝提升为实现证据。

## 当前资产与原范围

| 可直接读取的有限C2 | 原范围与已有证据 | 仍然开放 |
|---|---|---|
| [Provider处置](R36_PROVIDER_DISPOSITION.md)、[计划](../CT314_R36_PROVIDER_DISPOSITION.md)、[原审查](CT314_REVIEW.md) | 48父、110工作、61精确源；三表、256 direct/791 context source边；5种文档损坏拒绝，原独立双审各0/0/0。 | 三fact、两配置role及当前/来源/事务的真实C3；48父不覆盖全BP02或全部传递父。 |
| [OAD/use处置](R36_OAD_USE_DISPOSITION.md)、[计划](../CT315_R36_OAD_USE_DISPOSITION.md)、[原审查](CT315_REVIEW.md) | 139父、43工作、107精确源；Core67工作清单，13迁/54保留；四表、5种文档损坏拒绝，原独立双审各0/0/0。 | 共同allocation/key、各自slot、三事务的完整C3；54保留项与其它consumer的传递父未迁完；Credential-use独立。 |
| [Scenario处置](R36_SCENARIO_DISPOSITION.md)、[计划](../CT316_R36_SCENARIO_DISPOSITION.md)、[原审查](CT316_REVIEW.md) | 55父、77工作、104精确源；74清单/22子scope、其余270父待核；四表、6种文档损坏拒绝；原807 context case反边P2已闭，最终双审各0/0/0。 | 完整source/合法读取/逐次use/永久注册及其它coverage传递父；全部S1–S20未执行。 |

三份资产各自携带原16列、原预期、direct/context双向关系、case not_executed和C3 open。
这些是原C2处置及架构case状态，不抹去后继[CT317–323有限C3](C2_C3_COMPLETION_PATH.md)
的合成内容子覆盖，也不由后继局部测试反标原整项case passed/C3 closed。工作、来源、
边数不是独立原子义务数，不相加推断全域完成。原32CSV、机器、锁和上游输入未改。

## 接入验证与自包含边界

本次20资产逐文件与原已验收来源同bytes；11张CSV核UTF8/LF、宽度、唯一标识、
序列化往返、原计数及未执行/open状态，新增和修改Markdown的本地目标与29路径核对。
同一20文件导出后在无.git/object database条件下解析11表，证明该有限接入资产可读；
不是整个Contract闭包导出或Conformance通过。当前树保留所引原表、规范及其它输入；
没有把私有生成器或Git历史作为唯一含义载体。[本片审查](CT324_REVIEW.md)登记实际结果。

## 后继与停止点

[Memory处置](R36_MEMORY_DISPOSITION.md)与本片三域已均可直接读取其有限C2规范。
下一步须按这些实际scope核BP01执行/control/recovery的传递影响，先更新
[CT309](../CT309_R34_EXECUTION_DISPOSITION.md)的r36输入与范围，再恢复297原父实体处置；
不能直接沿旧r34输入写入，也不能把本次接入冒称传递核查已完成。

Memory强制C3、Provider/OAD等原source/current/事务、Scenario其余required source与
合法read/use、其余父双向追溯及[全域退出](CONTRACT_CLOSEOUT.md)继续。独立信任、
密码验证、原allocation/continuity、物理durability、OS/kernel/资源硬边界和运行/Gate
未因此闭合，真实安装执行保持关闭。三份原文中的“后继迁移待办”依其交付阶段读取，
当前资产接入状态以此页和当前索引为准，不原位重写原审查/原证据结论。
