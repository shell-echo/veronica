# PR11 离线测试检出独立性修复

## Scope、输入与阶段

`accepted / offline-test-isolation-subset`。输入为[CT193](CT193_NARAYANA_PROCESS_ID.md)、
[CT194](CT194_STARTUP_PROPERTY_BRIDGE.md)及原两个离线测试文件。远端必要P2指出：
Narayana模拟测试未创建scratch父目录，startup类初始化无条件读取忽略的原ZIP。
普通干净检出因此无法运行离线守卫。先复现，再消除这两个隐式前提。

唯一架构仍accepted r31/C1，本片仅Repository测试维护，不改变领域或成熟度。
实际shell与组件证据继续受原切片范围约束。

## 方案、Non-goals与所有权

复用unittest.mock与标准临时目录：Narayana测试将RUNS指向每例独占临时根；
startup离线守卫使用第一方合成字节和自有目录，原ZIP仅在显式启用的shell观察
路径读取。父目录按需创建在当前仓库内，未知清理保留；不添加新依赖或复制
生命周期控制器。与只补旧目录相比，隔离根可以避免依赖/污染旧原生现场。

不运行三种wrapper、java/javac/Keycloak或真实业务，不改变probe运行逻辑、原
锁/制品/旧结果/26CSV，不修改AGENTS、配置、权限或凭据，不绕过必要finding。
主会话唯一writer；两位独立reviewer从干净检出场景推导预期，再核精确提交、
断言与原始测试输出。不递归委派。

8条writer路径：STATUS.md、plans/README.md、本计划、plans/contract_foundation/
PR11_OFFLINE_TEST_REVIEW.md、tools/auth_probe/README.md、test_narayana_probe.py、
test_startup_properties.py、offline_test_support.py。scratch仅plans/contract_foundation/.checks/pr-merge-20261030/，
离线测试仅创建本仓库下自有pr11-offline-tests临时根。旧现场只读。

## 验证与停止、Rollback

在仅复制第一方所需源文件、无Git/忽略缓存/旧scratch的目录先复现；修复后用
同样新根执行普通discovery，预期11+3离线测试通过，3个原shell case显式跳过，
原ZIP与原CT193/CT194运行根仍不存在。当前源码相同范围补测，原始输出、退出、
路径/编码/链接及git diff --check核对；运行probe与shell实现字节不变，复用
未受影响旧实际证据，不重新运行native或业务全量。

必要finding或独立审查未闭，不合并对应PR；代码/来源范围扩大、清理unknown、
源树漂移即停止受影响操作，先更新计划。Rollback用新的显式提交，不改共享
历史或用户工作。首次修订的临时父目录接受预置软链接，独立审查已指出；改为
共享守卫在创建/使用前拒绝父及祖先软链接、核实际路径位于仓库根内，并补
两个软链接变体拒绝且不向模拟根外写入。有限检查不承诺多用户原子隔离。
剩余真实属性/反射/首次读取与CT189阻塞保持。

## 验证、独立审查与当前结果

原两个缺陷已在仅含第一方源、无Git/ZIP/旧scratch的树中分别复现。修后新鲜
9源文件导出与当前源码均17项：14通过、3个显式wrapper观察跳过；原CT188包
与CT193/CT194根未创建。长度/等长hash漂移及旧/存在/软链根守卫继续有效，
新增叶父和plans祖先软链变体均拒绝且模拟根外为空。原probe/stub/锁不变，
原实际组件/shell证据仅在未变路径复用，不称本次原生重验。

独立初审发现固定父目录软链边界后已集中修复，两路最终P1/P2/P3及
blocker/major/minor各0/0/0，无必要finding。8路径/UTF8/LF/本地链接与
git diff --check通过，见[审查](contract_foundation/PR11_OFFLINE_TEST_REVIEW.md)。
仅接受离线测试检出独立性和目录守卫，真实属性/认证/治理及C3整体未提升。
