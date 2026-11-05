# sqv 单一 bottle 的实际供给与原生边界

固定 sqv1.5.0、formula revision0、bottle rebuild1、arm64_golden_gate。
已取得其原压缩字节并完成有界读取与单文件静态签名正反例；没有安装、
执行、加载dylib、重定位或重签。
[原OpenSSL精确声明与供给](SQV_OPENSSL_DEPENDENCY.md)已核4.0.2/revision0/
rebuild0原manifest与实际bottle；独立发布认证及运行前置仍未关闭，
所有目标安装/执行继续关闭，原采集表五false保持。

## 原输入与成熟路线

沿[原根声明与verifier前置](GO_ASC_TRUST.md)，以候选外
[固定sqv公式](https://github.com/Homebrew/homebrew-core/blob/c25c4a72964691a09fdae6fa5e0c1389f039959d/Formula/s/sequoia-sqv.rb)
及其原JSON锁定对象，不从下载内容自选期望摘要。公式声明LGPL-2.0-or-later，
Cargo原源默认crypto-nettle，Homebrew配方选择crypto-openssl；源码与
构建配方都不能单独证明实际制品及全部依赖。

| 路线 | 本片取舍 |
|---|---|
| 系统curl、既有隔离CPython3.13.16标准库 | 用于固定对象HTTP、有界TAR读取和摘要；不作OpenPGP/Sigstore verifier |
| 系统otool/codesign | 只读实际Mach-O链接/签名；不执行目标，完整性不等发行身份 |
| brew fetch/install/verify、gh attestation | 成熟安装/重定位或认证入口，但自身准入、身份/根、网络/凭据与初始化需另核；本片没有运行brew/gh或采用其默认设置 |
| 源构建或自定义密码验证器 | 额外Rust/编译链不在范围；不重造OCI通用客户端、Mach-O/CMS/OpenPGP/Sigstore验证器 |

[Homebrew原bottle说明](https://docs.brew.sh/Bottles)区分目标、rebuild与
cellar/重定位条件；`:any`不表示原压缩内的Mach-O可以直接执行。
本片复用系统工具与标准库，只编排所选对象的有限静态读取。

## 实际取得与归档边界

| 项目 | 实际结果与限制 |
|---|---|
| [原registry blob](https://ghcr.io/v2/homebrew/core/sequoia-sqv/blobs/sha256:4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1) | 1,415,485 bytes，SHA256 `4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1`，对固定原公式 |
| HTTP | 原GHCR401，公开repo匿名pull token后307，跨host去授权，唯一一次跳转至pkg-containers.githubusercontent.com后200；TLS未绕过 |
| 数据保存 | 原压缩对象及选原件均平面0400数据；没有可用Cellar/runtime、执行位或候选导入 |
| TAR | 24成员，12普通文件、12目录，无链接；普通文件共3,959,192 bytes，完整gzip展开流含TAR填充3,983,360 bytes |
| 有界读取 | 规范唯一相对路径均在sequoia-sqv/1.5.0内；逐成员检查、读完gzip尾部，不任意解包；8份原文本与1个native平面保存 |
| sqv native | 3,915,040 bytes，SHA256 `c625193553a4d23bb88250f95af338611b7a01200526dd27710f26b54374456e`；Mach-O thin arm64 |
| 8份文本 | `.brew/sequoia-sqv.rb`、`.crates.toml`、`.crates2.json`、LICENSE.txt、NEWS、README.md、sbom.spdx.json、share/man/man1/sqv.1；均按原字节保存，不执行配方/脚本/test |

curl首项-q、默认TLS、显式子进程env仅PATH/LC_ALL及有限超时；匿名token只
留内存，只发ghcr.io，不保存Authorization/token或签名跳转query。这里
是父进程实际调用输入/脱敏HTTP收据，不是独立子环境观测或网络隔离证明。
原件/输出留忽略的受限检查目录，Git不传输二进制或匿名token。

包内没有INSTALL_RECEIPT.json。原`.crates2.json`声明crypto-openssl、
no-default-features、release和aarch64-apple-darwin；这只是包内构建声明。
包内配方与候选外公式有共同版本/源摘要/许可/openssl@4/构建flags，
但**不是同字节配方**：包内无bottle block/compatibility_version，且
`deny_network_access!`，当前固定公式有test网络例外。不能宣称原recipe
完全相同或已认证构建环境。SBOM只列本包源archive/SHA及LGPL结论，
未列完整Rust编入/原生依赖闭包；日期/编译器等自述不独立证明发行时间。

LICENSE.txt与已核1.5.0原源同字节，保留Library GPL v2正文；只支持本包
原许可材料对应，不是LGPL后续版本选择、静态编入/链接、分发/可重链接
义务及全部第三方许可/安全审查已完成。没有分发或安装该候选。

## 实际 native 链接与必要依赖停点

系统otool读取sqv的实际load commands（没有加载它们）：

| 实际声明 | 版本/边界 |
|---|---|
| `@@HOMEBREW_PREFIX@@/opt/openssl@4/lib/libssl.4.dylib` | compatibility/current均4.0.0 |
| `@@HOMEBREW_PREFIX@@/opt/openssl@4/lib/libcrypto.4.dylib` | compatibility/current均4.0.0 |
| `/usr/lib/libiconv.2.dylib` | 系统依赖，不将otool列名当系统实际供给/签名闭包 |
| `/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation` | 同上 |
| `/usr/lib/libSystem.B.dylib` | 同上；LC_LOAD_DYLINKER另指/usr/lib/dyld |

LC_BUILD_VERSION声明minos11.0、sdk27.0；不是该bottle标签的兼容测试。
原路径仍有Homebrew占位符，不能直接当可执行安装。动态链接版本4.0.0
是Mach-O库版本声明，**不是构建时OpenSSL包版本**，不推出任意4.x兼容。

[原OpenSSL公式JSON](https://formulae.brew.sh/api/formula/openssl@4.json)与
[固定配方](https://github.com/Homebrew/homebrew-core/blob/c25c4a72964691a09fdae6fa5e0c1389f039959d/Formula/o/openssl@4.rb)
对回4.1.0/revision0/rebuild0；固定配方SHA256
`50f58cda0dfd54aabc627e53205a88afc2e1780d83f43a99c525b58950c32049`
与原JSON相符。其arm64_golden_gate bottle仅有元数据摘要
`d239639f77a275caa217707e126790b3f5f5c86e5bc6e2a996e5df7fdaed44a6`，
cellar为/opt/homebrew/Cellar；声明Apache-2.0、ca-certificates及post_install
证书路径设置。尚未取得此bottle，不能声称已核其native/许可原文/ABI。

原无显式OCI Accept头的[版本manifest查询](https://ghcr.io/v2/homebrew/core/sequoia-sqv/manifests/1.5.0-1)
曾超时后一次重试404，只代表该次结果。[依赖核定](SQV_OPENSSL_DEPENDENCY.md)
按原实现显式OCI头恢复同一index/精确child，tab与supplement指向
OpenSSL4.0.2/revision0/rebuild0及b5aec…摘要，并实际取得对应bottle。
归档仍没有INSTALL_RECEIPT；原registry tab声明与独立来源认证分别核。
4.1.0/d239…继续仅为比较元数据，没有把它当原依赖替换。

已取得4.0.2的必要native及条件provider仅为静态数据；传递库/系统实际
版本、provider/dlopen/配置与信任材料读取、重定位前后字节/签名及最小调用初始化均未证。配方里的
ca-certificates/no_linkage不消去运行配置或信任边界，也不自动安装它。
此处触发的是依赖正向核定停点，已取得sqv的有限静态交付可以独立保留。

## 静态完整性与发布来源分别核定

同一平面原sqv，系统codesign显示`Signature=adhoc`、无TeamIdentifier。

| 预期先于结果选定的检查 | 实际结果 | 允许的结论 |
|---|---|---|
| 原件严格静态verify | exit0 | 原件满足该ad hoc签名的完整性/自指定要求，不是Homebrew/Sequoia发布者认证 |
| 原件严格verify加`anchor apple generic` | exit3，指定要求拒绝 | 候选不满足预选Apple发行根；没有从候选自报Identifier反选预期，不能以此断言恶意 |
| 独立副本offset8192翻转一字节，长度不变，重复相同严格verify | exit1，invalid signature | 该字节篡改被拒；原件摘要前后不变，反例仍0400数据 |

未进行重签/重定位/执行、信任更改、spctl/在线撤销或全机签名扫描。
严格静态校验不证明实际执行覆盖、ABI、漏洞排除或未来重定位结果。

[原公开attestation API](https://api.github.com/repos/Homebrew/homebrew-core/attestations/sha256:4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1)
返回HTTP200、12,527-byte JSON及一份bundle。只用标准库把DSSE payload
的base64还原为JSON读取：其五个subject中有精确目标名称
`sequoia-sqv--1.5.0.arm64_golden_gate.bottle.1.tar.gz`和固定SHA；声明
SLSA provenance/v1、Homebrew/homebrew-core的publish-commit-bottles workflow，
resolvedDependencies仅一个仓库来源，未给OpenSSL精确依赖。**未验证
bundle签名、证书链/独立根、OIDC身份/工作流、透明日志/时间或当前性**；
读取subject一致不能代替这些认证，也不能把payload的repo作为自选信任根。
GitHub连接器不支持该API端点，随后系统curl无用户凭据读取；端点错误与
密码验证结果分开记录。

[上游成熟实现](https://github.com/Homebrew/brew/blob/86e082cb082ab7914d8ffd29685f9ccbdbbbcdbd/Library/Homebrew/attestation.rb)
调用gh attestation verify，并传入独立expected repo；可选cert-identity。
该版homebrew-core分支未锁单一workflow，并有独立backfill repo/subject/
已验时间截止逻辑；不能只因存在同名bundle而绕过它们。这里只比较
固定原实现机制，不声称本机安装此版或原bottle已通过它。
[Homebrew供应链说明](https://docs.brew.sh/Homebrew-Security-and-Supply-Chain)
也不能代本对象密码验证；本片未运行gh/brew、读取用户token或导入信任根。

## 当前边界与可派发后继

供给可达的是这一固定sqv blob、实际24成员/单native及原bundle声明，
以及[精确原依赖声明与实际OpenSSL4.0.2](SQV_OPENSSL_DEPENDENCY.md)。
单文件ad hoc完整性及篡改拒绝仍不代独立publisher认证；新依赖三native
最低系统27.0，不从sqv单文件最低11.0推出整组兼容。Go原公钥指纹、
合法子钥、current/撤销及精确.asc验签仍未证。

后继先核原writer/构建来源认证与原配方差异解释，再核完整许可安全、
系统实际供给与provider/策略初始化、重定位/重签和最小离线调用。
未知保持所有安装/执行关闭，不通过当前版本替换、ABI号或自报签名
产生来源授权；不提高C1、Contract、Application或平台成熟度。
