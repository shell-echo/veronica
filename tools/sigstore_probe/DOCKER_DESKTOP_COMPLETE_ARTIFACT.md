# Docker完整制品、Apple认证与guest静态清单

后继[实际guest与源码/静态reader核定](DOCKER_GUEST_SOURCE_READER.md)已
复用本片完整对象，读取kernel字面及sealed许可，发现LinuxKit与Ubuntu
标签不一致，并取得EROFS一致指纹。完整source/维护与reader运行仍
未准入；以下保留本片原观察范围，后续新事实见该入口。

当前已取得4.98.0/245422 Mac arm64完整DMG，完整SHA256及独立Apple
静态认证通过；包内实际选定清单与资源封印已核。**guest完整包图、
精确源码/补丁/许可及维护绑定仍未闭合**。安装执行、VM/SDK新用途及
原五false关闭，不提高Contract/Gate成熟度。
见[计划](../../plans/CT264_DOCKER_COMPLETE_ARTIFACT.md)、
[审查](../../plans/contract_foundation/CT264_REVIEW.md)、
[实际静态清单](docker-desktop-4.98.0-vm-guest.json)与
[专用目标/OS资源前置](DOCKER_DESKTOP_FIXED_SUPPLY.md)。

## 完整对象与新的可完成传输条件

