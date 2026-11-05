# registry 验证的 OS 隔离、启动诊断与资源前置

[后继VM/container入口核定](VM_CONTAINER_SUPPLY_PREFLIGHT.md)已补
本机Docker候选的精确静态对象、Apple策略信任与声明目标；完整供给/
维护/运行授权仍未闭，本页OS/硬内存/SDK受阻结论保持。

当前没有完成准入的OS方案。已将启动失败定位到可复核的loader/ignition
阶段，具体被拒资源与根因仍未知；原生对照仍失败，512MiB总内存硬界未
证明。本片不改共享SDK关闭守卫、不运行合成密码或完整SDK初始化。
候选安装/真实registry/PGP/Node/npm/Go执行及五false继续关闭。
见[独立计划](../../plans/CT260_REGISTRY_OS_PREFLIGHT.md)、
[审查](../../plans/contract_foundation/CT260_REVIEW.md)和
[固定Adapter](NPM_REGISTRY_ADAPTER.md)。

## 观察对象与诊断强度

本机只读观察为macOS27.0.1/build26A434、Darwin27.0.0 arm64，kernel标识
xnu-13432.1.9~1。它们是本机所见值，不由版本号推导维护/支持或运行准入。
系统sandbox-exec存在；本地manual明确DEPRECATED，指向App Sandbox，
但弃用本身不说明本次故障原因或所有Seatbelt用途都失效。

旧三次SIGABRT/空stdout、stderr收据复用。只读取同进程名与对应时窗的
三份OS崩溃报告并保留最小脱敏字段；原收据没有PID，因此旧报告关联是
进程名/时窗吻合，不是精确PID绑定。三份均为EXC_CRASH/SIGABRT，
termination namespace 0x23、code2；faulting stack为dyld的
ignition_halt、boot_boot、ignite、CacheFinder/ProcessConfig/start。
没有Python测试/SDK栈；仅空输出不能独立证明进入程度，这些报告补强了
loader启动阶段的定位，仍不证明具体哪条权限失败。

