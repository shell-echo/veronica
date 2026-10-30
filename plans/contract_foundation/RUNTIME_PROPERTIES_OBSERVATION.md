# 原运行时属性安装与缓存观察

由[CT195](../CT195_RUNTIME_PROPERTIES.md)管理；本页是Repository组件技术记录。
[原启动桥接](STARTUP_PROPERTY_BRIDGE.md)已证明shell参数送达及原包录制路径，
还缺真实安装/有效属性和缓存关系。选择独立JVM直接调用原Recorder的方法，
以对象和实际getter核对结果。它不证明Keycloak自身的首次读取时机或旧FD来源。

## 输入、边界与原实现

[独立锁](../../tools/auth_probe/runtime_properties.lock.json)仅指向原Keycloak26.8.1 ZIP
的6个精确成员、大小/SHA。Quarkus Narayana3.40.1提供Recorder/工厂，core3.40.1
提供构造器类型RuntimeValue；Narayana7.3.4.Final提供属性/Bean/Utility，Logging
3.6.3.Final提供日志。Jakarta Transaction API2.0.1是未调用方法所涉类型的
verifier保守预置，尚不声称已证必需或最小闭包。原5 JAR首次运行缺少
ConfigurationProblem，恢复显式增加原development-mode-spi3.40.1，55228字节、
SHA为33638b290e946702730acf6e57aec4e3dd339815c3fa0f0ce5019288dc3367b9。
它是该接口的唯一owner；接口仅有JDK Set返回值，没有父接口。原core的
ConfigurationException实现它，原Recorder未调用方法也引用该异常。该关联
与类加载错误一致，不声称证明JVM具体验证顺序；不自动继续增加依赖。

原[工具准入](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)的三包精确字节继续复核，完整
原包/通知、JDK legal只读保留。两Quarkus JAR嵌入Apache-2.0；Jakarta API嵌入
LICENSE.md/NOTICE.md、POM声明EPL2.0及GPL2/CPE，新增development-mode-spi也
嵌入Apache-2.0且manifest/version与原发布一致。Narayana/Logging
许可沿用[组件来源](NARAYANA_PROCESS_ID.md)。6个manifest均无隐式Class-Path/
agent入口；没有新可执行下载或第三方源码复制到Git。原PGP未验和完整传递
许可/安全认证缺口继续存在，仅准可信开发工作站、无秘密的短时组件观察。

[原Recorder](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/extensions/narayana-jta/runtime/src/main/java/io/quarkus/narayana/jta/runtime/NarayanaJtaRecorder.java)
构造器只保存RuntimeValue，所选setDefaultProperties不读它；因此本片传null，
不调用其他需要运行配置的方法。方法将System属性putAll到传入Properties，
反射替换PropertiesFactory.delegatePropertiesFactory；catch后仅记错而继续。
必须检查真实委托对象更换、原工厂类/来源及有效getter值，不能把正常返回
当作安装成功。Narayana虽已有公开setter，本片不自行调用它替代已打包生产者。

[PropertiesFactory](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/common/classes/com/arjuna/common/util/propertyservice/PropertiesFactory.java)
初始delegate为null，getter会惰性建立工厂；[BeanPopulator](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/common/classes/com/arjuna/common/internal/util/propertyservice/BeanPopulator.java)
优先返回已缓存Bean；[Utility](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/arjuna/utils/Utility.java)
另缓存processHandle。原版本类指纹与固定源码关键调用已静态相互核对。
以上是框架实现参考，不是Veronica权限或架构输入。

## 受控正常/反例与实际观察约定

[第一方夹具](../../tools/auth_probe/RuntimePropertiesFixture.java)只调用原安装方法、
原getter和getpid；反射只读原delegate、Bean map与Utility handle。每个JVM初始
系统短键为UuidProcessId，先断言缓存空，避免隐含已有fixture状态。

| 模式 | 安装前 | 传入值 / 安装时System值 | 安装后先验 |
|---|---|---|---|
| cold | Bean/handle为空 | Socket / UUID | 新工厂为UUID；首次Bean/handle为同一原UUID实现 |
| late | 已缓存UUID Bean/handle | UUID / Socket | 新工厂为Socket；已缓存Bean/handle仍为同一UUID对象 |

