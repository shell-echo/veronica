# Suite3633n的MacGPG版本声明、对应源与维护边界

[本版manifest／producer后继](GPGSUITE_PRODUCER_BINDING.md)已明确
目标受阻，旧更新/诊断元数据不补本版连接；需本版原输入或明确新
取证范围恢复，不继续自动同义查询。本页源声明证据按原范围保留，
不升级为Suite实际成员/对应源/适用维护或运行准入。

本片取得并锁定MacGPG的**另一条2.5源码分支**及十三项精确供给声明，
核到两核心上游发布源/原树和相关补丁；仍不能证明它就是Suite
2026.1/3633n所含的实现。实际组件/SBOM、对应构建输入、独立发行
认证与适用补丁维护未闭，安装执行、精确制品后继和五false保持。
见[独立计划](../../plans/CT253_MACGPG_COMPONENT_SOURCE_PREFLIGHT.md)及
[前片发行边界](MACGPG_DISTRIBUTION_PREFLIGHT.md)。

## 新分支不等旧dev，也不等Suite制品

原MacGPG2公开分支列表另有gnupg-2.5.x，固定
[6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c](https://github.com/GPGTools/MacGPG2/commit/6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c)，
原root `cab2d04992fe96cbcbabb1f9123abe9f1cc1b358`，提交日期2026-05-07。
不能把默认dev的2.2.45/libgcrypt1.8.11套到它，也不能从日期较新
倒推3633n使用此分支。分支名/提交信息/原源内容定位不是制品认证。

[固定libs.json](https://github.com/GPGTools/MacGPG2/blob/6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c/libs.json)
实际有十三行，移除了旧libusb声明，libtasn1改为精确版本HTTPS地址；
这是原分支自身变化，本片没有改配方、升级候选或删除依赖求通过。
实际dylib/helper/system库闭包和本版二进制版本仍未核。

下表全部是**未取tar包的声明**。版本、源URL及SHA来自该固定原件，
不表示已取得对应包、验证摘要/旁签名或解决许可、安全/current。
readline/gettext仍指第三方镜像，不能把表内所有URL称独立官方发行。

| 原项 | 固定版本 | 声明源位置（未获取） | 原声明SHA256 |
|---|---|---|---|
| readline | 8.3 | [readline-8.3.tar.gz](https://mirror.kumi.systems/gnu/readline/readline-8.3.tar.gz) | `fe5383204467828cd495ee8d1d3c037a7eba1389c22bc6a041f627976f9061cc` |
| npth | 1.8 | [npth-1.8.tar.bz2](https://gnupg.org/ftp/gcrypt/npth/npth-1.8.tar.bz2) | `8bd24b4f23a3065d6e5b26e98aba9ce783ea4fd781069c1b35d149694e90ca3e` |
| gettext | 1.0 | [gettext-1.0.tar.lz](https://mirror.kumi.systems/gnu/gettext/gettext-1.0.tar.lz) | `d6342cbe1411a2fe7d139bfed80c2d63b1babc92acfedc72501cc105184f61ee` |
| gmp | 6.3.0 | [gmp-6.3.0.tar.lz](https://gmplib.org/download/gmp/gmp-6.3.0.tar.lz) | `be5c908a7a836c3a9bd9d62aa58563c5e9e7fef94c43a7f42dbc35bb6d02733c` |
| nettle | 4.0 | [nettle-4.0.tar.gz](https://ftp.gnu.org/gnu/nettle/nettle-4.0.tar.gz) | `3addbc00da01846b232fb3bc453538ea5468da43033f21bb345cb1e9073f5094` |
| libgpg-error | 1.61 | [libgpg-error-1.61.tar.bz2](https://gnupg.org/ftp/gcrypt/libgpg-error/libgpg-error-1.61.tar.bz2) | `7a85413f2bc354f4f8aa832b718af122e48965e9e0eb9012ee659c13c6385c93` |
| libgcrypt | 1.12.2 | [libgcrypt-1.12.2.tar.bz2](https://gnupg.org/ftp/gcrypt/libgcrypt/libgcrypt-1.12.2.tar.bz2) | `7ce33c2492221a0436f96a8500215e9f3e3dcb5fd26a757cd415e7a843babd5e` |
| libassuan | 3.0.2 | [libassuan-3.0.2.tar.bz2](https://gnupg.org/ftp/gcrypt/libassuan/libassuan-3.0.2.tar.bz2) | `d2931cdad266e633510f9970e1a2f346055e351bb19f9b78912475b8074c36f6` |
| libksba | 1.7.0 | [libksba-1.7.0.tar.bz2](https://gnupg.org/ftp/gcrypt/libksba/libksba-1.7.0.tar.bz2) | `e1d3a5745911f5a663fddecf526541c4241052a9e4cafbc92dc7f4096c7efdac` |
| sqlite | 3530100 | [sqlite-autoconf-3530100.tar.gz](https://www.sqlite.org/2026/sqlite-autoconf-3530100.tar.gz) | `83e6b2020a034e9a7ad4a72feea59e1ad52f162e09cbd26735a3ffb98359fc4f` |
| libtasn1 | 4.21.0 | [libtasn1-4.21.0.tar.gz](https://ftp.gnu.org/gnu/libtasn1/libtasn1-4.21.0.tar.gz) | `1d8a444a223cc5464240777346e125de51d8e6abf0b8bac742ac84609167dc87` |
| gnutls | 3.8.13 | [gnutls-3.8.13.tar.xz](https://www.gnupg.org/ftp/gcrypt/gnutls/v3.8/gnutls-3.8.13.tar.xz) | `ffed8ec1bf09c2426d4f14aae377de4753b53e537d685e604e99a8b16ca9c97e` |
| gnupg | 2.5.19 | [gnupg-2.5.19.tar.bz2](https://gnupg.org/ftp/gcrypt/gnupg/gnupg-2.5.19.tar.bz2) | `722aa8a426dd9b44e0d194b73bfee3a3e617d65674cd4d1d062e6df29f1788c6` |

## 两核心上游对应源的精确定位

| 上游源 | 原tag→commit→root |
|---|---|
| GnuPG2.5.19 | [gnupg-2.5.19](https://github.com/gpg/gnupg/tree/gnupg-2.5.19)：annotated tag `9df1a3820806ac64a77c2198081891abc0e45142` → commit `b0750c06a39adebcaa0d4f250156c3d3238545d9` → root `421e3648842e4b90e95ab241f0360958ecb86ede` |
| Libgcrypt1.12.2 | [libgcrypt-1.12.2](https://github.com/gpg/libgcrypt/tree/libgcrypt-1.12.2)：annotated tag `69276c18e5587b1c37bc14f4b0af698093a8cd09` → commit `efc346430901b84f1f580a147191624d7ded0db6` → root `7cfe26cadca113b7c5fe188f404c005a2d158428` |

固定原README/NEWS版本与[2.5.19发布公告](https://lists.gnupg.org/pipermail/gnupg-announce/2026q2/000504.html)、
[1.12.2发布公告](https://lists.gnupg.org/pipermail/gnupg-announce/2026q2/000503.html)
的版本/源tar位置相符。它们分别是2026-04-24及2026-04-15发布，
后者公告日期2026-04-21。Git对象原生内容哈希已核，未验证其
OpenPGP签名；GitHub verified/bad_email等接口标签不作为信任结论。

这里闭合的是**声明到原发布源定位/选读源码**，不是实际tar与Git
全树同字节、完整源包或二进制对应。构建脚本还会应用vendor补丁；
不能用上游tag单独代表MacGPG实现。GnuPG原COPYING与旧已核GPLv3
blob相同，直接复用。Libgcrypt原COPYING.LIB、COPYING及LICENSES
分别保留，库LGPLv2.1+、helper/文档GPLv2+与额外通知分开，不把
三原文提升为十三项依赖/全部补丁/完整包装资产的许可证闭包。

## 补丁、构建和发布输入

[原create_gpg.sh](https://github.com/GPGTools/MacGPG2/blob/6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c/create_gpg.sh)
对GnuPG先应用freepg目录中的.patch，再应用同层MacGPG补丁，忽略
freepg/skipped等嵌套目录。固定原树列21项FreePG、7项本地GnuPG
补丁，另有libgcrypt/GnuTLS/nettle各一项。vendored内容由MacGPG
固定树/blob定位；[FreePG说明](https://github.com/GPGTools/MacGPG2/blob/6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c/patches/gnupg/freepg/README.md)
仅把外部来源标为freepg/gnupg的master-freepg快照，没有给外部导入
revision。这不使已vendored字节变成浮动，但外部导入链/维护仍未证。

本次只选读三份相关FreePG补丁及一份libgcrypt本地补丁，不称完整
补丁语义审查或已成功应用：
FreePG0019修改detached/key压缩与不定长包处理，0026修改默认
compliance，0034修改文本签名处理；libgcrypt本地项是测试源的
时间头文件调整。它们触及接受/拒绝边界，不能假设原上游接口/
测试预期在vendor实现上等价，也不能据diff宣称Go .asc一定通过。
未apply patch、编译、运行测试、解析key或验证签名。

原构建仍有缓存、网络/解包、双架构构建、库路径处理和可选外部
CERT_NAME_APPLICATION签名。新增配置禁用libdns/CCID driver不等
所有网络、helper或Keychain路径被隔绝。Version.config、
add_version_plist.sh和payload tree与旧固定源相同，按同blob复用；
外部DEPLOY_RESOURCES_DIR/versioning.sh输入未因此消失。

[原CI文本](https://github.com/GPGTools/MacGPG2/blob/6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c/.gitlab-ci.yml)
还列libusb job，但十三行库存中没有libusb；test job使用echo/sleep，
deploy job仅有说明/find等内容。这不是已观察到的失败run，也不是
实际测试或发布通过。没有取得将该source、构建环境/依赖、签名/
上传及3633n摘要绑定的真实producer记录或完整构建输入。

## Suite3633n绑定仍缺哪一段

所查原GPGTools_Installer：
[dev固定源](https://github.com/GPGTools/GPGTools_Installer/tree/28e22e90ccf47ddd74165275be8ff36fd42905ee)
的Version.config是2024.1b2；同树Installer下仅列Uninstall.app，
Dependencies下仅列.gitignore。原stable-release-test固定commit
`642aca20b67ae464b523431c87d7776edffedb79`的提交信息为Version2023.3。
这些输入不能作为Suite2026.1的组件锁或对应源清单。

默认分支中3633/2026.1两个代码查询未返回结果，所见公开branch/tag
返回集合亦未提供3633n映射。这是有界观察，不证明厂商其它位置/
私有构建/完整对应源不存在。原官网source on request说明与发行
摘要复用前片证据，仍未取得本版原manifest、组件hash/补丁锁或
能够验证对应关系的完整source bundle。没有发送请求或购买服务。

即使将新分支视为源码候选，也必须先补：
3633n → 实际MacGPG及native成员/版本/摘要 → 精确tar/补丁/构建输入 →
原对应源与独立发布认证 → 本版适用维护/许可安全/隔离。
本片没有用source branch、CI文字、上游版本或Suite标签补造这些边。

## 维护覆盖：族、固定版本与实际用途分开

前片的上游EOL结论只针对旧2.2/1.8分支，不能套到新声明的2.5/1.12
维护族。新声明确有上游发布和修复记录：Libgcrypt1.12.2的原NEWS/
公告列T8211、T8208、T8212等修复；公告对GnuPG自2.5.7不受其中
所述ECDH问题影响给了特定API范围，不扩成所有密码用途安全通过。

[2.5.20原公告](https://lists.gnupg.org/pipermail/gnupg-announce/2026q2/000505.html)
在2.5.19之后列钥签名检查断言更正、certify-only钥的撤销签名检查
更正T8196。后者与本任务要求的证书/撤销验证相关，不能只凭“仍在
维护的2.5族”消除核验。尚未核vendor patch是否含等价更正及后续
更新；这里不宣称实际3633n有某已知可利用漏洞，也不按版本号
自动替换源码或依赖。Libgcrypt还有后续1.12.3/1.12.4发布，同样
不把其存在当1.12.2已修复或必然受影响的证明。

其余十一项仅有精确原声明，不是各原厂完整安全审查/补丁覆盖；
未取得实际组件/维护承诺前，不形成整组适用维护闭包。原源支持期、
厂商补丁/ELTS、实际binary对应及受限Go验签用途须分别核定。
具体运行仍须[原入口/隔离前置](OPENPGP_ENTRY_SUPPLY.md)，不能先运行
gpg --version、Suite或其Updater来发现版本后再决定是否可信。

## 验证与当前停止边界

四十份新原件461039 bytes均为普通0400数据；十二原树、十六源blob、
五签名commit/两annotated tag的原生内容关系和十三行库存已核。
三个主机身份域仍沿前片区分；没有DMG/installer/源tar/CI artifact
链接读取或挂载、安装、新候选/SDK/Go/OpenPGP/密码执行。
旧源/保护资产/五false、旧24与50+50/四拒绝按未受影响证据复用，
不重读或重算旧全量。见[审查](../../plans/contract_foundation/CT253_REVIEW.md)。

新源分支与维护族线索是本片新增事实；**3633n内实际组件及完整对应
源/适用维护仍未闭合**，停止精确制品后继与安装执行，不再靠反复
查同一网页来消除该缺口。需本版manifest/对应source和producer绑定，
而不是把最新分支提升为本版事实。C1/机器、原builder及Veronica
来源/current/授权缺口保持，不提高Contract或平台成熟度。
