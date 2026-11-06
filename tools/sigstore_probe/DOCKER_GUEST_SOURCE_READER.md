# 实际guest摘要、源码维护与成熟静态读取入口

后继[Mac arm64精确供给与运行前置](EROFS_MAC_SUPPLY_PREFLIGHT.md)已
取得固定reader/依赖、核静态链接并拒绝不适用OS门槛；bundle只读声明
不等独立认证。原kernel不一致和安装执行关闭继续保留，以下仍限原片范围。

当前 **blocked / kernel-producer-reader-admission**：实际kernel字节的
LinuxKit banner与组件/许可的Ubuntu标签不一致，不能据后者绑定对应
源码/patch/config/许可维护。desktop.img有EROFS一致指纹，成熟读取
入口已固定，但未准入或执行。完整制品继续复用，安装执行/VM/SDK及
原五false保持关闭，不提高Contract/Gate成熟度。
见[计划](../../plans/CT265_DOCKER_GUEST_SOURCE_READER.md)、
[审查](../../plans/contract_foundation/CT265_REVIEW.md)、
[静态结构化结果](docker-desktop-4.98.0-guest-reader.json)及
[原完整对象/Apple与封印边界](DOCKER_DESKTOP_COMPLETE_ARTIFACT.md)。

## 原对象复用与关键反证

固定4.98.0/245422 Mac arm64完整DMG，572651785 bytes，SHA256
`9c6f13ce4edda2abf20d801552b6acb96acd3d64b3e91b50c4484353802758b5`。
原dev/ino/size/mtime仍相符，复用整件SHA及内外Apple/资源封印的原时点
证据；没有下载、重复哈希整件/kernel/image或重跑签名/旧policy。
本次读取在相同只读DMG映射中，核精确路径/大小与读取前后identity。
复用旧身份不称新的current认证或后续运行许可。

| 实际资产 | 固定完整SHA256 | 新读取结果及限制 |
|---|---|---|
| kernel，39200776 bytes | e8576b7088c47232606cdffec3551e6f854ddc24753bb53cfe66eb1f4900568f | file识别ARM64 Linux Image；strings完整exit0得到两个7.0.14-linuxkit字面banner，含Alpine GCC15.2.0/binutils2.45.1和2026-10-30构建字样，未启动内核或重建 |
| desktop.img，590200832 bytes | bd74fe7a140d08ea66dba0309ecc412b478d0e7812b8b0cc18a3787868cfa9d0 | 现有file5.41/系统magic仅返回data；首尾各4096-byte原件已记录，偏移1024魔数字节e2e1f5e0与EROFS一致，不等整结构或校验和通过 |

前片sealed componentsVersion.json写linuxVersion=Ubuntu-7.0.0-33.33；
本次sealed OSS-LICENSES唯一kernel标签也为同一Ubuntu版本。
这两个一致的声明不能排除与实际kernel字节的矛盾。banner只是静态
字面信息，不能证明真正源revision、补丁应用、编译器供给、运行版本
或可重现构建；反证足以停止把Ubuntu入口当该SHA的对应源。

## 包内许可：已读通知不等适用闭包

本版nested frontend CodeResources、68148-byte LICENSE.rtf及
7855916-byte OSS-LICENSES已实际读取，后两项完整SHA与nested files2/
hash2相符；其所在同一未变app已在原片deep/strict核定。未执行frontend
或转换器，未把通知文本当源码或新的独立producer证据。

OSS-LICENSES有1681个字面Begin标签；kernel@Ubuntu-7.0.0-33.33段含
GPL-2.0相关标识及许可文本，其区段摘要/精确长度见JSON。未在这些
标签中发现五native库或erofs条目，只是此文本的范围观察，不能推断
二进制不含该组件、无其他通知或许可证缺失。LICENSE.rtf保留原始RTF，
未接受条款，不据局部文本作完整guest/源码许可或法律合规结论。

## 源码、patch/config与维护绑定仍未闭

