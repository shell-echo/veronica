# CT265 实际guest摘要、源码维护与成熟静态读取入口

## Scope、输入、状态与所有权

blocked / kernel-producer-reader-admission。主会话唯一writer，独立双审
未参与设计/实施并只读审精确candidate；execution baseline仅锁任务上下文。
输入为[实际对象/信任与停止点](../tools/sigstore_probe/DOCKER_DESKTOP_COMPLETE_ARTIFACT.md)、
[实际文件/摘要](../tools/sigstore_probe/docker-desktop-4.98.0-vm-guest.json)、
[前片计划](CT264_DOCKER_COMPLETE_ARTIFACT.md)和不变的target/OS/SDK边界。
复用原572651785-byte完整DMG及整件SHA、内外Apple时点观察，不下载、
重哈整件或重跑原签名/38项policy；新读对象须绑定精确来源与稳定性。
固定kernel SHA e8576b7088c47232606cdffec3551e6f854ddc24753bb53cfe66eb1f4900568f，
desktop.img SHA bd74fe7a140d08ea66dba0309ecc412b478d0e7812b8b0cc18a3787868cfa9d0。

本片优先核实际格式/内核声明、包内许可的适用边界，与确切producer/
源码、patch/config、适用维护的绑定。比较成熟静态guest读取方案，
只在本机已有系统入口确实适用时有界读取，不以缺工具为由自写解析器。
源/current/许可维护/读取前置未闭，停止受影响后继，安装执行保持关闭。

## 白名单与Non-goals

最多十一条：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT265_REVIEW.md,SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md}、
tools/sigstore_probe/{README.md,DOCKER_DESKTOP_COMPLETE_ARTIFACT.md,
DOCKER_GUEST_SOURCE_READER.md,docker-desktop-4.98.0-guest-reader.json}、
tools/registry_probe/README.md。新JSON仅记本次实际静态观测和未证事项。
私有原件、控制源、收据、临时资产仅本片0700目录；旧完整DMG/96MiB
及原证据只读，不删改。根/子AGENTS、代码、原锁/profile/环境/SDK共享
关闭守卫、C1/机器/CSV及原五false不变。

不安装/编译/执行新的reader、guest/app/backend/helper/plugin，
不启动VM/container/daemon、不连用户socket、不取镜像/runtime/大源码。
不挂载guest文件系统、加载驱动、不修改镜像/用户app/VM/配置/凭据/
TLS/代理/信任/Keychain，不接受条款、付费或新增共享设施。PR沿本会话
确认授权自行处理，核精确head与保护，不启自动/定时或绕过保护。

## 有界方法与成熟入口比较

1. 现有完整制品stat与原收据相符，复用原独立Apple/封印证据；不把
   此复用称新的current认证。用同一hdiutil只读/nobrowse/noautoopen/
   noautofsck/stdin关闭独占挂载DMG，记录device与实际Writable三false。
   不触碰已有attachment，每命令组结束；失败/超时也只回收精确自有
   attachment，未确认回收不收尾。只读设置不声称noexec/OS隔离。
2. 先用已有系统file5.41（明确系统magic、无-z/外部解压）识别两个实际
   文件；用系统strings只读kernel的字面版本/banner，最多16MiB文本。
   目标路径/大小及前后identity稳定，原文件摘要按同一未变DMG复用。
   许可读取本包已知LICENSE.rtf(68148 bytes)、OSS-LICENSES(7855916 bytes)
   及该nested app CodeResources；各<=8MiB，总新本地证据<=64MiB。
   新复制许可与原封印关联，不将Electron通知当全guest许可。
3. 比较已有bsdtar3.5.3/libarchive3.7.4的实际格式、hdiutil系统映像范围，
   以及相应专用成熟reader（依实际格式择一，如SquashFS-tools/e2fsprogs/
   libguestfs）。不因上游格式列表就声称本机支持。已有系统bsdtar仅在
   file识别属于其文档支持格式时一次-tf静态列表，输出<=16MiB；不-x
   落盘、不写guest。若格式不适用/列表失败，停止该入口，不换格式
   参数同义重试。专用工具不在已准入路径时，只核官方精确版本/供给/
   许可/维护/独立信任及运行前置，不安装或执行。自制格式/文件系统/
   内核/密码解析器不是本片范围。
4. 据实际新读取的banner/元数据/许可/格式，定向核本版producer、精确
   源/patch/config/许可与维护输入；新网络文本每对象<=3MiB，有界时间，
   不重下完整制品，不重复旧GPL未版本化入口或等价目录遍历。无法
   取得精确对应输入只记证据范围/未知，不推无源码、EOL或CVE已修复。
   组件表、banner、上游source/changelog或普通签名各不单独闭合producer。
5. 父编排用已有stdlib/系统工具，命令deadline30秒、CPU20秒、core0、
   输出普通独占文件按用途RLIMIT_FSIZE<=16MiB；自己的组超时结束并
   确认。格式读取失败不解除信任/资源或换新runtime。元数据原件/新
   收据保留，挂载finally卸载与自有attachment复核；只保留有用途资产。

## 验证、停止、Rollback、偏差与风险

Git diff --check、实际白名单、UTF8-LF与新增本地链接；实际格式/版本/
许可原件及控制源、系统工具结果和封印关联的定向检查。独立双审从
需求推正常/边界/失败再核精确candidate，不重跑未影响的旧检查。
38项仅复用，5密码/完整SDK仍未跑。仅文档/静态清单，不提高平台成熟度。

源/维护/独立信任/格式/供给/许可/安全或资源未知，停止受影响后继；
保留可审查diff及恢复条件，不将Apple/字面版本或部分许可证提升为
完整guest/source/运行通过。实质输入/方法/界限变化先更新计划。
Rollback用新显式提交或新索引切片，不重写共享历史。
后续复核确认，曾尝试补计划，但方法章节未完整纳入第二指纹阶段；
旧“事前补计划”不能作为成立证据。该已发生的计划记录偏差如实纠正，
不补造历史；原两次只读/精确回收、原件/许可及未运行reader的证据
按各自原范围仍有效，不能据本更正扩大旧授权或运行准入。
最终清理仅明确自有、已停止且不再用于证据/近期复用的临时输出；
保留完整DMG、旧96MiB、新必要原件、失败/审查证据及一份当前恢复入口。

## 已证结果与剩余绑定

kernel字面7.0.14-linuxkit与sealed组件/许可Ubuntu标签不一致，停止
按Ubuntu标签推对应源码；新许可完整SHA与nested封印匹配。镜像只获
EROFS一致指纹，未验结构/CRC/包图。选定固定erofs-utils1.9.4公开
只读入口，相关读路径fix已在tag内，但Mac arm64实际供给、独立信任/
依赖和OS资源前置仍未闭，未安装执行。完整制品与38旧项复用，
5密码/完整SDK未跑；十一文档/14新增链接及新原件/源关系核对通过，
独立实质双审各P1/P2/P3=0/0/0，无必要finding。整体blocked，
安装执行/VM/SDK和五false关闭。
