# OpenPGP 路线复选：OpenPGP.js 6.3.2 的有限后继

选择 **OpenPGP.js 6.3.2 的 Node ESM 发行包路线**作为单一后继候选，
继续核定供给与信任前置；不是安装、执行、源码构建或 Go 发行认证批准。
本片完成的是成熟路线比较和公开输入的静态核定。MacGPG 的
[本版 producer 缺口](GPGSUITE_PRODUCER_BINDING.md)仍受阻，本片未重查
其发行站、分支、制品或 manifest。见[独立计划](../../plans/CT255_OPENPGP_ROUTE_RESELECTION.md)。

## 候选比较与选择依据

| 路线 | 原依据与当前取舍 |
|---|---|
| OpenPGP.js6.3.2 | 固定 tag/源码、同版 npm metadata、SRI/registry 签名声明及候选外 registry key 入口可定位；公开 detached、主钥/子钥治理接口可核。选择继续核单一预构建包及 Node 供给，避免先运行未认证 Go；不承诺这些后继已闭合 |
| PGPainless2.0.4 | 固定源码声明2.0.X为LTS，SOP detached接口和Maven POM可定位；功能上可保留。当前没有可复用 JVM/JDK 准入，还需Java/Kotlin/BC/SOP等制品、许可与独立认证闭包，本片不并行展开或运行它 |
| sqv1.5.0 | [原接口和实际供给](GO_ASC_TRUST.md)继续有效；Homebrew OpenSSL 原构建/发行认证与运行前置未闭，保留候选，不换瓶或重查旧材料 |
| PGPy0.6.0 | [原拒绝理由](GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)仍成立；不加shim、降runtime、私有补丁或只取裸RSA原语 |
| GnuPG/MacGPG | 原成熟接口证据保留，包装本版成员/对应源/维护和producer绑定未闭；不把相同缺口再拆成同义调查 |
| 自制解析/密码验证器 | 成熟接口存在，不选择自编OpenPGP、手工子钥绑定或忽略撤销/时间换成功 |

选择原因是公开包身份/源码定位与非OpenPGP的registry签名入口可以分别
核查，不需要把缺失的MacGPG producer输入当作唯一前置。Node本身仍有
原生crypto/OS依赖和独立发行认证义务；这里没有证明它比JVM更安全，
没有认定npm签名等于维护者授权或重现构建。任何关键后继无法闭合时停止，
不因已选路线而降低接受条件。

## 两个固定原版本与维护边界

