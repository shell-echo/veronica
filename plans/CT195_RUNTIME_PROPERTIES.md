# CT195 原运行时属性安装与缓存观察

## 状态、Scope 与输入

`accepted / runtime-properties-observation-subset`。输入为[CT194](CT194_STARTUP_PROPERTY_BRIDGE.md)、
[原启动桥接](contract_foundation/STARTUP_PROPERTY_BRIDGE.md)、[CT193组件机制](contract_foundation/NARAYANA_PROCESS_ID.md)、
[原工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)和[离线维护](PR11_OFFLINE_TEST_REPAIR.md)。
唯一架构仍accepted r31/C1；本片为Repository技术调查，不定义Veronica权限、
身份或process-id策略，不升级Contract/Application或C3整体。

剩余缺口为原Recorder的反射安装是否实际成功、有效属性与首次组件读取/
已有缓存的关系。选择有限组件切片：第一方夹具调用原
NarayanaJtaRecorder(null).setDefaultProperties，而非自行实现安装器；两独立JVM
按cold/late时序读取原PropertiesFactory、CoreEnvironmentBean及Utility。

## 方案比较与 Non-goals

优先原Recorder/属性工厂/Bean缓存实现，JDK反射仅用于只读观察原委托对象、
beanInstances与processHandle。无需agent、attach、字节码改写、自定义属性工厂
或调度框架。与完整Keycloak启动相比，单一方法/受控时序便于界定依赖和结果；
不足是不能证明原应用实际何时首次读，也不能追认CT192 FD183创建者。

不启动Keycloak/事务/DB/HTTP，不重新执行已消耗的CT192/193/194调用，不改变
原provider参数、监听允许集或配置策略。UUID只作无socket的组件探针，仍有32位
碰撞风险，不推荐为生产身份/恢复策略。无新可执行包下载、安装、凭据/权限/
AGENTS/模型变化，不改Blueprint/Contract/机器锁/26CSV。

## 固定输入与新用途准入

复用原Keycloak26.8.1 ZIP、Temurin21.0.13+9与notice，重核原三包精确字节；
新根完整展开保留通知和JDK legal。只把静态核定的必要原JAR锁入独立组件锁，
逐member/大小/SHA、版本/许可及精确上游源码核对后才进入ready。原PGP未验和
完整传递许可/安全认证缺口保留，局限为可信开发工作站的无秘密短时组件观察。
执行前两位未参与本次设计/实现者核精确提交、类路径及调用字节；必要finding
未闭不运行javac/java。缺类/属性/观察字段与预期不符即停，不自动扩classpath。

初始静态锁定5个原JAR：Quarkus Narayana/core 3.40.1、Narayana JTA7.3.4.Final、
JBoss Logging3.6.3.Final有直接调用依据；Jakarta Transaction API2.0.1只是
verifier保守预置，不声称已证必需或最小闭包。Quarkus嵌入Apache-2.0，JTA原
LICENSE/NOTICE与POM声明EPL2.0及GPL2/CPE，全部通知保留；不修改/再分发二进制。
JBoss Logging使用原jdk provider选项限定本片日志实现。

首次类加载失败后，明确增锁同一原发行的Quarkus development-mode-spi3.40.1，
55228字节、原SHA/manifest/Apache-2.0嵌入许可均核。它是缺失ConfigurationProblem
的唯一owner；该类为无父接口、仅返回JDK Set的接口，原core中ConfigurationException
实现它。原Recorder未调用的方法引用该异常，具体verifier解析顺序仍未知。
这是一次基于原始失败的显式恢复修订，六JAR已通过本次受控组件调用；
该结果不形成通用依赖闭包。

## 受控时序与先验不变量

每个JVM初始系统短bean属性均为原UuidProcessId，采样前后核原类/code-source。
1. cold：原Bean和Utility handle尚空，传入Properties故意含Socket实现字符串；
   原方法合入系统属性、替换委托后，实际工厂属性为UUID，原Bean首次读取并由
   Utility取得同一个UUID实现和值。
2. late：先从原默认工厂生成UUID Bean/handle并留身份；再把系统属性改为Socket
   字符串、传入相反UUID值并调用原方法。实际新工厂属性为Socket，但原缓存
   Bean/handle仍为同一UUID对象；Utility与Bean实现读值相等，不实例化Socket。

