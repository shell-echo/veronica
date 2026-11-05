# Go旁签名的独立根声明与sqv静态前置

[成熟GnuPG入口与MacGPG供给前置](OPENPGP_ENTRY_SUPPLY.md)进一步核
显式detached输入、主钥状态和过期/撤销边界；固定包装源码不是已
认证的实际发行物，原联网配置/签名输入及完整供给/current仍缺。
没有解析公钥或验证Go .asc，安装执行继续关闭、五false。

[当前非Go替代入口复核](GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)确认
PGPy0.6.0有现有Python兼容及自签/撤销管理缺口，未选择或运行它。
原sqv路线继续保留，实际公钥/子钥/current与精确.asc验证仍未证；
以下根声明及原供给不因此升级，五false/安装执行关闭。

本片核定候选外的发行根**声明**、Go tar.gz适用渠道及单一后继候选
sqv1.5.0的原源/发行入口；没有验证Go1.27.3旁签名，没有安装或运行
Go/SDK/GPG/sqv。五项准入保持false。见
[独立计划](../../plans/CT239_GO_ASC_TRUST.md)及[前置核定](GO_PUBLISHER_COVERAGE.md)。

## 根声明、适用范围与实际材料

[Google原官方页面](https://www.google.com/linuxrepositories/)给出完整主指纹
`EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796`，声明Active (Primary)；同时将
`4CCA1EAF950CEE4AB83976DCA040830F7FAC5991`列为Obsolete。前者是候选外的
后继核验预期，来自原页面，不是从.asc、UID或keyserver选择。
这不是已导入/认证的信任根或实时撤销证明。

Go原发布讨论的[公钥链接说明](https://github.com/golang/go/issues/14739#issuecomment-324528605)
最初针对linux-amd64，随后[范围说明](https://github.com/golang/go/issues/14739#issuecomment-324767697)
扩展到所有tar.gz及后续发行，msi/pkg仍走各自签名。两条为2017年原实施
说明，作者接口标记CONTRIBUTOR，不冒称本版签名任务或当前owner委任。
固定[公开build流程](https://github.com/golang/build/blob/f3f2a8c6a9ad80562844990a5a769ae8ffc2a5fa/internal/relui/workflows.go)
的computeGPG按src.tar.gz/tar.gz后缀选择artifact并请求BuildGPG。
据这两类材料，可以把darwin-arm64.tar.gz列为该渠道的候选核验对象；
这是适用渠道的归纳，不证明本版实际密钥配置、签名任务或密码验证。

| 原材料 | 实际核定 |
|---|---|
| [Google页面所指公钥](https://dl.google.com/linux/linux_signing_key.pub)与[Go讨论原链接](https://dl.google.com/dl/linux/linux_signing_key.pub) | 两URL均200，实际19640 bytes、逐字节相同，SHA256 `54dea5f6c2a26091578cf52a999cebc6b64df478d37ad4dce96376b711e3b27c`；普通0400数据，未导入 |
| 公钥外层格式 | 一个PUBLIC KEY armor块；未解析OpenPGP，不据此声称证书数量、真实主指纹或子钥绑定已核 |
| 固定Go旁文件 | 复用原833-byte.asc，SHA256 `49cdba96f89bc9b8f39851992a2cdb81b595bdfb92eb9a8e4a422c1701c32640`；未重取、验签或从其keyID选择根 |
| 当前性 | 页面Active/Obsolete是发布者声明；实际公钥主指纹、签名子钥合法绑定/有效期、适用的当前撤销及本归档签名均未独立验证 |

不能把整份公钥数据中的所有证书/子钥都当许可集合，也不能用短keyID、
UID或“同属Google”替代完整预期主指纹与Go发行适用性。后继应验证完整
主指纹、合法签名子钥与当前知识，再核精确.asc和归档字节；本片未建keyring。

## 成熟候选比较与所选入口

| 候选 | 实际依据与取舍 |
|---|---|
| GnuPG2.5.24 / gpgv | [原下载页](https://gnupg.org/download/)及公式声明2.5.24；[原gpgv手册](https://www.gnupg.org/documentation/manuals/gnupg/gpgv.html)明确给定keyring中的键均视为可信，不检查密钥过期/撤销。小型验签入口仍需外部身份/当前性控制，不能把exit0当这些条件全部成立 |
| 同版full gpg | 可用成熟OpenPGP能力，但有更广的home/config/keyring/agent等治理面；本片未执行或建立环境，不借新下载工具自证来源。[GnuPG原完整性说明](https://gnupg.org/download/integrity_check.html)也区分既有可信工具与刚下载的自身 |
| **sqv1.5.0** | 选为后继单候选。要求显式keyring，成功输出主证书指纹，可限定签名时间/阈值；入口较专一，仍读取密码策略，不能将无证书存储等同完整初始化隔离 |
| 自定义OpenPGP/密码验证器 | 无必要；不写解析器、重造验签算法或把已准入JSON reader冒充OpenPGP verifier |

PATH及列明的系统/Homebrew位置没有找到gpg/gpgv/sq/sqv入口；这是有限
路径盘点，不是全盘软件不存在或已获准执行的结论。没有运行版本探针。

[原公式JSON](https://formulae.brew.sh/api/formula/sequoia-sqv.json)与
[固定公式](https://github.com/Homebrew/homebrew-core/blob/c25c4a72964691a09fdae6fa5e0c1389f039959d/Formula/s/sequoia-sqv.rb)
同为1.5.0；公式SHA256为
`bc814ee4d255e580503777f397399b18a41fcf193958d2b524a07ad1a82cf0c5`，与原JSON相同。
公式是生产配方，不是实际构建/发布认证。只锁下列静态输入，不跟HEAD或latest：

| 项目 | 精确声明/实际结果 |
|---|---|
| [源archive](https://gitlab.com/sequoia-pgp/sequoia-sqv/-/archive/v1.5.0/sequoia-sqv-v1.5.0.tar.bz2) | 实际367130 bytes；SHA256 `695749c7b8dc006c0d5ade1830bf6263453eff8211d1e18402f6686327124800`，与原公式一致 |
| 原归档与选读 | 78成员、实际展开727040 bytes，规范唯一相对路径且仅普通文件/目录；有界平面保存9份0400原文本，无任意解包或构建 |
| 原Cargo入口 | name/version为sequoia-sqv1.5.0，Rust最低1.85，bin sqv指向src/sqv.rs；未执行Cargo或原build.rs |
| 许可 | Cargo/公式声明LGPL-2.0-or-later，原LICENSE.txt含Library GPL v2正文；仅核本包原文，未完成实际依赖/制品的全部适用义务 |
| 目标bottle声明 | arm64_golden_gate、rebuild1、SHA256 `4901e4a68f1a3041e3289605044783cf056958c4d0ec735f94dd62afb73b99e1`；后续[实际供给核定](SQV_BOTTLE_SUPPLY.md)已取得该对象并核24成员/单native；精确依赖/独立发行认证/ABI运行未证 |
| 后端与依赖 | Cargo默认crypto-nettle；公式用no-default-features和crypto-openssl，直接声明openssl@4及构建工具。原Cargo.lock有313包声明，含sequoia-openpgp2.4.0、sequoia-policy-config0.8.2；不是实际选用/编入闭包，未解析下载这些依赖 |

源码TAR用既有隔离CPython3.13.16标准库读；系统Python3.9.6只用于本片
HTTP编排/路径盘点等控制工作，不作为Contract或OpenPGP validator。
原指南的系统curl读取遇TLS错误，记录保留且未绕过TLS；具体命令语义
按已取1.5.0原源码核，不把浏览到的指南当已成功取得的原HTTP对象。

## 1.5.0原实现能支持的验证边界

[原源码](https://gitlab.com/sequoia-pgp/sequoia-sqv/-/tree/v1.5.0/src)只读核定：

- keyring为必需显式输入，可读文件或stdin；没有由本片创建的用户信任库。
  get_certs按issuer handle筛选、按主指纹合并公开证书，再交成熟OpenPGP层
  验证；这不是Go授权决定，也不能把任何匹配issuer的证书直接当可信根。
- detached路径将原签名与data分别交DetachedVerifierBuilder和verify_file；
  inline/cleartext及output/overwrite是其它模式，不能混成后续最小调用。
- helper收集GoodChecksum的主证书指纹并去重；--signatures按不同证书计数。
  满足阈值可以成功，不代表所有附带签名均有效；stdout在最终阈值判定前
  可已有指纹。因此后继不能只看stdout或exit0，仍须核完整预期指纹、精确
  数据、要求的签名集合及其适用条件。
- --time为session reference，默认当前时间，并传入with_policy；默认
  not-after等于reference、not-before未限定，签名窗口端点按原比较包含。
  --policy-as-of另外控制算法策略时点，不能倒退这些值来绕过过期/未知。
  原CLI说明要求签名键合法绑定、键/证书未撤销或过期；实际检查委托
  sequoia-openpgp及策略层，本片没有实测或核全依赖实现。
- main调用parse_default_config；包内NEWS记录SEQUOIA_CRYPTO_POLICY，当前
  CLI从policy-config常量取得环境名，并说明绝对路径策略替代。具体常量/
  默认路径及完整配置行为还依赖未取得的policy-config原实现，
  显式keyring并不消除宿主策略、原生OpenSSL或全部初始化/文件/网络边界。
- 原build.rs会生成man/completions；公式还有cargo fetch/install及网络
  test。本片没有运行这些脚本/测试，发行元数据不是离线执行profile。

后继正常/失败验收应覆盖：完整预期根/合法子钥下的正确data，错data/
错签名/缺根/错根/未绑定子钥、过期/撤销/时间窗口、重复签名不能凑阈值，
其它有效证书及混合好坏签名不能越过调用方要求，策略漂移和读取范围未知
不得放行。上述是原需求/原实现给出的待验条件，本片产品/候选运行测试0。

## 当前状态与后继

已完成候选外主指纹/原链接/适用渠道声明及单一sqv1.5.0的原源/配方前置。
[实际bottle核定](SQV_BOTTLE_SUPPLY.md)另取得固定对象，核单native两条
openssl@4链接与ad hoc完整性正反例；缺原receipt/manifest，未确定原
OpenSSL精确版本，当前4.1.0仅元数据，未自动替换或安装。公开attestation
有匹配subject声明但尚未密码验证。后继优先恢复精确原依赖供给或另立
明确替换候选计划，再核完整认证/许可安全/初始化与离线运行前置。
公钥实际身份/子钥/当前性与.asc验签继续未证；五false、Go/SDK/verifier
安装执行关闭，不产生Veronica原source/current或提高平台成熟度。