固定[Apple XNU reason.h](https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/bsd/sys/reason.h)
把35命名为OS_REASON_LIBIGNITION，而SANDBOX为25；0x23=35。
固定[dyld CacheFinder源码](https://github.com/apple-oss-distributions/dyld/blob/fd8d0c4d52320ebf64db34f3cb280310d905c5ae/dyld/DyldProcessConfig.cpp)
显示该路径在SUPPORT_IGNITION条件下调用ignite取得shared-cache FD。
这是与栈一致的公开实现依据，不是本机二进制重现/完整源码绑定。
本机xnu标识的精确公开tag查询404；不从另一个公开revision解释code2的
私有细义，不把namespace本身当sandbox拒绝证据。

## 有新依据的一次有限原生对照

本机/System/Library/dyld不存在，而
/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld存在且包含
shared-cache成员。原profile读取/映射的Cryptex路径只到OS/usr/lib，
没有覆盖这个OS/System/Library/dyld目录。结合loader栈，形成有限假设：
补该单一cache目录read/map可能使系统/bin/echo启动。该推断不是根因。

只在私有诊断副本中补这一个目录；deny-default及网络/fork/write/其它
exec拒绝意图不变，不改交付profile或原代码。单一原生echo固定marker，
最小env、CPU5秒、wall15秒、core0；stdout/stderr为父亲自打开的独占文件，
kernel FSIZE各16KiB。自有session/group清理复用原已审控制函数。
这不是严格单变量重现：相对旧尝试，CPU/FSIZE更紧，输出从pipe改为
有硬文件界的regular file，自有TMPDIR/ALLOWED也不同，不能用它作单一
权限的因果排除，更不能断言cache目录一定无关。

实际约0.012秒，returncode=-6、无stdout/stderr/marker，组与组长均确认
结束，无超时，无SDK导入。取得与本次实际PID精确对应的OS报告，仍为
0x23/code2及同一dyld/ignition栈。故在此受限配置下单补cache目录没有
取得启动成功；不把它误记成OS负例通过。

两轮定向log show分别只查旧时窗三进程及本次精确PID的sandbox reporting；
均exit0但无匹配诊断，不能证明没有deny。没有被拒resource的新证据，
不再猜mach-lookup、路径、特权或放宽allow-default；最多两次预算只用
一次，不为耗完预算再跑。六个OS正/负检查均未取得完整结果。

## 成熟方案比较与当前选择

| 路线 | 原厂能力依据 | 适用差异与当前前置 |
|---|---|---|
| 本机Seatbelt/sandbox-exec | 本地manual描述profile后exec及子进程继承；原deny-default profile可审 | 已两阶段共四次启动失败，只有本次原生对照精确PID归因到loader阶段；没有可运行/完整拒绝结果，不继续同义试参 |
| App Sandbox＋签名helper | [Apple保护用户数据](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox)与[嵌入命令行工具](https://developer.apple.com/documentation/xcode/embedding-a-helper-tool-in-a-sandboxed-app)：entitlement限制资源，helper继承宿主sandbox | 需要独立签名app/helper、构建/供给及Python/native集成与读边界核定；不是给现有CLI加一串flag即可；也未证明本用途总内存硬界。不签改原Python/系统程序 |
| 受控Linux VM/container | [Docker资源控制](https://docs.docker.com/engine/containers/resource_constraints/)给出硬memory、swap及CPU/cgroup能力；[Desktop设置](https://docs.docker.com/desktop/settings-and-maintenance/settings/)区分整个Linux VM资源 | 可把内存硬界与工作负载边界一起验证，作为单一后继供给核定候选；本片未准入任何具体client/daemon/VM/image，也未证明内层文件/网络/fork/exec策略 |

本机只有docker client路径存在的观察，未执行该binary，未读凭据/endpoint
配置、连接daemon、启动VM/container或取镜像。文件存在不等精确版本/
独立来源/current/维护/授权通过。其余所查podman/colima/limactl/qemu/
prlimit没有PATH入口，也不据此断言机器绝无这些能力。

[Docker none网络](https://docs.docker.com/engine/network/drivers/none/)仍保留
loopback；它不等所有socket调用被拒。默认[seccomp说明](https://docs.docker.com/engine/security/seccomp/)
以广泛兼容为目标，不自动代本用途的禁止fork/其它exec负例。VM内存设置
也不等某一job内存cap；须核实际内核/daemon/cgroup、memory与swap、
专用资源归属及host socket/mount边界，不复制示例latest镜像或用privileged/
unconfined求通过。迁到Linux须重新核Linux runtime/native wheel的tag、
独立供给、许可与维护；原Darwin六包/native环境不能直接当Linux交付。

本片只选VM/container为后继静态核定路线，未作运行选型/准入。成熟路线
仍有供给/整合义务，不能据此改写自制通用sandbox、密码或资源框架；
没有证明成熟能力在已明确要求下存在必须自制的功能缺口。

## 资源限制：策略、机制与未证明项

| 项目 | 原实现/机制 | 目前结论与执行前必要验证 |
|---|---|---|
| CPU | 原preexec RLIMIT_CPU=15；本次原生对照5 | 每进程CPU时间，不是整组总预算；未做越界拒绝测试，fork拒绝也未证实，不能把它当聚合CPU保证 |
| 文件/输出 | 原RLIMIT_FSIZE64KiB、父管道每stream64KiB；本次regular输出文件16KiB | FSIZE不限制pipe。原父输出界与FSIZE职责不同；本次空输出仅证明未写，不证明越界拒绝已验 |
| wall/回收 | 原父wall45秒、TERM3/KILL2及组长退出后的group检查；本次wall15秒 | 控制流与38项策略证据复用；本次正常快速结束、组/组长确认。不把mock或未触发deadline当真实超时/后代回收试验 |
| 内存 | 原RSS512MiB父采样，无kernel hard cap | 采样有间隙且只观察目标，不能界定所有native/后代内存；不能作为本用途总内存硬界 |
| AS/RSS接口 | 本机stdlib只读RLIMIT_AS=RLIMIT_RSS=5，所见AS为无穷；未改父限额 | 正面源码显示可能存在地址空间机制，仍须核本机语义、shared-cache计量、mmap/native/后代及真实边界行为；当前未完成 |
| 隔离/FD/env | 最小env/-I/-B/新prefix、精确输入/读目录与禁网络/写/fork/exec意图 | 这些不互代OS边界；本地sandbox manual所述已打开FD仍可用的限制必须纳入stdio/FD清点；六个正负检查尚未完成 |

上表的“本地sandbox manual”指随本机系统提供的sandbox(7)，不是外部工程
的架构或契约输入。原资源值是待验证策略，不因API调用没有报错就宣称
越界拒绝已通过；本片只读getrlimit，没有memory压力试验或改系统限额。

固定[公开XNU RLIMIT_AS分支](https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/bsd/kern/kern_resource.c)
调用vm_map_set_size_limit，不能称macOS没有任何hard-AS机制。
[同源resource.h](https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/bsd/sys/resource.h)
将RSS作为AS的兼容别名。相对之下，[Apple归档manual](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/setrlimit.2.html)
描述的是旧RSS压力偏好及per-process CPU/文件语义，不能跨版本直接当
本机硬RSS/总内存保证。新公开源也未与本机13432.1.9内核绑定；目前既不
否认其实现，也不宣称512MiB总内存已可执行。本片没有冒险分配越界内存
或设置用户级NPROC来验证，也没有对共享环境施加全局限额。

## 继续与停止边界

38项policy/实际固定输入准备、原完整供给/许可/源关联按未影响范围复用，
本片不重跑旧测试/RECORD/runtime摘要。五项crypto只有实现，仍未执行；
public signer完整初始化的日志/GNUPG、vendored Ed25519及native路径未验。
所有代码、原输入锁、环境和共享关闭守卫未变，参考时点仍仅historical；
当前时点/签署时点/发行身份/Veronica来源授权缺口不由OS核定补齐。

后继若走VM/container，先独立核既有成熟入口的精确来源、维护、许可、
运行目标与独立信任，端点/配置读取授权与资源归属明确前不开daemon；
再锁最小runtime/native供给和完整边界。只有真实启动与允许读取、拒读/
写/网络/fork/其它exec、总内存/CPU/墙钟/输出/清理均证明，并有精确执行前
双审，才可在更新后的独立计划中改SDK守卫、运行原五合成密码测试和
完整public signer初始化。合成成功仍不开放真实registry或目标安装执行。

十路径/16新增本地链接/UTF8-LF与Git diff --check定向核通过；两份独立
实质复审各P1/P2/P3=0/0/0，必要finding已闭。官方页的JS占位已补为
可读官方Markdown/正文留存并独立核对；不是以URL存在代能力证据。
有限accepted只覆盖本片前置核定与准确停点，OS/SDK/资源执行阶段仍
blocked，不是密码/隔离/Contract通过。
