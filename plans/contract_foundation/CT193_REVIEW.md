# CT193 独立审查与验证

范围见[计划](../CT193_NARAYANA_PROCESS_ID.md)与[机制记录](NARAYANA_PROCESS_ID.md)。
主会话负责实现，两路未参与设计/实现的 reviewer 各自先从原要求和来源推导
正常、边界、失败场景，再核精确版本、执行配方、测试断言与实际结果。

先验包括两精确JAR/平台/许可、禁注解处理器与新私有根、原Utility/bean/属性/
类来源和值相同、默认唯一组内loopback监听=id且全机归属相符、UUID两次无TCP。
锁漂移、缺依赖、歧义、越界、超时、异常退出、清理未知须失败；default失败
不继续UUID，不能把组件成功追认为旧FD来源或真实治理权限。

11项离线测试通过，全部启动mock。首次准备在解包阶段因外层Python错误继承
8MiB文件界限失败；原现场244项保持，javac/Java未启动。修订仅把硬限留在
JVM子进程，新根及调用字节再经独立复核后执行；两个组件模式均仅一次，没有
Keycloak恢复或补跑。

实际javac退出0，仅一个class；default原SocketProcessId id52538等于两次
自有/全机可见唯一监听127.0.0.1:52538；UUID原属性选中内建实现，两次活组无
TCP。两模式均TERM/143、无KILL，查询窗口在预算内，组/默认端口收敛。两位
reviewer直接核原始ready/result/log/argv摘要及快照，独立重算两JAR原ZIP/锁
哈希、新JDK459文件/550项原TAR字节/过滤后模式，并新查实际组空和端口无监听。
执行前、修订配方及实际结果审查各P1/P2/P3与blocker/major/minor均0/0/0，
无必要finding；最终文档保持这些有限结论。

保护125/17/56/4、原三包/probe/三旧JDK、六CT192原始记录、26CSV/binding与
原工具前后核验通过；路径/编码/链接及git diff --check通过。受测运行文件
保持原字节，后继只归并文档结果。旧45项控制器与CT192定向3项只在未变范围
复用，不声称本次重跑；架构/机器输入未变，未新跑旧业务全量。

只接受独立组件机制与清理/完整性。旧CT192 FD183创建者、原Keycloak/Quarkus
配置传递与初始化覆盖、provider就绪、真实身份/治理/current、合法A/B与C3
整体仍未证明。UUID折32位有碰撞风险，不构成生产process-id策略选择。
