# OpenPGP.js 6.3.2：实际隔离供给与成熟 registry 入口

[单目标TUF后继](NPM_TUF_KEYS.md)已固定候选外keys实际源/独立预期与委派，
受控成熟客户端执行前双审后已实际读取，执行后双审各0/0/0；完整
独立认证/current与候选运行仍分别验收。

已取得唯一固定 npm 包，实际 SRI、43 个成员和选定 Node ESM 字节已核。
成熟入口选择继续研究 **pacote 22.0.1 的公开 manifest API**，以 npm CLI
12.2.2 的实际调用为依据；不是调用、安装或执行批准。完整许可、安全、
registry 当前授权、维护者/构建绑定、Node 独立供给与运行隔离仍未闭。
见[独立计划](../../plans/CT256_OPENPGP_NPM_SUPPLY.md)及
[审查范围](../../plans/contract_foundation/CT256_REVIEW.md)。

## 单一实际制品与完整成员

| 项目 | 实际结果 |
|---|---|
| URL | https://registry.npmjs.org/openpgp/-/openpgp-6.3.2.tgz |
| HTTP | 200，application/octet-stream；未跟随跳转或认证 |
| 压缩 bytes | 4500591 |
| SHA256 | 3eeea348b6e02e81387af584a189eab5446f3df223382127bc17ac06b6ea77b7 |
| SHA1 | b279c6b8380e605c3cd53766062ea14d1f254787 |
| SRI | sha512-wcZTzHz41LV8Y48zH/JlD1JT8YdNmpWOuMAjQ/podvvCwsjBEU37K3znJh4UQcj3hksE5z9TzvhbUbwzsGvlLQ== |
| 实际成员/普通文件 | 43/43，全部原 mode 0644 |
| 普通文件 bytes | 17421480，与原 metadata 声明相符 |
| 含 TAR header/padding 的解压流 bytes | 17456640；末尾零块1024 bytes |

SRI 与取得前已固定的 metadata 声明相符，仅证明字节完整性；metadata、
TLS 或本次内容摘要不构成独立 registry/维护者认证。未安装包或按归档路径
extract；只在任务独占区留原 tgz、清单及五份平面只读数据证据。

下表是实际完整成员名与大小，统一省略前缀 package/。它使包范围可脱离
Git 与本地证据目录理解，不把只选读的五份平面数据当完整运行图。

| 成员 | bytes |
|---|---:|
| LICENSE | 7652 |
| dist/node/openpgp.cjs | 1201696 |
| dist/node/openpgp.min.cjs | 396162 |
| dist/openpgp.js | 1256480 |
| dist/openpgp.min.js | 395214 |
| lightweight/package.json | 118 |
| package.json | 4784 |
| dist/lightweight/argon2id.min.mjs.map | 38492 |
| dist/lightweight/legacy_ciphers.min.mjs.map | 130569 |
| dist/lightweight/nacl-fast.min.mjs.map | 66020 |
| dist/lightweight/noble_curves.min.mjs.map | 266455 |
| dist/lightweight/noble_hashes.min.mjs.map | 22079 |
| dist/node/openpgp.min.cjs.map | 1862179 |
| dist/openpgp.min.js.map | 1860017 |
| dist/lightweight/openpgp.min.mjs.map | 1227435 |
| dist/node/openpgp.min.mjs.map | 1862463 |
| dist/openpgp.min.mjs.map | 1860313 |
| dist/lightweight/sha512.min.mjs.map | 74129 |
| dist/lightweight/unbzip2-stream.min.mjs.map | 29499 |
| README.md | 29992 |
| dist/lightweight/argon2id.min.mjs | 18645 |
| dist/lightweight/argon2id.mjs | 34911 |
| dist/lightweight/legacy_ciphers.min.mjs | 51985 |
| dist/lightweight/legacy_ciphers.mjs | 87132 |
| dist/lightweight/nacl-fast.min.mjs | 17098 |
| dist/lightweight/nacl-fast.mjs | 32541 |
| dist/lightweight/noble_curves.min.mjs | 46087 |
| dist/lightweight/noble_curves.mjs | 143541 |
| dist/lightweight/noble_hashes.min.mjs | 4321 |
| dist/lightweight/noble_hashes.mjs | 10784 |
| dist/lightweight/openpgp.min.mjs | 233780 |
| dist/node/openpgp.min.mjs | 395489 |
| dist/openpgp.min.mjs | 395333 |
| dist/lightweight/openpgp.mjs | 830978 |
| dist/node/openpgp.mjs | 1199440 |
| dist/openpgp.mjs | 1198986 |
| dist/lightweight/sha512.min.mjs | 16061 |
| dist/lightweight/sha512.mjs | 39898 |
| dist/lightweight/unbzip2-stream.min.mjs | 8291 |
| dist/lightweight/unbzip2-stream.mjs | 20950 |
| dist/types/config.d.ts | 1922 |
| dist/types/enums.d.ts | 5768 |
| dist/types/index.d.ts | 35791 |

