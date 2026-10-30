# CT197 无诊断类的原生 UUID 配置验证

## 状态、Scope 与输入

`accepted / native-uuid-configuration-subset`。输入为[CT196](CT196_FIRST_USE_OBSERVATION.md)、
[首用结果](contract_foundation/FIRST_USE_OBSERVATION.md)、[原属性安装](contract_foundation/RUNTIME_PROPERTIES_OBSERVATION.md)、
[原shell桥接](contract_foundation/STARTUP_PROPERTY_BRIDGE.md)、[原生命周期](CT189_PROVIDER_LIFECYCLE.md)
和[原工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。唯一架构仍
accepted r31/C1，本片只属Repository技术验证，不定义身份/授权或提高C3成熟度。

CT196取得诊断实现下的首用/有限生命周期正例，仍缺不加入诊断类时的独立运行。
本片选择在全新原发行目录通过原短bean属性配置内置UuidProcessId，验证一次原
kc.sh启动、固定公开discovery和正常停机。原包完整文件内容及providers边界先核，
不加入第一方Java/class/JAR，不编译、不插入agent/调试器/读取探针。

这只能证明本次给定原生配置下的生命周期；不直接观察实际Bean对象/选类值、
首次方法读取或旧FD183因果，也不把无诊断类等同完整无插桩或生产支持。

## 方案比较与实现边界

复用原Narayana内置实现和已验证的JAVA_OPTS桥接，原监督器负责监听/GET/清理。
相比继续诊断子类或新增调试/采样设施，本片不需要消费栈；容器需要另准入镜像/
daemon，自写PID/服务均无必要。UUID折32位仍有碰撞风险，不推荐生产身份策略。

抽取provider_lifecycle.native_launch共用原命令/环境构造，让既有默认CLI、
首用诊断与本片入口复用；保持原顺序、参数和值，默认CLI仍不显式设置JAVA，
诊断/本片仍固定私有JAVA。保留原supervise/discovery/prepare/组清理函数不变。
用原始已审调用哈希与定向测试核等价，不保留重复构造或兼容分支。

Non-goals：不登录/发证、配置管理员或导入realm，不写真实数据/治理/current、
不执行合法A/B读取，不改Blueprint/Contract/机器锁/26CSV。无新外部包、安装、
共享设施、凭据/权限/AGENTS/模型变化；不改变监听允许集，不重跑旧切片native。

## 独立启动前置和资源

原三包仍为Keycloak26.8.1 ZIP、Temurin21.0.13+9和notice exact size/SHA，保留
原许可/JDK legal。原PGP未验和完整传递安全/许可审查缺口仍限制为可信开发机、
无秘密短时loopback。原runtime六JAR与startup脚本锁复用，不复制依赖锁。

新私有根从已核原包展开，启动前全部Keycloak文件内容/路径必须与ZIP相同，
providers仅保原成员，任何额外class/JAR、软链、内容漂移均拒绝。运行前后核
providers成员/字节和诊断命名空间缺席、六原JAR/脚本保持。原厂重增强及临时
运行状态允许只发生在新实例；旧包、旧实例、七旧JDK与原始记录只读。

必要测试及两位未参与设计/实现者对精确代码/配方的独立审查通过，才允许一次
原kc.sh start-dev调用。无javac或独立组件JVM，本片失败不自动重启/扩参数。
最小环境，显式私有JAVA/JAVA_HOME，唯一process实现配置为原UuidProcessId，
无诊断目录属性、附加classpath或外部JAVA_OPTS注入。

仍为dev-mem/local cache、预选127.0.0.1 HTTP端口、固定hostname，health/metrics
关闭、无bootstrap admin。原supervise的120秒启动/GET预算、1秒/64KiB固定公开
discovery、GET前后同组/可见端口归属核对保持；唯一允许监听仍为预选IPv4端口。
正常TERM宽限5秒，无KILL、组空和端口可重绑才接受。异常监听即拒绝并清理，
unknown保留现场并停止，不杀竞争者。采样不等于全程无socket或OS隔离。

heap512MiB/metaspace256MiB、ActiveProcessorCount=2，禁attach/perfdata/dump，
私有home/tmp/error；子文件硬限8MiB，原归档展开不受外层8MiB限制。只有已核
清理后才核JDK/实例完整性，unknown不得记为不变。服务日志留私有原文件，不回贴。

## 所有权、路径与验证

主会话负责关键实现、整合和最终验收；两位独立reviewer只读、不递归，先依据
原需求/原脚本/已审行为列正常/边界/失败场景，再核精确代码与实际raw。
11条writer白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
NATIVE_UUID_CONFIGURATION.md、CT197_REVIEW.md；tools/auth_probe/README.md、
provider_lifecycle.py、first_use_probe.py、native_uuid_probe.py、test_native_uuid_probe.py、
test_provider_lifecycle.py。
scratch仅plans/contract_foundation/.checks/ct197-20261030/；相关既有测试使用各自
自有临时根，新离线测试用已核安全临时父目录。execution baseline留任务上下文。

验证至少git diff --check、路径/UTF8/LF/链接；新入口的原包/成员/软链/额外JAR/
诊断类/参数与unknown守卫，当前和无Git/缓存/旧scratch源树测试；受影响首用
诊断13项、原生命周期完整定向套件（含模拟和合成Python端点真实OS路径）。
用保存的原调用重建哈希、函数AST核原控制语义不变；不重跑旧Keycloak/JVM。
原0.3秒启动期限和0.03秒过期观测用例在ps/lsof先超时时存在标签竞态，本片
隔离这两个用例的启动成员观测；纯期限用例的监听观测为即时空结果，过期用例
仍保留延迟监听。保留真实sleep进程/清理及deadline断言，并补禁止GET断言；
独立观测超时与真实OS端点用例保持。首次失败记录保留，修复后重跑相关套件。
实际原实例结果、完整新JDK/六JAR/脚本、原三包/七旧JDK、保护125/17/56/4、
26CSV/binding/旧CT192–196raw及原工具前后分开核。未变旧业务证据按范围复用。

## 停止、Rollback、偏差与剩余风险

输入/锁/执行字节漂移、原包不纯净、需要新依赖或权限、原共享行为不能保持、
异常监听/退出、超限、清理unknown、必要finding未闭即停，保留可审查现场；
范围/验证实质变化先改计划。Rollback用新显式提交/独立后继，不改共享历史。

## 实际结果与接受范围

执行前双审各0/0/0后仅运行一次，控制器exit0/44.253s，原实例66761在39.001s
内完成就绪、固定公开discovery及正常TERM/143；无KILL，组空、端口可绑。
57样本仅末两次有同一自有127.0.0.1:50282/FD249监听，GET前后归属吻合。
启动前505文件/14目录与原ZIP逐内容/目录集合一致，providers仅原README；
运行后486个JAR及松散路径无本项目诊断类，原六JAR/脚本、providers字节/模式保持。

完整新JDK459文件/550条目按原TAR内容和data_filter后落盘模式独立核验，原
三包/七旧JDK、125/17/56/4保护集合、26CSV/binding/旧CT192–196raw及工具前后
保持。原两短限测试的标签竞态已修正，12项新测试/13项首用在当前与干净源树
均通过，相关生命周期45项通过；未重跑旧Keycloak/JVM或旧业务全量。
实际独立双审各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding。运行代码
与受测状态保持，后续仅补六页结果文档；本片原生额度已用完，不再启动。

只接受该给定无本项目诊断类配置的有限生命周期。不反向改标CT189原配置旧失败，
不声称对象级首读/旧FD因果、
真实认证/治理/current、合法A/B或C3完成。后继按实际结果核认证/治理独立供给
前置，不用工程配置选择代替领域授权。
