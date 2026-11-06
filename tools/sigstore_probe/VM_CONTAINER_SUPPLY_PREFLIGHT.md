# 成熟VM/container入口的精确供给、维护、独立信任与目标

[修复候选与完整VM/guest核定](DOCKER_DESKTOP_FIXED_SUPPLY.md)已固定
4.98.0/245422 Mac arm64原厂期望对象，细化guest/源码、专用target及
OS/资源前置。本页旧4.96.3是原观察，未升级或转用旧Apple结果认证
新版；完整供给/运行未准入，安装执行和五false关闭。

已核本机Docker Desktop4.96.3/build244472及其中CLI29.9.2的精确静态
对象，补Apple代码签名/本机策略信任观察和声明目标。维护/完整供给/
实际engine/专用资源/许可适用性及OS硬界尚未闭合，入口保持未准入。
本片不执行Docker、backend/helper/plugin，不连daemon或取镜像；SDK/
5项合成密码/完整初始化、真实registry与候选安装执行及五false继续关闭。
见[独立计划](../../plans/CT261_VM_CONTAINER_SUPPLY.md)、
[审查](../../plans/contract_foundation/CT261_REVIEW.md)、
[OS前置](NPM_REGISTRY_OS_PREFLIGHT.md)。

## 单一成熟入口与实际静态对象

本片承接已比较的Seatbelt、App Sandbox/helper与Linux VM/container路线，
只核既有Docker Desktop作为一个成熟入口候选。它具备官方维护与版本化
分发、原生CLI、VM/engine整合能力；实际执行前仍须独立验收完整边界。
目前缺口是供给/current/用途与验证前置，未证明成熟方案缺少必须自制的
功能，不新增自制VM、通用sandbox、密码或资源机制。

本机$HOME/.docker/bin/docker为symlink，实际指向
/Applications/Docker.app/Contents/Resources/bin/docker。
Info.plist声明com.docker.docker、4.96.3/244472，主程序com.docker.backend，
最低macOS14。CLI与backend都是Mach-O arm64；最低版本只是包声明，
不替本任务在已观察macOS27.0.1上的兼容/隔离验收。

| 本机静态文件（相对Docker.app） | bytes | SHA256 |
|---|---:|---|
| Contents/Resources/bin/docker | 43052752 | 6bbc39e9f2950720216f64c22d6e38afdd86a4672eee0d4e4389263c40ebd3e3 |
| Contents/MacOS/com.docker.backend | 221228320 | d5def32427caf5de9e0918cd0441dcd654d35418f23f09d0223ee28d61061269 |
| Contents/Info.plist | 2719 | 4782e34c6dfb9b61023696e75202d90e4376376c22b0998bb3cac9a47558264f |
| Contents/_CodeSignature/CodeResources | 23819 | d304e340437dc08c750889abc64927cdf5e4a1a21398e2af1a7a14de1e87652e |
| Contents/Resources/componentsVersion.json | 494 | 336a91902c629eff21cd53b8e604fa33ac88c20bc20f07ccaa6720101f5f2e2b |

新对象各按完整文件摘要固定；两可执行文件在摘要期间stat稳定，静态信任
检查后版本身份仍为4.96.3/244472。没有重复旧runtime/RECORD全量检查。

494-byte组件表声明channel=main、CLI/Engine29.9.2、buildx0.38.1、
compose5.6.1、credential helpers0.9.12、Kubernetes1.36.1、
Linux Ubuntu-7.0.0-33.33；另有Desktop CLI4.96.3、Agent1.152.0等字段。
这些是包内声明，不是已运行版本/完整SBOM或全部native/guest源码映射。
本片未查询daemon，实际服务、guest磁盘/内核/image及运行闭包仍未知。
原Darwin六包/CPython不能直接作为Linux runtime/native供给。

## 版本化发行元数据与独立信任的层次