[LinuxKit内核文档](https://github.com/linuxkit/linuxkit/blob/master/docs/kernels.md)
说明正式kernel包承载kernel/modules/config，构建还依赖系列配置、
patches及builder；[公开kernel目录](https://github.com/linuxkit/linuxkit/tree/master/kernel)
本次仅列5.x/6.x系列，无所需7.0.x目录。它限定该次目录观察，不证明
厂商源码不存在；未拉镜像、builder或大源码，也未将一般文档当本版
producer。需要厂商将实际kernel SHA映射到精确源、patch/config、
modules及构建输入，并解释Ubuntu标签与LinuxKit字面的差异。

[上游7.0.14标签](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux/+/refs/tags/v7.0.14)
是2026-06-27的stable源入口，未证明Docker该SHA只含该上游revision。
[当前kernel.org列表](https://www.kernel.org/)未列7.0为当前stable/LTS；
[上游维护说明](https://www.kernel.org/category/releases.html)将分发内核
支持交给发行方。没有据未列出直接推厂商EOL、无补丁或脆弱；同样不把
Docker本版CVE修复声明、较新构建日期或版本号当适用维护已闭。
本片不重跑旧Ubuntu/GPL未版本化入口；确切producer/源、patch/config/
完整许可与维护仍未知，guest内部包/服务/runtime图也尚未读取。

## 成熟静态reader比较与唯一后继

先据真实结果缩小格式，再比较已有系统入口、成熟专用reader与自制。
系统file5.41显式使用/usr/share/file/magic.mgc、不用-z或用户magic；
现有bsdtar3.5.3/libarchive3.7.4的文档支持archive/ISO等，不能据上游
格式列表推本机EROFS读取能力，故没有对data盲跑-tf或换参数试解包。
hdiutil只用于已认证外层DMG，不挂载guest文件系统/驱动；自写文件系统/
压缩/内核parser没有已证必要性，拒绝引入。

[上游EROFS布局](https://github.com/torvalds/linux/blob/v7.0/fs/erofs/erofs_fs.h)
的super offset为1024，[magic定义](https://github.com/torvalds/linux/blob/v7.0/include/uapi/linux/magic.h)
为0xE0F5E1E2。本片仅比对四字节指纹；没有解释/接受feature flags、
CRC、压缩算法或完整目录图，不把签名字节当格式验证成功。

选定单一后继：[erofs-utils1.9.4](https://github.com/erofs/erofs-utils/tree/v1.9.4)
的公开dump.erofs入口。tag对象20ca6747ae03043895a3120c1ea3c863a573213a，
对应源f36cadb5c563995ab3aa8572a60ed6b721b9557d；这两个是外部依赖的
精确来源锁，不是Veronica内容权威或Repository候选链。
[本版man](https://github.com/erofs/erofs-utils/blob/v1.9.4/man/dump.erofs.1)
提供--cat/--path到stdout、--ls/--path目录读取及-s；可在准入后减少
通用落盘解包的副作用。[fsck入口](https://github.com/erofs/erofs-utils/blob/v1.9.4/man/fsck.erofs.1)
用于一致性检查，但--extract涉及完整inode数据/额外CPU和IO；本片
未运行任一工具，不使用--no-sbcrc，不准入写guest或extract目录。

[1.9.4 ChangeLog](https://github.com/erofs/erofs-utils/blob/v1.9.4/ChangeLog)
包含fragments提取修复；实际核[读路径修复](https://github.com/erofs/erofs-utils/commit/d91fc81373228849446fa5728fe65cb95b3abef7)
与tag关系：修复是本版祖先、相差两个提交，已包含，不把检索收录日期
误当修复晚于发行或声明仍未修复。此项修复包含不等安全无漏洞、完整
current或实际镜像feature兼容。

[固定COPYING](https://github.com/erofs/erofs-utils/blob/v1.9.4/COPYING)
声明大部分liberofs采用GPL-2.0+ OR MIT，其他文件MIT但有逐文件例外；
没有将其概括成全图纯MIT。[configure](https://github.com/erofs/erofs-utils/blob/v1.9.4/configure.ac)
有lz4/lzma、libzstd/libdeflate等条件分支，还需明确实际Mac arm64制品/
编译、链接与开启功能依赖闭包。GitHub对tag返回verification.valid，
只是服务端观察，不代独立OpenPGP身份/bootstrap的本地验证。
当前PATH未找到dump.erofs/fsck.erofs，未扫描全盘断言缺失，未取得/
安装/编译或执行新reader；没有引入新runtime来绕过供给停点。

## 运行前置、回收与验收边界

后继需先锁定reader精确供给、许可/安全维护、独立信任及实际压缩功能，
再设精确只读image/输出文件、拒网络/guest执行/额外device/写入的OS
隔离和host资源硬界。原512MiB总内存/VM与host预算、专用target问题
仍开放。普通deadline/CPU/FSIZE或只读挂载不等OS/内存硬边界；不得
先运行未准入parser补source或操作系统证据。

本片现有Apple签名系统file/tar和Xcode实际strings均静态验Apple锚；
用可信host工具有界检查已认证包，不是候选运行准入。两次DMG只读
挂载分别用于格式/许可及未知格式的首尾指纹。后续复核发现，所称
“事前补计划”的阶段说明未完整写入方法章节，现记为已发生的计划
记录偏差，不能沿用该项判断或补造过去。原回收/字节等证据各按原
范围有效。每次实际Writable三false、精确device/路径、stdin关闭和
readonly/nobrowse/noautoopen/noautofsck，最终自有attachment清零，
所有组结束、DMG身份稳定。没有guest mount、解包、候选或VM执行。

十一文档/14新增本地链接、新原件/17源关系的定向验证通过；独立
实质双审各P1/P2/P3=0/0/0，无必要finding。旧38项policy及未影响
签名/失败/供给证据复用，
5密码/完整SDK未跑，原代码/锁/profile/环境/关闭守卫和五false未改。
发布只交付这些新静态事实与准确停止点，不等完整供给/来源/运行通过。
