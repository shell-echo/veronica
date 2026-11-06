# Docker修复候选、完整VM/guest供给与专用验证目标

[后继完整制品取证](DOCKER_DESKTOP_ARTIFACT.md)已用条件Range保留96MiB
完整范围；续取因HTTPS连接错误停止，仍非完整DMG，未进入Apple或
本版guest读取。本页原厂期望锁与目标/资源前置继续有效，安装执行关闭。

固定单一候选为Docker Desktop **4.98.0 / build245422 / Mac arm64**。
这是官方发行元数据与修复候选锁；完整VM/guest、独立发行认证、许可与
实际目标未闭，安装执行、SDK及原五false关闭。
见[计划](../../plans/CT262_DOCKER_FIXED_SUPPLY.md)、
[审查](../../plans/contract_foundation/CT262_REVIEW.md)、
[旧入口观察](VM_CONTAINER_SUPPLY_PREFLIGHT.md)和[OS停点](NPM_REGISTRY_OS_PREFLIGHT.md)。

## 固定对象和修复适用性

2026-11-06观察的[官方发行页](https://docs.docker.com/desktop/release-notes/#4980)
将4.98.0记为2026-11-03，Apple-chip链接指向build245422；不以其它平台
或latest替代。下表区分原厂期望与实际取证，不能互相代替。

| 对象 | 固定值 | 证明范围 |
|---|---|---|
| 发行入口 | [Mac arm64 Docker.dmg](https://desktop.docker.com/mac/main/arm64/245422/Docker.dmg) | 固定URL，HEAD声明572651785 bytes，非文件实测 |
| 原厂期望SHA256 | `9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5` | [77-byte checksum文本](https://desktop.docker.com/mac/main/arm64/245422/checksums.txt)声明；文本自身SHA256为`6cb2c39e23f80dc258e296373a68c9d135906d4f2b090f0c2f88e7201808d01f` |
| 旧本机对象 | 4.96.3/244472，CLI29.9.2 | 复用原静态观察，不冒称本次重读或新版字节 |

| 比较版本 | 本用途相关的原厂依据 | 有限决定 |
|---|---|---|
| 已装4.96.3 | 4.97段描述4.96.x及以前第三方token日志问题和VM网络修复 | 不选作新用途修复候选，未读用户日志或推断实际泄露 |
| 4.97.0 | [该段](https://docs.docker.com/desktop/release-notes/#4970)列CVE-2026-114409与CVE-2026-99999修复 | 有新版修复依据，不能覆盖4.98新增Linux TCP项 |
| 4.98.0 | 列Linux IPv4 TCP UAF的CVE-2026-98432修复 | 选为Mac候选；另列的WSL2 CVE-2026-112917及WSL3.0.3条件不当Mac事实 |

跨版本累计覆盖、实际guest源码/补丁与binary对应、Mac功能暴露和全部
当前漏洞适用性没有逐项闭合；不由版本号较新或下载可达推全栈安全。
4.98 Mac段还声明移除com.docker.vmnetd并自动卸载旧helper，因此现机
升级有外部副作用，不在本片取证范围，不修改用户现有Desktop。

同源HTTPS/checksum不是独立发行认证。完整下载实测、外层/内层签名、
资源封印、Apple当前策略/撤销与完整producer关联须分别取得。旧版的
Docker Inc (9BNSXJN65R)和Notarized Developer ID只证明原观察，不能
转为4.98.0身份或完整guest源码/安全通过；ETag/日期也不提供这些证明。

一次配置600MiB/180秒deadline的私有DMG取证仅收到1272648 bytes；
curl在自身deadline退出28，实测整体约180.03秒，自有进程组已结束，
父控制器没有另触发超时。配置deadline不当作精确墙钟硬界。
此为不完整响应，不是完整文件摘要不匹配或发行篡改结论；前缀摘要不
用作DMG身份。完整摘要条件未成立，未执行image info/verify、DMG或app
签名/策略检查，也未挂载、安装或执行包内程序。没有扩大时间/信任
或改用其它提取器重试；失败收据和事前固定的控制源保留。

## 完整VM/guest供给和对应源码

不从旧494-byte组件表或跨版更新列表拼装4.98.0完整manifest。

| 层 | 必须固定的供给与绑定 | 当前缺口 |
|---|---|---|
| host | 本版Info/build、CLI/backend/helper及实际加载的库/plugin、封印和独立Apple身份 | 仅新DMG期望锁；旧对象不能转用 |
| VMM/OS | 所选Apple Virtualization调用方、system framework/host OS适用支持、代码身份/升级边界 | 精确本版实现、host兼容与实际配置未验 |
| VM boot/guest | boot配置、kernel/config/modules/补丁、initrd/rootfs/系统包、启动服务/磁盘模板的实际字节/摘要 | 未取得本版完整manifest及producer关联，不填推断版本 |
| 容器栈 | Engine/containerd/runc或实际替代runtime、cgroup/seccomp/LSM与必要网络/共享组件 | 本版闭包及源/许可/维护映射未闭 |
| workload | Linux arm64镜像index/平台manifest/layer/config digest、CPython/六包/native和固定fixture | 未取镜像/runtime；Darwin六包不等Linux供给，不自动resolver/pull |
| 源码/许可 | 精确源/补丁/config、binary构建关联与通知，Desktop使用主体/条款 | 未闭；Engine开源许可不代Desktop许可，未接受条款/查账号/付费 |

[官方许可页](https://docs.docker.com/subscription-billing/desktop-license/)
将开源通知指向应用内Acknowledgements，部分GPL源码指向未版本化
[License.tar.gz](https://download.docker.com/opensource/License.tar.gz)。
只读HEAD声明22544578 bytes、Last-Modified为2017-04-06；源目录GET
返回HTTP404/NoSuchKey。HEAD因大小保护exit56，body下载0；目录GET
进程exit0不等HTTP成功。未取/解包源码包，HTTP头不认证内容或年代，
也不证明没有其它当前源码供给；但该入口未给245422到guest组件的
对应关系，不能结完整源码/补丁义务。发行页不等完整rootfs SBOM。

VMM/许可HTML超时的部分响应保留作失败证据，不当完整页面；取得
Docker官方文档仓库对应完整小型Markdown作能力/链接依据，仍不等
4.98.0的producer证明。所核入口未取得完整绑定，不宣称全网不存在。
恢复需本版完整包/封印/manifest和逐项guest/源码/维护/许可关联，补
独立身份与当前授权；只有版本列表、旧目录或同源hash仍保持关闭。

## 专用验证目标

选择**任务独占、可回收的macOS arm64验证机，固定4.98.0候选并使用
Apple Virtualization framework后端的Linux arm64 VM**作为待核类型。
尚无已分配机器、endpoint或运行授权；host/OS支持、许可、供给、资源
owner及退出边界须先闭合，不创建付费/共享设施。

[官方VMM说明](https://docs.docker.com/desktop/features/vmm/)将Apple
Virtualization列为稳定选项。Docker VMM要求至少4GB VM内存，4.86起
使用Docker自身实现，不能沿用旧libkrun身份；本片完整原件未核定其
Mac适用发布状态，Windows发行段的Beta不转用。选前者依据其稳定定位，
不宣称已测满足本用途。HyperKit为Intel遗留路线，不用于
此arm64目标；没有必须自制VM/通用sandbox的已证功能缺口。

不能复用当前承载用户desktop-linux/socket及既有VM磁盘的Desktop
实例；另建context、容器或目录不自动产生专用VM。目标记录必须绑定
host资产/owner/回收授权、固定client/endpoint/engineID/VMID、kernel/
arch/runtime/cgroup与磁盘/网络归属、唯一任务标记和漂移拒绝条件；
socket owner、可连接或版本自报不足。内层容器不能约束host backend，
VM边界也不能代内层文件/网络限制。

host启动前须核调用方、配置/日志/缓存/辅助服务、更新/telemetry副作用，
只访问任务独占位置；不复用用户home/auth/helper/代理/CA/plugin或继承
socket/FD。显式endpoint和干净env/config仍须与实际服务身份核对。
未闭时不连daemon，也不用替代client绕过停止条件。

## OS隔离和资源硬界的执行前验收

以下是同一实际目标必须取得的证据，不是已通过测试或Docker命令。

| 关口 | 正常、拒绝和失败证据要求 |
|---|---|
| host/VM | 启动/配置/磁盘/日志/共享目录/管理接口均为任务资产；无用户卷/容器/凭据，host网络/后台行为另有限界和回收；不能用内层策略推host限制 |
| 文件 | 固定输入和完整runtime必要只读成功；其它host/guest读、写、mount/socket/device/管理接口不可达，含symlink/继承FD；rootfs只读不等禁止所有读取/临时写 |
| 网络/进程 | 对外、host服务及loopback socket均拒绝，none网络仍有loopback；初始化后fork/其它exec真实拒绝，clone线程需求另核，default seccomp不能代测 |
| 工作负载内存 | 512MiB聚合硬界含解释器/native/后代，明确匿名页/页缓存/共享页计量、swap硬界和组OOM；实际故意越界、无逃逸/泄漏且不影响其它任务；配置回显/RSS不足 |
| VM/host预算 | VM及host backend/helper独立于512MiB另定数值、计量/强制机制和越界回收；VM memory设置不等host进程组硬界。未锁数值/机制不能运行，4GB最低值不等已分配预算 |
| CPU/时间 | 固定quota/period及有效cgroup，另有全工作负载累计CPU预算、父wall deadline/强制回收；每进程RLIMIT_CPU或限CPU数不等累计总界 |
| 文件/磁盘/输出 | tmp/磁盘块及inode、单文件/总输出/日志都须明确数值/硬机制，含host后台增长；stdout/stderr有界，不以应用长度检查替代 |
| 初始化 | public signer日志/GNUPG/Ed25519/native及后代自启动起计入边界；必要初始化行为与随后拒绝条件分阶段锁定、关窗口并实测，无遗留FD/线程/后代绕过 |
| 回收 | 超时/OOM/启动失败/控制连接中断均fail closed；任务进程/容器/VM不遗留，按精确归属回收，不prune用户资产 |

所有前置闭合后，以新独立计划和执行前双审锁精确目标/输入/限制及
共享守卫变更，再考虑五项合成密码与完整SDK初始化。旧38项policy按
未影响范围复用；真实crypto/Linux供给/跨VM端到端尚无结果。合成通过
也不开放真实registry/PGP/安装或Contract/Gate成熟度。

十文档/16新增本地链接、UTF8-LF、Git diff --check与新来源/期望值/
HTTP语义/控制源绑定通过，最终两份独立复核各P1/P2/P3=0/0/0，必要
finding已闭。有限accepted只指核定与准确停点；未取得完整DMG/guest/
源码/独立认证或实际target。无新传输条件/完整固定对象时复用失败，
不原样重试；安装执行、SDK及五false保持关闭。
