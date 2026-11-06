# CT264 复用分段补齐Docker制品及Apple/guest核定

## Scope、输入、状态与所有权

blocked / guest-source-maintenance-binding。主会话唯一writer，两位未参与
实施者独立只读审精确候选；execution baseline在任务上下文锁定。
输入为[前片取证/停止点](../tools/sigstore_probe/DOCKER_DESKTOP_ARTIFACT.md)、
[固定候选/目标前置](../tools/sigstore_probe/DOCKER_DESKTOP_FIXED_SUPPLY.md)、
[前置计划](CT263_DOCKER_ARTIFACT_INTAKE.md)及其未变的OS/SDK停点。
复用23个不重叠完整piece/100663296 bytes及原头/摘要收据，不重哈未变
旧body、不接纳截断前缀。旧38项policy/签名/失败/源/许可按原范围复用，
5密码/完整SDK未跑，不重复旧全量检查或提升成熟度。

仍固定4.98.0/245422 Mac arm64，572651785 bytes，完整预期SHA256
9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5。
先核新可完成条件，再补全同一对象；完整SHA、独立Apple静态认证成立
后才读本版VM/guest实际清单，核源码/补丁/许可/维护绑定。未知保持关闭。

## 白名单与 Non-goals

最多十一条：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT264_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,DOCKER_DESKTOP_ARTIFACT.md,DOCKER_DESKTOP_COMPLETE_ARTIFACT.md,
docker-desktop-4.98.0-vm-guest.json}、tools/registry_probe/README.md。
JSON清单只在实际进入可信读取阶段后按事实创建，未进入不造空清单。
私有原件/控制源/收据/临时资产仅本片0700目录，旧96MiB只读复用。

不安装或执行Docker/app/backend/helper/plugin、启动VM/container、
连接daemon/用户socket，不取镜像/新runtime/大源码包，不改用户app/
VM磁盘/配置/凭据/日志/诊断、系统信任/代理/TLS/Keychain/AGENTS。
不接受条款、付费或新增共享设施。代码/原锁/profile/环境/SDK关闭守卫、
C1/机器/CSV及原五false不改。PR按本会话明确授权自行处理，逐项核定
保护条件与精确head，不自动/定时合并、不绕过保护或改凭据。

## 新条件核定与有界取证

1. 比较原每段独立curl（完整段可复用，但TLS新连接阶段失败）、已有
   浏览器（未有受控范围复用/输出证据）与系统curl同进程连接池。选
   成熟curl的--next/默认连接复用；不引入下载器或自制HTTP/密码协议。
   旧问题只形成假设：减少重复TLS握手可能改善获取，不作根因判断。
2. 禁用curlrc，固定官方URL、HTTP/1.1、identity及前片强ETag的If-Match。
   单一curl进程顺序取三个未完成4MiB区间（slot16/18/22），配置每段
   deadline45秒、合计180秒、每文件5MiB；全局--fail-early、无--retry
   或重定向/完整GET回退。必须各exit0/206、精确范围/总长/长度/ETag/
   实际bytes；无重复关键头、所有组结束。不从参数推断复用：明确
   要求第2/3项num_connects=0、整体实测至少512KiB/s，才认本次客户端
   实际报告连接复用/吞吐前置成立。失败即停止，不只延长原GET。
3. 探针成立才以同一原生连接池方式一次补剩余不重叠4MiB区间，单进程
   顺序请求，单段配置deadline60秒/整体1800秒；不重取已有完整段。
   原生传输错误由--fail-early停止；父收到头/范围校验失败即终止自有
   组，可能取消一笔已开始的顺序请求，不声称原子逐请求派发。
   不做同义改参。计入原96MiB、所有新输出与完整拼接的磁盘界
   1200MiB；输出/新body有界，自有组超时/失败回收。配置deadline含
   调度延迟，不当精确墙钟硬界。原生客户端内在连接恢复不等已证明
   零重连，以实际num_connects收据为准。
   首批实际新增20个完整4MiB，累计188MiB；slot47在已复用连接上取得
   3060768 bytes后curl28/60.004秒停止，group结束。此为新响应体超时，
   与原TLS建立失败区分。系统curl原文将timeout列为原生--retry可处理
   transient错误，并说明--output普通文件在重试前移除失败数据。
   据此只允许一次定向恢复：复用全部188MiB完整范围，仅补90个缺口，
   同一连接池/4MiB/60秒/1800秒/磁盘界不变；每项最多原生--retry 1、
   retry-delay1/retry-max-time120并加--fail，不用retry-all-errors或
   retry-connrefused，不改变TLS/身份条件。max-time约束每次尝试，
   retry-max-time不是严格墙钟界，以父整体deadline为准。只用原生
   --output，不向body重定向/append，不使用失败前缀；实际完整长度和
   最终SHA仍强制。恢复再失败就停止，不新增同义轮次；保留首批证据。
