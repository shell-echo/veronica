# CT193 Narayana process-id 机制与有限合成验证

## 状态、Scope 与输入

`accepted / narayana-process-id-mechanism-subset`。CT192 已证同次 P 与额外 loopback Q
不同，尚未知创建来源。新的静态候选是原 Narayana SocketProcessId：默认端口
0、loopback ServerSocket、以实际端口作为组件 process id。本片追原包/官方
源码及配置路径，并在独立合成 JVM 验证默认 socket 与内建 UUID provider。

输入为 [CT192](CT192_BOUNDED_CORRELATION_DIAGNOSTIC.md)、[实际关联](contract_foundation/PROVIDER_CORRELATION_DIAGNOSTIC.md)、
[原来源分层](contract_foundation/PROVIDER_LISTENER_PROVENANCE.md)、[恢复前置](contract_foundation/PROVIDER_RECOVERY_PREFLIGHT.md)
及[原工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)。唯一架构仍为
accepted r31/C1，本片只属 Repository 技术调查，不定义 Veronica 身份或权限。

## 有限选择与 Non-goals

优先使用原发行包的 Narayana 内建 process provider/属性机制，不自写身份生成
或网络拦截器。原包虽含 Byte Buddy/agent，但仅加载 agent 不产生 bind 栈，
bootstrap 重转换/模块边界需额外实现；当前更直接的内建候选先验证，不引入探针。

不启动 Keycloak，不重启或回填 CT192/旧实例；不修改 provider_lifecycle、监听
允许集或 provider JVM 参数，不做 JFR/attach/DTrace/agent。无真实交易/DB/治理/
认证/发证，不选择生产 process-id 策略，不承诺 UID 唯一性或恢复兼容性。无需
新下载、SDK、包、共享设施、系统 Java/权限或凭据变化；不改 Blueprint/Contract/
Application/机器锁/26 CSV。Narayana process id 不是 Veronica Run/actor 归属。

## 工具、许可与执行前置

复用原 exact Keycloak26.8.1/JDK21.0.13+9/notice；从新私有实例读取原 Narayana
7.3.4.Final 与 JBoss Logging3.6.3.Final 两 JAR，额外锁定原 ZIP member/大小/SHA。
核包元数据、源 revision、publisher notice 和原通知保留关系。PGP 未验与完整
传递许可/安全认证未闭不消失；只接受可信开发工作站、无真实数据的短时组件
fixture，不形成共享/生产准入。静态源码链接是实现参考，不是平台权威。

本片单独准入原 JDK 的 javac/java：只编译第一方小 fixture，然后 default 和
uuid 两个模式各运行一次。先按精确提交及调用字节做执行前双审，必要 finding
未闭不执行。原三包/原工具/旧运行记录、保护集与当前平台/空间先核；新根必须
独占私有，无软链/覆盖。原缓存/JDK/CT192 数据只读，新展开保全部通知。

编译 -proc:none、固定 classpath 仅两已核 JAR；不调用构建系统、网络 resolver 或
注解处理器。编译输出/fixture 目录独占，最小 env、私有 home/tmp/error，heap
512MiB、metaspace256MiB、2CPU、禁 attach/perfdata/dump，JVM日志硬限8MiB（外层Python只输出固定摘要/异常，不对归档展开施加此文件界限）。编译
最多30s；每模式启动/观察最多15s，ps/lsof单次最多5s且受剩余预算约束。只允许
default 模式在127.0.0.1创建一个组件随机监听；uuid模式应无TCP监听。不发HTTP、
不connect目标端口；fixture阻塞等待清理，按复用的实际自有组TERM/必要KILL、
核组空/端口释放，未知保留现场并停。观察不原子，不称OS网络隔离。

## 实现与验证

第一方 fixture 只触发原 bean/Utility.getpid，报告原 provider 类型及值；UUID
模式通过原属性加载路径设置内建实现，不能用手工伪造输出替代原消费。默认
预期来自原源码/官方配置：component id 等于其绑定端口，typed行属于本次组；
UUID预期为原实现类型且无TCP，不能据此声称适用于原provider或安全唯一。
原 UUID 实现把128位值折成32位，源码明确提示碰撞概率增加；本片不推荐把
它直接用于真实交易/恢复或改变原生产 process-id 策略。
若属性路径、类加载或所需依赖不符，停止并报告，不自动扩classpath/重启补证。

复用既有 prepare、ps/lsof、stop_group 等控制器能力，不复制生命周期系统。
新增相关离线测试覆盖锁漂移/根逃逸、输出/模式歧义、错误归属/多监听/期限及
清理未知。实际编译/两个模式与离线测试分开验收；provider原45+CT192定向仅
按未变范围复用。至少git diff --check、路径/编码/链接、原三包/旧记录/保护
输入/原工具前后核验。原架构消费代码不改，复用旧当前/无Git证据，不新跑业务全量。

## 所有权、路径、停止与 Rollback

主会话唯一 writer，负责关键链设计/实现/验收。只读取证者不评审自己的材料；
两位独立复核者先列原正常/边界/失败场景，再核精确执行前版本及实际结果。
不递归、不改AGENTS/模型/代理/权限。

10个writer路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
NARAYANA_PROCESS_ID.md、CT193_REVIEW.md；tools/auth_probe/README.md、narayana_probe.py、
narayana.lock.json、ProcessIdFixture.java、test_narayana_probe.py。scratch仅
plans/contract_foundation/.checks/ct193-20261029/，旧资料只读，Git基线仅留任务上下文。

原包/锁/必要审查漂移、依赖或权限范围扩大、真实副作用未收敛即停，先更新计划。
实际每模式只运行一次，无自动native重试；编译失败可诊断，但不借fixture启动
Keycloak补证。Rollback用新显式提交，不改共享历史或用户工作。

## 偏差与剩余风险

首次准备在解包时被外层Python错误继承的8MiB文件界限拒绝，未启动javac/Java。
保留部分展开与原调用记录，移除外层界限，仅在JVM子进程保留日志硬限；独立
复核修订配方后以新根完成组件验证，未重用或覆盖失败根。首次失败未启动
编译/组件；原两模式各只执行一次，无Keycloak恢复。即使合成机制吻合，也不能追认CT192的FD183由它
创建；原 Keycloak/Quarkus 的初始化/覆盖和真实调用仍需独立证据。CT189仍
blocked，真实身份/治理/current、合法A/B与C3整体保持开放。

## 验证、审查与当前接受范围

11项离线测试通过。精确执行前双审及修订配方复核通过后，实际javac退出0
（5.428s），仅产生一个第一方class；default实际原SocketProcessId两样本唯一
自有127.0.0.1:52538、id=52538，uuid实际原UuidProcessId两样本无TCP。两模式
各一次，分别1.095s/1.070s，均SIGTERM后143退出、无KILL；组空、默认端口
释放，新JDK459文件/550条目与原TAR字节和过滤后模式一致。原三包、原probe
964文件/1072模式、三旧JDK、六CT192原记录及首次失败244项保持。

保护125/17/56/4、26CSV/binding、原admitted工具前后核验通过；实际结果独立
双审各P1/P2/P3及blocker/major/minor=0/0/0，无必要finding。运行文件此后字节
保持；原45+3项控制器证据按未变范围复用，不声称本次重跑旧全量。路径/编码/
链接及git diff --check通过，记录见[审查](contract_foundation/CT193_REVIEW.md)。
仅接受本地合成机制与资源/字节收敛；后继先核原Keycloak/Quarkus属性传递及
初始化覆盖，再独立决定恢复前置，不在本片追加provider或组件调用。
