# 映射根进程归属独立审查

[计划](../CT204_PROCESS_OWNED_MAPPING_ROOT.md)与[边界](PROCESS_OWNED_MAPPING_ROOT.md)
限定范围。主会话唯一writer；两位未参与调查/设计/实现的reviewer先据原目标、
完整r31职责及SQLite原机制列正常/边界/失败先验，再核精确candidate和真实断言/
证据。只读取证者未参加最后双审，PID不能代替来源认证。

两路审查各P1/P2/P3和blocker/major/minor均0/0/0，无必要finding。先验正常为
原进程根可读写、新exec进程新连接可见已提交cut；fork继承引用即使相等也须
在连接访问前拒绝，事务中fork后不commit/检查或rollback父连接；超时仅回收
自有child。r31独立来源/owner职责不提供根认证，SQLite原机制不允许child使用/
关闭父进程继承的连接，这些预期不由作者的运行结果倒推。

代码在构造保存PID，事务入口及root/journal getter先检查，yield后再核；异常
路径只有原进程查询in_transaction/rollback。没有把PID放入领域字节或当Root
ID，没有自动重连、pool或认证协议。原46测试方法体AST完全相同；新增6项用
真实fork加Python tripwire/事务记录器证明API拒绝和两收尾路径零连接访问，
_exit不触发继承finalizer；有界pipe/输出/waitpid轮询和超时case回收自有child。
独立exec则用新连接真实提交restriction，父进程读当前并拒旧cut。

修前47项中1失败，child只到isolation_level tripwire，没有原生继承SQLite
调用；修后当前及无Git/缓存28文件源树各52项通过，无跳过。12项受测字节、
39保护输入、源树运行文件及9路径/编码/链接/diff-check通过。两reviewer只读，
未重跑共享测试/child/native，集中返修0轮。结果文档不改受测代码，按未变
范围复用已有测试，不声称全量或真实认证/治理服务端到端通过。

审查明确API guard不能拦原始sqlite3.Connection的GC/解释器退出finalizer；
调用方须避免child finalize继承连接。一般fork child正常退出安全、继承raw
重包装/直接SQLite/私有代码、原可信根供给/跨进程来源认证/current、真实身份/
完整发布审计/治理及C3仍开放。该原始生命周期风险不被PID检查消除；只接受
组件API的进程归属拒绝，不声明一般fork安全、物理fence或OS隔离。
