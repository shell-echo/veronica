# 有界关联诊断的验证与独立审查

`accepted / bounded-correlation-diagnostic-subset`。范围见 [CT192](../CT192_BOUNDED_CORRELATION_DIAGNOSTIC.md)，
实际关联与局限由[诊断](PROVIDER_CORRELATION_DIAGNOSTIC.md)记录。

两位未参与设计/实施的复核者已从 CT189 的严格监听/请求/清理、CT190 同次预期
与 CT191 完整观察列先验场景，覆盖原包/旧组/目录前置、一次调用、拒绝前留证、
期限/端口竞争/查询异常/清理未知及不同结论层级。执行前精确提交与真实结果
已分别核对，两路各 P1/P2/P3 与 blocker/major/minor 均 0/0/0，无必要 finding。

代码只转换 owned scratch 根及匹配的准入测试/说明。原 45 项控制器证据只在
实际未变观察/HTTP/清理范围复用；三项定向新测通过：新根与旧根/软链拒绝边界、
正常 OS 模拟就绪/TERM 停机、unknown 清理保留。另有普通及显式优化模式的
6 项调用器漂移负例，均在 marker/启动前显式失败；原字节恢复并独立重算。
这些是定向新测，未称新跑控制器全量，也不以模拟替代实际关联或真实就绪。

源码逐字差异仅 owned 根和其错误说明，测试其它函数 AST 保持；运行/采样/
HTTP/停止参数逻辑未变。原包大小/SHA、原工具 payload/mode、旧两次 JDK 与
结果/日志、125/17/56 保护集、26 CSV/binding 均复核通过；旧组为空、无清理
未知标记，本机平台及空间符合范围；执行前精确审查通过后才执行一次调用。

实际只有一次 start-dev 调用：expected P=55206；32 个 startup 样本仅末项非空，
owned 行 PID=PGID=29392/FD=183/127.0.0.1:55240，成员一致、全机可见 P 查询空，
窗口完整。两路均独立重算 expected/result 摘要、固定 argv 及样本/窗口；异常
规则严格拒绝、无 discovery GET，ready/passed=false。TERM 后 KILL、exit=-9，
控制器含清理 22.641s，整体 26.098s，只证失败清理，不证正常停机。

主会话实际重查组空、P/Q 无可见 owners 且可 bind，新 JDK 459 文件/550 条目
比原归档字节与过滤后模式通过；原 probe 964 payload/1072 mode、旧两次 JDK/
结果/日志、原三包、125/17/56 保护集、26 CSV/binding 及工具后验保持。复核者
另做只读 ps/lsof 和原字节/摘要核验，未重启实例；重新 bind 使用主会话已存
实际记录，不把未执行检查写作复核者新测。原架构/Contract 当前及分别仅包
无 Git 消费按未变范围复用。

九个 writer 路径、810 个本地链接/锚点、UTF8/LF 与 git diff --check 通过；实际
运行后未再修改控制器、测试或原始诊断记录，受测源码摘要与后验保持。

可接受的结论仅是有限同次关联诊断完成。CT189 正常生命周期仍 blocked，
Q 的创建栈/原因及安全性未知；不提升真实身份/治理/current、合法 A/B 或 C3。
一次性调用已消耗，不重试或回填旧结果。
