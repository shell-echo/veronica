# CT261 成熟VM/container入口供给与目标前置

## Scope、状态、输入与所有权

accepted / vm-container-supply-preflight。主会话唯一writer；两位未参与
实施者只读审精确候选。execution baseline已在可见任务上下文锁定；
Git只作Repository追溯，不成为架构/领域输入。

输入为[OS/资源停点与成熟路线比较](../tools/sigstore_probe/NPM_REGISTRY_OS_PREFLIGHT.md)、
[前置计划](CT260_REGISTRY_OS_PREFLIGHT.md)、
[固定registry Adapter](../tools/sigstore_probe/NPM_REGISTRY_ADAPTER.md)。
复用38项policy、5项未跑crypto、原4次失败与原供给/源/许可/SDK守卫证据，
本片不重跑这些检查或继续同义Seatbelt试参。

只核既有本机Docker Desktop单一候选。已知只读元数据为4.96.3/build244472、
com.docker.docker；docker路径指向该app内CLI，版本自报不是来源证明。
核精确文件/原厂发行渠道、维护/许可/安全边界、Apple独立代码身份/本地
策略信任，以及未来运行目标；不把存在/自报/同源checksum当独立认证。
不自制通用VM/container、密码或资源框架。

## 白名单与 Non-goals

仅十路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT261_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,NPM_REGISTRY_OS_PREFLIGHT.md,VM_CONTAINER_SUPPLY_PREFLIGHT.md}、
tools/registry_probe/README.md。代码/原输入锁/profile/六包环境不改。
私有证据、脱敏选段、临时产物仅本片自有.checks目录0700。

不执行Docker或其helper/plugin/backend，不连接daemon/Unix socket/远端
engine，不启动app/VM/container，不取镜像/DMG/新runtime，不安装升级/签改
现有包，不修改系统代理/TLS/权限/Keychain/全局缓存或用户配置/AGENTS。
五false、SDK关闭守卫、Blueprint/Contract/C1/机器/CSV保持。
不运行真实registry/PGP/Node/npm/Go或合成密码/完整SDK初始化。
PR最终人工合并；前驱未合并则按其固定已审内容建立依赖PR。

## 定向调查与验证

1. 只读已知app的Info、直接目录中的version/component/manifest/license
入口；限选定CLI与主backend的size/SHA和架构/代码签名，避免全盘扫描。
以完整文件摘要与封印/签名覆盖界区分已装对象、原厂DMG与实际运行服务；
签名/本地policy核只用系统工具读取，不执行候选。先核本地manual；
允许一次codesign strict/deep校验（<=30秒）及一次spctl只读assessment
（<=15秒），若本机支持则no-cache/ignore-cache；不写assessment规则或
信任配置，不绕过失败。完整图/源码/guest供给未明就保留未知。
2. 官方网页/源码与本机供给入口对照，保存可读原文和精确URL/观察时点；
只取小型文本checksum/元数据，不取发行包/镜像。核本版/较新修复与适用
维护范围，不从发布日期或Apple签名推全栈无漏洞；许可只列适用条件与
未定事实，不代用户作付费/合同承诺。
3. 运行目标只读默认Docker配置中的currentContext、所选context的
Name/Endpoints.docker.Host/SkipTLSVerify及路径socket元数据；相关环境
覆盖只选DOCKER_HOST/CONTEXT/CONFIG/TLS_VERIFY/CERT_PATH的非空覆盖情况（空串与未设置不作区分）及
必要脱敏目标分类。不得输出auths/token/helper凭据或复制原始配置，
不读取TLS密钥/连接端点；自定义未知目录/URL含userinfo或不可安全解释
则标未知、停止受影响解析。最多16个context元数据，单JSON<=64KiB。
把配置声明与实际engine/VM身份、liveness、专有资源与授权分开。
4. 明确OS允许/拒绝、全生命周期初始化/FD、资源hard cap/CPU/文件/
输出/wall/回收、Linux runtime/native供给与专用engine前置。仅形成
待验证清单，不编写可运行Docker命令/取latest镜像，不改SDK守卫。
5. Git diff --check、实际十路径/新增链接/UTF8-LF、外部/本机新证据的
定向绑定与文档核，两份独立精确审查。旧未影响证据直接复用。

## 停止、Rollback、偏差和风险

来源/current/维护/许可/完整闭包/目标/OS或资源不明，停止安装执行；
签名或policy失败不改信任/权限求通过。范围、输入、验证变化先更新计划。
以新显式提交回滚，不重写共享历史或用户工作。已记录并收口一项临时输出偏差：签名显示参数把requirements写到仓库
根的任务自有文件；白名单检查检出后确认归属并转存私有证据，原目标
app/系统信任未改，未重跑校验或扩大执行。驱动源原样留存为文本。
有限accepted仅前置核定/准确停点，不等Docker/engine/image供给全部通过，
也不等OS/资源/SDK/密码/Contract/生产准入。新可执行用途须独立计划与
精确执行前双审，条件未闭仍保持SDK、安装和目标执行关闭。
收尾确认命令/代理停用，只清理明确自有且无后续用途的可再生产物；
保留必要来源/诊断/审查/恢复证据，不清理外部app/配置或共享缓存。

## 有限交付结果

十文档/14新增本地链接、UTF8-LF、Git diff --check与新摘要/封印/声明的
定向收据绑定通过；代码/原锁/profile/环境未改，38旧检查直接复用，
5合成密码与完整SDK初始化未执行。
两位独立实质复审各P1/P2/P3=0/0/0，必要finding已闭：环境收据只支持
没有非空覆盖值，不能区分空串/未设置；原收据/driver保留，解释侧记
不冒称重读。临时requirements输出偏差已确认归属收纳并披露，未改
目标app/系统信任或重复原生审计。
本机入口的精确字节、已签封印与独立Apple策略观察已建立；同源DMG
期望值、已装app与实际运行engine仍分开。完整Linux/guest/plugin图、
许可/维护适用性、专用目标与OS/资源硬界未闭，有限accepted只覆盖入口
前置核定，不准入Docker/VM/SDK或真实registry/安装执行，五false保持。
