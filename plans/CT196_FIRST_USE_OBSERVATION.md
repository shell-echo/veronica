# CT196 原应用 PID 首次消费观察

## 状态、Scope 与输入

`accepted / first-use-observation-subset`。输入为[CT195](CT195_RUNTIME_PROPERTIES.md)、
[原属性安装](contract_foundation/RUNTIME_PROPERTIES_OBSERVATION.md)、[CT194桥接](contract_foundation/STARTUP_PROPERTY_BRIDGE.md)、
[原生命周期](CT189_PROVIDER_LIFECYCLE.md)、[工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)
及现有受审生命周期控制器。唯一架构仍accepted r31/C1；本片为Repository诊断，
不定义Veronica身份、权限、process-id策略或新的Contract/Application成熟度。

剩余缺口是Keycloak实际消费PID时的调用路径、诊断类的运行时可见性和独立启动
前置。选择原Narayana Process扩展点的有限观察：第一方诊断类继承原UuidProcessId，
首次getpid调用原super getter并记录有界栈，后续继续返回原实现值。只证明已选择
诊断实现的首次PID消费，不证明最早CoreEnvironmentBean读取、所有Process实例
或无插桩原启动的完整因果，也不追认旧FD183。

## 方案比较与 Non-goals

JDK统一日志记录类加载/初始化，不能等同方法首次读取；JFR采样不能保证捕获
首次调用。JDI方法进入事件可精确定位，但新增调试transport/暂停边界，不纳入
本片；不采用agent、attach、字节码替换或自建追踪框架。原ClassloadingUtility
TRACE只记录加载尝试。原Process扩展点可以保留框架选择/缓存与原UUID算法，
只补现成设施不提供的首次消费栈；新类仅为短时诊断，不注册Keycloak业务provider。

不改原属性工厂、生命周期控制器或监听允许集，不登录/发证、导入realm、设置
bootstrap admin、写真实数据/治理/current或执行合法A/B读取。不引入外部可执行
包/SDK/服务，不改系统Java、凭据/权限/AGENTS/模型、Blueprint/Contract/26CSV。
UUID仍有32位碰撞风险，诊断继承不构成生产策略。旧切片调用额度不复用。

## 原输入、新用途和启动前置

重核原Keycloak26.8.1 ZIP、Temurin21.0.13+9和notice；原PGP未验、完整传递
安全/许可认证缺口保留，只准可信开发工作站的无秘密短时loopback观察。
完整原包/通知与JDK legal保留。原六JAR复用[runtime锁](../tools/auth_probe/runtime_properties.lock.json)，
原kc.sh复用[startup锁](../tools/auth_probe/startup.lock.json)，不复制新依赖锁。

固定Narayana原Process位于com.arjuna.ats.arjuna.utils，原UuidProcessId可继承。
ClassloadingUtility使用Class.forName，不能由TCCL推定早期可见性。Keycloak同版
providers文档允许附加依赖JAR并要求rebuild；只有诊断类进入实际原消费者才能
证明本次可见性。第一方JAR只含唯一诊断class，无服务声明、依赖副本、配置或
原包同名类；打包前查原ZIP命名冲突，运行前后核class/JAR和六原JAR字节。

两位未参与设计/实现者按原需求和固定源码列正常/边界/失败场景，独立核精确
代码、编译/组件/原启动调用及启动前守卫。必要finding未闭不运行javac/java。
新私有根完整展开一次；原缓存/旧实例只读。仅允许一次编译、一次独立组件
JVM和一次原kc.sh start-dev调用；组件失败/清理unknown绝不启动Keycloak。
原shell自身重增强分支属于这次调用，不自行重复启动或扩classpath。

组件先经原Recorder安装诊断类属性，再由原Bean/Utility消费，要求唯一有界
首用记录、原UUID getter值一致、真实来源与重复读取不重复记录；两次组内
TCP采样为空，TERM正常退出、无KILL及组空。确认后才把单class JAR放进新实例
providers目录，以原JAVA_OPTS短bean属性选择诊断类；原launcher负责重增强。

Keycloak仍start-dev、dev-mem/local cache、固定127.0.0.1预选端口、health/metrics
关闭、不设管理员。复用原supervise的120秒预算、固定公开discovery GET、同组
及全机可见端口归属前后核对；唯一允许监听仍为预选IPv4 HTTP端口，任何其它
监听立即拒绝，不以插桩成功放宽。GET无代理/重定向，1秒/64KiB，不跟响应端点。
正常TERM宽限5秒，必要KILL后仍核组/端口收敛但不能接受正常生命周期。