4. 只读复用旧完整段、新完整探针与新数据，检查覆盖连续无重叠/缺口，
   拼接精确大小并核完整SHA。只有该条件成立才进入Apple/image阶段。
   ETag/分段SHA/HTTPS不单独构成独立身份/current或完整producer认证。
5. 仅用系统codesign显示/严格验证（含已知Docker Team的Apple锚需求）
   及spctl open/primary-signature只读策略assessment；支持则同时
   ignore-cache/no-cache。每命令配置deadline30秒、输出有界，不执行
   包内代码、不改规则/签名/信任。外层独立认证不成立不挂载或换提取器。
6. 外层通过后才只读、nobrowse/noautoopen/stdin关闭的独占mount，
   <=30秒启动，记录精确device/路径与回收。内层app严格/deep静态核及
   Info/CodeResources/组件表、VM boot/kernel/initrd/rootfs和必要native
   的实际目录/完整SHA/封印关联；只读清单不作运行版本。重要文件读取
   前后identity/size稳定，结束detach；任何失败不放宽边界求通过。
   首轮attach/readonly参数成立，但作者断言误用VolumeReadOnly等字段；
   实际diskutil返回Writable/WritableMedia/WritableVolume三个false。
   未进入内层读取，精确自有device已detach且复核无attachment。
   仅据此修正实际字段判定，允许一次纠错后的重新只读挂载；保留首轮
   原源/收据，不把误断言当系统不只读或绕过认证/资源条件。
7. 对实际新组件查确切官方源/补丁/许可/维护与producer关联，小文本
   <=3MiB，不重复旧GPL同义入口。未闭闭包保持安装执行关闭；真实
   target、OS/资源及Linux workload仍属后继执行前置，不解锁SDK。

## 验证、停止、Rollback和风险

Git diff --check、实际白名单/UTF8-LF/新增链接、新原件/收据/清单绑定，
独立双审先推正常、边界、失败再核精确候选。只补实际变化影响范围；
提交/发布同树不触发重复整轮审查。无新SDK/密码/OS运行。
来源/current/许可/供给/签名/封印/维护或资源不明，停止受影响后继，
保留准确状态和恢复条件；完整目标未达不写完整供给accepted。
输入/Scope/验证实变先更新计划。Rollback用新显式提交，不改共享历史。
偏差：首轮只读字段误断言及一次纠错重挂载已如上记录，限制未降低。
GitHub通道问题不绕过凭据/保护；写入失败先只读核实际结果。
命令/代理停用后清理明确自有无用途可再生产物，保留必要失败/原件/
审查与续办证据；不删除旧96MiB、用户文件或共享缓存。

## 已证结果与后继

完整固定DMG/SHA、内外Apple静态身份与系统策略、所选10文件和7资源/
组件表封印及两轮只读回收均已证。十一文档/14新增本地链接、136连续
piece/113新有效原头、五实际控制源绑定的定向检查通过；独立实质双审
各P1/P2/P3=0/0/0，无必要finding。旧38项复用，5密码/完整SDK未跑。
实际清单/报告和审查保留当前自包含状态。guest镜像内部、源码/patch/
config/许可及适用维护、target与OS硬界未闭，因此整体保持blocked；
后继从实际kernel/desktop.img/native SHA取得producer或成熟静态读取
输入，不重下完整对象、不重复旧GPL同义调查、不准入安装执行。
