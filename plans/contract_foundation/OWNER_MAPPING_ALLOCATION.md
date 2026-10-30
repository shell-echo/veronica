# owner根内的稳定映射分配

[CT202计划](../CT202_OWNER_MAPPING_ALLOCATION.md)管理本次有限组件范围。
唯一架构仍是完整accepted r31及独立[C1输入](BLUEPRINT_INPUT_SCOPE.md)。本页不
定义新平台authority、身份、物理数据库拓扑、治理授权或Gate。

## 核查与实现边界

[前片](FIXED_MAPPING_CONNECTION.md)已固定单实例连接。原MappingStore构造器仍
允许调用者另开same-context库，原根A有restriction时B仍可报告局部match；实际
调用方仅离线测试，没有Lineage服务或独立根分配/认证producer。新要求反例在
修改前34项中1失败、原33通过；这是新准入入口要求，不反向改写前片有限结论。

r31 member00物理副本不成为owner、同外部身份不跨产品合并；member01定义逻辑
Lineage唯一writer与原子成员但不定数据库拓扑；member04独立真实来源/current
供给；member08历史限制/当前比较仍适用。故选同一另行可信根内的有限producer，
不声称已解决可信根的原始发行、真实Lineage来源或跨根唯一。

MappingStorage保存原已选SQLite根，空库初始化一次，显式allocate/open。meta
以完整canonical Context JCS bytes唯一；events按context+sequence和context+
idempotency唯一。allocate在BEGIN IMMEDIATE事务内检查/创建并回读完整日志，
已存在时保留其全部状态；open只读既有分配，缺失失败。MappingStore只承载根
和冻结context及日志业务，raw connection/create构造移除，无兼容wrapper。

所有预算/事件读、CAS和幂等按context隔离，原Cut/Command/Binding字节不变；
root/日志/intent同库同事务。重复allocate、两个实例/连接和磁盘重开共享日志，
restriction不被新实例清空；跨context相同selector/idempotency不混用。
SQLite唯一键/写锁复用已准入工具，不用库内UUID/路径/inode认证，也不添加
第二catalog和跨物理库孤儿恢复义务。私有SQL布局直接改，不迁移未发行旧库。

原连接固定/read-only getter、unsafe配置拒绝、历史重试/current、WAL并发、
readonly/关闭失败不fallback和损坏/触发器事务回读继续保留。连接生命周期与
根的可信选择归原owner。该getter允许owner SQL，不是任意Python/SQL攻击隔离。

## 验证与剩余义务

当前41项通过：原33项迁移保留，新增raw入口拒绝、重复分配跨实例保限制、
missing open不写/不可override、跨context幂等/current隔离、磁盘分配竞争与
重开、分配IGNORE/改写回滚及不修复损坏、readonly纯读/缺失不建、根连接与
context alias固定。独立无Git/缓存28文件源树同样41项通过；精确candidate
两路独立审查各P1/P2/P3和blocker/major/minor均0/0/0，无必要finding；
集中返修0轮。9路径/编码/本地链接/diff-check通过，受测代码字节保持，结果
文档按未变范围复用已有测试，不冒称最终版本重跑全量或真实服务端到端。
旧39保护输入保持；本片不运行provider/JVM或无关全量。

同一可信根只是本片前提。换成不同自洽根、任意私有Python/SQL整库改写、文件
替换/恢复及跨根重启重连仍不能认证。真实Lineage身份/parent/namespace、合法
mapping发行、根分配原供给、独立来源认证/current/期限非撤销、完整发布/审计、
治理与C3整体仍开放；local-binding-match不返回actor，也不授予任何能力。
