# 映射根句柄的进程归属

[CT204计划](../CT204_PROCESS_OWNED_MAPPING_ROOT.md)限定本次有限生命周期片。
唯一架构仍是完整accepted r31及独立[C1输入](BLUEPRINT_INPUT_SCOPE.md)，不以PID/
路径/对象引用发行Root事实、身份、来源信任、授权或平台Gate。

## 原供给与实际可达范围

[显式预期根](EXPECTED_MAPPING_ROOT.md)只比较本进程独立预选引用。当前实例化
仍仅本候选测试，未见真实Lineage服务、原owner可信根配置/认证producer、真实
consumer或跨进程合法来源读取通道。source_binding是架构/工具锁，不认证运行
中的根。r31 member00/01分离物理存储和逻辑owner，member04原供给/reader/current
信任不能由本地句柄、PID或同次响应自证；真实原根供给和跨进程认证仍缺。

本片实施前根未保存创建进程。fork继承source与expected引用后相等仍成立，
事务未在访问继承连接前拒绝；修前47项中1失败、原46通过。反例的child仅访问
纯Python tripwire而非SQLite，证明旧控制流到达连接属性；没有实际使用继承
SQLite证明越权/损坏。此缺口为资源生命周期边界，不推翻前片有限接受结论。

## 实现、依据与范围

根保存构造PID，统一_check_process在事务入口及root/journal的connection getter
先于连接访问拒绝继承句柄；事务yield后再次核进程，子进程不能commit。异常
路径只在创建进程中查in_transaction/rollback；child保留原异常，不cleanup或
close继承连接。已有allocate/open、snapshot/read/apply仍经同一事务入口，不
复制业务writer。显式expected_storage及完整Binding/current、根内分配、SQL/
JSON字节/schema和源锁保持。原进程可继续；新进程应另开连接及显式选择新根。

[SQLite原fork规则](https://www.sqlite.org/howtocorrupt.html)与
[独立连接隔离](https://www.sqlite.org/isolation.html)是机械约束依据；对比成熟
[SQLAlchemy进程池策略](https://docs.sqlalchemy.org/en/21/core/pooling.html)，当前没有
pool，增加ORM不能补缺失根信任。故仅用标准库PID检查与既有事务，不新增依赖/
池/认证协议。这些外部说明不是Veronica架构或领域事实来源。

这只约束已构造句柄的创建进程；PID不是持久身份/认证材料。不能检测把继承
raw连接重新包装成新根，也不阻止直接SQLite/改私有Python或SQLite调用内部
fork等任意代码。调用方负责原连接的进程本地性、生命周期和可信根供给；
自动重连、物理库识别、跨进程来源认证/非撤销/期限/current治理均未实现。

PID guard只覆盖组件API，不拦原始连接的GC/解释器退出finalizer。
[CPython 3.13源码](https://github.com/python/cpython/blob/3.13/Modules/_sqlite/connection.c)
展示该路径会关闭连接；child必须避免finalize继承连接，例如受控exec/_exit或
先fork后开连接。一般fork child正常退出安全未验证且不受本片保证，不能把
组件拒绝误当raw连接生命周期自动解决。测试不执行这条不安全原生路径。

## 当前验证与后继

当前52项通过，原46项保留，新增六项：fork后引用仍匹配但连接访问前拒绝、
全部公共入口/getter拒绝、事务进入后fork不commit/rollback、body异常传播且
child不检查连接状态，以及独立exec/新连接实际提交restriction供parent读取/
拒绝旧cut。fork仅用Python连接tripwire/事务记录器，不在child操作继承SQLite；
child有pipe/输出/等待上限，_exit避开继承finalizer；新增超时反例验证仅自有
child经信号和有界waitpid轮询收敛，不留下未知child状态。
独立无Git/缓存28文件源树同样52项通过；两路精确candidate审查各P1/P2/P3与
blocker/major/minor均0/0/0，无必要finding，集中返修0轮。原46测试方法体AST
逐一不变，39保护输入/受测字节及9路径/编码/链接/diff-check保持。结果文档
按未变范围复用有效测试，不声称最终版本重新全量。
不运行provider/JVM/网络认证或无关全量。新exec测试为合成原身份下真实本地
SQLite事务，不是真实认证/治理服务端到端。

原Lineage身份/parent/namespace、mapping合法发行、可信根原始供给/来源认证/
current/期限非撤销、跨进程来源协议、完整发布审计、治理与C3整体仍开放。
本片接受范围只为根句柄进程生命周期，不是物理fence或OS安全隔离。
