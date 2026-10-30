# Narayana process-id 机制与有限合成验证

本记录由 [CT193](../CT193_NARAYANA_PROCESS_ID.md) 管理，只是 Repository 技术
调查。CT192 的实际自有组监听为 127.0.0.1:55240，预选 HTTP P=55206；创建者
仍未知。旧日志无 HTTP listening/JDWP/JGroups 地址标记，不能凭日志缺项排除
组件。旧同类字符串扫描漏掉的直接 ServerSocket 引用包括 SocketProcessId；
此处把它列为强机制候选，未追认旧 FD183 的实际创建来源。

## 来源、原字节与许可

复用 [原工具准入](AUTH_PROBE_TOOLCHAIN_ADMISSION.md) 的完整原三包，不重新
下载可执行制品。新增 [组件锁](../../tools/auth_probe/narayana.lock.json) 精确
固定原 ZIP 的 Narayana JTA 7.3.4.Final（1,670,549 字节）和 JBoss Logging
3.6.3.Final（62,672 字节）两成员及 SHA-256。JAR 的 Maven 元数据/原 publisher
报告与版本一致；Narayana manifest 的 Scm-Revision=47b67 对应官方发布源码。

Narayana 的[精确源码 POM](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/pom.xml)
及[LICENSE](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/LICENSE)
声明 Apache-2.0，原报告为两组件分别保留 Apache-2.0 全文；Logging 原嵌入 POM
同样声明 Apache License 2.0。Narayana JAR 未找到独立 LICENSE/NOTICE 文件，
不声称其自带通知，也不用 Keycloak 根许可替代组件许可。全部原发行通知、
242 个 JDK legal 文件和完整第三方报告保留；只链接/读源码，未复制第三方实现
到 tracked 内容。夹具是第一方代码，二进制及外部源码仅留 ignored scratch。

原 PGP 未验、报告 best-effort、传递漏洞/许可独立认证未完成的限制继续存在；
不据此宣称供应链安全或生产准入。本次独立准入仅为可信开发工作站的短时、
无秘密合成组件执行：原 javac 仅解析两个锁定 JAR/编译第一方类，-proc:none、
无构建系统/网络 resolver；原 java 只执行这个类及两个锁定组件。升级任何组件、
改变 classpath/平台/生产用途均需重新核来源、许可、安全与退出边界。

## 原生调用与属性路径

[Utility](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/arjuna/utils/Utility.java)
在非 Android 环境默认选择 SocketProcessId；getpid 通过原 CoreEnvironmentBean
取得 Process 实现，再调用它的 getpid。[SocketProcessId](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/internal/arjuna/utils/SocketProcessId.java)
使用 InetAddress.getByName(null) 和 ServerSocket，默认端口 0、尝试数 1；持有
socket 并把实际 localPort 作为组件 id。原 class major=61，base 与版本17目录
中的该类字节相同；manifest 的 detectMultiReleaseJar 不等于标准 Multi-Release。

[CoreEnvironmentBean](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/arjuna/common/CoreEnvironmentBean.java)
与 [BeanPopulator](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/common/classes/com/arjuna/common/internal/util/propertyservice/BeanPopulator.java)
支持短 bean 属性 CoreEnvironmentBean.processImplementationClassName，优先于旧
FullPropertyName 别名；须在 bean 初始化前设置。UUID 模式通过这一系统属性
选择原 [UuidProcessId](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/internal/arjuna/utils/UuidProcessId.java)，
不是夹具手工制造 id。该实现将 UUID 折为有符号32位数，源码明确提示碰撞概率
增加；允许负值不代表安全唯一性，不推荐据此直接改变真实交易/恢复策略。

原包还含 Byte Buddy/agent；仅加载 agent 不给出 bind 栈，bootstrap 重转换和模块
边界需要额外实现。当前先用内建 provider/属性，避免自行生成身份或网络拦截器。
Quarkus 3.40.1 的 Narayana recorder 会复制系统属性并另行禁用 transaction
status manager；但原 Keycloak 初始化时机、覆盖关系、完整配置桥接及这次监听的
真实调用尚未验证。node-name/recovery 设置不能直接替代 process provider。

