# CT263 Docker完整制品、Apple认证与guest绑定

## Scope、输入、状态和所有权

blocked / docker-artifact-intake。主会话唯一writer；两位未参与实施者
分别只读审精确候选。execution baseline在可见任务上下文锁定，不把
Git身份写成领域或架构输入。
输入为[固定候选/专用目标](../tools/sigstore_probe/DOCKER_DESKTOP_FIXED_SUPPLY.md)、
[前置计划](CT262_DOCKER_FIXED_SUPPLY.md)及其中未变的OS/SDK停点。
复用旧38项policy、5密码未跑、旧Apple/失败/源/许可/目标前置证据，
不重复旧大文件或原生审计，不把旧对象的Apple结果转用。

固定Docker Desktop4.98.0/245422 Mac arm64，572651785 bytes，预期SHA256
9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5。
目标是取得完整对象后做系统工具静态认证、资源封印/VM/guest实际清单
和源码/补丁/维护绑定；任一未知仍停止依赖该条件的安装执行。

## 白名单与 Non-goals

仅十路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT263_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,DOCKER_DESKTOP_FIXED_SUPPLY.md,DOCKER_DESKTOP_ARTIFACT.md}、
tools/registry_probe/README.md。私有原件、收据、临时产物仅本片0700
自有.checks目录；不改源码/原锁/profile/SDK关闭守卫/环境、C1/机器/CSV。

不安装或执行Docker/app/helper/backend/plugin、启动VM/container、
连接daemon/用户socket，不取镜像/新runtime，不修改现有app/VM磁盘/
配置/凭据/日志/诊断/系统信任/代理/TLS/Keychain/AGENTS。不接受条款、
付费或创建共享设施。原五false、SDK、5密码/完整初始化保持关闭；
PR只发布，不合并或启用自动合并。

## 有新依据的取证与验证

1. 固定本地候选路径$HOME/Downloads/Docker.dmg只查metadata：本次不存在，
   不扫描Downloads/home或其它磁盘。复用前片官方URL/checksum/HEAD，不
   原样重跑失败的180秒完整GET，不变更网络/证书配置。
2. 只用已有系统curl的成熟Range/If-Match能力，不引入下载器或自制协议。
   禁用curlrc自动配置，同一官方固定URL，HTTP/1.1，Accept-Encoding:identity，以前片强ETag
   作If-Match；先首尾各64KiB，单请求配置deadline15秒/输出128KiB。
   必须exit0、206、精确Content-Range/总长、ETag及实际长度；200/412/
   截断/重定向/差异立即停止，不接纳无条件GET回退。
   两小探针成功才试4MiB单段（deadline20秒，文件界5MiB）。完整且
   平均至少1MiB/s才允许分段取证；否则保留失败/吞吐证据，停止完整下载。
3. 符合上述条件才以最多4并发、8MiB固定不重叠范围一次拼接；同一条件
   请求/头校验，单段deadline30秒，不自动retry，整体配置deadline600秒、
   总本地占用<=1200MiB。首个失败停止新请求并回收自有进程组。只认
   全字节精确大小/最终预期SHA，不把ETag或局部摘要当完整对象认证。
   配置deadline有调度延迟，不声称精确墙钟硬界。控制源事前固定/记录。
   首批已实测一个8MiB完整段约25秒，其它段30秒截断；首个失败即停止，
   所有组结束。此新证据否定用4MiB探针外推持续吞吐，不说明网络根因。
   允许仅一次自适应续取：复用同一ETag/范围校验完整的4MiB探针及8MiB
   段，截断前缀不算完成；剩余改4MiB固定段、4并发、每段配置deadline
   60秒、整体1800秒，仍无自动retry/完整GET回退、同一1200MiB占用界。
   该预算依据已见约83–88kB/s低速段与完整段差异；不保证完成时间，续取
   再次失败就收口，不继续同义改参或只延长原完整GET。
4. 完整摘要成立才可一次系统codesign/spctl静态读取/严格验证与本机
   Apple策略assessment（<=30秒/命令，无修改信任，支持则no-cache/
   ignore-cache）。外层独立Apple认证未成立，不挂载或换提取器绕过。
   成立后才可一次只读/nobrowse/noautoopen/stdin关闭的独占mount
   （<=30秒），只用系统工具与标准库读取本版Info、封印/manifest/
   许可及实际boot/kernel/initrd/rootfs/必要native文件。记录精确device
   与mount归属，结束detach；不执行包内程序或接受license。实际读取/
   哈希期间大小/identity稳定；不可确认封印覆盖就保留未知。
5. 清单区分本版声明/实际文件/运行对象；只对确切新组件定向查官方
   版本源码/补丁/维护依据。小型文本<=3MiB，不盲试同义URL/下载大源码
   包；未闭guest和host闭包、许可及producer绑定仍关闭安装执行。
6. Git diff --check、十路径/UTF8-LF/新增本地链接、新范围与原件收据绑定；
   两份独立审查先推正常、边界与拒绝条件再审精确对象。旧有效检查按
   未影响范围复用，不跑SDK/密码/OS或完整原测试。

## 停止、Rollback、偏差与剩余风险

网络/来源/current/许可/身份/完整供给/封印/源码或维护不明，停止受影响
的后继动作；缺摘要不进Apple/image阶段，缺独立认证不进mount，未知
运行目标与OS/资源始终不发执行许可。范围实变先改计划，保留可审diff。
外部连接器不可用时不改认证/代理或以原生Git绕过，发布待通道恢复。
回滚用新显式提交，不改共享历史或用户工作。偏差尚无；有限接受只指
核定/准确停点，不等完整供给、OS/资源/SDK或Contract/Gate成熟度。
命令/代理确认停用后，只清理明确任务自有且无用途的可再生产物；
保留必要来源/失败/审查/恢复证据，不动用户资产或共享缓存。

## 实际结果与恢复条件

首尾64KiB和4MiB探针均完整206，范围/总长/ETag/字节核通过。8MiB批次
因截断停止，所有组结束；按事前更新计划仅做一次4MiB续取，复用完整
段、不使用截断前缀。最终有23个不重叠完整piece，共100663296 bytes
（96MiB），并非完整DMG。新段在HTTP响应前出现curl35连接错误，未用完
60/1800秒预算，也不是再次curl28；其它自有请求已取消并确认组结束。
停止条件已命中，不继续改参/回退GET；完整摘要与Apple认证/挂载/本版
manifest/guest源码及维护绑定均未进入。完整段是必要续办资产，私有
保留；原件/失败/控制源收据保留，不把局部SHA当发行认证。

需新的可完成传输条件或完整固定对象，才可在新计划下复用已验完整段，
补全相同对象并核最终SHA后进入Apple阶段。没有此新依据不重启同一
下载。实际target/OS/资源/SDK仍另有停点，五false与安装执行保持关闭。
本片可提交受阻核定及验证/审查结果，但不把状态改成完整制品或供给
accepted，也不提高Contract/Gate成熟度。

十文档/12新增本地链接、UTF8-LF、Git diff --check、新范围/头/收据与
执行控制源绑定通过；两份独立实质审查各P1/P2/P3=0/0/0，无必要finding。
旧有效证据仅复用，新增验证不等完整DMG/独立认证通过。计划仍blocked，
没有因审查通过提升安装、执行或更高成熟度。
