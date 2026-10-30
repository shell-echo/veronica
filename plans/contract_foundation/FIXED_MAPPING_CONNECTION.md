# 单映射实例的固定存储连接

[CT201计划](../CT201_FIXED_MAPPING_CONNECTION.md)管理本次有限内部组件切片。
唯一架构为完整accepted r31及[C1输入](BLUEPRINT_INPUT_SCOPE.md)，本页不定义
新的持久分配、原身份、授权、公共Contract或Gate。

## 核查与实际影响

[完整预期Binding读取](BOUND_MAPPING_READ.md)已拒绝跨canonical context串用；
相同context并不独立认证物理数据库。实际调用方仅本组件测试，无真实Lineage
服务或存储allocation producer。旧公开connection可赋值，transaction、snapshot
与apply从它动态取库。A已record/restrict、B同context仅record时，将A.connection
改为B连接会令A读取从restricted变成local-binding-match；修前反例29项中1项
失败，另28项通过。这是合成来源下实际SQLite路径，不是已证生产授权绕过。

r31 member01只定义逻辑Lineage writer和原子事务，不定义数据库拓扑；member00、
04、08要求原身份/独立精确读取、当前性与历史不可恢复，但不提供物理存储
分配producer。BP04 Workspace Binding、库内UUID、路径或连接地址不能补此权威。

## 实现、替代方案与边界

沿用Python property/私有字段，把构造时已由原owner选定的连接保存一次；公开
connection保留getter且无setter/deleter。transaction、_snapshot、apply直接使用
该私有连接，避免展示getter重新挑库。构造、SQL/Schema/字节格式、Binding冻结、
CAS、历史重试和事务内回读不变。无需新依赖、包装层、持久catalog或重分配API。
只核context/Digest仍不能区分另一同context自洽库；库内标记可复制，另建文件
身份/稳定catalog会引入缺失的原供给和生命周期，故未纳入本片。

正常已有实例保持原读写；公开换库/删除拒绝，另一库不被写入，readonly不能
换成RW升级，原连接关闭后失败不fallback。两个连接访问同一真实磁盘库仍可
合法观察当前限制，不把连接地址当全局身份。调用者负责连接生命周期。

不防任意同进程Python私有字段/方法修改，也不防SQL/deserialize/backup完整
改库、文件替换/恢复。getter仍暴露可写原连接。另造same-context实例及重启/
重连的存储选择仍未认证；封装不成为原来源认证、物理fence或持久allocation。

## 当前验证与后继

当前33项通过，保留原28项并新增五项有状态测试：受限源对照另一同context
正面源、公开赋值/删除与原库写入、展示getter改写不影响内部读写、真实磁盘
readonly不升级且仍观察原writer限制、关闭连接不fallback。原两连接竞争、
磁盘重开、WAL/current、完整Binding、损坏/回滚断言仍执行。独立无Git/缓存
28文件源树同样33项通过；r31/工具前后核验、旧39保护输入保持。两路独立代码/断言/结果审查各P1/P2/P3和blocker/major/minor为0/0/0，
无未关闭必要finding。最终文档的一项P3旧缺陷现在时表述已消歧；集中返修
1轮（仅文档）。9路径编码/链接/diff-check通过；未运行provider/
JVM或无关全量。验收结果文档增量不改受测代码，按范围复用已有测试。

此片仅证明同一实例公开接口不重绑定。后继真正Lineage身份/parent/namespace、
原mapping合法发行、持久存储分配、独立认证/current/期限非撤销供给、完整发布
审计、治理与C3整体仍开放；不能把local-binding-match提升为真实actor或授权。
