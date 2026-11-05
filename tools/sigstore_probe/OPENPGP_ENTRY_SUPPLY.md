# Go发行验签的成熟OpenPGP入口与独立供给边界

[当前后继路线复选](OPENPGP_ROUTE_RESELECTION.md)已将OpenPGP.js6.3.2
Node ESM列为单一后继候选；本页GnuPG接口和MacGPG供给证据仅保原范围，
原本版producer缺口仍受阻。复选不等新候选供给/独立认证/运行准入。

[后继官方发行/维护核定](MACGPG_DISTRIBUTION_PREFLIGHT.md)补版本化
Suite频道和候选外身份线索，并明确本页固定GnuPG2.2/libgcrypt1.8
常规维护已结束、适用厂商延长覆盖未证。本页接口/固定源证据仍按
原范围成立，不升级为2026.1实际组件/安全或运行准入，安装执行关闭。

本次选择**完整GnuPG的公开detached验证/机器状态接口**作为后继
非Go验证路线，核定MacGPG2单一包装供给候选，未接受该候选安装或
运行。固定源码有能力接口依据，实际发行物、候选外签名身份、
current、安全/许可闭包及隔离仍缺；Go旁签名尚未验证。五false保持。
见[计划](../../plans/CT251_OPENPGP_ENTRY_SUPPLY.md)和
[既有Google根声明](GO_ASC_TRUST.md)。本记录是工具前置，不定义平台事实。

## 有限比较与固定原源

| 成熟路线 | 适用性及未闭边界 |
|---|---|
| 既有sqv1.5.0 | 明确keyring/策略/时点的detached接口仍适用；原Homebrew OpenSSL发行认证及运行前置未闭，复用既有证据，不再调查或换瓶 |
| PGPy0.6.0 | 已核现有Python兼容与自签/撤销管理缺口，拒绝直接采用；不加shim、降runtime或私有补丁 |
| 完整GnuPG / MacGPG2 | 公共接口可提供密码验证、签名钥和主钥指纹及过期/撤销状态；本次仅核接口和独立包装路线，非运行证明 |
| 同包gpgv | 原文明确默认信任整个keyring，且不检查过期/撤销；不能独自满足本任务current要求 |
| 自编OpenPGP/裸RSA/手工key绑定 | 成熟接口已有，不选择自制密码或把数学签名当完整认证 |