两例均直接检查安装前后委托对象不同、安装后原QuarkusPropertiesFactory类和
原JAR来源、实际PropertiesFactory.getDefaultProperties值；只调用返回不算成功。
反射失败被原方法catch后也必须由对象/属性断言拒绝。源码先验来自原Recorder
putAll/field.set、BeanPopulator缓存优先及Utility缓存，不从新输出反推。

首次5 JAR尝试已结束并保留。恢复仅允许在新component-recovery根重新编译一次
第一方小类（-proc:none --release21，classpath仅已核6 JAR），cold/late各一次；
cold失败不继续late。编译30s，每例启动/观察15s；heap512MiB、
metaspace256MiB、2CPU、禁attach/perfdata/dump，私有home/tmp/error，子文件硬限
8MiB。原归档展开不继承这一文件界限。复用既有prepare、managed、ps/lsof及
stop_group，不复制生命周期系统。Ready≤8KiB、实际TCP两样本须为空；这不是
全生命周期无socket或OS隔离证明。TERM后正常退出且无需KILL、组空和JDK/输入
字节不变才通过；unknown保留现场并停，无原生重试补证。

## 所有权、路径与验证

主会话负责方案、关键实现和最终验收；只读取证者负责原类依赖，不审自己输出。
两位独立reviewer先列原正常/边界/失败场景，再核执行前及原始实际结果，不递归。
10条writer路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
RUNTIME_PROPERTIES_OBSERVATION.md、CT195_REVIEW.md；tools/auth_probe/README.md、
runtime_properties.lock.json、RuntimePropertiesFixture.java、runtime_properties_probe.py、
test_runtime_properties_probe.py。scratch仅plans/contract_foundation/.checks/ct195-20261030/；
离线测试仅使用已核本仓库自有临时根，旧原生记录/缓存只读。临时Git基线留任务上下文。

至少git diff --check、路径/UTF8/LF/链接、锁漂移/目录软链/协议和cold失败不继续/
超时与unknown清理的离线测试（无需ZIP/旧scratch）以及当前/无Git源树验证。
实际编译/两JVM、两真实采样/退出/组空、原三包/旧现场/保护125/17/56/4、26CSV/
binding及原工具前后核验分开记录。未变原14离线/45+3控制器与架构证据仅按
未变范围复用，不新跑旧业务全量。最终双审必要finding未闭不accepted。

## 停止、Rollback、偏差与剩余风险

依赖/原包/锁/执行字节漂移、扩大权限或类路径、原缓存非预期、协议歧义、
异常监听/退出、清理未知即停，保留可审查结果；范围/验证实质变化先改计划。
Rollback使用新显式提交，不改共享历史/用户工作。首次编译已退出0，cold在类
加载阶段因缺少io.quarkus.dev.config.ConfigurationProblem退出1，未取得ready/
TCP样本，late未启动。无TERM/KILL，组已空，新JDK459文件/550项与原包一致；
原调用和失败根保留。五JAR静态候选未形成可运行闭包，该次没有真实属性结果。
原调用停止后静态锁定缺失owner，显式修订为一次有界恢复：保留首次9份原始
文件及完整展开树，另建调用记录和新根，按新锁/代码/配方重新独立双审后执行。
累计最多2次编译、2次cold与1次late，不用重复实例填补证据，不自动继续扩容。
恢复若失败，保留阻塞结论并停止本片原生观察。

恢复实际编译退出0（5.882s），cold/late均核原委托更换、原类来源和有效getter。
cold系统/工厂/首次Bean均UUID；late新工厂为Socket，而原Bean/handle身份仍为
UUID，Utility与Bean实现值相等。两例各两空TCP样本、TERM/143、无KILL，三个
自有组均核空，新JDK459文件/550条目与原TAR字节/模式一致；六JAR、原三包、
旧现场/五个旧JDK和保护输入后验通过。实际结果独立双审各P1/P2/P3及
blocker/major/minor均0/0/0，无必要finding；仅接受该受控组件子范围。

该组件结果不能证明Keycloak原启动中的首次读取位置、完整覆盖集合或旧FD来源。
CT189/真实身份/治理/current、合法A/B与C3整体仍开放。后继先选原应用首次
读取的观察方式、资源界限和独立启动前置，不在本片再次启动。