固定[官方arm64对象](https://desktop.docker.com/mac/main/arm64/245422/Docker.dmg)，
共572651785 bytes，完整SHA256为
`9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5`，
与前片已锁官方checksum一致。完整摘要在连续无重叠/缺口的拼接中
计算，文件dev/ino/size/mtime绑定前后稳定；没有重哈未变旧96MiB。
期望摘要、HTTPS、ETag和局部SHA各有边界，独立Apple身份另行验证。

比较原独立curl、未有受控分段输出的浏览器及系统成熟curl连接池后，
选单进程--next/默认连接复用；作者控制源只编排固定对象和验收，
不实现HTTP、密码或通用下载器。不改curlrc/代理/TLS/CA/Keychain，
每次以-q禁用隐式配置，固定HTTP/1.1、identity、If-Match及官方URL。
原96MiB的23个完整piece只读复用，不使用截断前缀。

| 阶段 | 实测 | 验收范围 |
|---|---|---|
| 新条件探针 | 补slot16/18/22，共12MiB；12.746835秒，约987140 bytes/s；num_connects=1/0/0 | 精确206/范围/总长/ETag/长度与exit0，实际报告连接复用并满足512KiB/s门槛 |
| 首批连接池传输 | 新增20个4MiB，共80MiB，累计188MiB | slot47在HTTP206且num_connects=0后body超时，curl28/60.004222秒；不归为旧TLS建立失败 |
| 唯一定向恢复 | 复用188MiB，只补90个缺口/375519497 bytes；传输阶段673.591780秒，exit0/组结束 | curl原生--retry 1处理受支持暂态错误；所有最终范围完整，再核整件SHA |

恢复前先读本机curl手册并更新计划：--output普通文件由原生客户端在
重试前移除失败数据；不用append/stdout重定向、retry-all-errors或
retry-connrefused。单次尝试60秒、retry-delay1/retry-max-time120，
父整体1800秒、单文件5MiB与计入完整拼接的1200MiB磁盘预算不放宽。
retry-max-time不是严格墙钟上界。原生恢复实际有新连接，不能声称
全程零重连；最终90行num_connects之和3。配置的每项retry限1，保存
原始stderr/JSON，但未单独跟踪各次尝试，不能由父回调时间推迟延根因。
完整结果不证明网络故障已根治或未来持续吞吐保证。

## 独立Apple静态认证与只读生命周期

同一完整对象上系统codesign显示Docker Inc (9BNSXJN65R)、Apple Root CA
链和stapled票；严格验证要求Apple generic锚及该Team，exit0。
spctl open/primary-signature带ignore-cache/no-cache返回accepted、
source=Notarized Developer ID。imageinfo显示ULMO、未加密/无SLA。
旧4.96.3的信任没有转移到新对象；本次结果限定新对象及观察时系统策略，
不等完整source/current/producer、安全无漏洞或执行准入。

首次只读attach已成功，但作者误用diskutil字段名而在内层读取前停止。
实际Writable/WritableMedia/WritableVolume都是false；精确自有device
已detach并核无attachment。事前补计划后仅一次字段纠错重挂载；同样
readonly/nobrowse/noautoopen/noautofsck/stdin关闭，自有mount与device
关联，三个Writable字段均false。没有接受条款或触碰用户app/VM。
此设置不宣称noexec或已实现OS隔离。

内层app为com.docker.docker、4.98.0/245422、arm64，最低macOS14.0；
主入口com.docker.backend。codesign --deep --strict及同一Apple/Team
要求exit0；spctl execute仅作静态policy assessment，返回Notarized
Developer ID，未执行app。每个原生命令的组结束、目标stat稳定；两轮
精确自有挂载均已detach并核无剩余attachment，不强制卸载其它设备。

## 本版清单与封印的实际范围

可见bundle元数据共264项，linuxkit目录恰有7个普通文件。所选10文件
共897073400 bytes，完整SHA见JSON；这不是整个guest或全依赖Manifest。

| 实际对象 | 本次证明 | 尚未证明 |
|---|---|---|
| componentsVersion.json | 494 bytes，SHA f7f6d4d7c0d757e45cf4605bcfe3392bd7afac83426639533d97237f8f5e46a1，与已验CodeResources files2/hash2相符 | 声明不等逐个guest实际版本/完整源或producer构建 |
| kernel | 39200776 bytes，完整SHA e8576b7088c47232606cdffec3551e6f854ddc24753bb53cfe66eb1f4900568f，files2/hash2相符 | 实际内核配置、补丁、modules及源/维护映射 |
| desktop.img | 590200832 bytes，完整SHA bd74fe7a140d08ea66dba0309ecc412b478d0e7812b8b0cc18a3787868cfa9d0，files2/hash2相符 | 内部格式/包/服务/runtime/initrd/rootfs图未解析，不自制文件系统解析器或启动镜像 |
| 五native库 | libMoltenVK、libepoxy.0、libkrun、libsailor、libvirglrenderer.1的实际完整SHA均与files2/hash2相符 | 精确版本、对应源/补丁/许可和适用维护未知，不按文件名推版本 |
| 三host入口 | backend/socket/virtualization逐件完整SHA；主入口由primary CodeDirectory验证，后两项为files2 cdhash/requirement | cdhash不当完整文件SHA；不当完整host供给或运行结果 |

封印组件表声明engine/CLI29.9.2、buildx0.38.1、compose5.6.1、
credentialHelpers0.9.12、Kubernetes1.36.1、linuxVersion Ubuntu-7.0.0-33.33、
gitCommit cd60164f8c91e91743b73d143cb3c8fe3041982e；其余字段原样保存
在JSON。gitCommit只是厂商组件声明，非Veronica内容权威或已取得源码。
未见单独initrd/rootfs文件只描述可见目录，不证明desktop.img内部不存在。
LICENSE.rtf及7855916-byte OSS-LICENSES仅观察到路径/大小，未读内容；
后者超本片小文本界，不绕过限制，完整许可仍未闭。

## 源码、维护与停止条件

[本版发行说明](https://docs.docker.com/desktop/release-notes/#4980)声明移除
Mac vmnetd helper及Linux TCP CVE-2026-98432修复；可见清单未见该helper。
声明与实际封印对象已有版本层关联，仍缺kernel SHA到修复补丁/构建
配置的producer绑定，不能把WSL专项修复当Mac证明。既有GPL入口旧HTTP
观察和许可指向按原范围复用，没有重跑同义下载或当本版对应源码。

仅据新组件声明作有界官方核查：[Ubuntu精确source入口](https://launchpad.net/ubuntu/+source/linux/7.0.0-33.33)
在检索工具中不可达；[Ubuntu原公告](https://lists.ubuntu.com/archives/resolute-changes/2026-September/029821.html)
含历史33.33的main-version包装记录；[官方PPA目录](https://ppa.launchpadcontent.net/canonical-kernel-team/ppa/ubuntu/pool/main/l/linux/)
本次列39.39的dsc/diff及7.0.0原tar，未检索到所要33.33 dsc。
这些均不能将实际Docker kernel SHA绑定到对应源/config/patch；不可达或
某目录未列出不证明源不存在或停维护。未下载大源码包或验DSC签名。
[LinuxKit上游](https://github.com/linuxkit/linuxkit)是通用工具包入口，目录
名不确定其本版revision或desktop.img构建。没有全网不存在的结论。

后继必须先取得绑定上述实际SHA的本版producer/SBOM/源码、补丁/config/
许可与维护输入，或建立经独立计划核定的成熟静态guest读取入口以缩小
包图未知；不能直接运行Docker/VM来补证据。专用实际target、Linux
workload供给与host/VM内存/CPU/磁盘/进程硬界按原计划仍待验证。
38旧policy及未影响源/签名/失败证据复用；5密码测试和完整SDK初始化
未跑，共享关闭守卫/原锁/profile/环境/原五false不改。

本片有限交付覆盖完整制品、独立Apple观察及选定实际清单；源码/维护/
许可、完整guest和执行目标仍受阻。验证与独立双审结果见审查记录；
发布不把这些开放项变成完整供给或运行通过。
