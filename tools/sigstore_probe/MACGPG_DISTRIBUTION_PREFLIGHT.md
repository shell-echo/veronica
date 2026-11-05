# MacGPG官方发行渠道、候选外身份与维护停点

[后继组件/对应源核定](MACGPG_COMPONENT_SOURCE_PREFLIGHT.md)发现另有
新2.5源码分支及十三项精确原声明；本页旧dev EOL不迁移为新维护族
结论。新分支仍未绑定Suite3633n内实际成员，vendor补丁/对应源/
后续更正覆盖和运行未闭，安装执行与五false保持。

本片核到版本化Suite渠道、GPGTools发行主指纹声明与候选外Apple
团队线索；**没有完成实际MacGPG发行认证或当前维护准入**。先前
GnuPG2.2.45/libgcrypt1.8.11源码路线的常规维护已结束，适用厂商
延长维护未证；精确制品获取与运行隔离的后继步骤停在此前置。
安装执行关闭、五false保持。见[独立计划](../../plans/CT252_MACGPG_DISTRIBUTION_PREFLIGHT.md)
及[原成熟入口](OPENPGP_ENTRY_SUPPLY.md)。

## 官方频道与精确定位的实际覆盖

本次web工具可读[原官网](https://gpgtools.org/)与
[原Hotfix列表](https://releases.gpgtools.org/nightlies/)。前者标Suite
Beta，后者标Latest Hotfix，列2026-08-21、2026.1、build3633n、展示
大小64 MB。两页给同一SHA256：
`16fa6c1dfa6b440e900632618a6ebaac7d974c3faed3a0e14ce3d1ee6826c9c5`。
官网将下载/旁签名链接到releases.gpgtools.com；org与com的这个
连接来自原网页，不是第三方镜像或猜测域名。

旁签名实际定位为
[GPG_Suite-3633n.dmg.sig](https://releases.gpgtools.com/nightlies/GPG_Suite-3633n.dmg.sig)。
web工具因application/pgp-signature类型不支持而拒绝读取正文；
未保存旁签名字节。去掉.sig最初只用于推断DMG文件名；审查中一次
超范围下载链接读取又返回了DMG定位元数据，但工具按内容类型拒绝。
这些观察不等原HTML字节、原HTTP响应或实际DMG字节。展示64 MB
也不是精确制品长度，网页SHA只是候选外声明，未与实际制品比对。
本片未取得或保存DMG、installer或payload字节，没有mount、展开或
运行。额外读取是已停止的偏差，不能用来补供给/认证或扩大后继授权。

[旧系统频道](https://releases.gpgtools.org/oldies/)明确为Unsupported
old operating systems，不能拿它作为当前供给回退。另一个
[旧release-notes页](https://gpgtools.org/releases/gpgsuite/release-notes.html)
顶部仍为2023.3、其中MacGPG为2.2.41，不能替2026.1给出本版组件
清单。这里不推断所有官方位置都没有更新。Suite发行号、Mail8 beta、
MacGPG/GnuPG版本、补丁Revision、Apple身份和许可证分别核定；
新Suite日期或“基于最新版”宣传不证明其中的实际组件已受维护。

本机curl访问官网仍以TLS错误35结束，没有改TLS/代理/凭据或重试。
web工具页面可能来自缓存；保存的是带来源的观察，不是原HTTP
HTML、独立传输或实时current证明。取得网页定位不等本机已能有界
取得制品，也不抹除本机失败。

## 三种独立身份不得互相代替

| 身份 | 候选外预期依据与当前边界 |
|---|---|
| GPGTools OpenPGP发行根 | [官网](https://gpgtools.org/)及[Imprint](https://gpgtools.org/imprint)列完整主指纹`85E38F69046B44C1EC9FB07B76D78F0500D026C4`；只是预先选定的声明，尚未认证证书/自签/子钥/撤销/current或本版.sig |
| GPGTools Apple团队 | 固定GPGKeychainAccess原工程声明`PKV8ZPD836`，来自MacGPG候选之外；可作后继比对输入，不等当前MacGPG发行委任、Developer ID Installer/Application证书或本版签名已核 |
| Google Go发行根 | 继续沿[原Google根声明](GO_ASC_TRUST.md)；上述两项都不授权Go发行，也不替Google主/子钥/current或固定Go .asc验证 |

官网公钥链接解析为
[GPGTools-00D026C4-260622.asc](https://gpgtools.org/GPGTools-00D026C4-260622.asc)。
web首次返回text/plain和88行元数据，后续读取报告不可访问；未获得
可保存的完整正文，不以文件名/行数当内部真实主指纹或更新/撤销证明。
不从签名issuer、UID、keyserver、候选证书字段或记忆反选信任根，
不运行未准入GPG去认证其自身供给。

候选外团队声明固定在GPGTools/GPGKeychainAccess的
[原工程](https://github.com/GPGTools/GPGKeychainAccess/blob/5628953be1eec08bb7a53644f6bdb7f0d99657fc/GPGKeychain.xcodeproj/project.pbxproj)：
commit `5628953be1eec08bb7a53644f6bdb7f0d99657fc`、root
`722662f6b9e68f8d8b1f39f8eb645390d2e3b725`、工程tree
`e6ec88e40eff6582bccbf7c419bac056895f1e2f`、blob
`f5a37516a575fc7ad55c8fc58e17e1ab14aeb43f`。原工程有四处团队
声明，日期在2023年；原对象内容关系不认证当前团队控制或2026制品。

另有[GPGTools作者原邮件](https://lists.gnupg.org/pipermail/gnupg-devel/2025-April/035845.html)
于2025-04-02报告自编GnuPG2.4.7的dirmngr，路径为/usr/local/MacGPG2/
bin/dirmngr、团队号相同。这是历史自编诊断的旁证，**不是本版
发行签名/委任或安全维护声明**；不保存无关整机日志，不把作者身份
当密码认证。第三方安装器团队表不作独立根或执行入口。

## 当前维护：从未知补到明确的上游EOL边界

[GnuPG原维护表](https://gnupg.org/download/index.html)将GnuPG2.2和
libgcrypt1.8的EOL列为2024-12-31，GnuPG2.4列为2026-06-30；前两项
有可购Extended Long Term Support的脚注。它也明确不能保证其列出
的第三方binary当前。故先前固定2.2.45/1.8.11不能再凭原README的
旧LTS字样认定仍有常规维护。没有自动升级到表内新版本或别的路线。

EOL不等于已发现本版可利用漏洞，也不证明厂商绝无自有补丁或ELTS。
本次没有取得绑定2026.1实际MacGPG/所有原生依赖、支持期限、安全
通告处理及补丁覆盖的厂商承诺；2025年的自编2.4.7报告也不能证明
2026.1实际内含版本。需要的是本版组件/对应源和适用维护覆盖，
不能从Suite仍有更新、邮件Support Plan或单个团队号倒推。

[官方FAQ](https://gpgtools.org/faq)的通用源码提供说明，以及Hotfix的
source on request，都不是已取得本版完整对应源。没有发送邮件、
支持请求、购买支持/ELTS或启用Mail试用。此前十四项libs.json库存
仍仅覆盖其旧固定源，不升级为2026.1实际runtime图或许可证闭包。
原工程LICENSE.txt保留35147-byte GPLv3原文，只核该辅助来源。
[通用条款](https://gpgtools.org/legal)对MacGPG/GnuPG的许可标签也不能
替本版逐组件原文和对应源；不据网页标签作整体权利结论。

## 运行隔离及精确制品的后继边界

| 后继条件 | 现有依据和本片停点 |
|---|---|
| 精确制品供给 | 只有版本/build/摘要/展示大小和.sig定位；实际DMG长度/摘要、来源与内容、分离MacGPG组件未核，获取后继尚不派发 |
| 发布认证 | Apple预期团队与OpenPGP预期主指纹均非候选自选；实际证书链、签名覆盖、当前委任/撤销/新鲜度未核，不把HTTP摘要当独立认证 |
| 维护/许可/安全 | 旧分支EOL明确，本版组件/对应源/厂商延长维护与全部适用依赖条款/安全未闭，安装执行关闭 |
| 配置/网络/服务 | 原源auto-key-retrieve、编译路径和helper风险按原范围复用；[官方隐私说明](https://gpgtools.org/privacy)也描述Suite Updater会联网提交版本信息，其旧日期不证明本版行为。显式keyring/no-options/no-autostart不等OS隔离或停止已有服务 |
| 文件/进程/资源 | 候选须先经独立准入，再核独占目录、只读输入、动态库/helper加载、网络与写入约束、agent/Keychain/自动更新隔绝、时限/输出/子进程和清理；本片没有可运行launcher或隔离成功收据 |

成熟原渠道、固定原工程和现有系统静态工具已有适用分工；未选择
brew/第三方自动安装、候选自验、完整Suite试装或自编OpenPGP/DMG
解析器。当前不足以派发实际制品/运行步骤；后继先补本版组件与
适用维护和独立发行认证前置，不继续把旧固定源当新Suite实现。

## 验证与剩余风险

五份原Git对象/文本作为普通0400数据，独立于十二项网页来源观察；
原Git内容哈希只定位辅助声明，不验证OpenPGP签名或Apple制品。
九文档定向检查与双审记录见[审查](../../plans/contract_foundation/CT252_REVIEW.md)。
审查的单次超范围DMG链接读取已按计划记录；工具拒绝且未取得/
保存制品字节，底层HTTP方法/传输量未知，不再称全片零GET。
旧Go材料、原源/测试和保护资产没有相关改动或外部变化信号，直接
复用CT251仍有效证据；此前24与50+50/四拒绝没有在本片重跑。
不提供Veronica来源/current/授权，不补原builder，C1/机器、七保护
资产与五false保持，不提高Contract或平台成熟度。