| 项目 | 固定源码定位 |
|---|---|
| OpenPGP.js6.3.2 | [tag](https://api.github.com/repos/openpgpjs/openpgpjs/git/tags/7315fc8044e7e41a56e724defae9fe9ba754bffc) → commit `5f33328a3b601fb9c9dce310d1ecc137db0dbc75`，root `8257ca630423121d9d7ea90500ca0277b0cb0a42`；原tag时间2026-09-24 |
| PGPainless2.0.4 | [tag](https://api.github.com/repos/pgpainless/pgpainless/git/tags/2148c8e62ba4d3a8b82b3de61938c7f4b79817b8) → commit `fdb0748c9ecd661518587e71fc4f5e8dda355615`，root `f5a47feb44e57575e66e2c9e7dca192a8ea836d2`；原tag时间2026-07-09 |

原生Git内容关系不等OpenPGP认证；GitHub的verified标签不成为信任根。

OpenPGP.js固定[README](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/README.md)
说明主版本升级/旧版EOL公告及npm弃用标记；本次版本页仍列6.3.2为latest，
所取同版metadata没有deprecated字段。这是维护渠道观察，不是无限支持期、
域名current或安全通过。原[安全通告](https://github.com/openpgpjs/openpgpjs/security/advisories/GHSA-8qff-qr5q-5pr8)
将CVE-2025-47934的6.x修复点列为6.1.1，并明确detached验证不受该特定
inline数据替换缺陷影响；不能据此排除其它漏洞、嵌入依赖或运行时风险。
[6.3.2发行记录](https://github.com/openpgpjs/openpgpjs/releases/tag/v6.3.2)
另列大数据、解压限制和packet解析修复；没有执行回归测试或重现这些修复。
原LICENSE为LGPLv3，源码声明v3或后续版本；[实际包后继](OPENPGP_NPM_SUPPLY.md)已取唯一tgz，完整嵌入许可/通知仍未核齐。

PGPainless固定[SECURITY](https://github.com/pgpainless/pgpainless/blob/fdb0748c9ecd661518587e71fc4f5e8dda355615/SECURITY.md)
列2.0.X为LTS；原CHANGELOG的2.0.4条目列策略实例覆盖、钥绑定/
撤销哈希策略、过期/非文档签名和嵌套深度等修复。它们是可定位维护依据，
不是本片对BC/JDK或所有用途的安全判断。其原Apache2.0许可不覆盖全部
转依赖；旧审计范围也不能自动扩大到2.0.4。

## 原精确供给声明及实际核定后继

[同版npm metadata](https://registry.npmjs.org/openpgp/6.3.2)实际5275 bytes，
name=openpgp、version=6.3.2，gitHead与上述固定源码commit相同。声明：

- tarball：`https://registry.npmjs.org/openpgp/-/openpgp-6.3.2.tgz`；[实际包核定](OPENPGP_NPM_SUPPLY.md)已取得唯一该对象。
- SRI：`sha512-wcZTzHz41LV8Y48zH/JlD1JT8YdNmpWOuMAjQ/podvvCwsjBEU37K3znJh4UQcj3hksE5z9TzvhbUbwzsGvlLQ==`。
- shasum：`b279c6b8380e605c3cd53766062ea14d1f254787`。
- fileCount=43、unpackedSize=17421480；原值是声明；实际43成员/17421480 bytes及压缩4500591 bytes已对回。
- 无普通dependencies；可选peer为@openpgp/web-stream-tools。不能称零依赖。
- `exports.import`指向`dist/node/openpgp.mjs`；main/require及browser/
  lightweight入口不同，不混用成一个已验单位。

固定[package.json](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/package.json)
及[Rollup声明](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/rollup.config.js)
显示开发依赖参与打包，包括noble库、tweetnacl、web-stream工具、解压及
argon2id/WASM；Node构建保留builtin模块、内联动态导入。普通依赖为空
不排除包内代码、WASM/native、构建依赖或许可义务。[实际包后继](OPENPGP_NPM_SUPPLY.md)已核完整清单/固定lock及有限map对应，
仍未认证实际嵌入版本、完整许可或构建关系；gitHead字段本身没有认证dist字节。

6.3.2的engine/固定README为Node>=18；devEngines构建要求>=22。
可变main文档所述Node22不替代本版声明；这些下限也不证明旧Node18仍
受安全维护。后继须另选一个受维护且版本锁定、独立认证的runtime。
`prepare`会构建，`postversion`会push/publish；源码checkout、npm安装、
解析package配置和运行钩子分别治理，本片均未执行。

对照[PGPainless-SOP POM](https://repo.maven.apache.org/maven2/org/pgpainless/pgpainless-sop/2.0.4/pgpainless-sop-2.0.4.pom)
实际2349 bytes：compile声明sop-java15.0.1、kotlin-stdlib1.9.21，
runtime声明pgpainless-core2.0.4、jsr3053.0.2。固定version.gradle另声明
BC1.84、Java sourceCompatibility11，未形成完整resolved图或受维护JDK选择。
POM提示存在更丰富Gradle metadata；未取JAR、旁签或把POM当制品认证。

## 公开验证入口与不可省略的策略

OpenPGP.js原[verify](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/src/openpgp.js)
在显式signature时走verifyDetached。后继应由成熟API读取旁签名/公钥，
把固定archive的原始二进制输入createMessage，限定detached路线，
不转UTF8/cleartext、不从返回文本重建待验archive。这里没有可执行adapter。

`expectSigned`默认为false；开启后也只借anyPromise要求至少一个签名成功。
返回对象或result.data存在不表示全部接受。后继必须核所需非空签名集合，
处理每一项verified的完成/拒绝、流的完整消费及所有输出/资源失败，
不能只await第一个成功Promise。原createVerificationObjects还会筛选
text/binary文档签名；对输入中被忽略/额外的packet与签名类型须有明确
外部政策，不能以返回数组直接证明输入集合已完整覆盖。

原[key](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/src/key/key.js)
和[subkey](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/src/key/subkey.js)
提供主钥自签/撤销/过期、子钥binding/撤销/过期以及签名子钥embedded
backsig与算法要求的检查路径；本片未核完整传递实现或执行这些检查。
原[message](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/src/message.js)
在验证后以signature-created时点调用getSigningKey，不能直接代当前合法
主/子钥状态。所给证书未见撤销也不证明当前未撤销。

未来只接受候选外Google完整主指纹
`EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796`及经成熟实现验证的合法子钥，
不按UID、issuer短keyID或任意返回keyID反选根。签署时点与当前委任、
当前证书/撤销知识、新鲜度和外部时间政策仍须分别输入和验收。
固定config默认拒MD5/RIPEMD，文档签名还拒SHA1，但RSA下限2047、
maxDecompressedMessageSize=Infinity，且存在可放宽设置；默认配置不等
本任务完整策略。不启用insecure/unauthenticated兼容开关求通过，
仍需外部字节/深度/内存/时间/输出限额及OS网络、进程、写入隔离。

PGPainless原[SOP实现](https://github.com/pgpainless/pgpainless/blob/fdb0748c9ecd661518587e71fc4f5e8dda355615/pgpainless-sop/src/main/kotlin/org/pgpainless/sop/DetachedVerifyImpl.kt)
分离cert/signatures/data及notBefore/notAfter，排空/关闭验证流后取
verifiedDetachedSignatures；不因其列表或日期接口就替代当前授权/完整主指纹。
本片仅比较这一公开能力，不深入第二条运行路线。

## 独立信任入口及各角色的边界

[npm原文](https://docs.npmjs.com/about-registry-signatures/)定义registry ECDSA
签名覆盖`name@version:dist.integrity`，签名key从候选包之外的官方keys
端点读取。这可作为不先依赖OpenPGP的后继认证入口，不等本片已验签。

[独立keys响应](https://registry.npmjs.org/-/npm/v1/keys)实际580 bytes：
两项P256声明，一项expires=2025-01-29；另一项expires=null。按后者的
scheme/到期声明选候选输入，不从包反选任意自报公钥：

| 字段 | 记录值与限制 |
|---|---|
| keyid声明 | `SHA256:DhQ8wR5APBvFHLF/+Tc+AYvPOdTpcIDqOhxsBHRwC7U` |
| keytype/scheme | ecdsa-sha2-nistp256；实际密码与key格式适用性未验 |
| 公钥base64解码字节SHA256 | `fb190a462123443500cbcdb6519623e7179e9f38d84ad4e9362b72d2b68b62c1`；与npm keyid分别记录，不假设二者编码相同 |
| 包声明的联系 | 两条dist.signatures均使用该keyid；不是两位独立签署者，也没有完成任一ECDSA验签 |

expires=null不是无限授权/永不撤销。keys端点/官方文档本身的身份、
当前控制、密钥轮换/撤销、预期与成熟验证入口仍须准入，不能把HTTPS
成功或keyid字符串匹配当独立发行认证。Registry签名若随后有效，也只
覆盖registry对包名/版本/SRI的声明；不自动认证源码gitHead、真实构建输入、
维护者授权/发布工作流或Google的Go发行委任。

收到的同版metadata没有dist.attestations地址；固定发布脚本只给出
postversion调用npm publish，所见workflows目录列测试/文档/benchmark等。
未猜地址或证明全站/其它渠道不存在provenance，也未取得构建认证。
后继须核registry与维护者/制品来源的适用授权及构建绑定，不能把
registry root、OpenPGP.js维护者、Node发布者与Google根相互替代。

## 后继切片、升级退出与保持关闭

[实际包与registry后继](OPENPGP_NPM_SUPPLY.md)已核单包SRI/完整成员、
固定lock/有限map关系和成熟pacote公开入口；完整许可/嵌入版本及构建认证
仍缺。下一有限切片优先核TUF registry钥target的独立root/current和成熟
客户端准入，不从未认证Node/npm自举；本片没有执行新客户端/密码。
Node确切发行、当前维护/漏洞与独立发行身份、实际native/OS供给及首运行
隔离须另闭。若必须先用未认证Node/npm或Go来证明自身可信，停止该路径。
若来源绑定不可补，不将缺口迁移成已通过，可回到PGPainless等成熟备选
作明确差异比较，或撤销本候选；版本升级需独立计划和变更相关验收。

供给、许可/安全、独立认证与首运行任一未知，继续保持安装/执行和五false
关闭。没有读取Go .asc/公钥或执行验签、导入候选/新依赖、构建或运行
Node/npm/Java/Go/SDK。C1、原builder、Veronica来源/current/授权未补齐，
本片选型/双审不提高Contract或平台成熟度。

本片41份新原件/头共347520 bytes；23原生tree、21选读源blob、两commit/
两annotated tag内容关系已核，仅作定位/完整性。另有三次有界metadata
HTTP读取及官方网页观察，不冒称独立传输环境或当前密码认证。
旧原件、七保护资产、五false和24及50+50/四拒绝按未影响范围复用。
