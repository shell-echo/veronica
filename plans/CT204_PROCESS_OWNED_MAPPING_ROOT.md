# CT204 映射根句柄的进程归属

## 状态、缺口与实际可达范围

`accepted / process-owned-mapping-root-subset`。当前实际消费者仍仅本候选测试；
没有真实Lineage服务、原owner可信根配置、独立认证/current producer或跨进程
来源读取通道。source_binding只锁架构/工具，不认证运行中的Lineage根。真实
原根供给和跨进程认证正面结论继续停止，不用PID/路径/对象引用替代。

前片只约束本进程显式expected_storage引用。本片实施前MappingStorage未记录
创建进程；fork继承后该引用比较仍可成立，原连接可能被继续访问。SQLite要求
子进程另开连接，不能使用或关闭父进程继承的连接。所选有限片为根句柄进程
归属检查，不是来源认证。测试禁止子进程实际触碰继承SQLite连接，用纯Python
tripwire验证拒绝位置，另以exec新解释器/新连接验证合法独立会话。

## Scope 与 Non-goals

- MappingStorage记录构造进程；根事务入口先检查进程，再触碰连接。根和journal
  的connection getter同样拒绝继承句柄；内部仍使用原私有连接，不从getter挑库。
- 事务yield后再次核进程，子进程不得commit；异常路径仅在创建进程内回滚，
  子进程不查in_transaction、不rollback/close父连接，保留原异常传播。
- allocate/open、snapshot/read_current/apply经同一事务入口保护，不复制各writer
  的业务/SQL。完整Binding/expected root、根内分配、CAS/intent和字节格式不变。
- fork子进程的本地对象相等不能成为跨进程可移交来源。原进程继续可用；合法
  新进程应另开连接、构造并显式选择自己的根，再进行原本地owner操作。
- 不建立跨进程认证协议、Root ID、PID authority、IPC服务、凭据、catalog或
  自动重连；不证明物理库身份、root原始合法性/非撤销/期限或治理准入。
- 调用方仍负责raw连接来源与生命周期；拿继承raw连接重新包装成新根、直接
  调SQLite/改私有字段或fork发生在SQLite调用内部等任意同进程代码不受此封装
  保护。不能把PID检查当OS隔离或原来源认证。无真实reader/服务/生产运行。

## 权威输入与成熟方案比较

唯一架构仍为[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
及独立[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。member00身份/存储
分离，member01逻辑Lineage writer/原子成员，member04独立原供给及reader/current
信任，member08当前/事务失败纪律仍适用；完整包/ADR不由本页摘要替代。
[CT203](CT203_EXPECTED_MAPPING_ROOT.md)、[来源评估](contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
及[候选说明](../spec/contract/source_inputs/service_account_mapping/README.md)提供边界。
这些输入不为PID或本地句柄授领域authority。

[SQLite fork说明](https://www.sqlite.org/howtocorrupt.html)要求子进程自行打开连接，
[SQLite隔离说明](https://www.sqlite.org/isolation.html)允许独立连接按事务观察已提交
变化。它们仅为框架资源机制依据，不是Veronica架构来源。比较成熟
[SQLAlchemy进程池处理](https://docs.sqlalchemy.org/en/21/core/pooling.html)：其连接池/
进程检查解决复用连接生命周期，但当前单根直接使用sqlite3、无pool；引入新ORM/
依赖并不能供给缺失的原根信任。本片用已有标准库getpid与原事务入口实施相同
必要资源约束，不自建连接池/认证协议、不增依赖。原准入工具/SQL布局/schema/
源锁、完整r31及旧原生现场保持。

原始连接finalizer不受组件PID守卫控制：[CPython 3.13实现](https://github.com/python/cpython/blob/3.13/Modules/_sqlite/connection.c)
在GC/解释器退出可关闭原始连接。因此caller必须避免child回收/正常finalize
继承连接，例如在受控fork后exec/_exit，或在创建连接前完成fork。本片不保证
一般fork child正常Python退出安全，不能用guard代替这条原连接生命周期前置。
测试不运行这条不安全路径。该原实现仅为机械边界证据，不提升根认证。

## 所有权、白名单与验证

主会话唯一writer，负责架构判断、关键实现、整合验收；只读取证者不参加最后
双审。两名未参与设计/实现的reviewer先按原目标/职责和SQLite原机制列正常/
边界/失败先验，再核精确candidate、断言/证据，不递归。baseline临时会话锁定。

白名单9路径：本计划、STATUS.md、plans/README.md；plans/contract_foundation/
PROCESS_OWNED_MAPPING_ROOT.md、CT204_REVIEW.md、SERVICE_ACCOUNT_MAPPING.md；
spec/contract/source_inputs/service_account_mapping/README.md、local.py、tests/test_mapping.py。
scratch仅plans/contract_foundation/.checks/ct204-20261030/与测试自有临时目录。
不改AGENTS/accepted包/旧计划、SQL/JSONschema/source锁/launcher/其它候选或原生现场。

先以真实fork+纯Python连接tripwire复现旧根未在连接触碰前拒绝；不读取继承
SQLite来复现。修后覆盖所有公共读写/分配/getter入口、事务fork后commit拒绝
及异常路径不触碰连接，原进程可继续；事务边界用Python记录器避免child碰
SQLite。独立exec新解释器/新连接在自有临时磁盘库应用限制，父进程观察已提交
结果。所有测试child有pipe/等待超时，正常_exit不运行继承连接finalizer；仅
超时收敛自有child，不处理无关进程。不运行网络/provider/JVM。

当前和无Git/缓存28文件源树运行相关suite；原46项保留，加强进程边界并核
原工具/r31前后与39保护输入。路径/编码/链接/git diff --check与精确双审后
提交推送/PR合并，核合并树和本地/实际远端一致，清理本片已合并分支。按未变
范围复用有效证据，不重跑无关全量或native。

## 停止、Rollback、偏差与剩余风险

若需真正root发行/来源认证、跨进程签名/当前证明、原reader或新公共Contract
才能接受，停止相应正面声明，先补原owner输入并更新计划；输入/锁漂移、未闭
finding、未知child状态/副作用或范围变化停受影响后继。回滚用新显式提交/
独立后继，不重写共享历史；初次交付后最多两轮集中返修。真实身份/parent/
namespace、mapping合法性、可信根原始供给/认证/current非撤销与期限、跨进程
来源协议、完整发布审计、治理和C3整体仍开放。只接受原根句柄进程生命周期。

## 验收结果

所选组件API进程边界实现及验收完成：修前47项中1失败，child只到Python
tripwire而未触碰继承SQLite；修后当前及无Git/缓存28文件独立源树各52项
通过，无跳过。原46测试方法体AST完全相同，新增6项及自有child超时回收、
独立exec真实磁盘提交观察通过。39保护输入与原SQL/JSON schema/源锁/工具
保持，9路径/编码/本地链接/diff-check通过。两路独立代码/断言/证据审查各
P1/P2/P3及blocker/major/minor均0/0/0，无必要finding，集中返修0轮。结果文档
明示raw finalizer/一般fork退出不受保护，不提升为来源认证或一般fork安全。
受测代码字节未变，按范围复用证据；未重跑native或无关全量。原可信根供给、
跨进程来源认证及C3整体仍开放。