## 先验验证边界与当前结果

[第一方夹具](../../tools/auth_probe/ProcessIdFixture.java) 触发原 Utility/bean，
要求二者共用同一原实现和值，报告实际类、code-source、id、原端口/尝试数。
[控制器](../../tools/auth_probe/narayana_probe.py) 只在新私有根编译一次并依次
运行 default/uuid，各模式最多一次；default 失败就不运行 uuid。编译30秒，
每模式启动/观察15秒，JVM日志硬限8MiB，固定内存/CPU、禁 attach/perfdata/dump，私有
home/tmp/error。复用原控制器解包、ps/lsof、组清理；无 HTTP/连接/交易或 Keycloak。

正常预期来自上述原源码：默认模式两个实际采样须唯一 IPv4 loopback 监听、
PID/PGID 为本次自有组、地址端口等于原 id，且全机可见端口归属相符；UUID
模式须实际选中内建类，两个样本无 TCP 监听。每次结束须 TERM 无 KILL、组空、
默认端口释放，JDK/原输入不变。失败观察不伪造空集合；清理未知保留现场并停。
这些是有限非原子采样，不是 OS 网络隔离、长期无网络保证或生产恢复验收。

11 项离线测试通过，覆盖协议/来源、锁漂移/路径逃逸、归属/多监听、超时、
清理未知、default 失败不继续，以及后验查询失败不能留下 passed。所有单元
测试启动均 mock，与下面的真实编译/组件调用分开。

首次准备在解包时因外层 Python 错误继承 8MiB 文件界限失败，未启动 javac/
Java。部分展开和原记录保持；修正为仅 JVM 子进程施加日志硬限，固定第一方
Python 摘要/异常不施加会阻止原 JAR 展开的文件界限。修订配方独立双审通过
后，在新根完成一次编译和每模式一次真实验证，未重用失败根。

| 实际组件验证 | 结果 | 清理及耗时 |
|---|---|---|
| javac --release 21 / -proc:none | 退出0，仅一个 ProcessIdFixture.class | 组空 / 5.428s |
| 默认原 SocketProcessId | 原id=52538；两次owned/global均唯一PID/PGID43431、FD7、127.0.0.1:52538 | TERM、143、无KILL / 1.095s |
| 原属性选择 UuidProcessId | 原id=1046516954；两次本次活组无TCP监听 | TERM、143、无KILL / 1.070s |

Utility/bean 原值相等、类及 code-source 均来自精确 Narayana JAR，原默认
port/max仍为0/1。查询窗口均有序且在15秒内；整体受控执行21.068s。当前三个
自有组已空、默认端口无可见监听且可重绑；无 cleanup-unknown。JVM日志均
0字节；新JDK459文件/550条目逐项对原TAR字节及data_filter后模式一致，
两JAR仍与锁/原ZIP一致，manifest无隐式Class-Path或agent入口。

原三包、原probe964文件/1072模式、三旧JDK、六CT192原始记录和首次失败
244项保持；125保护输入/17个r31包文件/56原机器文件/4旧native记录、26CSV
及两source binding保持，原admitted工具前后通过。旧45项控制器及CT192定向
3项证据按未变范围复用，未新跑旧业务全量或真实服务。10条writer路径、UTF8/
LF、本地链接/锚点与git diff --check通过。实际结果独立双审各0/0/0，无必要
finding；仅接受本地独立组件机制和资源/字节收敛，见[审查](CT193_REVIEW.md)。

CT189 仍 blocked。本次合成验证只证明该独立组件机制，不证明旧 FD
创建者、Keycloak 配置已生效或 provider 就绪。后继先核原启动配置的属性传递与
初始化/覆盖，再独立决定有限恢复前置；真实身份/治理/current、合法 A/B 和 C3
整体仍开放，accepted r31/C1、旧机器锁与26 CSV不变。
