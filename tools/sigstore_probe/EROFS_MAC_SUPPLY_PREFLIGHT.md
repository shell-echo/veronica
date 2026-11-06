# erofs-utils Mac arm64供给、依赖与运行前置

后继[三bottle独立认证闭合判断](BOTTLE_AUTH_CLOSURE.md)已核候选外
workflow/原run与未验签声明的范围，判断现有输入不能闭合首运行；
需新独立输入恢复。以下原供给/OS门槛与kernel反证继续有效，安装执行关闭。

当前 **blocked / erofs-independent-trust-runtime**。固定reader及两个外部
原生依赖已取得并完成有界静态核定；一份lz4因minos过高被拒绝，改核
同版Tahoe目标。独立发行/构建认证、完整许可安全/系统库和运行硬界
仍未闭，未安装、重定位/重签、编译或执行候选，原五false不变。
见[计划](../../plans/CT266_EROFS_MAC_SUPPLY_PREFLIGHT.md)、
[审查](../../plans/contract_foundation/CT266_REVIEW.md)、
[精确静态供给](erofs-utils-1.9.4-mac-supply.json)与
[原guest/源码停点](DOCKER_GUEST_SOURCE_READER.md)。

## 选定供给与实际可达范围

比较原厂固定源构建、[MacPorts1.9.4](https://ports.macports.org/port/erofs-utils/)
与[Homebrew1.9.4](https://formulae.brew.sh/formula/erofs-utils)。前两者不能
消去编译器、构建依赖/原生图和独立发布认证；本片选Homebrew精确
bottle静态供给，未运行brew/port或接受包管理器自动安装行为。
原erofs1.9.4 tag/source/公开入口及读路径fix直接复用，不重查旧源链。

以实际[API快照](https://formulae.brew.sh/api/formula/erofs-utils.json)和
外部公式源15bd78e715ad494b25d7937eaa097d31660ee1fd锁版本/配方，三个
配方完整SHA均与API ruby_source_checksum相符。检索页缓存曾给lz4
1.10.0，实际保存API为1.11.0；不拿旧检索结果覆盖当前锁。该源码锁
仅是候选外部依赖provenance，不定义Veronica内容权威。

| 固定对象（均revision0/rebuild0） | 实际bytes | 完整bottle SHA256 |
|---|---:|---|
| erofs-utils1.9.4 arm64_golden_gate | 301294 | 52f5839126989be9551bfd9c74c9b1ca3ad3fae118a63b627d38111403fd83c0 |
| lz4 1.11.0 arm64_tahoe，所选替代 | 306894 | f25384fe48be399693954cf6b1b48da50ae795a29058ca7abfe91fc4c3e8b623 |
| xz5.8.4 arm64_golden_gate | 788797 | b2b5d6523153be05c20bcc51cd358ea3dd1f4bf893748fdedb779ab508ea63ce |
| lz4 1.11.0 arm64_golden_gate，拒绝用于本目标 | 306893 | 464d0e2782c24627a2ffa99093daaf8a7f9e2acbdae1ac4587d8724b85f2dbf9 |

四份原件均从固定GHCR blob有界取得，SHA与所选digest相符；GET按401
挑战取得匿名pull scope，未借用户凭据。首次reader的正常307被作者
只列302的控制源拒绝；保留源/失败收据，事前补计划后只消费已保存
官方Location，不重取reader registry/token、不改TLS/摘要/资源界。
API/摘要/HTTPS及下载可达不提供独立发行或当前信任认证。

## 实际Mach-O、OS门槛与直接依赖

只读TAR元数据/固定普通成员，不extractall，不保留执行位。四包共202
成员（18/38/108/38），逐包路径/类型/大小界已核；静态读取两个reader
入口和三份dylib，其余programs不执行。系统otool经Apple锚静态核，
file/otool/codesign读取的不是候选执行结果。

| 实际对象 | 架构/minos | 直接链接与范围 |
|---|---|---|
| dump.erofs、fsck.erofs | arm64 / 27.0 | lz4.1、lzma.5及Apple libz.1/libcurl.4/libxml2.2/libSystem.B |
| lz4 golden_gate | arm64 / 27.2 | 仅另依赖libSystem；本机复核27.0.1，门槛不满足，拒绝运行 |
| lz4同版Tahoe | arm64 / 26.0，SDK26.5 | 与本机仅静态版本门槛相容；同一API中明确替代对象，未把OS版本降级或执行试错 |
| liblzma5.8.4 | arm64 / 27.0 | 仅另依赖libSystem；不把这两项当系统cache完整图 |

原生install names仍含@@HOMEBREW_PREFIX@@，并非可直接运行布局。
reader linked-current为lz4 1.10.0/liblzma14.3.0，所选库为1.11.0/14.4.0；
compatibility-version与install-name相符只提供静态必要条件，不等
重定位、符号/行为ABI、平台或真实workload通过。未改install_name、
重签或加载；任何后续变换都须锁新字节及原始来源关联。

Mac配方运行依赖仅lz4/xz，构建另有autoconf/automake/libtool/pkgconf，
lz4另列cmake；Linux的libfuse/util-linux/zlib-ng不被混作Mac事实。
实际发现的Apple libcurl/libxml2等说明配方两项不是完整native图；
其共享cache身份、补丁、传递库/初始化与实际系统维护仍未核闭。
所有五份Mach-O的strict静态完整性返回0，但均Signature=adhoc且
TeamIdentifier未设置，没有独立Apple发布者认证或公证结论。

## 配方、SBOM、许可与维护边界

原包没有INSTALL_RECEIPT.json；三包source-only SPDX各仅一项source、
filesAnalyzed=false，不能代runtime/tab或完整依赖图。包内非bottle配方、
source checksum/版本是声明关联，未证明本次实际builder、全部输入、
patch/config或完整制品到源码可重现关系。

reader的COPYING与原固定1.9.4许可摘要相符，描述liberofs通常GPL-2.0+
OR MIT、其余MIT及逐文件例外，但原bottle没有其引用的LICENSES文本。
lz4的LICENSE区分lib的BSD-2-Clause和其它代码的GPL-2.0-or-later；
xz的COPYING区分liblzma0BSD、脚本/工具及逐文件例外，并保留相关许可
文本。配方SPDX、摘要通知或选中一个dylib不能直接关闭完整许可图。

[lz4 v1.11.0原发行说明](https://github.com/lz4/lz4/releases/tag/v1.11.0)
声明与旧版二进制兼容；它不是所选bottle的运行/安全/构建证明。
[xz5.8.4发行](https://github.com/tukaani-project/xz/releases/tag/v5.8.4)及
[GHSA-5qpq-xqfv-j9pg](https://github.com/tukaani-project/xz/security/advisories/GHSA-5qpq-xqfv-j9pg)
将相应decoder分配失败问题列为5.8.4修复，支持版本取舍，不等完整
current/漏洞评估或实际binary适用性通过。旧erofs读路径fix证据复用。
Homebrew测试只展示mkfs构造用例，没有本项目dump/fsck正常/拒绝测试；
公式旧“fsck不支持提取”注释也不被当本版实际运行失败。

## 独立信任：新声明已取得，密码和producer仍未闭

GitHub连接器不覆盖该attestations endpoint，故仅用既有curl无用户
凭据读取官方公开API。三个所选bottle各一份Sigstore0.3 bundle，
DSSE只base64/JSON解声明；各subject包含本次完整digest，SLSA v1，
没有进行签名、证书/日志/根/时间/current认证，不按声明发信任。

reader声明dispatch-build-bottle.yml；所选lz4/xz则声明
publish-commit-bottles.yml。预期repo独立固定Homebrew/homebrew-core，
原gh前置的dispatch期望不能因payload写了publish就默默放宽；必须
先从候选外核定各对象身份/工作流，再核实际验签后条件。声明中的
github-hosted只描述签名路径，不认证native builder；此边界直接复用
[既有producer机制核定](OPENSSL_BOTTLE_PROVENANCE.md)。

新reader的OCI index可读，但所选child digest请求HTTP404，已停止，
未改变Accept/认证/来源同义重试，不推blob缺失、损坏或恶意。
因此没有把OCI层/producer/tab/source关系补成已认证闭包。
[成熟gh入口](GH_ATTESTATION_PREFLIGHT.md)及其供给、独立root/current/
初始化/执行停点继续适用；不运行未准入verifier自证这些新bundle，
不引入自制密码/证书/日志客户端或把两个不同发行者互相自证。

## 原停止点、记录纠正与运行恢复条件

完整Docker DMG、实际kernel/image SHA、原Apple、EROFS指纹和38旧项
全部按未变范围复用，本片没有重下/重哈/挂载DMG，5密码/完整SDK
仍未跑。7.0.14-linuxkit与sealed Ubuntu标签不一致的producer/source/
patch/config/许可维护停点保持；reader供给不能补平该不一致。

本片纠正前片“事前补计划”记录：指纹阶段未完整落入计划方法章节，
不能沿用这项判断，不补造过去。原字节、只读/精确回收及其它验证按
各自范围保留；原0 finding返回不能代此后见偏差已被审查。三处受影响
文字已如实修正，本片双审还须核此更正，不重做旧取证。

运行恢复需三个所选对象的独立producer/发行认证、完整许可安全/
原生和系统供给、精确重定位字节/加载图、实际专用target与固定image、
正常/损坏/越界拒绝测试、拒网络/guest exec/写入/额外device的OS控制
及group内存/CPU/磁盘/输出硬界。已配置deadline/CPU/FSIZE或采样不等
512MiB总内存硬界；不直接执行--version/--help或parser来补前置。
当前保持blocked，安装执行/VM/SDK/guest mount和原五false关闭。
十三路径/18新本地链接、新制品/原件关系定向核通过。独立双审初审
同一P3指出dylib自身ID误列加载依赖，已据原LC命令拆为install_name
与实际load_dylibs并经增量双审关闭；最终各P1/P2/P3=0/0/0，无必要
finding。发布不提高Contract/Gate、完整信任/供给或运行成熟度。
