# 当前读取的独立预期根约束

[CT203计划](../CT203_EXPECTED_MAPPING_ROOT.md)管理本次有限入口收紧。
唯一架构为完整accepted r31及独立[C1输入](BLUEPRINT_INPUT_SCOPE.md)，不新增
Root领域事实、原owner身份、物理拓扑、读写权限或平台Gate。

## 原供给核查与可达路径

[根内分配](OWNER_MAPPING_ALLOCATION.md)只在另行选定的同一SQLite根内按完整
context唯一。实际调用方仍全为本候选测试；未发现真实Lineage服务/原owner根
分配配置、独立认证/当前信任producer或真实consumer。原MappingStorage直接
保存连接，库内context/Digest、路径/UUID和内存对象都不能证明根的真实来源。
r31 member00/01划分身份/存储与逻辑writer，member04要求独立原供给和准入；
这些规则不提供可由本函数生成的可信根bootstrap。

本片实施前read_current的完整Binding可限定context/selector，却不能表达
consumer先选的根。A已restriction、B同context仅record时，传入B的source会
报告B局部match。旧入口的未绑定读拒绝反例在42项中1失败、原41通过；它是
新输入要求的可达反例，不是生产授权绕过或前片有限结论失效证明。

## 实现与原职责边界

已有read_current新增必需keyword expected_storage；完整Binding冻结后，先核
该值为精确MappingStorage且与source持有的本进程根引用相同，再做原context
核对和同事务当前cut检查。错误类型/根或缺根不触发SQLite，也不从source的
私有根、连接、响应或cut自动填预期。原allocate/open、writer/CAS/intent、
SQL布局/JSON schema/源锁完全不变，无wrapper或兼容fallback。

根预期来源仍由consumer负责。本片只验证显式引用匹配，不认证来源；source
与expected同时来自不可信响应依然不能建立信任。不同wrapper即使指向同一
物理库也不自动等价；合法多连接/重开分别显式选择各自owner根并维持原业务。
没有持久Root ID、跨进程转交或文件身份认证，也不把引用比较升为authority。

选择Python必需keyword和直接引用比较来表达这层局部输入约束，复用原SQLite
事务；不自建认证协议或持久catalog，不拿同context/摘要/路径标记充当原根。
真正根供给、认证/轮换/撤销和跨根身份需要原owner可信输入，本片未伪造它。

## 当前验证与后继

当前46项通过：原41项全部保留，并显式使用预声明的owner根变量；新增未给根
的TypeError/零SQL、受限A/正面B交叉根拒绝且_snapshot tripwire/trace空、错误
类型/None/subclass不能回填、同物理库不同wrapper严格引用边界、磁盘重开新根
显式选择。原Binding/跨context/alias、分配竞争/重复/重开、readonly/WAL/回滚
断言仍执行。独立无Git/缓存28文件源树同样46项通过；两路精确candidate审查各P1/P2/P3及blocker/major/minor均
0/0/0，无未关闭必要finding；最终文档一项P3调用点计数口径已校正，集中返修
1轮（仅文档）。旧39保护输入与受测代码字节保持；9路径/
编码/链接/diff-check通过，结果文档按未变范围复用测试。此处不运行provider/JVM/真实认证或无关全量。

原Lineage身份/parent/namespace、mapping合法发行、根原始分配及独立认证/
current/期限非撤销、跨进程信任/物理根等价、整根SQL/文件替换恢复、完整发布
审计、治理与C3整体仍开放。LocalMatch仍只为局部cut，不返回actor或授权。
