# CT202 owner根内的稳定映射分配

## 状态、剩余缺口与实际可达范围

`accepted / owner-root-mapping-allocation-subset`。前片固定单实例构造连接；
本片实施前，不同实例可从另一同context数据库构造，并各自报告局部match。真实调用方
只有本候选测试，无Lineage服务、原owner分配或独立source认证producer。
完整r31规定逻辑authority唯一writer/原子义务，不指定数据库拓扑或可信根。

本片选择一个可实现的有限本地生产者：原owner必须预先另行选定可信SQLite
根连接；该根内按完整canonical context唯一持久分配日志。重复分配和不同
实例打开同context必须读取同一已分配日志，不能重新初始化已知restriction。
重开正确根后可继续该日志；打开缺失context必须失败而不隐式分配/换库。
根本身的真实权威/跨根唯一、整个根替换恢复和外部来源认证仍未提供。

## Scope 与 Non-goals

- 新MappingStorage唯一负责owner根连接、根初始化、显式allocate和open；
  MappingStore只持有根与冻结context，负责该日志业务。移除原raw connection+
  create构造入口，实际调用方迁移，无兼容wrapper/自动迁移或新重分配API。
- 原SQLite根内meta以canonical Context JCS bytes为唯一键，events以context+
  sequence和context+idempotency为唯一键。按context隔离所有读、预算、CAS和
  幂等；各context仍仅record/restrict两事件，Cut/Command/Binding字节不变。
- 显式allocate在BEGIN IMMEDIATE下检查/分配，验证完整结果后提交；已分配
  日志只返回当前状态，不改写/恢复；open只读取既有分配。根初始化只接受空库。
  原限制/事件/anchor/intent仍同根同事务，不用多个数据库拼接原子性。
- 同根不同连接/实例和重开共享分配，两个不同context即使selector/idempotency
  相同也隔离；同context重复allocate和竞争不产生第二日志或抹掉限制。
- 根/实例连接保留只读getter；事务与写入使用原已选根。readonly、关闭、损坏、
  缺失/unsafe配置失败不fallback；实际旧WAL/竞争/回滚/current要求保持。
- 不新建持久registry/第二数据库、随机身份、文件身份校验、路径路由或权限。
  不防私有Python篡改/任意SQL整根改写/文件替换；另选不同根仍可自洽，不认证。
  不运行provider/JVM/网络认证，不发行真实Lineage身份或治理许可，不提升C3。

## 权威输入与成熟机制比较

唯一架构为[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
和独立[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。member00同外部身份
不合并产品身份、存储副本非owner；member01逻辑Lineage sole writer、uniqueness/
lineage/current及持久publication原子义务；member04独立来源/current认证；
member08历史不可改写、当前比较和事务失败纪律。完整包/相关ADR继续适用，
不从这些规则推出物理分配authority。前置范围见[CT201](CT201_FIXED_MAPPING_CONNECTION.md)、
[来源评估](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)及[候选说明](../spec/contract/source_inputs/service_account_mapping/README.md)。

沿用已准入SQLite唯一键/事务与原JSON/JCS；同根分区即提供可测局部唯一分配。
只固定实例连接不足以生产分配；可复制库内UUID/路径/inode不足以认证根；
另建catalog和每context物理库会增加跨库原子/崩溃孤儿义务。选择单根内canonical
键，不复制writer实现，不新增依赖/公共Contract。原schema/source绑定/launcher、
工具与完整r31保持；SQL私有布局直接更换，不兼容未发行旧候选持久库。

## 所有权、白名单与验证

主会话唯一writer，直接负责实现/整合/验收。只读取证者不参与最终验收。
两名未参与设计/实现的独立reviewer先据原目标/r31列正常、边界、失败预期，
再审精确candidate和实际断言/源树证据，不递归。execution baseline临时锁定于
本任务上下文，不写tracked文档。

白名单9路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
OWNER_MAPPING_ALLOCATION.md、CT202_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md、local.py、tests/test_mapping.py。
scratch只plans/contract_foundation/.checks/ct202-20261030/与测试自有临时目录。
不改accepted包、AGENTS、旧计划、JSON schema/锁/launcher、其它候选或原生现场。

先用实际两库复现原raw构造可另行选择同context源，再验证移除该入口及根内
稳定分配；当前和无Git/缓存独立28文件源树运行全部相关组件测试。覆盖重复/
并发分配、同context双实例/磁盘重开保持restriction、跨context相同selector和
idempotency隔离、missing open不创建、readonly不隐式write、分配故障/触发器回滚、
原33项的Binding/alias/unsafe/WAL/竞争/故障检查迁移并保持或加强。验证至少
路径/编码/链接/git diff --check、r31/原工具前后核验、原39保护输入。测试证据
按受影响字节范围记录复用，不重跑无关native/整仓。双审后提交推送/PR合并，
核精确合并树和本地/实际远端一致，清理本片已合并分支。

## 停止、Rollback、偏差与剩余风险

若需原owner根权威/跨根证明、外部contract/真实consumer兼容、迁移/restore或
新领域事实才能接受，则停受影响正面声明；输入/范围变化先更新计划，锁漂移、
未闭finding或未知副作用停止后继。Rollback为新显式提交/独立后继，不重写共享
历史；初次交付后最多两轮集中返修。真实身份/parent/namespace、mapping合法
发行、根分配来源/独立认证/期限非撤销/current信任、完整发布审计、治理与C3
整体仍开放。同根局部producer不等于真实Lineage服务或跨根唯一/物理fence。

## 验收结果

实现及所选有限范围验收完成。修前新要求raw构造反例34项中1失败，原33项
通过；修后当前及无Git/缓存28文件源树各41项通过，无跳过。原33业务断言
迁移保留、新8项实际SQLite分配/隔离/回滚/重开检查通过。39保护输入与原
schema/源锁/工具保持；9路径/编码/本地链接/diff-check通过。两路独立实现/
断言/结果审查各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding，集中
返修0轮。结果文档不改变受测代码，按范围复用有效证据；未重跑无关全量或
native。只接受同一另行可信根内的局部分配，真实根供给/跨根认证及C3不关闭。
