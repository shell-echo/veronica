# 无诊断类的原生 UUID 配置

由[CT197](../CT197_NATIVE_UUID_CONFIGURATION.md)管理，属于Repository配置验证。
[CT196](FIRST_USE_OBSERVATION.md)已取得诊断实现的首用栈与受控生命周期正例，
本片验证不加入本项目诊断类时的独立启动。结果不等同对象级选类/首次读取见证。

## 原输入与验证方式

复用[原三包准入](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)、[六JAR锁](../../tools/auth_probe/runtime_properties.lock.json)
及[原脚本锁](../../tools/auth_probe/startup.lock.json)，Keycloak26.8.1和Temurin21.0.13+9
不变。原PGP、完整传递许可/安全审查缺口继续限制为可信开发机、无秘密短时
loopback；完整通知/JDK legal保留，不引入新外部制品。

原[Narayana UuidProcessId](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/internal/arjuna/utils/UuidProcessId.java)
通过UUID折为有符号32位值，仍有碰撞风险。本片通过已验证的原JAVA_OPTS短bean
属性配置它，仅用于有限配置实验，不推荐生产身份/恢复策略。不新增Java类、
JAR、agent或调试transport，也不以额外读取探针确认运行时Bean。

[控制器](../../tools/auth_probe/native_uuid_probe.py)先从已核原包展开新私有根，
全部Keycloak文件内容/目录集合与原ZIP比较；只读校验已确认原包含505文件、
14目录，实际新根仍须再核。providers成员/字节/模式保存为同次前置，任何额外
JAR、class、目录、软链或内容漂移都拒绝。原包与运行后JAR均检查本项目诊断
命名空间缺席，原六JAR/脚本保持。原厂重增强和临时状态只允许写新实例。

## 共用启动构造与保持范围

provider_lifecycle.native_launch集中构造原start-dev命令和最小环境，不执行进程
或写文件。默认CLI保留JAVA_HOME选择，首用诊断和本片固定私有JAVA；参数顺序、
值和环境插入顺序保持。原supervise、discovery、prepare、组/端口清理等函数AST
未变，共用构造重建CT196实际原始argv/env哈希一致，未重跑其native调用。

新入口仅设置原UuidProcessId短bean属性，无诊断目录或附加classpath。仍为
dev-mem/local cache、预选IPv4 loopback HTTP，health/metrics关闭、无管理员；
复用原120秒、固定公开GET及GET前后归属复核、5秒TERM宽限。出现额外监听、
不符discovery、KILL或unknown均不能通过，不自动重启。只在确认清理后核
providers/诊断命名空间、JDK完整性；unknown不伪造不变结论。

## 当前验证与剩余项

新增12项离线测试当前及无Git/缓存/旧scratch源树各通过；受影响首用13项在两
源树均通过，以上JVM/OS/HTTP均mock。原生命周期完整45项通过，包含合成Python
端点的真实OS路径；这不是Keycloak结果。两个原短期限用例曾被ps/lsof先超时
打断，已隔离其启动成员观测，保留真实sleep/清理与原deadline/no-GET断言；
过期用例仍保留延迟监听，独立观测超时/真实端点覆盖保持。失败记录保留。

旧业务/架构机器证据按未变范围复用；原包/七旧JDK、旧CT192–196原始结果与
保护输入前后分开核验。执行前独立双审各0/0/0后，唯一一次原配置运行已完成，
见[审查](CT197_REVIEW.md)。

| 实际项 | 结果 |
|---|---|
| 调用 | 控制器exit0/44.253s；原kc.sh实例66761，39.001s |
| 初始发行内容 | 505文件/14目录，库存摘要与原ZIP独立重建结果相同；providers仅README |
| 监听/公开GET | 57样本仅末两次见同一PID/PGID66761、FD249、127.0.0.1:50282；固定discovery的issuer/token_endpoint经原控制器校验 |
| 正常停止 | TERM/143，无KILL，组空、端口可重绑 |
| 无诊断类边界 | 运行后486个JAR及松散路径无本项目诊断命名空间；providers唯一原README及字节/0600模式保持 |
| 新JDK | 459文件/550条目，内容与原TAR相同、权限符合data_filter后的安全提取结果 |

原命令/环境哈希与同次launch/expected记录独立重建相符，唯一process实现选项
为原UuidProcessId；这是配置意图，不是Bean对象类型采集。原六JAR/脚本、三包、
七旧JDK、旧原始记录、保护125/17/56/4、26CSV/binding和原工具前后通过。
9份实际原始快照保持，实际结果独立双审各P1/P2/P3及blocker/major/minor均
0/0/0，无必要finding。无编译、独立组件或诊断JAR；实例已停止，额度已用完。

只证明该给定无本项目诊断类配置的有限运行，不直接证明
实际Bean实现/取值、最早读取、完整无插桩路径或旧FD因果。CT189原配置旧失败
不改标，真实认证/治理/current、合法A/B及C3整体仍开放。
