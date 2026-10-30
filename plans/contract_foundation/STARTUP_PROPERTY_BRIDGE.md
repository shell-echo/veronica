# 原启动属性桥接与初始化覆盖

本记录由 [CT194](../CT194_STARTUP_PROPERTY_BRIDGE.md) 管理，只是 Repository
技术调查。当前问题是 [CT193 组件](NARAYANA_PROCESS_ID.md) 的短bean属性如何
穿过原launcher、何时进入原Narayana属性工厂，以及哪些覆盖/缓存仍会影响它。
原CT192 FD183创建者未知；本片不恢复provider，不以送达argv证明实际配置生效。

## 原来源与新用途

沿用 [原三包](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)，只读原Keycloak26.8.1 ZIP和
完整通知。原kc.sh为7137字节，SHA-256为
`5f68e52cc8f86336b4b674e48a465ca9249e27dd4ba5aafa126437b648020afe`，
与[精确官方源码](https://github.com/keycloak/keycloak/blob/24ed1dadf3f246a555adb6d3d4a99e9b3003fb3b/quarkus/dist/src/main/content/bin/kc.sh)
相同，单member由[startup锁](../../tools/auth_probe/startup.lock.json)固定。
该脚本按原发行Apache-2.0保留完整通知；这里不复制上游实现到Git。Quarkus与
Narayana类仅静态读，不执行JAR。原PGP/完整传递许可/安全认证限制继续存在。

新用途仅是标准/bin/sh执行原脚本、第一方[假Java](../../tools/auth_probe/argv_java.sh)
记录argv。JAVA由测试环境显式固定为私有stub，无JAVA_HOME或真实Java后备；
stub不解析属性、不加载类、不发网络请求。只需现有unittest与原managed组清理，
无需新launcher、参数解析器或依赖；无新包/安装/凭据/权限变化。

## 原shell传递与覆盖边界

原脚本将JAVA_OPTS交给xargs/esceval_args处理；随后追加的JAVA_OPTS_APPEND
仍排在SERVER_OPTS前。CLI -D经esceval放入SERVER_OPTS，最后才是-cp、原
QuarkusEntryPoint和非-D配置参数。因此同名选项在argv中的顺序为环境、append、
CLI；这里核顺序，不自行实现或声称已实测JVM的重复属性取值规则。

短bean键为CoreEnvironmentBean.processImplementationClassName，内建类见CT193。
原JAVA_OPTS已非空时替代默认值，但原脚本仍追加add-opens、locale、append等。
假Java首次返回10会触发原status10分支，prepend kc.config.built后再次exec原
参数串；这条shell分支需要验证。它不代表真实重增强或新构建产物已经运行。
当前受审provider控制器构造的环境未设置该短bean键，这是源码事实；原CT192
没有另采JVM系统属性/Bean值，不能从构造源码追认当时实际值。

## 原包录制初始化链

下表均为原ZIP成员的静态字节，完整原包SHA沿用原准入。Quarkus源码固定
[3.40.1 recorder](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/extensions/narayana-jta/runtime/src/main/java/io/quarkus/narayana/jta/runtime/NarayanaJtaRecorder.java)、
[processor](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/extensions/narayana-jta/deployment/src/main/java/io/quarkus/narayana/jta/deployment/NarayanaJtaProcessor.java)
及[属性工厂](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/extensions/narayana-jta/runtime/src/main/java/io/quarkus/narayana/jta/runtime/QuarkusPropertiesFactory.java)，
版本元数据与原类关键调用一致。源码是框架实现参考，不是Veronica领域权威。

| 原成员（省略keycloak-26.8.1/前缀） | 字节 | SHA-256 |
|---|---:|---|
| lib/lib/main/io.quarkus.quarkus-narayana-jta-3.40.1.jar | 92647 | 8b7962d6515e14f3d90f1bef86f01db853b60a880cb54ea4337f3f28c4a48c37 |
| lib/lib/deployment/io.quarkus.quarkus-narayana-jta-deployment-3.40.1.jar | 19218 | 122a0892c8def7096286f90838bb7b58e540facbada3468517473b7a504e967f |
| lib/quarkus/generated-bytecode.jar | 3360737 | 945c4ca8faa9f354ba8f6aebe494bf2a494b70aca894e27e49ab7c103ee17761 |

generated包的io/quarkus/runner/ApplicationImpl.doStart原Code在offset198构造
NarayanaJtaProcessor$build1103997526，在205调用StartupTask.deploy；后续才是
Keycloak runtime persistence任务（738）、startup initializer（898）和HTTP
openSocket任务（1138）。这些是同一原方法中的录制顺序，不是所有类初始化
或运行线程的全序，也不证明该旧实例实际走到此处。

该recorded task的deploy_0在57创建空Properties，依次调用setDefaultProperties
（66）、disableTransactionStatusManager（71）、setNodeName（76），再配置
timeout/reaper/config。原Recorder.setDefaultProperties在1取System.getProperties、
4调用putAll，随后反射安装QuarkusPropertiesFactory（11/17/27/30）；该工厂
返回所保存Properties。原processor还会移除构建JVM系统属性并记录运行时重加。
这说明存在使用运行时属性的已打包静态路径，未执行其中任一调用。

关键限制是Recorder在反射替换异常时仅记录error并继续；有调用不证明安装
成功。原BeanPopulator对已缓存CoreEnvironmentBean直接返回；Utility还缓存
processHandle。setNodeName取得CoreBean不证明它是首次取得，不能用属性工厂
顺序消除缓存或更早读取。node-name与disableTSM不替代process实现配置。

原ZIP中177个Keycloak/Quarkus JAR、13951个class的直接符号扫描未见process
implementation属性名/两个setter；SocketProcessId命中限deployment native-image
注册。这个absence只限直接UTF8/常量符号，不能排除反射、拼接字符串、依赖
内部调用、早期缓存或后续覆盖，不构成完整无覆盖证明。

## 参数观察与当前结论

[测试](../../tools/auth_probe/test_startup_properties.py)先拒绝原script漂移和旧/
已存在/软链根。真实观察只在已审调用标记下运行：env短bean属性、env→append
→CLI顺序及配置引号保留、status10第二次参数保留。原shell实际执行，目标仅
假Java；5秒预算、独占记录、capture≤64KiB后验、实际自有组清理与核空。

两个不启动shell的守卫已通过；三种原shell观察尚未执行，待独立执行前双审。
原运行代码/旧证据保持，只在未变范围复用，不新跑旧全量或服务。

当前只确认静态桥接可达。尚缺首次Bean/Utility读取时机、实际反射安装与最终
实现/值的同次运行观察；旧CT192监听来源和真实provider生命周期仍未知。
CT189保持blocked。后继必须先选具体观察点与启动前置，再独立计划，不在本片
追加JVM/Keycloak。真实身份/治理/current、合法A/B、C3整体及生产策略未提升。
