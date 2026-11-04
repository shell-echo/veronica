# tsp-asn1 剩余权利与时间戳替换路线

当前选定 **sigstore-go v1.4.0 的显式根、证书 bundle 库 API**，作为单一后续
核查候选。原 Python 链的安装准备暂停在未证边界；旧 wheel 表保留原范围。
**新候选尚未准入，安装/import/构建/执行仍为零，原五项准入均 false。**
对应[独立计划](../../plans/CT236_TSP_ASN1_ALTERNATIVES.md)。

## 原类型及修改的来源核定

固定 RFC3161 1.0.9 原树 `0b64b07260532624957e1dce2186a128c97de8aa`、local
tsp-asn1 0.0.1 和[已核来源链](TSP_ASN1_PROVENANCE.md)。原创建的1049-byte
本地类型块与现存文件之间，能逐字节解释四处类型引用的名称限定、三处
注释空格变化及最终一个 LF；183-byte 双许可头保持。以下是代码关系，
没有为原作者补发授权或将相似类型形状视为合法复制证明。

| 现存定义 | 原创建块与现存修改 | 剩余许可问题 |
|---|---|---|
| AttributeCertificateV2 | 原创建时已有空结构和TODO，现存保留 | 未见单独归属/条款；空结构不用于推整个文件权利 |
| ExtendedCertificate | 原字段保留；signature_algorithm 改指 cryptography_x509::common | 依赖接口引用不自动提供本地定义的许可闭包 |
| ExtendedCertificateInfo | certificate 及 attributes 分别改用 PyCA certificate/common 类型 | 本地新增部分与依赖类型的适用条款仍须区分 |
| CertificateChoices | Certificate分支改指PyCA；其余本地分支保留，三个注释前空格调整 | dual Apache/BSD header 指向RFC根LICENSE，完整适用上下文仍未证 |

