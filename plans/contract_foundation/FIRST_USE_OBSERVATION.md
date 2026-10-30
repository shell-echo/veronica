# 原应用 PID 首次消费观察

由[CT196](../CT196_FIRST_USE_OBSERVATION.md)管理，属于Repository技术调查。
[原Recorder组件](RUNTIME_PROPERTIES_OBSERVATION.md)已证明受控属性安装和缓存身份，
仍未证明Keycloak实际首次消费方。这里选择诊断实现的首次getpid，而不是把类
初始化、加载尝试、静态调用顺序或采样absence当作最早方法读取。

## 原来源与选择依据

原输入沿用[三包准入](AUTH_PROBE_TOOLCHAIN_ADMISSION.md)、[六JAR锁](../../tools/auth_probe/runtime_properties.lock.json)
和[原启动脚本锁](../../tools/auth_probe/startup.lock.json)。Narayana7.3.4.Final原JAR
提供[Process](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/arjuna/utils/Process.java)
（com.arjuna.ats.arjuna.utils，只有int getpid）和可继承的
[UuidProcessId](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/internal/arjuna/utils/UuidProcessId.java)。
原class分别146/886字节，SHA分别为
2d89303fb9fe2051791354909ca299e9b78288f0f77abd15fe933a6cb1661507、
f5f24e879f1b29d01951ec38417ffbfe74506656a5e1654d4b9c8c7b22281598。
原UUID构造保存折32位值，getter返回它；未复制算法或推荐生产使用。

