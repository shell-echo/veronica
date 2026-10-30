# CT201 单映射实例的固定存储连接

## 状态、权威缺口与实际可达范围

`accepted / fixed-mapping-connection-subset`。CT200要求显式完整预期Binding，
已拒绝不同canonical context串源；同context存储替换仍不在其证明范围。
修复前的MappingStore把构造参数保存为可重赋值的公开connection，事务/快照/写入
随后均从它取连接。修复前把已有受限实例的该属性换成另一同context自洽库，可以
让后续检查观察另一套历史。此为owner内部实际可达路径，非已证生产越权。

仓库调用方仍仅本候选测试，没有真实Lineage服务、存储分配producer或已授权
持久allocation契约。r31规定逻辑writer/事务义务，不规定物理部署/数据库拓扑。
不能借BP04 Workspace Binding、库内自发UUID、文件路径或连接ID充当原分配权威。

选定有限修复：固定一个MappingStore构造时已经由原owner选定的连接，公开
connection仅提供读取，内部存储操作直接使用同一私有已选连接。只证明实例内
连接绑定不被公开属性重赋值/删除或展示getter替换；不实现真正持久分配producer。

## Scope 与 Non-goals

- 沿用已有私有context封装方式固定连接；不增加第二个wrapper/registry/Binding
  类型、兼容写setter或重新分配API。已有读取connection的调试/owner用法保留。
- transaction、_snapshot和apply均使用构造时同一连接；context、当前比较、
  record/restrict/幂等/原子intent与schema/源锁/编码字节不变。
- 用同context两数据库实际复现：A已有restriction，B只record；公开重绑定曾
  令原实例观察B局部match。修后拒绝重绑定/删除，原实例仍受限；写入仍归原库，
  只读连接不能被升级为可写连接，关闭原连接后失败而不自动挑另一库。
- 两个不同连接访问同一真实磁盘库的现有并发/current语义保持，不把Python
  连接身份归一化为平台事实、全局store ID、权威来源或物理fence。
- 不防同进程代码任意修改私有属性/方法或用SQL/deserialize/backup重写完整库，
  不检测底层文件替换/恢复；另造同context实例、跨重启重新分配仍不能认证。
- 不启动provider/JVM/网络，不造真实身份/namespace、分配记录、治理许可、
  A/B披露或C3完成证明。调用者仍负责原连接生命周期及真实来源/存储供给。

## 适用权威输入与成熟方案

唯一架构仍为[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)，
独立预期在[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。member00身份/
lineage/actor非授权；member01 Lineage唯一writer及同key原子成员；member04独立
trust/current和精确reader前置；member08不改写历史恢复正面结果及当前比较。
完整相关ADR保留，这些要求不赋予新的物理存储分配authority。
[CT200](CT200_BOUND_MAPPING_READ.md)、[当前来源评估](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
及[内部候选](../spec/contract/source_inputs/service_account_mapping/README.md)提供范围。

已有Python只读property/私有连接、SQLite事务和JSON/JCS足以固定已选连接；
不需要新框架/依赖。对比只核context/Digest不能区分同context自洽库；库内UUID
可复制，不能独立认证；另建持久catalog/文件身份/fencing会引入当前缺失的原
供给及生命周期，超出本片。选择最小封装修复，不把框架对象当平台Contract。
原已准入CPython/SQLite/工具及完整r31/源绑定/Schema保持。

## 所有权、白名单与验证

主会话唯一writer，直接负责关键实现、整合及验收；只读取证代理不参与最终
双审。两名未参与设计实现reviewer先据原需求/r31列正常、边界、失败先验，再
审精确candidate和实际断言/证据，不递归。临时execution baseline只在会话中锁定。

白名单共9路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
FIXED_MAPPING_CONNECTION.md、CT201_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md、local.py、tests/test_mapping.py。
scratch仅plans/contract_foundation/.checks/ct201-20261030/及测试原有自有临时目录。
不改AGENTS、accepted包/旧plan/schema/锁、其它候选或旧原生现场。

验证至少git diff --check、路径/编码/链接；先复现同context公开重绑定后的
状态变化，再测修后限制保留、原库写入、公开删除/替换拒绝、展示getter不
重定向内部连接、只读权限不升级、关闭原连接不fallback。保留原28项的完整
Binding/跨context/alias、事务/重开/两连接/WAL/readonly/损坏等断言；当前和
无Git/缓存源树执行，launcher前后核精确r31与原工具，旧39保护输入保持。
未影响旧证据复用，不运行Keycloak/JVM或无关全量。双审完成后提交推送/创建并
按本次用户明确授权合并PR，核精确合并树/本地远端一致和本片分支清理。

## 停止、Rollback、偏差与剩余风险

如发现其它真实consumer/公共兼容、必须重分配/迁移或新原事实，来源/锁漂移、
必要finding未闭、未知副作用或scope实质改变即停受影响路径，先更新计划。
Rollback用新显式提交/独立后继，不重写共享历史。初次交付后最多两轮集中返修。
真实持久存储分配和合法重启/重连供给、same-context新实例/完整存储重写、原
身份/parent/namespace、来源认证/current非撤销/期限、完整发布审计、治理和C3
整体仍开放。此修复不是SQL/进程隔离、源认证或物理数据库身份/fence证明。

## 验收结果

修前同context换库反例在29项中1失败；修后当前及无Git/缓存28文件独立源树
各33项通过，无跳过。39保护输入、原schema/源锁/工具及受测代码字节保持；
9路径编码/本地链接和diff-check通过。两路独立审查各P1/P2/P3与blocker/major/
minor均0/0/0，无未关闭必要finding；最终文档复核的一项P3旧缺陷现在时措辞
已改为修复前背景，集中返修1轮（仅文档）。仅接受实例公开接口固定连接的
有限范围，原持久分配和真实输入缺口不变。未运行provider/JVM或无关全量。
