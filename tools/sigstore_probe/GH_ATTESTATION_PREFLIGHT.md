# 单一 GitHub CLI attestation 入口的静态前置

选择 GitHub CLI **2.103.3 / macOS arm64 官方 ZIP**，只核一个本地文件/
本地 bundle/显式 custom root 的成熟验证入口。实际字节已隔离取得，
直接源码范围和独立信任缺口已核；**没有安装、执行或验证 OpenSSL
attestation**。来源或当前性未知继续关闭安装/执行，原采集表五false保持。

## 选择与精确供给

| 成熟路线 | 对本问题的适用性与取舍 |
|---|---|
| Homebrew `brew verify` | 上游已有 wrapper，但另引入 brew/Ruby/配置与 gh 的准入闭包；不能消去本次 gh 本体和信任前置 |
| GitHub CLI `attestation verify` | 直接支持本地 artifact/bundle、独立证书身份和 custom root；选为本片单一候选，保留完整 CLI 初始化边界 |
| 既有 Sigstore 库路线 | 可缩减 CLI 外壳；此前 sigstore-go1.4.0 的 Go 供给/执行仍未闭。此 CLI 声明1.3.0，不复用1.4.0的兼容或安全结论 |
| 自制验证器 | 无已证功能缺口足以支持重写通用密码/attestation 机制；不采用 |