MacGPG2[原Readme](https://github.com/GPGTools/MacGPG2/blob/b138f31faa80c26f86edc3ebe09c03389061b347/Readme.md)
说明它是带macOS补丁的GnuPG，并指向gpgtools.org发行站点。固定
原dev观测为`b138f31faa80c26f86edc3ebe09c03389061b347`，原root
`366c9e4e0e53fdac3289f4ef28509429ba5c2fbd`；这是源码定位，**不是
最新稳定发行或完整发行认证**。原提交日期在2024年；不把它或当时
README的LTS文字当当前支持期结论。

[libs.json](https://github.com/GPGTools/MacGPG2/blob/b138f31faa80c26f86edc3ebe09c03389061b347/libs.json)
指定GnuPG2.2.45、原tar.bz2 SHA256
`d1abecd2b6c052749fd5748ba9de7021567e06b573dc6becac8df25cb87500e8`。
这里只核**声明**，未取得该tar包，未证明它等同Git树或MacGPG二进制。
上游原tag gnupg-2.2.45指向annotated tag
`6a563841bbba698a9bf28dee9691b981a41e0e83`，再到commit
`8e3fc26d4a1e3d9e0a69198a30fd79bc564c58e6`、root
`1289a3288394d459928dc85e4af96cf20ca4d903`；选读该树原文档。
GitHub的MacGPG verified、上游unknown_key/bad_email只是API声明；
未进行OpenPGP认证，不以其中任一值替代独立信任或直接宣告签名错误。

## 实际公开入口及成功条件的依据

原[GnuPG gpg文档](https://github.com/gpg/gnupg/blob/8e3fc26d4a1e3d9e0a69198a30fd79bc564c58e6/doc/gpg.texi)
的`--verify`支持显式旁签名文件及数据文件。后继若准入，应只把既有
固定Go .asc和archive作为这两个显式输入；不使用单文件猜测、stdin
回退、cleartext或自动找数据。这里只记录调用形态，不提供可执行
launcher，不是当前运行授权。MacGPG补丁/实际构建未全核，原上游
接口文字不能证明包装二进制实现等价。

原[doc/DETAILS](https://github.com/gpg/gnupg/blob/8e3fc26d4a1e3d9e0a69198a30fd79bc564c58e6/doc/DETAILS)
定义NEWSIG分隔各次验证、GOODSIG/错误类状态，以及VALIDSIG的完整
签名钥指纹和可选primary-key-fpr。后者给出主钥，主钥签名时可与
签名钥相同；不能把首字段一概当Google主钥，不能按UID、短keyid或
.asc issuer反选根。后继预期仍是候选外官方声明的完整Google主指纹
`EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796`，公钥实际解析、自签、
主/子钥绑定及当前状态必须由准入的成熟验证器核实。

VALIDSIG只表示密码数学有效；文档明确它也可伴随EXPSIG、EXPKEYSIG、
REVKEYSIG。因此**exit 0或单独VALIDSIG/GOODSIG都不足**。未来受限
验证至少须同时检查进程成功、每个NEWSIG上下文的完整状态、精确
数据输入、全指纹/主钥关系、所需签名集合、允许算法与时间政策，
拒绝BADSIG/ERRSIG/NO_PUBKEY、过期/撤销状态、FAILURE/ERROR、缺失/
截断输出、额外不受政策覆盖的签名及未知必需状态。这里未实现该
状态消费器或宣称已有完整执行政策；具体接受集合须执行前另核。
不得用ignore-time-conflict、忽略warning、放宽算法/时间或时钟回拨
换取成功；trust-model always也不能补候选外publisher授权。

原[gpgv文档](https://github.com/gpg/gnupg/blob/8e3fc26d4a1e3d9e0a69198a30fd79bc564c58e6/doc/gpgv.texi)
说明其省略过期/撤销检查。完整gpg的状态能力优于裸gpgv，但离线
证书只能反映所给证书和所用时点，**未见撤销不证明current**；官方
当前委任、证书更新/撤销覆盖和新鲜度仍需独立原来源输入。Google
旧渠道说明不自动变成本版具体签名任务的证明。

## MacGPG供给、初始化与签名身份

[原构建脚本](https://github.com/GPGTools/MacGPG2/blob/b138f31faa80c26f86edc3ebe09c03389061b347/create_gpg.sh)
不是离线验证器：会创建build与默认仓库外`../Caches`，调用Python、
xcrun、pkg-config、curl -L、shasum、解压/patch、configure/autogen、
make/install与部分测试，再合并x86_64/arm64、改动态库路径并打包。
目标路径编译为/usr/local/MacGPG2，包含gpg-agent、dirmngr、scdaemon
等辅助程序；单独拷贝gpg不能据此声明依赖完整或可重定位。Readme
称最低10.12而构建声明10.15，两者都是源声明，未测试本机兼容。

原脚本的codesign_binary在CERT_NAME_APPLICATION未设置时直接不签；
设置后才从Keychain查证书，可能解锁Keychain，并签名、检查签名。
这既未钉定团队身份，也不证明实际发行制品签过名。原
[版本包装](https://github.com/GPGTools/MacGPG2/blob/b138f31faa80c26f86edc3ebe09c03389061b347/add_version_plist.sh)
还可能source外部DEPLOY_RESOURCES_DIR中的versioning.sh；Version.plist
中的版本/BuildNumber/CommitHash是构建输入生成，不能自证发布来源。
本次未执行这些脚本，也未访问证书或Keychain。

原payload/skel的
[gpg.conf](https://github.com/GPGTools/MacGPG2/blob/b138f31faa80c26f86edc3ebe09c03389061b347/payload/etc/skel/.gnupg/gpg.conf)
启用auto-key-retrieve，dirmngr.conf指向keys.openpgp.org；不能把
包装默认配置当离线安全执行配置。上游公开no-options、显式独占
homedir/keyring、no-default-keyring、no-auto-key-import/retrieve、
disable-dirmngr、no-autostart、batch/no-tty、专用status-fd和stdin
关闭可以作为后继隔离设计输入。它们不构成OS网络/写入/进程隔离，
no-autostart只阻止自动启动，不能隔绝已有agent/dirmngr。实际
配置、完整动态库和helper加载、进程/资源/输出/时限与清理须先核。

十四项原声明库存如下；每项有SHA256，并非实际供给或已验证许可：

| 原声明 | 固定版本或URL内版本 |
|---|---|
| readline / npth / gettext | 8.2 / 1.6 / 0.21.1 |
| gmp / nettle | 6.3.0 / 3.9.1 |
| libgpg-error / libgcrypt / libassuan / libksba | 1.51 / 1.8.11 / 3.0.1 / 1.6.7 |
| sqlite / libusb / libtasn1 | 3450100 / URL v1.0.26 / URL 4.19.0 |
| gnutls / gnupg | 3.6.16 / 2.2.45 |

libtasn1地址是HTTP，readline/gettext是第三方镜像；脚本会跟随跳转，
没有本片的有界获取/独立发行认证政策。不得直接运行它来解决供给，
也不擅改地址/版本求通过。十四项不是实际gpg动态链接全图或唯一
runtime闭包；补丁、payload、构建工具及适用的转依赖仍待精确核定。
此路线在源声明上不依赖Go/Homebrew OpenSSL，但**不能因此称其
实际独立供给/发行信任已闭**。

## 原件、许可与当前可证明范围

保留固定原树/commit/tag元数据和选读原件，仅普通0400数据。原源
blob与树/对象内容关系按Git哈希核对；这是内容定位，不是OpenPGP
签名验证。没有installer/DMG/依赖tar包、完整可构建源码树或候选
执行。MacGPG官方发行站点本次TLS连接失败，未取得版本化发行物、
候选外Developer ID团队声明或发行收据；不能从记忆/候选签名字段
补团队预期，也未做pkgutil/codesign/spctl对该路线的实际检查。

上游原COPYING保留GPLv3全文35069 bytes，README给出GPL用途说明；
MacGPG构建脚本自身标注LGPLv3.0。两者不授权十四项依赖、补丁和
全部包装资产；不把原仓库license=null理解为无许可证，也不宣称
整体许可证闭包已完成。支持期/安全通告和升级退出尚未核定，不能
把2024原版本或旧LTS说明作为当前安全结论。

复用旧Go archive 68196737 bytes、原.asc 833 bytes及Google公钥
19640 bytes的既有大小/SHA；本次不重取、解析或验签。CT248两h1/
两checkpoint签名及24项测试、旧50+50/四拒绝只按未变输入复用，
不扩大到Go发行认证。七保护资产及五false保持，C1/机器、原builder
和Veronica来源/current/授权缺口不变。

下一步应先取得可定位的原官方发行渠道、候选外发行签名身份和当前
维护/安全依据，再在独立计划中核精确制品、完整适用许可/原生依赖
与受限运行配置；供给不可证时停止这条包装路线。即使verifier随后
准入，Google证书/子钥/current与固定Go .asc认证仍是独立待办；
必要模块图和Go运行不能由此自动开放。