[Docker官方release notes](https://docs.docker.com/desktop/release-notes/#4963)
将本版记为2026-10-22，并给出Apple-chip构建244472的发行入口。
本片只取[原厂checksum文本](https://desktop.docker.com/mac/main/arm64/244472/checksums.txt)：
77 bytes，声明Docker.dmg SHA256为
 a3ac78b7de67af169ca58f33a4fa4c26007840870574c80c59a7ab0c7f68d954。
未取或挂载DMG，因此此处只固定原厂声明的期望值；没有DMG实测或
“本机app来自该DMG”的逐字节证明。同源HTTPS/checksum也不单独构成
独立发布者信任或可重现构建。

只使用系统工具静态读取目标，得到如下独立于Docker下载校验和的信任观察：

- app与CLI显示Developer ID Application: Docker Inc (9BNSXJN65R)，
  链为Developer ID Certification Authority→Apple Root CA，runtime签名。
  app标识com.docker.docker，CLI标识docker；签名显示时间在2026-10-22。
- 一次app strict/deep校验exit0，约1.262秒，报告valid on disk并满足
  Designated Requirement；一次Gatekeeper execute类型的只读assessment
  exit0，约1.116秒，source=Notarized Developer ID。
- 本地manual确认ignore-cache与no-cache分别控制assessment结果的读取
  和写入；本次两者同时指定。没有更改assessment规则/信任/权限或签名；
  该选项不证明所有OS内部缓存和联网校验行为都被观察或禁止。
- 已签CodeResources对Resources/bin/docker和componentsVersion.json均
  给出hash2，分别与上表完整SHA256相等；CLI字节和版本声明因此与本次
  通过静态校验的app资源封印相联，不只凭CLI签名显示字符串判可信。

[Apple的Developer ID/公证检查说明](https://help.apple.com/xcode/mac/current/en.lproj/dev1cc22a95c.html)
支持上述系统策略检查角色。本地通过提供当次代码完整性/签名身份/系统
策略信任的观测，完整厂商构建provenance、复现构建、所有依赖安全、
未来revocation/current或Veronica运行授权仍需分别证明。它不认证正在
运行的某个engine，也不把原厂DMG或所有外部plugin纳入相同闭包。

签名显示的一份requirements输出曾因输出路径参数落在仓库根；白名单
检查已检出并确认任务归属，转存私有证据，执行源原样保留。app/系统
信任未更改，校验收据未因路径收口而重跑；此临时偏差不扩安装执行。

backend所含entitlement中app-sandbox=false，hypervisor/virtualization
为true，并有unsigned-executable-memory许可；这里只读其值。能力声明
既不证明VM已启动，也不提供本任务的deny-read/write/network/fork/exec
边界；host backend的完整启动/日志/凭据/外部配置读取须另审。

## 当前维护与许可停点

同一原厂发布页在观察时列4.97.0（2026-10-26）与4.98.0（2026-11-03）。
[4.97安全段](https://docs.docker.com/desktop/release-notes/#4970)列出第三方
API/OAuth明文日志问题（描述范围含4.96.x及以前）和VM网络栈修复；
[4.98安全段](https://docs.docker.com/desktop/release-notes/#4980)另列Linux
TCP修复和WSL2专属项。WSL项不能直接当Mac适用事实；实际guest/功能
暴露及CVE对应尚未独立逐项核验。4.96.3虽含CA信任修补，仍不能由日期/
签名/下载尚可用推导当前全栈维护安全已通过。实际本机影响未知，应用
日志和diagnostics不在本片读取范围；没有扫描、生成或清理这些资产。

[Docker Mac安装/支持说明](https://docs.docker.com/desktop/setup/install/mac-install/)
提供当前与前两代macOS的一般支持政策；它不代本版guest/current维护
或本任务兼容证据。本片不升级/卸载现有app、清理其VM磁盘、改系统
信任或把较新版本安装到用户环境。后继若变更版本，须先锁该版实际
供给、独立认证及适用维护，再评估升级/退出与资源归属。

[Docker Desktop许可说明](https://docs.docker.com/subscription-billing/desktop-license/)
适用Subscription Service Agreement，并含开源组件的单独许可义务。
Desktop使用条件与Engine/CLI开源许可不可互换。本任务的使用主体、
订阅/适用条件、完整组件通知及所需源码交付未核，不能记完整许可通过；
账号认证值未进入证据/输出；未代用户接受条款/订阅/付费。

## 运行目标：配置声明与实际服务分开

本片仅选择性解析默认Docker配置的currentContext与匹配context元数据，
没有复制原始用户配置或输出auths/helper/header/TLS材料，也不读TLS钥。
所查DOCKER_HOST/CONTEXT/CONFIG/TLS_VERIFY/CERT_PATH五字段均未观察到非空覆盖值；收据用bool(value)，不区分未设置和空串。
currentContext为desktop-linux；唯一匹配的docker Host声明为
unix://$HOME/.docker/run/docker.sock，SkipTLSVerify=false。
该路径存在、类型为Unix socket、owner为当前UID、所见mode0755。
仅对路径做metadata读取，没有连接socket；Unix路径上的false字段也
不构成TLS认证或服务身份/归属证明。

[Docker contexts说明](https://docs.docker.com/engine/manage-resources/contexts/)
与[CLI环境/参数说明](https://docs.docker.com/reference/cli/docker/)
明确context/host可以被参数和环境覆盖。因此上述只描述本次静态配置；
实际engine ID/API/VM ID/guest架构/内核/cgroup、liveness、专用性和任务
资源授权均未取得。没有读取其他任务容器/镜像/卷或连接远端endpoint。

本任务未来只应面向明确归属、可回收的专用Linux验证目标，不能把这个
当前用户Desktop socket直接当隔离实验室。target须显式固定，启动时
最小env和专用config需防止用户context、auth/header、plugin、代理和
CA自动注入；禁止用替代客户端绕过当前不连daemon的停止条件。

## OS隔离与资源硬界的执行前置

| 前置 | 必须取得的实际证据 | 当前状态 |
|---|---|---|
| 供给/current/许可 | 锁定client/backend/VM kernel/runtime/native/image与必要plugin，独立身份、维护/完整许可和升级退出边界 | 仅本机入口静态身份与部分封印绑定已核，完整图与维护/许可未闭 |
| 目标/副作用范围 | 明确专用engine/VM及资源owner，固定host/context/flags、干净config/env与FD；禁碰用户现有容器/卷/磁盘 | 只有desktop-linux/socket配置声明，未连接或准入 |
| Linux运行闭包 | 对应Linux CPython/六包/native及镜像digest、原文/源/许可/独立信任；不从Darwin锁推兼容 | 未取新供给，不使用latest示例或自动resolver |
| 隔离允许与拒绝 | 在同一实际目标核所需读取成功，以及其它文件读/写/网络含loopback/fork/其它exec失败，rootfs/mount/socket/特权/FD边界完整 | 六OS检查未完成；默认网络/seccomp配置不能代本用途负例 |
| 内存/CPU/文件 | 实际cgroup/VM支持与生效配置、工作负载总内存512MiB含native/后代、swap计量及组OOM行为；VM/host backend开销另定预算，CPU配额/总时间与文件/磁盘/输出硬界 | API/文档和RSS采样不等内核硬界；未做实际越界/逃逸/回收试验 |
| wall/清理/初始化 | 父wall、输出界、自有进程树与容器/VM生命周期回收；完整public signer日志/GNUPG/Ed25519/native导入全部计入 | 原38项控制流证据仅复用，不等跨VM端到端；SDK初始化未跑 |
| 执行前准入 | 新独立计划锁源/输入/限制及精确对象，必要双审关闭后才可改SDK关闭守卫 | 本片只核前置，不发执行许可 |

[OS核定](NPM_REGISTRY_OS_PREFLIGHT.md)中已比较的hard memory/swap、
CPU cgroup、none网络保留loopback及seccomp局限继续适用，官方原文和
未影响证据复用。本片不重复Seatbelt失败或用host权限放宽求通过。
完整前置闭合后才可在同一受控边界运行原五项合成密码和完整SDK初始化；
合成通过仍不开放真实registry、目标安装或更高Contract/Gate成熟度。

十路径/14新增本地链接/UTF8-LF、Git diff --check与新摘要/封印/声明
绑定定向核通过；独立实质双审各P1/P2/P3=0/0/0，必要finding已闭，
环境覆盖的收据含义与临时输出偏差均已准确收口。有限accepted仅覆盖
本片入口核定，不等完整Docker/VM/image供给、安全/OS/资源或运行通过。
38项既有策略检查及旧供给按未影响范围复用，5项密码测试仍未执行，
代码/原锁/环境和共享SDK关闭守卫不变，五false保持关闭。
