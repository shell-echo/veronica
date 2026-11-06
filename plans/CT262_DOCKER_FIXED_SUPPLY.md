# CT262 Docker修复版、VM/guest供给与专用验证目标

## Scope、输入、状态与所有权

accepted / docker-fixed-supply-preflight。主会话唯一writer，两位未参与
实施者分别只读审精确候选；execution baseline在任务上下文临时锁定。
输入为[入口核定](../tools/sigstore_probe/VM_CONTAINER_SUPPLY_PREFLIGHT.md)、
[OS前置](../tools/sigstore_probe/NPM_REGISTRY_OS_PREFLIGHT.md)、
[固定Adapter](../tools/sigstore_probe/NPM_REGISTRY_ADAPTER.md)及
[前置计划](CT261_VM_CONTAINER_SUPPLY.md)。它们是供给调查与执行停点，
不提供Blueprint/Contract或运行准入。

比较已装4.96.3、4.97.0与当前官方4.98.0的适用修复，固定单一Mac arm64
候选；只读取官方小型版本化checksum、发行/组件/源码/维护/许可入口，
核完整VM/guest、必要host与Linux运行闭包的绑定缺口。确定专用验证
目标的设计范围、OS允许/拒绝与资源硬界必须取得的证据，不创通用机制。
范围有限，完整供给未闭允许准确收口为未准入，不制造通过。结果见
[固定对象/完整闭包/专用目标核定](../tools/sigstore_probe/DOCKER_DESKTOP_FIXED_SUPPLY.md)。

## 白名单与 Non-goals

仅十路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT262_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,VM_CONTAINER_SUPPLY_PREFLIGHT.md,DOCKER_DESKTOP_FIXED_SUPPLY.md}、
tools/registry_probe/README.md。私有来源/收据/验证与恢复记录只放本片
0700自有.checks；源码、原锁/profile/SDK守卫、环境、C1/机器/CSV不改。

不执行Docker/helper/backend/plugin、连接daemon/socket/远端engine、
启动app/VM/container或取镜像/源码包/新runtime，不安装升级或修改
用户app/配置/日志/diagnostics/VM磁盘、系统信任/代理/TLS/Keychain。
不以替代client绕过停点，不读凭据或接受条款/付费。复用旧38项policy、
5项未跑密码、签名/失败与供给证据；不重跑旧大文件摘要/原生审计、
OS同义试参或完整SDK。五false和安装执行关闭；PR最终人工合并。

## 调查与验证

1. 新鲜官方发行元数据锁Mac Apple-chip版号/build/URL/SHA256期望值；
   区分原厂修复声明、实际适用性、下载实测、独立Apple信任与完整provenance。
   读取本版与前版必要段，不从累计版本号推出全部旧修复或安全通过。
   公开文本不足以核guest时，仅一次固定官方DMG的隔离静态取证，私有
   目录上限600MiB/180秒，先核完整预期SHA；不把下载当安装或发行认证。
   系统工具先只读image info/DMG签名与策略；失败不绕过。只有完整摘要
   与外层独立Apple静态认证成立，才可一次只读、nobrowse/noautoopen、
   stdin关闭的任务独占mount，限本版manifest/组件/许可和guest实际文件
   完整摘要/封印绑定；不接受license、不执行任何包内程序。原生读取
   单命令<=30秒，mount<=30秒；记录准确device/mount归属并在结束detach。
   不允许替代提取器、网络挂载/自动启动、写原用户app或升级安装。
2. 官方许可页链接的源码分发目录、版本化供给/manifest入口与成熟VM
   后端官方能力定向核；网页只取小型文本，不猜测无限URL；DMG仅按上项。
   锁确实
   可见对象；没有精确本版VM/kernel/initrd/rootfs/engine/containerd/runc/
   native及源码补丁映射，就列未知并停止依赖它们的安装执行。
3. 专用target只定义任务独占资源/固定身份/最小配置/回收边界与验收输入，
   不占用当前用户desktop-linux；将host启动、VM与容器工作负载隔离分层。
   原512MiB总工作负载预算与VM/backend独立预算分开，记录必要实际越界、
   swap/OOM、CPU累计、磁盘/输出/wall与完整初始化前置。
4. Git diff --check、十路径、UTF8-LF/新增本地链接及新元数据/引用与结论
   定向绑定；独立双审先推正常/边界/拒绝条件再核精确候选。旧检查仅按
   未影响范围复用，无新SDK/crypto测试执行。

## 停止、Rollback、偏差与剩余风险

来源/current/许可/完整闭包/独立认证/目标归属/OS或资源未知，受影响安装
执行停止。新用途运行前需独立计划、精确供给与执行前双审，不能以本片
文档审查解锁。Scope/输入/验证实变先修计划；保留可审diff与恢复条件。
回滚用新显式提交，不重写共享历史或用户修改。范围已在取证前显式补充
一次有界DMG隔离静态读取，用于公开目录不能绑定本版guest的缺口；未
扩候选执行/安装授权。偏差尚无；有限接受只
覆盖核定/准确停点，不等完整供给、OS/资源/密码/SDK或Contract成熟度。
确认命令与审查停用后，仅清理明确任务自有、可再生且无用途的产物，
保留必要来源/诊断/审查与恢复证据，不清外部或共享缓存。

## 当前取证结果

4.98.0/245422 Mac arm64原厂期望锁已核；一次DMG取证按180秒deadline
结束（实测约180.03秒），只收1272648 bytes、curl退出28且自有组结束，
完整摘要未取得。未进入
image/签名/挂载阶段，无安装或包内执行。未版本化GPL入口的2017年
HTTP声明与源目录404不能绑定本版guest，完整供给/源码/独立信任未闭。
专用目标只选定类型，实际资源/身份/数值硬界未建立；SDK/5密码/完整
初始化仍未跑，旧38项仅复用。范围补充在取证前完成，无安装执行扩权。

十文档/16新增本地链接、UTF8-LF、Git diff --check与新来源/期望锁/
HTTP语义/控制源绑定通过；最终两份独立实质复核各P1/P2/P3=0/0/0，
必要finding已闭。deadline与VMM状态表述已收紧到保留原件范围。
有限accepted只覆盖本片核定与准确停点，完整guest/源码/独立信任、
实际target与OS/资源仍未准入。无新可完成传输条件或完整固定对象时，
复用失败证据，不原样重试；后继仍需独立计划和执行前双审。