[固定官方发布](https://github.com/cli/cli/releases/tag/v2.103.3)的 API
记录 release424663522、非 draft/非 prerelease、immutable=true。
[原 tag](https://github.com/cli/cli/tree/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc)
与 release target 同指源码63837fb778d6a39f02be0ce76ff89f2bc8d74bdc。
这是精确供给声明；API 状态、不可变标记或 tag 关联均不代独立发行认证。
版本仅固定本片输入，不作最新或安全承诺。

| 对象 | 实际大小与 SHA256 |
|---|---|
| [gh_2.103.3_macOS_arm64.zip](https://github.com/cli/cli/releases/download/v2.103.3/gh_2.103.3_macOS_arm64.zip)，asset679195704 | 14,106,091 bytes；`d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062` |
| [原 checksum](https://github.com/cli/cli/releases/download/v2.103.3/gh_2.103.3_checksums.txt)，asset679195516 | 1,971 bytes；`f756e7859d90dbb5e85aae5194206c37da220bec9bac23d3d659078a8e766fdc` |
| 唯一 `bin/gh` 成员，保存为0400数据 | 38,931,264 bytes；`5f8d7527e2bdf584249b030cdd1550c91d75e8afb40aa3c11573d416817a1260` |
| ZIP `LICENSE` 与固定源码原许可同字节 | 1,068 bytes；`6da4adc42392c8485e40b4251c7e332fc3352df1947c9ffade71dd60b14a7a4f` |

ZIP 的实际大小/摘要同时匹配发布 API 与原 checksum。238个归档成员共
39,327,316未压缩字节：一 gh、一 LICENSE、236 man；无重复名、绝对/
父路径、反斜杠或软链，仅取两选定成员，不安装目录。只静态核此新ZIP，
未重扫旧bottle/TAR。checksum 与制品来自同一发布，不构成独立信任。

原源码/JSON 共28个返回UTF8对象214,800 bytes；其大小/摘要锁保存内容，
不冒称独立 wire/连接器环境观测。checksum 经连接器不可得后，以系统
curl首项-q、默认TLS、显式PATH/LC_ALL、无认证/自动跳转，逐项检查唯一
release-assets.githubusercontent.com HTTPS跳转取得两asset。没有读取
用户凭据或运行下载内容；失败的原测试文件获取不算测试或必要证据。

## 实际 native 与许可边界

系统 otool 静态见单 arm64 Mach-O、minos13.0、SDK26.2；四个动态库为
libSystem.B、libresolv.9、CoreFoundation、Security。内嵌 Go buildinfo
声明 go1.27.3、CGO_ENABLED=1、darwin/arm64、同63837fb…revision/
modified=false、go-gh2.17.0 与 sigstore-go1.3.0；这些是字节内声明，
不证明源码到机器码的完整构建链或系统库实际兼容。

系统 `codesign --verify --strict --all-architectures` 返回0，表示本次
本地静态完整性/Designated Requirement检查通过。display 报告
Developer ID Application: GitHub、TeamIdentifier VEKTX9H2N7，链到
Apple Root CA。**团队身份来自候选签名显示，本片未从候选外锁定预期
发行团队，也未做独立当前吊销/公证核定，不能当完整publisher认证。**
没有用系统成功结果自行签发执行许可，未调用spctl或执行候选。

[主包原MIT](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/LICENSE)
与ZIP许可相同；[原构建配置](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/.goreleaser.yml)
列macOS签名/许可hook，只读未运行。主许可不代所有静态Go/native依赖
通知或权利闭包；没有全依赖通告/实际可达风险排除，不宣称完整许可、
安全或升级准入。升级/退出须重新锁版本/字节、核差异与适用证据。

## 入口实际可达范围

下面是固定源码的直接路径；没有运行 CLI 或以源码分支证明系统隔离。

| 路径与原实现 | 本片可证边界 |
|---|---|
| [verify.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verify/verify.go) | RunE先建立HTTP/ExternalHTTP、OCI及API client，再建Sigstore verifier，后进入runVerify；本地bundle不绕过这些初始化 |
| [artifact/file.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/artifact/file.go) | 本地文件以os.Open流交给摘要库；`oci://`是另一分支，不选OCI输入不等整个进程无网络 |
| [verify/attestation.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verify/attestation.go) | 本地bundle走GetLocalAttestations，再按predicate过滤；密码验证后另核证书extensions |
| [verification/attestation.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verification/attestation.go) | `.json`为单bundle，`.jsonl`为bundle流；未知扩展拒绝。旧API外层响应不能因同为JSON就直接当bundle，须固定选中原bundle并保留原始关系 |
| [sigstore.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verification/sigstore.go) | 非空custom-root只建Custom verifiers并提前return，不进入此函数的默认PGI/GitHub TUF建根分支；不是全进程离线证明 |
| [tuf.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verification/tuf.go) | 无显式根时可走PGI/GitHub TUF、CLI cache/.sigstore/root、1日cache和有界fetcher；单独`--bundle`不能排除它 |
| [ghcmd/cmd.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/internal/ghcmd/cmd.go)、[root.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/root/root.go) | main先读配置/建立telemetry、启动受build-tag控制的update检查；root登记扩展与alias。没有因内置子命令而排除配置、凭据、外部进程或网络面 |
| [factory](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/factory/default.go)、[HTTP client](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/api/http_client.go) | 工厂包裹token refresher并建立client；实际HTTP请求才走相应认证transport。不能把建立client说成已发请求，也不能以`--bundle`跳过auth gate推断从不读凭据 |

边界止于上述CLI源码和内嵌声明。[go.mod](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/go.mod)
固定sigstore-go1.3.0、go-tuf2.4.2、go-gh2.17.0；未完成这些依赖全部
init/密码路径或实际binary可达分析，没有可运行的隔离profile。

## 根格式、密码策略与独立预期

`createCustomVerifiers`以ReadBytes('\n')循环，每一完整行单独交给
NewTrustedRootFromJSON；只在readError==nil时处理。末行无LF会被忽略，
pretty JSON跨行也不能按该路径作为一对象读；重复issuer只取先建的
verifier。本片只静态定位，没有执行缺LF/错根密码反例或修第三方源码。
后继必须明确单行JSON+LF、预期对象数/issuer/根摘要与独立原来源，不能
把未知根重排后视为已认证，也不能把同issuer多行当自动合并。

根内最低CA的Issuer.Organization只用来选择代码策略；不能据这个字符串
信任根。选择PGI时原代码要求SCT、透明日志与observer timestamp各至少1；
GitHub实例策略要求signed timestamp至少1；其它issuer采用启发式custom
策略。证书内issuer组织只选择已配置verifier，没有独立根时不得使用。
`--no-public-good`会拒PGI根/证书，不是通用离线开关，不预设此flag。
旧CT227只有特定时点TUF目标字节关系，未认证其中CA/日志或本次current，
不能直接升级成此CLI的独立信任输入。

本次仍未执行的**策略预期**由[候选外原入口与原workflow](OPENSSL_BOTTLE_PROVENANCE.md)
固定；这是要求，不是从待验payload提取后回填：

| 条件 | 独立预期与未证部分 |
|---|---|
| artifact | 原OpenSSL bottle SHA256 b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69，11,004,627 bytes；本片不换对象 |
| repo/owner | Homebrew/homebrew-core / Homebrew；本地bundle模式只比证书创建时名称，不检测后来rename或复用，当前归属须另有适用观察 |
| OIDC issuer / SAN | `https://token.actions.githubusercontent.com`；拟要求精确`https://github.com/Homebrew/homebrew-core/.github/workflows/dispatch-build-bottle.yml@refs/heads/main`，不选宽regex或仅owner |
| source/signer digest | 63837fb…仅是**CLI源码**，绝不能填作bottle身份。bottle候选外原run head为ec2789fa03ecc51b4351fa5326fefef213b46e6d；各证书字段是否可按此约束需独立核证，不以predicate resolvedDependencies代证书字段 |
| predicate / runner | provenance/v1；github-hosted约束只能描述签名upload job，不能证明27-arm64 native builder或真实构建链 |
| 根/时间/current | 独立预期CA/日志/TSA/根摘要、适用时点与当前吊销/归属仍未闭；不从bundle或CLI内嵌根自行决定信任 |

[policy.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verify/policy.go)
将artifact摘要与SAN交给Sigstore policy；
[extensions.go](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/verification/extensions.go)
另比较OIDC issuer、source repo/owner及显式digest/ref。`--cert-identity`、
regex、signer-repo、signer-workflow互斥；精确SAN路线不同时传这些选项。
仍须在已准入环境做错对象/根/身份/时点等真实正反例，不能用本片静态
关联检查代替。成功结果是至少一项通过后返回通过子集，不表示输入的
所有attestation均通过；后继须明确选中结果及其额外内容策略。

原手册/verify.go也明确predicate可由workflow控制。即使未来验签成功，
也仅证明适用根/身份/策略下签名声明与subject关系，不能补实际上传工具/
原JSON/artifact到bottle的完整原builder证据缺口，不能产生Veronica
source/current/授权或提高Contract/Application/平台成熟度。

## 当前结论与后继

本片关闭单一CLI的实际ZIP供给/静态完整性及直接入口范围核定，未关闭
独立CLI发行团队/current、完整依赖许可安全、根/身份/时点认证或首运行
隔离。所有目标安装/执行继续关闭，五false保持，无产品或候选运行测试。
后继有限切片应先锁**候选外CLI发行身份与适用当前认证**，并为一个根
对象建立独立预期/来源；不能通过执行新gh来验证它自身或据未知根放行。
[发行声明与单根核定](GH_PUBLISHER_ROOT.md)已补官方PGI/身份策略声明与
实际API索引、原根来源/格式边界；真实bundle/密码认证/current和根内
语义仍未闭，所有目标安装执行继续关闭，不把声明或索引当认证通过。
旧producer/原artifact内容缺口保持，只有新的原材料才能使其结论前进。
