# owner根内映射分配独立审查

[计划](../CT202_OWNER_MAPPING_ALLOCATION.md)与[边界](OWNER_MAPPING_ALLOCATION.md)
限定范围；主会话唯一writer，两名未参与设计/实现的reviewer先依据原目标、
完整r31职责和原API业务断言列正常/边界/失败先验，再审精确candidate与证据。
只读取证者未参与最终独立双审。此页不替代平台Gate或原事实认证。

两路审查各P1/P2/P3和blocker/major/minor均0/0/0，无必要finding。先验是同根
同context唯一claim、重复分配/新实例/同磁盘重开保留restriction；跨context
相同selector/idempotency独立；missing open拒且不create；readonly、竞争、
unsafe和损坏/触发器故障不隐式修复，原事件/current/intent保持原子。
这些预期来自r31 member00/01/04/08职责和原组件业务，不是从运行输出倒推。

实现MappingStorage保存另行选定根，canonicalcontext唯一键及context范围的
sequence/idempotency唯一约束；BEGIN IMMEDIATE allocate，open只读既有分配；
MappingStore所有读/预算/写/CAS/重试按冻结context隔离，原SQL写事务内完整
回读。旧rawconnection/create入口移除，无兼容fallback/第二catalog。直接用
合法root构造journal对象也不能在缺meta时读/写成功，不创建分配或产生正面
current；root本身仍是外部预先可信输入，非函数认证结果。

原33项迁移未弱化，8新增状态测试实际覆盖竞争重开、跨context、重复分配、
readonly/missing、分配IGNORE/改写回滚及损坏不修复、根getter/alias等边界。
修前新增要求34项中1失败，修后当前及独立无Git/缓存28文件源树各41项通过，
无跳过。12项受测字节、39保护输入、源树对应运行文件与9路径/编码/本地链接/
diff-check通过。两reviewer只读取证，未重跑共享测试或native，集中返修0轮。
结果文档不改受测代码，原证据按未变范围复用，不宣称最终版本重新全量。

实际root仍仅合成测试使用的SQLite。真实Lineage身份/parent/namespace、原根
分配及来源合法认证/current/期限非撤销、跨根唯一/替换恢复、任意Python/SQL
整根篡改、完整发布审计、治理与C3整体不在已证范围。LocalMatch仍无actor或
权限；同根局部producer不能升为真实来源认证、正式Contract、Gate或物理fence。