编译30秒、组件15秒；heap512MiB/metaspace256MiB/2CPU，禁attach/perfdata/dump，
私有home/tmp/error，子文件硬限8MiB；原归档展开无外层8MiB硬限。首用记录最多
16KiB、最多32帧，明确截断标志、OS PID、原有符号32位值、原类来源与线程；
不写完整系统属性、参数或秘密。应用记录须唯一且PID属于就绪HTTP监听的同次
JVM，栈须有原Narayana调用者及其原JAR来源；缺失/歧义/错源不能通过。记录不
代表全局首用或完整栈，采样为空也不代表生命周期无socket/OS隔离。

## 所有权、验证和路径

主会话负责方案、实现、整合与验收；原类只读取证者不验收自己材料。两位独立
reviewer只读核执行前及原始实际结果，不递归。临时execution baseline留任务上下文。
10条writer白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
FIRST_USE_OBSERVATION.md、CT196_REVIEW.md；tools/auth_probe/README.md、FirstUseProcess.java、
FirstUseFixture.java、first_use_probe.py、test_first_use_probe.py。scratch仅
plans/contract_foundation/.checks/ct196-20261030/；离线测试仅用既有安全的自有临时根。

至少git diff --check、路径/UTF8/LF/链接，离线覆盖协议/来源/多记录/软链/限额、
重复消费、原参数与诊断JAR范围、组件失败不启动/unknown不作完整性结论；
当前和无Git/原缓存/旧scratch源树均验证。实际阶段分别核编译、组件两TCP样本、
原实例首用/固定公开discovery/正常停机、组/端口、完整JDK与原六JAR/三包保持。
旧125/17/56/4、26CSV/binding、旧原始输出及六旧JDK与原工具前后核验；旧测试
按未变代码/依赖复用，不新跑旧业务全量。最终实际独立双审未闭不accepted。

## 停止、Rollback、偏差和剩余风险

输入/源/调用字节漂移、命名冲突、原SPI不满足、需要更多依赖/权限、协议歧义、
异常监听/退出、资源超限、清理unknown或必要finding未闭即停；不自动重试。
范围/输入/验证实质变化先改计划，保留失败现场和可审查diff。Rollback用新显式
提交/独立后继，不重写共享历史或删除用户工作。

## 实际结果与当前范围

执行前独立双审各0/0/0后仅运行一轮，控制器退出0/63.326s。编译56451退出0/
5.849s；组件56622的原Utility首帧、值-1822285739、两帧未截断及重复读取唯一
777字节记录通过，两TCP空样本，TERM/143、0.908s。随后原kc.sh实例56705通过
就绪：67样本中仅两样本有同一自有127.0.0.1:55871/FD250监听，固定discovery
经原curl校验issuer/token_endpoint；TERM/143、48.841s，无KILL、组空/端口可绑。

应用唯一8588字节首用记录PID56705与就绪监听相同，值26687374、线程1，32帧
truncated=true。栈内见KeycloakMain.start、原录制startRecoveryService任务、
NarayanaJtaRecorder.startRecoveryService、QuarkusRecoveryService、恢复模块初始化、
Uid及Utility.getpid；不是完整栈或最早Bean读取。诊断类实际来源为私有单class
JAR，原UUID/Narayana来源精确匹配锁，类可见性在本次运行得到正面见证。

新JDK459文件/550条目按原TAR内容与data_filter后落盘模式核验，六原JAR、原三包、六旧JDK、
保护125/17/56/4、26CSV/binding、CT192–195原raw与原工具前后保持；三个新组均
核空。13项当前/干净源树mock及路径/链接检查通过。实际独立双审两套分级
均各0/0/0，无必要finding；
运行代码、夹具、锁和受测依赖未变，后续仅补结果文档。

只接受本次插桩配置下的首次PID消费和有限生命周期。原应用
最早Bean读取、无插桩路径、旧FD因果、真实身份/治理/current、合法A/B及C3整体
仍开放。本片原生额度已用完，后继须另建计划；先核无诊断类配置验证与后续
认证/治理接入的独立前置，不把本次受控正例反向改标CT189旧失败。
