# sqv 的 OpenSSL 精确依赖声明与实际供给

固定sqv1.5.0 arm64_golden_gate/rebuild1的原registry声明现明确指向
**openssl@4 4.0.2、revision0、bottle rebuild0**，并取得其唯一对应
bottle作0400隔离数据。闭合的是精确声明与字节供给关系；原writer/
构建来源独立认证、当前性、完整许可安全与运行前置仍未证；
[原run与发布机制核定](OPENSSL_BOTTLE_PROVENANCE.md)另核内容对应和差异
解释范围，全部目标
安装/执行关闭，原采集表五false保持。

## 原输入与有限读取方式

沿[单sqv当前核定](SQV_BOTTLE_SUPPLY.md)，复用原sqv blob SHA256
`4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1`、
1,415,485 bytes及原选文件，不重取/重扫归档或重跑其静态系统校验。

[Homebrew固定bottle读取实现](https://github.com/Homebrew/brew/blob/86e082cb082ab7914d8ffd29685f9ccbdbbbcdbd/Library/Homebrew/bottle.rb)
显式指定`Accept: application/vnd.oci.image.index.v1+json`；用此原头读取
同一[1.5.0-1 index](https://ghcr.io/v2/homebrew/core/sequoia-sqv/manifests/1.5.0-1)
成功。原无显式OCI头请求曾超时/404；两个时点的结果不证明请求头是
唯一原因，旧失败不抹除，也不扩成registry不存在的结论。

| 成熟路线 | 本片用途或停点 |
|---|---|
| 系统curl及既有隔离CPython3.13.16标准库 | 限定所选repo/ref，读取原JSON、摘要与有界TAR；不提供publisher密码验证 |
| 系统otool/codesign | 只读实际native的LC与签名完整性，不加载或执行 |
| brew/gh/skopeo/oras、源构建 | 可复用的成熟供给/认证机制，但工具自身准入、独立身份/根、运行/构建链另核；本片不运行这些工具自证新候选 |
| 自定义通用OCI/密码/重定位实现 | 无必要，不写新公共工具或Contract；私有检查只核当前固定对象的关联条件 |

curl首项-q、默认TLS，显式env仅PATH/LC_ALL、有限超时。原challenge的
公开repo匿名pull token仅留内存，授权只发ghcr.io；blob一次307跳转到
pkg-containers.githubusercontent.com后去授权取200。不保存token/
Authorization或签名URL query。父进程env输入不等独立子环境观测或
网络隔离，未读取用户凭据/改变配置/信任。原数据不随Git分发。

## 原 receipt／manifest 与精确依赖链

没有从sqv归档补造INSTALL_RECEIPT.json；读取的是原registry的
`sh.brew.tab`与SBOM supplement。它们与包内文件、独立来源认证分别核。

| 对象 | 实际字节与SHA256 |
|---|---|
| sqv index | 23,619 bytes；`c5f6f3b4840acf87204c340416985303289bc1a228d7c9e30950054ab730641d` |
| [sqv child](https://ghcr.io/v2/homebrew/core/sequoia-sqv/manifests/sha256:2bf17ddc748d582792889936c86c036c844983a4cedd20f8cc376c108b4ad89e) | 5,549 bytes；`2bf17ddc748d582792889936c86c036c844983a4cedd20f8cc376c108b4ad89e` |
| [OpenSSL4.0.2 index](https://ghcr.io/v2/homebrew/core/openssl/4/manifests/4.0.2) | 26,920 bytes；`ef2bcde8ce504c43e664ef77ef98dc37ca8f3b0ac1e2dd430fd30f0b647e75bc` |
| [OpenSSL child](https://ghcr.io/v2/homebrew/core/openssl/4/manifests/sha256:649310ed19b04e015ebadd52924639db57143f045276e3417e8065ca9e2b9d54) | 4,715 bytes；`649310ed19b04e015ebadd52924639db57143f045276e3417e8065ca9e2b9d54` |

sqv只选ref `1.5.0.arm64_golden_gate.1`、arm64/darwin与固定blob摘要
共同匹配的唯一descriptor；再核child原字节的digest/大小、child层
SHA/大小对原sqv、descriptor/child相同tab及supplement，不从tag名
单独选制品。tab列原直接OpenSSL4.0.2/revision0/rebuild0/pkg_version4.0.2；
supplement有同版本及`RUNTIME_DEPENDENCY_OF`原sqv的边，明确指向
`b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69`。

OpenSSL原index只选`4.0.2.arm64_golden_gate`、arm64/darwin与此SHA
共同匹配的唯一descriptor，child原digest/大小、单层SHA/大小及tab/
supplement再交叉核。两tab还列ca-certificates2026-08-13/revision0/
rebuild1，sqv间接、OpenSSL直接；没有下载/安装该证书包或信任它的键。
原manifest平台声明macOS27，不等实际兼容/当前安装结果。

[同时点固定公式](https://github.com/Homebrew/homebrew-core/blob/7cfb7d16e577e5e2588870e24c40336747ba1ba6/Formula/o/openssl@4.rb)
也列OpenSSL4.0.2及目标bottle同一SHA，公式原文SHA256
`ceea03101321c8ce519695435b0fe741ecf2e46376f3be6fca26baf34984675d`。
当前4.1.0/d239…只是另一个元数据对象，没有替换原4.0.2。LC库版本
4.0.0也不代此包版本、ABI运行或升级兼容证明。

## 实际 OpenSSL bottle 与选读

[原bottle](https://ghcr.io/v2/homebrew/core/openssl/4/blobs/sha256:b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69)
实际11,004,627 bytes，SHA256与上述原期望相符。没有创建Cellar/runtime、
链接、执行位或可运行安装。隔离CPython标准库有界读取的结果为：

- 7,758成员：1,987普通文件、30目录、5,741符号链接，无hardlink/其它类型。
  普通文件37,411,680 bytes，完整gzip展开流含TAR填充41,891,840 bytes。
- 路径规范唯一，均在openssl@4/4.0.2内；链接只核逻辑in-root目标及
  直接目标在成员清单中存在，没有物化/解引用，也不声称可用安装。
- 平面0400保存13原文本：包内配方、LICENSE.txt、SBOM、openssl.cnf与
  ct_log_list.cnf、两个版本/配置头、三个pkgconfig文件、config/default
  provider/legacy provider三个man原文。另保存两个主dylib及一个条件性
  legacy provider；未提取bin/openssl为可用工具，不执行原脚本/test。

| 平面原native | 大小 | SHA256 |
|---|---:|---|
| libcrypto.4.dylib | 4,795,808 | `46d47c355bb0418371481484235ee2106ccfd2fa172cef691fafe96767d6ad0f` |
| libssl.4.dylib | 928,912 | `5c9feafadd3bcc9589666b3a10eb7e9bf49b4af5baa1ad49fb1d109085ddea15` |
| ossl-modules/legacy.dylib | 147,136 | `4a6bfd0d1789d2cae1d4c21f1193439828e54887d0f5f7b146bb43aa6df2999b` |

三个都是arm64。libcrypto的LC_ID与libssl的LC_ID仍有PREFIX占位符；
libssl与legacy的实际LC_LOAD_DYLIB指向CELLAR占位符下4.0.2/libcrypto，
三者另有/usr/lib/libSystem.B.dylib。系统名不等系统实际供给/签名闭包。
三者LC_BUILD_VERSION均minos27.0/sdk27.0；sqv自身minos11.0不消去
依赖最低27.0的约束。本片未证明宿主/整组ABI兼容或任何执行成功。

三原件系统codesign显示adhoc、无TeamIdentifier，严格静态verify各exit0，
预先指定Apple generic anchor约束各exit3。它们证明相应自完整性与
身份约束拒绝，不是Homebrew/OpenSSL独立publisher认证；未重签/重定位、
加载dylib、spctl/在线撤销或运行OpenSSL/sqv/Go/SDK。

## 原 writer、认证与初始化仍未证的部分

[原sqv配方来源](https://github.com/Homebrew/homebrew-core/blob/7cfb7d16e577e5e2588870e24c40336747ba1ba6/Formula/s/sequoia-sqv.rb)
的旧bottle block本身不是所选rebuild1，去掉该block后的原文与包内
sqv配方同字节；只核实现文本对应，不把删去身份字段当完整配方认证。
OpenSSL child所报[原source配方](https://github.com/Homebrew/homebrew-core/blob/0bfe60623eef56f79960bc5982fad1395eaa0c9a/Formula/o/openssl@4.rb)
仍为4.0.2，但其bottle block是rebuild2且没有golden_gate；其余文本与
包内配方还差make test是否加`if build.bottle?`。没有用该source链接
替换已选bottle或将其宣称为精确构建证明。原writer/构建链与这处声明
差异的完整认证解释仍开放。
[原run核定](OPENSSL_BOTTLE_PROVENANCE.md)已确认run head的非bottle配方
与包内原文同字节，并核keep-old继承旧index source的机制；本次实际
上传工具/入参JSON仍缺，不把机制推断或文本相同升级为来源认证。

LICENSE.txt实际10,175 bytes，SHA256
`7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a`，
含Apache License2.0原文，与包内/公式Apache-2.0声明分别定位。源archive
SHA声明736b…及版本头4.0.2不是所有编入来源/修改/第三方许可、NOTICE/
安全通告或分发义务全部审毕；未取得源码archive或完成全闭包安全审查。

[原公开attestation API](https://api.github.com/repos/Homebrew/homebrew-core/attestations/sha256:b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69)
实际11,891-byte JSON，一份bundle。只把DSSE payload的base64还原为
JSON：唯一subject声明精确目标名称/上述SHA，workflow声明为原repo的
`dispatch-build-bottle.yml`。没有验证签名/独立根/证书身份/工作流/
透明日志/时间或current，不把声明选择当认证。sqv原bundle也未新增验签。

原openssl.cnf启用openssl_init/config_diagnostics，provider段及原man
描述默认provider的隐式装载与配置/环境影响；legacy在归档中存在不
代表sqv必须加载它。原配方还声明ca-certificates/no_linkage与post-install
证书symlink。未运行配置初始化、provider或系统库，未重定位前后比对/
重签；不能把显式keyring、静态LC列表或保存配置当完整离线隔离。

## 验证边界与后继

原index/child层与sqv→OpenSSL声明关系定向核验；九个内存静态关联反例
拒绝重复descriptor、错架构、child字节digest不符、sqv层错摘要、tab
不一致、用当前4.1.0替换原版本、错rebuild、supplement错依赖SHA和
OpenSSL层错摘要。它们不是候选执行、密码验证、重定位或ABI功能测试。

[原构建／发布核定](OPENSSL_BOTTLE_PROVENANCE.md)已补单次run/声明关联、
非bottle配方同字节和旧source继承机制。后继优先单一成熟attestation
验证入口的供给与独立信任前置，同时保留实际工具/JSON/artifact的
来源证据缺口；未知继续关闭。再核minos27及系统实际供给、完整许可安全、provider/配置/
策略初始化、重定位/重签与最小离线调用。Go根/子钥/current/.asc密码验证
仍未证。本片不反向定义C1或Contract，不产生Veronica source/current/
授权，不提高Application/平台成熟度。
