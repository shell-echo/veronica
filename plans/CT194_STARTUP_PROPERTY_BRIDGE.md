# CT194 原启动属性桥接与初始化覆盖

## 状态、Scope 与适用输入

`accepted / startup-property-bridge-subset`。输入为 [CT193](CT193_NARAYANA_PROCESS_ID.md)
及其[组件机制](contract_foundation/NARAYANA_PROCESS_ID.md)、[原工具准入](contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md)、
[CT192 实际关联](contract_foundation/PROVIDER_CORRELATION_DIAGNOSTIC.md)与当前原控制器。
本片只做 Repository 技术调查；唯一架构仍 accepted r31/C1，不定义领域身份、
权限或 process-id 策略，不反向扩充 Blueprint/Contract。

实际缺口是：组件短bean属性已经单独验证，但尚未核原kc.sh的参数位置、覆盖
与reaugmentation保留关系，也未把原Quarkus录制任务接到实际属性工厂初始化。
只读初核已见原脚本传递路径与原包调用顺序；Bean/Utility缓存是否先初始化仍未知。
选定有限切片：固定原脚本/版本来源，完成已打包调用的静态链，执行三种原shell
参数观察，明确这条桥接到实际运行生效之间尚缺什么。

## 方案选择与 Non-goals

使用原发行kc.sh和原Quarkus/Narayana属性机制；标准/bin/sh与unittest足够观察
argv，无需重写launcher、实现属性解析器、加agent/SDK或复制第三方源码到Git。
第一方假Java只记录传入的NUL分隔argv并返回固定0/10，不解析JVM属性或加载类。

不运行java/javac/javap/Keycloak/交易/DB/HTTP，不继续已消耗的CT192或CT193调用。
不改provider_lifecycle、narayana_probe、监听允许集或真实provider参数。不选择
UUID生产策略，不追认旧FD183来源，不做登录/发证/治理、真实current或合法A/B。
无新可执行包下载、安装、共享设施、凭据/权限/AGENTS/模型变更；不改机器锁或26CSV。

## 原输入、新用途准入与执行边界

复核原Keycloak26.8.1 ZIP/notice精确字节，新增startup.lock.json只锁原kc.sh
member/大小/SHA；原脚本归原发行根Apache-2.0，完整原包/通知只读保留。Quarkus
3.40.1与Narayana7.3.4.Final只静态读原类和固定官方源码；不执行这些JAR。
原PGP未验、完整传递许可/安全认证限制继续存在，本片不扩大到共享或生产准入。

原脚本仅展开已核单一member到新私有根，JAVA显式固定为已核第一方stub，最小
env无JAVA_HOME/工具注入变量，无PRINT_ENV/debug，不给真实Java后备路径。stub
只在自有capture目录独占写first/second.argv；第三次或模式异常失败。原shell
的标准uname/readlink/dirname/sed/xargs等只走固定系统PATH。启动前独立双审精确
提交、测试/假Java/锁与调用字节；必要finding未闭不执行。

仅一次failfast套件：两个不启动shell的锁/根守卫测试，再执行三种原shell case：
1. JAVA_OPTS短bean属性完整进入JVM入口前；
2. JAVA_OPTS、JAVA_OPTS_APPEND、CLI -D按原顺序进入，配置参数含空格/引号保留；
3. 假Java首次10退出触发原reaugmentation分支，第二次只增加kc.config.built且
   保留原参数；两次均是假Java，不发生真实重增强。

每case复用既有managed/stop_group，观察预算5秒、子进程文件硬限8MiB；capture
总量后验拒绝超过64KiB。只有已审调用显式设置本片执行标记才运行三个wrapper
case，普通discovery跳过这些case。只观察shell/stub参数和退出，无服务/网络请求；按实际自有组
清理、核组空，unknown保留现场并停。参数观察是shell真实执行，不是JVM系统
属性消费；静态任务顺序不等于首次Bean创建顺序或旧实例因果。

## 所有权、路径与验证

主会话唯一writer，亲自核目标、关键实现/断言和最终组合。只读取证者负责原
Quarkus类/源码，不审自己的取证材料；两位未参与本次设计/实现的reviewer先
从原要求与来源列正常/边界/失败预期，再核精确执行前版本及实际原始结果。
不递归委派；所有写入只在当前restored仓库。

9个writer路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
STARTUP_PROPERTY_BRIDGE.md、CT194_REVIEW.md；tools/auth_probe/README.md、
startup.lock.json、argv_java.sh、test_startup_properties.py。新scratch仅
plans/contract_foundation/.checks/ct194-20261030/。旧记录只读，临时Git基线留任务上下文。

验证至少git diff --check、路径/UTF8/LF/链接、真实wrapper三case断言/退出/组空、
原包/工具/旧现场与保护125/17/56/4、26CSV/binding前后核验。CT193原运行文件、
组件原始结果保持，原11项/45+3项及架构/机器输入旧证据按未变范围复用，不新跑
旧业务全量。两路独立实际审查未闭不声明accepted；最终文档自包含当前结果、
风险与后继，不复制Git候选/冻结/交接流水。

## 停止、Rollback、偏差与剩余风险

原包/锁/源/调用字节漂移、需要JVM或更多依赖/权限、stub不能被唯一固定、
参数歧义/超额、未知清理、必要finding未闭即停，保留现场并先更新计划。不得
借shell测试启动真实provider补证。Rollback使用新显式提交，不重写共享历史。

无执行偏差，单次套件已完成，原三种case未重跑。原包录制调用早于后续任务，仍不能排除更早
CoreEnvironmentBean或Utility初始化、反射或后续setter。CT189仍blocked，
CT192创建者/真实属性生效与服务就绪未证；后继先据本片结果选独立的首次读取
时机/实际值观察前置，不把参数送达或静态符号缺项当最终配置生效证明。

## 实际验证、审查与接受范围

单次套件5项全通过、0跳过，原shell三例共四次假Java记录；env短bean属性在
-cp前，env→append→CLI同键顺序及带空格/撇号的配置参数原样；status10第二
次仅prepend kc.config.built=true。各例exit0、无清理信号，分别0.663/0.274/
0.231s，实际组37134/37181/37243已空，无cleanup-unknown。原script/stub副本
字节保持，全部原始argv逐token重构验证，不只依赖派生observed文件。

原三包/probe964文件1072模式、四旧JDK、CT192六与CT193十二原始记录、旧
失败244项、保护125/17/56/4、26CSV/binding、原admitted工具前后核验通过。
执行前及实际结果独立双审各P1/P2/P3与blocker/major/minor为0/0/0，无必要
finding；运行文件此后保持。路径/编码/链接和git diff --check通过，见
[审查](contract_foundation/CT194_REVIEW.md)。旧11项/45+3及架构证据按未变范围
复用，未新跑旧业务全量。仅接受原shell参数观察与原包静态初始化链，不接受
真实JVM最终属性、首次读取/反射安装、旧FD归因或provider生命周期通过。