[CoreEnvironmentBean](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/ArjunaCore/arjuna/classes/com/arjuna/ats/arjuna/common/CoreEnvironmentBean.java)
按属性经[ClassloadingUtility](https://github.com/jbosstm/narayana/blob/47b67151904c5d864cdf1336ed206ca2245bee28/common/classes/com/arjuna/common/internal/util/ClassloadingUtility.java)
构造并缓存Process；原Utility又缓存handle。loadClass使用Class.forName，不依赖
TCCL推定；指定类找不到会返回null，Utility返回-1，并不自动回退Socket。属性未
应用而保留默认Socket属于另一种情况，仍须被严格监听检查拒绝。

[JDK21统一日志](https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html)
给出class+init类初始化事件；[原JFR事件元数据](https://github.com/adoptium/jdk21u/blob/2ab10ca20c191701c3a9f3153bfc6e93d63714c1/src/hotspot/share/jfr/metadata/metadata.xml)
的ExecutionSample是采样，不能保证捕获首次方法进入。
[JDI MethodEntryRequest](https://docs.oracle.com/en/java/javase/21/docs/api/jdk.jdi/com/sun/jdi/request/MethodEntryRequest.html)
能请求方法进入事件，但本片不引入调试transport/暂停。
原加载TRACE只有类加载尝试，不能取得首次PID消费方。因此使用原Process扩展点，
仅补首用栈；不是新的属性工厂、PID算法、授权服务或追踪平台。

[Keycloak同版providers说明](https://github.com/keycloak/keycloak/blob/26.8.1/docs/documentation/server_development/topics/providers.adoc)
要求加入JAR后rebuild，附加依赖与应用共用类加载器。原包模型的357个Runner
JAR含Narayana，不含providers JAR；parent-first包不含com.arjuna。原
[QuarkusEntryPoint](https://github.com/quarkusio/quarkus/blob/6ce99878508d792f3c2a2a7f9520b086a1c32cab/independent-projects/bootstrap/runner/src/main/java/io/quarkus/bootstrap/runner/QuarkusEntryPoint.java)
由模型建立RunnerClassLoader。新JAR进入重建模型才具备可见性，原模型不能证明
新增类或更早构建阶段的可见性；本次实际首用记录才是选定路径的正面见证。

## 诊断与独立启动前置

[FirstUseProcess](../../tools/auth_probe/FirstUseProcess.java)继承原UUID，只在第一次
getpid调用原super getter后用JDK StackWalker记录最多32帧，AtomicBoolean保持
每类加载器一次；后续继续返回原值。原字段、工厂和缓存不由诊断代码写入。
记录含OS PID、原有符号值、线程、nanoTime、截断标志及两类来源，最多16KiB，
独占创建私有目录下按PID命名的文件。不记录完整属性/参数或秘密；写入失败使
本次诊断失败。它改变所选实现，不能追认为无插桩原路径或所有Process的首用。

[组件夹具](../../tools/auth_probe/FirstUseFixture.java)经原Recorder和Utility首次消费，
并重复读取核值与唯一记录；原六JAR、原factory实际类及来源核验保持。只有
组件成功、正常TERM且组空后，[控制器](../../tools/auth_probe/first_use_probe.py)
才把唯一诊断class打入新实例providers JAR。无META-INF/services、配置、依赖
副本或原同名类；原脚本和命名空间冲突先检查。原launcher执行重增强，诊断
短bean属性从已验证的JAVA_OPTS通路送达。

应用仍只允许预选127.0.0.1 HTTP listener，复用原120秒/固定公开discovery及
归属前后核对；新宽限为5秒正常TERM。原服务启动、GET/停机和首用分别验证；
首用记录必须唯一，PID对应同次就绪HTTP listener，原Narayana调用者来源准确。
类不可见、缺失/重复记录、异常监听、KILL或清理unknown均不接受，不自动恢复。
无管理员/登录/发证/真实数据或治理写入；原安全/许可缺口及本机非OS隔离限制保持。

## 当前验证与开放项

当前及无Git/原缓存/旧scratch的干净源树各13项离线测试通过；JVM/OS/HTTP均mock，
涵盖原Java file:/ URI、负值、PID/来源/
边界、唯一记录/软链、组件失败不启动、unknown不读、不接受KILL、原应用参数
及单class打包、ready软链/不完整超时与编译失败不启动。执行前双审各0/0/0后，
唯一原生调用已结束；实际结果如下。
原三包、旧现场、架构/机器输入/26CSV和旧工具按计划保护，未受影响旧测试复用。
实际编译、组件、应用首用/就绪和正常停机分别由原raw核验，见[审查](CT196_REVIEW.md)。

| 阶段 | 实际结果 | 清理 |
|---|---|---|
| 编译 | 56451，exit0，5.849s；仅诊断类/夹具两class | 无信号，组空 |
| 组件 | 56622，值-1822285739，原Utility.getpid首帧；777字节/2帧未截断，重复读取不增记录；两空TCP样本 | TERM/143，0.908s，无KILL/组空 |
| 原应用 | 56705，唯一127.0.0.1:55871/FD250；67样本中两次非空，公开discovery通过；8588字节/32帧明确截断 | TERM/143，48.841s，无KILL/组空/端口可绑 |

控制器退出0/63.326s。应用record PID56705对应同次readiness listener，原有符号
值26687374、线程1。保留栈内的调用路径为KeycloakMain.start经Quarkus启动、
原录制startRecoveryService任务、NarayanaJtaRecorder/QuarkusRecoveryService、
RecoveryManager/AtomicActionRecoveryModule初始化、Uid到Utility.getpid；其中间
帧保留在有界原记录，省略表示不作为完整路径结论。最后保留帧为Optional.orElseGet，
truncated=true，不把32帧当全栈。诊断class来源为私有providers JAR，原UUID
和Narayana调用者为锁定原JAR，这才证明本次Class.forName可见性。

新JDK459文件/550条目独立按原TAR重核字节/过滤模式。六JAR保持，单class JAR
与编译字节一致，其SHA为3ee6dae6e5e832c2e7cf50fedb414f20fbe705b5102c70580c522836ff550a0c。
原三包、旧展开964文件/1072模式、六旧JDK、CT192–195原始输出及保护125/17/56/4、
26CSV/两个binding和原admitted工具前后核验通过。实际独立双审两套分级均各
0/0/0，无必要finding；原始
服务日志保留且不回贴，公开discovery沿用原控制器校验结果，未进行登录或发证。

原应用最早Bean读取、无插桩首用、旧FD183来源、真实身份/治理/current、合法
A/B和C3整体保持开放。仅接受本次插桩配置下的有限观察；CT189旧失败结论不
改变。后继另建计划，先核无诊断类配置验证与后续认证/治理接入前置，不复用
已消费额度。