原[创建文件](https://github.com/trailofbits/rfc3161-client/blob/5c2161837b7e177f93791c7ce8af9363d35349a4/rust/src/certificate.rs)、
[改依赖文件](https://github.com/trailofbits/rfc3161-client/blob/98086f39fdb5d380f82a529643dff800530b65b9/rust/src/certificate.rs)和
[当前文件](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/tsp-asn1/src/certificate.rs)
支持上述变化。公开该path最近10条查询实际返回两条已核修改，根LICENSE
最近5条查询返回初始发行；[当前观察的最新发行](https://github.com/trailofbits/rfc3161-client/releases/tag/v1.0.9)
仍是v1.0.9。两次有界检索分别为repo内license和tsp-asn1/license组合，后者
无结果；前者命中[打包及版权主体讨论](https://github.com/trailofbits/rfc3161-client/issues/96)，
其原评论引出[PR97的README补丁](https://github.com/trailofbits/rfc3161-client/pull/97/files)。
该补丁新增Copyright 2024 Trail of Bits与Apache许可通知，已体现在当前
固定README的项目级材料中；它未逐项澄清这四类型的归属/双许可适用范围。
检索记录含两份规范化摘要，不冒称GitHub原始响应；上述观察不证明其它
材料不存在，项目通知也不等于本片完整权利通过。

原根Apache及早期PyCA双许可正文的适用范围沿[原核定](TSP_ASN1_PROVENANCE.md)
保留，不能补写空Cargo/SBOM或把PyCA许可无条件移给RFC新增/修改部分。
本片无法关闭完整权利缺口，转入替换比较；原类型仍在源码引用链中，
不能用“未使用”排除。

## 成熟替换比较与选择

| 路线／精确原输入 | 真实能力与供给差异 | 处置 |
|---|---|---|
| 继续rfc3161-client 1.0.9 | 当前Sigstore Python已调用其解析、response、builder与TSA根/中间证书验证；旧库存和原字节可复用，但本地类型权利、native组成及其它准入仍未闭 | 保留原材料和缺口，不继续据其准备安装；没有虚构新修复wheel |
| [rfc3161ng 2.1.3](https://github.com/trbs/rfc3161ng/tree/e56ea22c93a0f4809374d9c216801b16c441d0c4) | [setup.py](https://github.com/trbs/rfc3161ng/blob/e56ea22c93a0f4809374d9c216801b16c441d0c4/setup.py)声明MIT和pyasn1/python-dateutil/pyasn1_modules/requests/cryptography；[LICENSE](https://github.com/trbs/rfc3161ng/blob/e56ea22c93a0f4809374d9c216801b16c441d0c4/LICENSE)另有名称不得用于广告/推广的通知。[check_timestamp入口](https://github.com/trbs/rfc3161ng/blob/e56ea22c93a0f4809374d9c216801b16c441d0c4/rfc3161ng/api.py)核imprint/nonce/content/digest；取首个signerInfo的签名，以显式证书或仅在certificate==b""时取嵌入列表首证书的公钥验签，未配对signer identifier与证书。默认None原样传入loader，不承诺缺参自动回退；固定PKCS1v15，未提供当前builder等价的独立根/链与用途校验 | 不选作直接替代；需额外适配和安全机制，完整依赖/许可及目标Python兼容也未核。MIT标签不能省略附加通知 |
| [sigstore-go v1.4.0](https://github.com/sigstore/sigstore-go/tree/be417d95ee77934bb35e808d4f23728d13c70a72) | [原根LICENSE](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/LICENSE)为Apache-2.0；完整bundle/TrustedMaterial/identity/artifact/TSA验证API可表达原证书用途，不需要自行补一个ASN.1或X509验证器。[go.mod](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/go.mod)要求Go1.27.0，供给/完整依赖/许可/安全/发布认证及实际构建仍未知 | 选定为后续单候选，仅库API静态核查，不选择示例CLI或认定整个Go调用闭包已更小/更安全 |
| 本地复制旧Rust类型、改写Python SDK或自制时间戳验证 | 改header、补BSD或重写类型不能制造原始授权；实现新通用密码/ASN.1验证器还增加维护面 | 不选择；先核成熟完整SDK路线 |

固定 Python consumer 的
[models.py](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/models.py)
直接导入 TimeStampResponse/decode_timestamp_response，
[verifier.py](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/verify/verifier.py)
导入 VerifierBuilder/VerificationError，并把独立TSA根/中间证书交给builder。
换一个包名或仅替check_timestamp不能满足这条调用契约；也不能清空bundle
时间戳来回避原依赖。原项目/root许可声明只作各自原范围材料，未完成任一
替代候选的完整使用或分发许可审计。

## 所选原 API、信任输入与失败边界

原版本固定为 `be417d95ee77934bb35e808d4f23728d13c70a72`，不跟随main。
下表是可继续实现的原API映射与未来要求，本次没有创建或运行Adapter。

| 原入口 | 现有源码支持及后继要求 |
|---|---|
| [root.NewTrustedRootFromJSON](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/root/trusted_root.go) | 消费显式本地原字节；未来先核独立预期/hash/合法用途/current，再交parser。JSON可解析不认证根；不走FetchTrustedRoot/TUF自动选择 |
| [Bundle.UnmarshalJSON](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/bundle/bundle.go) | protobuf JSON解析后做bundle validate。未来只接原锁定证书bundle的v0.3/messageSignature/SHA2_256/大小/hash与完整proof/checkpoint形态，不从候选反选预期；本片未实际解析/验签 |
| [verify.NewVerifier / Verify](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/signed_entity.go) | 可组合WithTransparencyLog(1)、WithSignedCertificateTimestamps(1)、WithSignedTimestamps(1)；Verify先查log/时间，再查证书、签名和identity。原WithTransparencyLog允许proof或promise，单独选项不强制同时有proof/checkpoint，后继输入检查必须保留原形态要求 |
| [NewShortCertificateIdentity](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/certificate_identity.go)及[NewPolicy](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/signed_entity.go) | issuer与SAN独立完整预期分别作精确值，两个regex参数留空；用WithCertificateIdentity和WithArtifact实际文件reader。不使用忽略identity/artifact/time的Unsafe/NoObserver/CurrentTime选项，也不以声明摘要替代实际blob |
| [VerifySignedTimestamp / WithThreshold](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/tsa.go) | 读取entity时间戳，以SignatureContent.Signature的字节作为message；最多32条，按已验证TSA URI去重，坏时间戳进入错误列表，不自动使所有坏项都fatal；阈值要求至少一条有效TSA |
| [SigstoreTimestampingAuthority.Verify](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/root/timestamping_authority.go) | 拒绝nil root；将显式Roots/Intermediates/Leaf及signature reader交timestamp-authority/v2/pkg/verification.VerifyTimestampResponse，再拒绝早于非零start或晚于非零end的时间，相等不被这层guard拒绝。该委派的完整实现/依赖尚待准入核定，不冒称已实际验证TSA |

对应原[日志验证](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/tlog.go)、
[时间戳数量上限](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/internal/limits/limits.go)、
[签名验证](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/verify/signature.go)与
[TrustedMaterial接口](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/pkg/root/trusted_material.go)
也已按同一原树核字节；这只支持当前原API映射，不替代其传递实现或实际运行验收。

未来选择WithSignedTimestamps(1)，要求原用途的实际TSA证明；它比原Python
路径“可丢弃无效TSA，另有有效Rekor时间仍可能满足阈值”更严格，并非运行
等价已证。WithObserverTimestamps(1)会把TSA和log时间合计，不代替该要求。
本次不承诺拒绝每个无效附加时间戳，不能把“阈值满足”写成“全部时间戳有效”。

时间端点以所选Go模块已锁protobuf-specs v0.5.2的
[TimeRange原定义](https://github.com/sigstore/protobuf-specs/blob/0342fe5797edd558c58098033220fb27a2542a28/protos/sigstore_common.proto)
为独立依据：区间为双闭[start,end]，end可缺省。旧Python的TSA guard用
gen_time小于end，Go在该guard只拒绝After(end)：其余验证成立时，恰等于
end会产生不同结果。后继按原协议双闭区间验收，明确接受此变化，不添加
仅为旧实现排除终点的兼容守卫；仍须独立合法根/时间预期，不能借此放行
未知。反例须分别含早于start、恰等start/end、晚于end和缺省end，检查
guard与委派证书/签名验证各自结果，不能声称整条路径已在终点实测成功。

重复材料也有差异：旧Python在验证前对TimeStampResponse对象做set去重，
发现相等重复即抛错；其对象相等/hash如何对应不同DER字节，本片未实测。
Go对已验证TSA按URI去重并收集错误；同一有效响应出现两次时，库在阈值1
仍可能满足。后继要求在原始响应bytes层拒绝完全重复材料，再用Go的URI
去重计算独立TSA阈值，不能把后一机制当原始材料完整性守卫。精确反例为
同一有效DER复制两份必须在输入边界拒绝；两份不同bytes但同URI仅计一TSA，
阈值1与2分别验其结果；不宣称与旧Python的对象set行为等价。

keyless证书用途不借SDK也可支持公钥验证而扩展；KMS原bundle仍是独立拒绝
场景，未来必须实测，并保留显式证书identity策略。

## 精确材料与供给前置

| 原材料 | bytes／SHA256 |
|---|---|
| sigstore-go go.mod | 4130／`62b36a910d0ad2758f87a82750b326ece21f018061bd371ad8e8dee09a82a294` |
| sigstore-go LICENSE | 11357／`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| sigstore-go verify/tsa.go | 4572／`cc1a461b3a591e3b63958571455010de33f3a470593f91374b84eb02f7e83424` |
| sigstore-go root/timestamping_authority.go | 2423／`16b4f9d8f6cb248a069e8c44be93b0f355be2ed9181eae49db13177e98fc1992` |
| rfc3161ng LICENSE | 1287／`e143d7e7c519378f6dcdfe8ca559e7c1954a262f36236ee7e8ff5487fcc646c8` |
| protobuf-specs v0.5.2 sigstore_common.proto | 10572／`b64c874fb5831bb599872370528d262a211c6b4c9ab5f33db714767dd973a83f` |

原18份文件及补充的TimeRange原文件均已核UTF8/bytes/SHA/Git blob，其中
两个Python consumer与已核原文件同字节。原26读取记录为24原响应/2查询
摘要，另补五份原记录（版权评论/补丁、协议tag/文件/原树）。未复制新完整
许可或第三方源码到tracked内容；原文件只作
私有只读数据，setup.py即使原mode为可执行也未执行，只用AST读声明。

[Go原README](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/README.md)
写测试Go1.23+，实际go.mod为1.27.0；本片按后者记录工具链前置，不凭README
降格。go.mod声明timestamp-authority/v2 v2.2.0、digitorus/timestamp固定
20231217伪版本及pkcs7固定20260821伪版本；这只锁声明，不是完整解析/构建
证明。SDK模块归档尚未取得，也未查完整依赖的许可/安全与发布认证，
不能把原Cosign通告排除0改成Go SDK安全通过。

已由[单一Go工具链核定](GO_TOOLCHAIN_INTAKE.md)取得Go1.27.3实际archive及
单driver静态签名关系，完整认证/许可/安全与首运行隔离仍未证。具备后再对单一SDK的
实际依赖/制品/许可/安全及发布信任作有限核定；若任何前置无法证明，保持
blocked并重新评估路线。未来运行验收须含正常证书bundle及错blob/SAN/issuer/
根、缺TSA/坏DER/坏签名/错imprint/错时间、阈值与重复TSA、缺proof/checkpoint、
KMS混用、初始化/网络/文件副作用边界；本片未执行这些产品测试。

当前交付只关闭本片的原类型变动核定与路线选择。原tsp权利、native完整
组成/通知、选定Go候选的供给与安全及Veronica真实来源/current均仍可能未知，
五项准入保持false；完整许可或独立发布认证没有因选择新语言/SDK而通过。
