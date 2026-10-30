# CT194 独立审查与验证

范围见[计划](../CT194_STARTUP_PROPERTY_BRIDGE.md)及[桥接记录](STARTUP_PROPERTY_BRIDGE.md)。
主会话负责shell链与实现；只读取证者核原Quarkus字节/源码，未参与独立验收。
两位独立reviewer须先从原要求、精确上游来源与原脚本列正常/边界/失败预期，
再核精确版本、假Java固定、调用配方与原始argv/退出/组空证据。

先验正常场景为env短bean键在-cp前、env→append→CLI同键argv顺序、配置
空格/撇号保真、status10第二次只prepend built。原包/member漂移、旧/存在/
软链根、stub非唯一或第三调用、超时/异常退出/组未收敛必须失败。原静态
任务顺序、属性工厂catch继续与Bean/Utility缓存不得被提升为真实配置成功。

执行前两路精确审查无必要finding后，单次套件5项无跳过通过，含两个守卫和
三种原shell观察，共四次假Java调用。两位reviewer亲自对四份原NUL记录逐
token重构全argv，核script.pid/VM公共项/server属性/原jar路径/入口/配置；
env键位置、三同键顺序、引号与第二次参数差异完全吻合。三份原脚本/stub
副本hash与锁/受审代码相同；driver和三case均exit0，限额内、无清理信号，
当前三组均空，原始与派生记录相同，无cleanup-unknown。未复跑shell或JVM。

执行前及实际结果独立审查各P1/P2/P3与blocker/major/minor均0/0/0，无必要
finding。原三包/probe/四旧JDK、CT192/CT193原始记录与旧失败现场、保护
125/17/56/4、26CSV/binding和原工具前后保持；路径/编码/链接/diff检查通过。
运行文件此后未变，最终仅归并文档。原CT193组件/11项测试、原45+3控制器及
架构输入证据按未变范围复用，未新跑旧业务全量或服务。

仅接受原shell向假Java的参数观察和原包静态初始化桥接；真实JVM取值/反射
安装、首次Bean/Utility读取、旧FD183来源仍未证明，CT189及真实身份/治理/
current、C3整体保持开放。后继先独立选择实际值/首次读取观察点与启动前置。
