# Provider 监听的有限静态来源核查

[CT190](../CT190_LISTENER_PROVENANCE.md)只读原精确发行包及对应官方源码，不执行
JVM/JAR/Keycloak。当前结论是**实际 TCP listener 来源仍未知**；本报告不授予
新启动、不放宽允许集，也不改变 [CT189 blocked](CT189_REVIEW.md)。

## 原事实与证据层级

原两次实例均被允许集拒绝，未取得 discovery readiness，TERM 后需 KILL 才清理。
首轮未保存拒绝地址；恢复轮保留本组 `127.0.0.1:64331`。两次均未独立保存预选
HTTP 端口，不能重建两端口关系。日志出现 DBus native-unixsocket transport
marker，只证明该日志出现，不证明它创建了所见 TCP socket。

原 [catalog](../../tools/auth_probe/artifacts.lock.json)的 ZIP 大小和 SHA 重算匹配；
在 ZIP 内以标准库读嵌套 JAR，核目标 class、POM/manifest、服务注册和摘要。
原包字节存在是一级事实；同版本官方源码条件是技术参考，未完成源码到发行
class 的可复现构建证明；实际调用/配置和 socket 创建栈仍是另一个未知层级。
静态字符串扫描不等于 Java 调用图，也不保证发现全部来源。

## 有限候选与条件

| 原包内组件 | 可证的源码条件与适用边界 |
| --- | --- |
| DBus 5.2.0 core + native-unixsocket | 原服务注册指向 `NativeTransportProvider`，其支持类型为 UNIX；[`bindImpl`](https://github.com/hypfvieh/dbus-java/blob/29dbfbb1abbaa2cdef9d38a04a9a10067a75f9cf/dbus-java-transport-native-unixsocket/src/main/java/org/freedesktop/dbus/transport/jre/NativeUnixSocketTransport.java#L73-L82)使用 `StandardProtocolFamily.UNIX` 和 UnixDomainSocketAddress。可排除该直接 bind 路径作为 TCP 创建点，不能排除间接触发其它组件。 |
| Quarkus core-deployment 3.40.1 / DevModeCommandLineBuilder | [`configureDebugging/getRandomPort`](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/core/deployment/src/main/java/io/quarkus/deployment/dev/DevModeCommandLineBuilder.java#L510-L644)先处理 port<=0，再判断 debug=false；因此后者不能单独排除随机端口路径。未禁调试时的端口占用重试也可调用 getRandomPort，短暂创建、关闭 `ServerSocket(0)`。JAR 存在不证实际调用，Keycloak start-dev 不能直接等同此开发模式启动器。 |
| Keycloak model-infinispan 26.8.1 / JGroupsConfigurator | [`configureJGroups`](https://github.com/keycloak/keycloak/blob/24ed1dadf3f246a555adb6d3d4a99e9b3003fb3b/model/infinispan/src/main/java/org/keycloak/spi/infinispan/impl/embedded/JGroupsConfigurator.java#L119-L159)在 holder transport=null（local）时早退，非 local 才继续发现/TLS 和 TCP/FD_SOCK2 配置。该类没有 createServerSocket 方法；原命令要求 cache=local，不等于已观察实际 holder 或下游运行调用。 |
| H2 2.4.240 / NetUtils、WebServer | [`WebServer.start`](https://github.com/h2database/h2database/blob/c8eb81be7a30786b7534377a7e475bdaa08aeeb8/h2/src/main/org/h2/server/web/WebServer.java#L410-L415)显式调用 [`NetUtils.createServerSocket`](https://github.com/h2database/h2database/blob/c8eb81be7a30786b7534377a7e475bdaa08aeeb8/h2/src/main/org/h2/util/NetUtils.java#L159-L209)。内存数据库与服务模式是不同维度；原 dev-mem 配置不证 WebServer.start 已执行，也不证明所有服务路径未执行。 |

上述源码均按固定版本对应来源核查，外部链接只是技术 provenance。DBus 原包
manifest 的 Git-Revision=29dbfbb 与固定源码一致。原 Temurin 包内 src.zip 的
`java.base/sun/nio/ch/PipeImpl.java` 委托 `IOUtil.makePipe`；未追完本机 native
调用，不能用其它平台的 pipe/socket 实现归因本次 Darwin 监听。其余 JDK 内部、
JGroups 下游及其它组件未穷尽，不能声称已排除全部候选。

Quarkus 与 H2 的固定源码分别由官方 [3.40.1 tag](https://api.github.com/repos/quarkusio/quarkus/git/ref/tags/3.40.1)
和 [version-2.4.240 tag](https://api.github.com/repos/h2database/h2database/git/ref/tags/version-2.4.240)
核对到表中源码位置，不用默认分支冒充原版本。

## 原包定位

下列 JAR 均位于原 ZIP 的 `keycloak-26.8.1/lib/lib/` 下，名称中的版本与原
metadata/class 核对。摘要是供应商制品内字节 provenance，不是领域信任根。

| 相对路径 | SHA256 |
| --- | --- |
| main/com.github.hypfvieh.dbus-java-core-5.2.0.jar | `9dfadd65bdfec2154ccf23039f9ae6239dc625735b933653d9403e11c2c9cf10` |
| main/com.github.hypfvieh.dbus-java-transport-native-unixsocket-5.2.0.jar | `efeb82fecd6e176e5e9f63fb6d6775f19c194584bf001fd579a1a5b560bbf061` |
| deployment/io.quarkus.quarkus-core-deployment-3.40.1.jar | `3a843dd7e1e521ee096a53a1f540a5756f441137d9704df1a3d4018fbe315154` |
| main/org.keycloak.keycloak-model-infinispan-26.8.1.jar | `b000ce9ff8aaa3e422fddc8ffbc821fc27116d37ae779dab3d4bce206394eedf` |
| main/com.h2database.h2-2.4.240.jar | `b5226b45e9a457b648986e1b248ded80e0a2d13dea63eb250901a287f30ab91f` |

## 预期记录和恢复前置

未来另行准入的新实例会先独占生成私有 `expected.json`，再检查端口并启动；
记录包含预选端口、固定 discovery/issuer/token URL、唯一允许 listener 以及实际
传给 Popen 的 argv 摘要。同次返回结果和 unknown 清理 marker 带相同预期；
记录的 phase=prelaunch 只表示计划，不声称进程已启动。记录失败或冲突零启动。
仅摘要 Popen argv，不包含环境或 shell 展开后的完整 JVM 命令，不是配置认证。
旧实例记录不修改，不能用未来字段给旧样本补造预期。

下一有限恢复计划需先确定如何在原保护边界内取得预选目标与实际 socket 的
同次关联及创建来源，再独立审查运行/退出前置；若需要新的观察机制、准入规则
或运行参数，先评估后另行规划。本报告不允许任意 loopback、自动恢复或再次
启动。PGP、完整传递许可/安全认证、真实身份/治理/current 与合法 A/B 仍开放。