两例都需要安装前后委托不同、安装未改变已有cache、原factory/Recorder/Narayana
code-source准确、Utility与Bean持有同一实现且值相等。late的Socket只是配置值，
不构造该实现；UUID折32位的碰撞风险不变，不作为生产策略推荐。

[控制器](../../tools/auth_probe/runtime_properties_probe.py)每轮编译一次并依次运行
cold/late各一次；cold失败停止。首次尝试已结束，恢复仅一轮新根/独立调用记录，
累计不超过两次编译、两次cold和一次late。复用既有prepare/managed/java_options及组清理，
恢复固定6 JAR、禁注解处理器、私有home/tmp/error、512MiB heap/256MiB metaspace/
2CPU、禁attach/perfdata/dump。编译30s，每模式15s，子文件硬限8MiB；展开原包
不受外层8MiB界限。Ready是单行18字段，≤8KiB；来源、属性、缓存布尔和有符号
int严格核对，截断/多行/冲突拒绝。真实两个组内TCP样本须为空且进程仍活；
TERM退出、无KILL、组空及原JDK/输入不变才通过。不发送HTTP、不开交易/DB。
查询非原子，不能据空样本声称全生命周期从未socket或OS隔离。

## 实际观察、验证与剩余缺口

新增10项离线测试通过，独立无Git/ZIP/旧native根的源树同样10项通过；全部
compiler/JVM/ps/lsof均mock。覆盖cold/late证据、属性/来源/布尔矛盾、锁/hash/
路径逃逸、无效模式、异常TCP留证、ready软链/截断超时、KILL拒绝及cold失败/
unknown清理不继续late。原14离线及45+3控制器、架构机器证据按未变范围复用。
首次执行前双审通过后，编译退出0（1.046s），cold因ConfigurationProblem缺失
退出1（0.096s），没有ready/TCP样本，late未启动；无信号、两个组34238/34257
已空，新JDK459文件/550条目与原TAR字节/模式一致。该次未取得实际安装/属性
结果，不能把缺类安全退出改标组件通过。原三包/旧输入与原工具后验通过。
原实例、9个原始输出及首次代码/配方保留。

显式增锁唯一缺失owner、修正来源索引笔误并重新双审各0/0/0后，仅在新根执行
一次恢复：控制器退出0（13.441s），编译退出0（5.882s，组69212）。原方法两次
均实际更换delegate，安装后的factory/Recorder/Narayana来源精确匹配原JAR；
有效PropertiesFactory getter和传入Properties均体现System覆盖。

| 模式 | 实际工厂 / Bean实现 | Utility与同一Bean实现读值 | TCP采样窗口（启动后秒） | 退出 |
|---|---|---|---|---|
| cold | UUID / UUID，安装前缓存空 | -1533356291 / -1533356291 | 0.271798–0.306260；0.397587–0.427820，均空 | TERM/143，0.627s |
| late | Socket / UUID，原Bean/handle身份保留 | -348921019 / -348921019 | 0.258957–0.287953；0.368774–0.394331，均空 | TERM/143，0.585s |

cold/late组为69413/69433，各样本均核同组唯一leader仍活；无KILL，三个组现已空。
late表中值是安装后的Utility/Bean两次读取，不把未序列化的安装前数值当作
独立数值见证；缓存身份及原不可变UUID实现共同支持受控时序结论。
恢复JDK459文件/550条目按原TAR独立核字节与过滤模式，六JAR保持锁定字节。
原三包、旧展开树964文件/1072模式、五个旧JDK、旧CT192/193/194原始记录及
125/17/56/4保护集合、26CSV/两个binding和原工具前后核验通过。
实际结果独立双审各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding，
见[审查](CT195_REVIEW.md)。接受仅限受控组件时序，当前代码和原始记录已核匹配。

组件结果只说明受控顺序下原方法/消费者的行为。Keycloak完整
启动中的首次Bean/Utility读取、实际覆盖集合与旧FD183创建者仍未知；CT189
保持blocked。真实身份/治理/current、合法A/B和C3整体仍开放；后继先选择原
应用观察点、资源界限和独立启动前置，不在本片复用旧调用额度。