选定公开 exports.import 对应 dist/node/openpgp.mjs，1199440 bytes，
SHA256 9274be7afb7fe902c39acb686066c379874e8a444b7d10fea3f5eab60596f95e。
main/require、browser 与 lightweight 是不同发行入口，不能互换本次核定。
没有独立 .wasm 成员，但 Node ESM 文本有内联 WASM 数据/加载分支和
WebAssembly.Memory；未解码或执行，不能称无 WASM/native 供给与资源风险。
文本可见 module/createRequire、node:crypto 等 builtin 使用；尚未形成
完整静态 JS 可达图、模块初始化/内存界或 OS 依赖闭包。

包内 LICENSE、package.json、README 与
[固定源码](https://github.com/openpgpjs/openpgpjs/tree/5f33328a3b601fb9c9dce310d1ecc137db0dbc75)
原 blob 分别为 0a041280bd00a9d068f503b8ee7ce35214bd24a1、
357251690046a9f69a1c30554d6f41f8fe3e5798、
50cc2c7992283ee48e8c1d231f1775d3d7c1d460，逐字节相同。
这不证明生成的 dist 来自该源码、锁或适用补丁，也未证明 reproducible build。

## 嵌入声明、source map 与许可缺口

Node minified ESM map 实际1862463 bytes，SHA256
f9288d904ee49869fe1f39fd80499942a2a2166626a79fd50d49d10109c10e63，
包含124个 sources。选读的五段自有 sourceContent 与固定源 blob 相同：

| sourceContent | 固定原 blob |
|---|---|
| src/config.ts | 87cf9c61f9b4d19ab4c76e12eee54307e130b3b0 |
| src/key/subkey.js | 5c475f48476623b85b2213e037e094dbb2bdd141 |
| src/key/key.js | 5800e16cd0827afe15b91166c3ad3fada9a5f64e |
| src/message.js | 49fb4284c2041e8da8cb71dde6a45acb58e97ee6 |
| src/openpgp.js | 27304f95234c9cf6999a757be8af0bac2dbc131c |

map 对应 minified 变体；选定非 minified Node ESM 无独立 map。sourceContent
可以与任意生成输出一起打包，因此上述对应不是所选输出的构建认证、完整
源覆盖或执行等价证明。

map 可见八个外部包名。固定原
[package-lock](https://github.com/openpgpjs/openpgpjs/blob/5f33328a3b601fb9c9dce310d1ecc137db0dbc75/package-lock.json)
实际500667 bytes、lockfileVersion=3、blob
6b8f078821ad7f25da1cea9475ba0a8402c92a36，声明如下。
版本/许可来自这个锁，不能提升为已认证的实际嵌入版本或完整 SBOM。

| map 可见包名 | 锁声明版本 | 锁声明许可 |
|---|---|---|
| @noble/ciphers | 1.3.0 | MIT |
| @noble/curves | 1.9.7 | MIT |
| @noble/hashes | 1.8.0 | MIT |
| @openpgp/tweetnacl | 1.0.4-2 | Unlicense |
| @openpgp/unbzip2-stream | 2.1.0 | MIT |
| @openpgp/web-stream-tools | 0.3.1 | MIT |
| argon2id | 1.0.1 | MIT |
| fflate | 0.8.3 | MIT |

没有取得这八项 npm 包或逐项认证嵌入字节/全部 transitive 构建输入。
根 LICENSE 是7652-byte LGPLv3文本，包含对 GPLv3 的引用；43成员中未见
单独完整 GPLv3 或八包各自完整许可/NOTICE 集合。可见 MIT header 与 lock
license 标签不能替代必要原文、通知与适用条件核定，完整权利/分发未准入。
固定版普通 dependencies 为空，但 optional peer、构建期嵌入代码、
WASM 和 Node builtin 均须单独治理，不能称零依赖。

## 成熟入口比较及精确原源

| 路线 | 有限结论 |
|---|---|
| npm CLI12.2.2 audit signatures | 有成熟调用，但官方要求已安装依赖，源码 loadActual 扫树；本任务不能先安装未准入包来满足前置 |
| pacote22.0.1 manifest | CLI实际使用的公开库API，可研究固定registry/exactspec的元数据验证，避免完整安装前置；仍需完整SDK/Node/初始化准入 |
| 自制 ECDSA/registry verifier | 已有成熟入口，不选择手工密码、替换私有缓存或拼造packument求通过 |

[官方说明](https://docs.npmjs.com/verifying-registry-signatures/)列 npm>=8.15
及已安装依赖；此下限不等本次固定 npm12 可在 Node18 上执行。
实际固定源为 npm/cli v12.2.2 lightweight ref → commit
60e11343e61316d966c86805d803df5a0eb99230，root
3ace7860fd8cb55725f8ab299d5949a579d7bc3a。
API verification 为 unsigned；未取得可独立核验的 raw commit，不能声称
已原生重建/认证该 commit。选读范围内15个 tree 与16个 blob 内容关系已
按原生 Git 对象核定；这些摘要/来源定位不等签署者或当前授权认证。

同一原树 vendor 下实际 pacote=22.0.1、@sigstore/tuf=5.0.0，不从当前
main 或名字猜版本。三者 engines 同为
^22.22.2 || ^24.15.0 || >=26.0.0，这只是兼容声明，不是已选受维护
Node、独立发行认证或可运行保证。仅保留 npm 原 LICENSE、pacote ISC、
TUF Apache2 原文，尚无完整 SDK/转依赖供给、许可与安全闭包。

原源入口：[audit](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/lib/commands/audit.js)、
[VerifySignatures](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/lib/utils/verify-signatures.js)、
[pacote公开API](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/node_modules/pacote/lib/index.js)、
[RegistryFetcher](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/node_modules/pacote/lib/registry.js)、
[Fetcher](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/node_modules/pacote/lib/fetcher.js)、
[TUF client](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/node_modules/@sigstore/tuf/dist/client.js)。
未取得或执行整个 CLI 发行包。

## CLI → pacote 的实际正常、边界与失败语义

CLI auditSignatures 拒绝 global，以 Arborist.loadActual 读已安装树；
空树报错。按 workspace/omit/type、spec与版本过滤，部分节点可跳过。
这是 signatures 分支；audit fix/reify 是另一分支，不混称前者会安装。
现有源未证明它重算实际已安装 JS 字节，metadata认证不能替代文件完整性。

VerifySignatures 先 initTUF，再为 registry 设置 key，调用公开
pacote.manifest，显式 verifySignatures:true、verifyAttestations:true，
合入 buildRegistryConfig 产生的 registry作用域 _keys 及 flatOptions，
并设 before:null。未来应限定精确 openpgp@6.3.2、固定 npm registry 和
//registry.npmjs.org/:_keys 作用域；不开放任意 git/file/directory spec
或其它 fetch/extract/build 路线。后展开 flatOptions 对有效参数的影响、
配置来源、缓存及 import 初始化仍须核，不能只见两个 true 就判策略锁定。
不修改私有 packument/manifest cache 来绕过真实源或时间检查。

| 场景 | 固定实现行为与调用方必需约束 |
|---|---|
| 正常有签 | verifySignatures 默认false；显式开启且有 integrity/signatures 时，逐项找 keyid，SHA256验证 mani._id + 冒号 + mani._integrity 的base64签名 |
| 身份不符 | 包名、_id、精确版本映射检查；不符报 EMANIFESTMISMATCH |
| 缺失/空 signatures | manifest可能成功返回；CLI在registry有keys时另计missing。后继必须要求非空且完整的预期签名覆盖，不能只看返回对象 |
| 缺钥/坏签 | EMISSINGSIGNATUREKEY / EINTEGRITYSIGNATURE；找第一个同keyid，不把重复签名当独立root或阈值 |
| 钥过期 | EEXPIREDSIGNATUREKEY 比较包发布时间，不是当前时间；无发布时间回退2015-01-01。必须另核真实发布时间与current委任，不能用包字段自证 |
| integrity | dist.integrity由ssri处理，只有shasum时可回退SHA1；共同算法摘要冲突报EINTEGRITY，无共同算法的合并不等精确SHA512接受。后继须强制预固定SHA512并另对实际tgz字节核 |
| provenance | verifyAttestations为独立路径，只有dist.attestations时才进入；会调用sigstore.verify。当前同版metadata未见该字段，不能把开启选项当producer认证 |
| 输出/网络/缓存失败 | 不得吞错改成功；manifest仅是metadata路径，不会因此认证所取tgz/生成dist/已安装文件，也未核全部import或副作用闭包 |

这里没有新的 adapter 或密码实现，更没有调用上述 API。单次 registry
签名即使将来有效，也只覆盖registry对name/version/integrity的声明；
不替 OpenPGP.js维护者授权/构建来源、Node发布者或Google的Go发行根。

## 候选外 TUF key 入口与独立信任前置

CLI实际请求的 TUF target 为 **registry.npmjs.org/keys.json**，不是
trusted_root.json、PGI CA根或Go公钥。目标钥从keyId/publicKey.rawBytes/
validFor.end映射到keyid/PEM/expires；未在这一映射看到validFor.start核验。
只有 TUF_FIND_TARGET_ERROR 才转 raw registry /-/npm/v1/keys 后备；
其它TUF错误传播。后备的E400/E404可返回null，不能把缺钥/跳过变成功。

@sigstore/tuf5.0.0 默认 mirror=https://tuf-repo-cdn.sigstore.dev，
initTUF 构造并 refresh；默认 cache 是 appDataPath(sigstore-js)，构造会
创建cache/targets并从rootPath或随包seeds初始化root，随后可联网/写缓存。
refresh、target不存在、下载、本地读失败有不同错误分类，不能等同可
忽略的离线缺失。成熟入口并不自动满足本仓库网络/写入隔离政策。

所取固定 seeds 仅作数据观察：其中该mirror的root version15、
expires=2026-11-20T13:58:18Z、解码字节SHA256
73747011d0857ada15479a16c4cae0f3ed03aac698b523b97e1de314ac9d9ca8。
该供给核定未采用其为信任根、未refresh/getTarget；新目标见上述后继；其时点TUF分发核验不代完整
新鲜度/轮换/撤销知识。包内seed或尚未到期日期不能自行建立候选外独立根。
旧keys响应及原keyid/公钥字节摘要按[原边界](OPENPGP_ROUTE_RESELECTION.md)
复用，不重复读取；keyid与DER摘要不同的既有事实仍不推导编码或认证。

## 可派发后继与保持关闭

下一有限切片优先核 registry.npmjs.org/keys.json 的独立TUF根、实际target、
时间/current与成熟客户端精确可达边界；先比较可复用已准入客户端与
新SDK，确认不用未认证Node/npm自举，限制新供给与副作用后再独立索引。
若必须扩展客户端/crypto/根授权或运行网络，先更新范围并完成其准入；
本片不隐含授权执行新TUF、ECDSA或Node。

并行的未闭义务包括八包实际嵌入/完整许可通知、维护者发布/构建绑定、
Node精确受维护发行与独立认证、全部初始化/OS依赖及首运行隔离。不能
把registry target成功当这些义务已通过；若候选无法闭合，明确退出或
比较成熟备选，不回到MacGPG同义调查或手工密码。

本片新核单一tgz、24份固定源原件共682843 bytes、成员/入口/map关联和
有界标准库读策略。3种正常/17种拒绝反例覆盖路径、链接、特殊/稀疏、
重复/大小/总量/数量、危险PAX、压缩上限、截断及尾随垃圾；这些是数据
读取守卫检查，不是 OpenPGP.js、npm、TUF 或密码功能测试。
旧24、50+50/四拒绝、raw及七保护资产/五false只按未受影响范围复用。

完整许可/安全、独立认证/current、运行前置未闭时，安装和执行继续关闭，
五项准入不改。原Google主指纹/公钥/Go archive/.asc、C1、原builder和
Veronica来源/current/授权缺口不由本次供给或Repository审查补齐；
不提高Contract/Gate或生产成熟度。
