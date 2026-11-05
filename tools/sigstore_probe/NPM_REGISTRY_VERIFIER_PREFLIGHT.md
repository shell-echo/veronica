# npm registry 签名验证：成熟公开入口与运行前置

[固定输入Adapter后继](NPM_REGISTRY_ADAPTER.md)已实现库与策略测试，
OS启动受阻，SDK密码测试和真实执行仍关闭；原静态核定不替新用途准入。

选择已锁定 **securesystemslib1.6.0 的 SSlibKey.verify_signature**，作为
单一静态后继。它是成熟数字签名库的公开接口，不是现成npm包管理器；
未来仍需很窄的npm输入/身份/时间Adapter。本片只完成路线比较、公开
调用及源/精确供给/初始化关联，不实现Adapter、不导入或执行新用途。
见[独立计划](../../plans/CT258_NPM_REGISTRY_VERIFIER_PREFLIGHT.md)、
[审查](../../plans/contract_foundation/CT258_REVIEW.md)和
[原实际包](OPENPGP_NPM_SUPPLY.md)。

## 成熟候选比较与单一选择

| 路线 | 能力、缺口与本次取舍 |
|---|---|
| npm CLI12.2.2／pacote22.0.1 manifest | 原成熟registry调用仍有效；CLI依赖已安装树，库需完整Node/SDK及初始化准入。当前不能先运行未准入Node来认证npm包，保留能力，不取新包或换私有缓存求通过 |
| securesystemslib1.6.0公开SSlibKey | 提供key/Signature容器、算法与实际曲线检查和验证异常，原四项crypto供给已在完整六包环境内；选作单一静态后继，新registry用途仍须独立准入 |
| cryptography50.0.2直接原语 | 能提供PEM/ECDSA能力，也是所选SDK后端；已有上层成熟Key/Signature接口，优先用它，不另复制通用算法分派/异常体系 |
| 自制ECDSA/ASN.1/通用registry机制 | 没有需重写密码或通用协议的功能缺口，不采用 |

这一选择只替换registry签名核验的后继入口，OpenPGP.js的Node ESM仍是
Go发行旁签名验证候选，两层不能混同。Python入口不表示OpenPGP.js/Node/
Google供应链或运行问题已解决，也不意味着Python比其它runtime更安全。
npm框架目前无法满足已明确的可复用受控runtime/独立认证前置；未来薄
Adapter只能固定本对象的输入和外部政策，不能演化为自制通用registry库。

## 固定原源与当前维护观察

securesystemslib原v1.6.0 tag
8e3bc7938e131e37e2db87f313ec35bbca5dc3aa指向commit
040b9a93d50ebfb20aa2780035b9081950e06114，root
5390aa49cb2d5c7e49c63bdb1efad5122ce25ea5。
[原README](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/README.md)
说明其为TUF/in-toto提供数字签名接口；[pyproject](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/pyproject.toml)
要求Python~=3.10、crypto extra的cryptography>=48。不执行文档中的pip或
私钥生成示例，不用动态latest替换本版。

公开[发行页](https://github.com/secure-systems-lab/securesystemslib/releases/tag/v1.6.0)
在本次latest观察中仍为v1.6.0，发布时间2026-10-20T08:40:21Z。
[固定安全政策](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/docs/SECURITY.md)
提供私密报告入口，未给版本支持期限；latest不是长期维护/无漏洞承诺。
[本版CHANGELOG](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/CHANGELOG.md)
列ML-DSA默认注册、私钥/公钥不匹配拒绝、DSSE UTF8长度等改动；
它们不证明本任务registry用例已测或所有路径安全。

GitHub tag verification=bad_email、commit=valid只是服务观察，不能互相
补成独立发行/current认证。保存42份固定源/metadata文本299239 bytes；
25tree/38源blob内容关系通过，33同包模块212262 bytes同时与原wheel/
安装内容逐字节同。API JSON按内容保存，不冒称原始HTTP wire。
这只补所选Python源关系，不是native源码到机器码或独立构建认证。

## 精确供给与复用边界

完整原环境仍为CPython3.13.16 traditional GIL／Darwin arm64、六wheel。
新调用的适用Python依赖为securesystemslib[crypto]→cryptography→cffi→
pycparser；TUF/urllib3作为原环境组成保留，不能据此删成四包或新建venv。
原依赖/marker/完整RECORD、payload/runtime及许可已证范围见
[原有限准入](../../plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)、
[锁](../tuf_probe/requirements.lock)及
[伴随许可](../tuf_probe/THIRD_PARTY_LICENSES.md)，按未受影响范围复用。

| wheel | bytes | SHA256 |
|---|---:|---|
| tuf 7.0.1 | 56253 | d30434bda6e079ab303fb30d1b3006d939a10ca34783b1573d61cd9b802fa45c |
| securesystemslib 1.6.0 | 874777 | 1c1aa00f058f4851f038d409c8ca4a727db854a91f07ec3a0fa047bb93e43e0e |
| urllib3 2.8.0 | 135717 | 0cf3cae568d36aa9576b28dfb35f11328f1cb974ca7647d9475ebb86c75ac6e3 |
| cryptography 50.0.2 | 3914904 | fa8f5efb344d6908a1ce62f4a24e2e5780f825d6f53f5f50ec5ffacac72936cb |
| cffi 2.1.1 | 184764 | 19ee6127ee34de7d83ce3d371ebc5ed91addbdcc39f9ab15ce4eb35a4e534971 |
| pycparser 3.12 | 62600 | a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e |

runtime完整归档25374794 bytes、SHA256
ca8aa2715d2c89a213b6fbf85f76ae0be7e8e8796f9c61f770d8154caf53bcec，
[固定发布](https://github.com/astral-sh/python-build-standalone/releases/tag/20261001)、
CPython3.13.16+20261001 aarch64-apple-darwin install_only；原
installer1.0.1仅为既有恢复工具，不用于本片安装或新增运行依赖。
wheel精确文件名、URL和marker保留在原锁；本片所有旧工具、锁和环境不改。

原securesystemslib MIT及vendored Ed25519 CC0、cryptography Apache/BSD、
39 Rust组件/OpenSSL4.0.3保守许可superset、cffi MIT-0例外及pycparser
BSD原文继续保留。SBOM是声明而非精确编入认证，源匹配也不等二进制
权利/重现构建。旧OSV/OpenSSL公开通告为有日期的有限观察，本片未
重查或称最新安全通过；新用途的安全/运行验收仍须完成。

## 公开调用、编码与失败语义

[固定_key.py](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/securesystemslib/signer/_key.py)
公开SSlibKey.from_dict(keyid, key_dict)、SSlibKey.verify_signature(
Signature, data)可用于选定P256分支；内部_crypto_key/_verify等只解释
路径，未来不直接调用私有方法或改全局dispatch registry。

调用方应提供新建、严格受控的key_dict：keytype=ecdsa、
scheme=ecdsa-sha2-nistp256、keyval.public为由独立已固定公钥字节形成
的PEM。from_dict会pop字段，不能复用被消费的外部dict，也不能直接接受
候选输入决定算法、URI、对象类型或其它key class。已弃用的
ecdsa-sha2-nistp256 keytype不等本次选择的ecdsa keytype。

verify_signature先核Signature.keyid与Key.keyid，再将Signature签名hex
解码；P256路径使用成熟load_pem_public_key，检查实际
EllipticCurvePublicKey及SECP256R1，随后ECDSA(SHA256)验证原始data。
本片没有解析SPKI/DER或密码运算。成功为不抛异常返回None，不能用
truthiness、对象存在或仅构造成功判接受；坏签抛UnverifiedSignatureError，
其它格式/库/钥失败可包装为VerificationError，均须失败关闭。
缺crypto后端时P256不会退回Ed25519；不得捕获后改成功或忽略某条签名。

[npm规范](https://docs.npmjs.com/about-registry-signatures/)给出待验原文
name@version:dist.integrity；[既定pacote源](https://github.com/npm/cli/blob/60e11343e61316d966c86805d803df5a0eb99230/node_modules/pacote/lib/registry.js)
实际以SHA256与base64签名验证该消息。未来先严格匹配外部固定
openpgp／6.3.2及精确SHA512 SRI，再形成其原始UTF8字节；不额外预哈希、
canonical JSON、DSSE PAE、换行、trim或从返回文本重建消息。
npm的base64签名须严格解码后把DER签名字节转Signature所需hex，不转raw r||s；
公钥base64字节须按
独立预期核对后包装PEM；不得把编码转换当验签或公钥认证。
SSlibKey不会替调用方证明所给keyid标签的外部授权/指纹含义；其匹配只是
对象标签相等，仍须独立全公钥字节、用途、算法和时点政策。

## 完整同包初始化盘点与未证运行

只导入公开signer包也会加载其它实现并注册Key/Signer映射，
[__init__](https://github.com/secure-systems-lab/securesystemslib/blob/040b9a93d50ebfb20aa2780035b9081950e06114/securesystemslib/signer/__init__.py)
含AWS/Azure/GCP/HSM/Vault/TKey/GPG及可选Sigstore实现。所选接口不需要
这些extra，不构造私钥Signer、不接受from_priv_key_uri、不联网找钥。
注册GPG class不等执行GPG：源码的版本/签署子进程在相应函数调用里，
但_gpg.constants会在导入时读GNUPG环境，未来须清空环境防继承配置。

还有实际模级作用：包根会设置WARNING日志级别/StreamHandler；
_key无条件导入vendored Ed25519模块，该模块有模级指数/表预计算，
不因后续只选择P256而消失。它们必须包含在时间/内存/输出及进程隔离
验收，不能以“只调用一个方法”宣称无初始化或无native加载。
原TUF执行时的同包使用证据可复用为已有观察，不等新的registry用途准入。

以下是按全部语法import保守收集、补齐父包initializer后对回的33模块；
包含未调用/可选/失败分支，不是动态实际可达图，也不证明完整第三方
native初始化无副作用。未导入、执行或测量这些新用途。

| 同包模块 | bytes |
|---|---:|
| securesystemslib/__init__.py | 611 |
| securesystemslib/_gpg/__init__.py | 754 |
| securesystemslib/_gpg/common.py | 33737 |
| securesystemslib/_gpg/constants.py | 3754 |
| securesystemslib/_gpg/dsa.py | 6700 |
| securesystemslib/_gpg/eddsa.py | 6526 |
| securesystemslib/_gpg/exceptions.py | 1413 |
| securesystemslib/_gpg/functions.py | 10984 |
| securesystemslib/_gpg/handlers.py | 734 |
| securesystemslib/_gpg/rsa.py | 5904 |
| securesystemslib/_gpg/util.py | 10348 |
| securesystemslib/_internal/utils.py | 1608 |
| securesystemslib/_vendor/__init__.py | 0 |
| securesystemslib/_vendor/ed25519/__init__.py | 0 |
| securesystemslib/_vendor/ed25519/ed25519.py | 7125 |
| securesystemslib/exceptions.py | 1295 |
| securesystemslib/formats.py | 5502 |
| securesystemslib/signer/__init__.py | 3451 |
| securesystemslib/signer/_aws_signer.py | 8002 |
| securesystemslib/signer/_azure_signer.py | 9211 |
| securesystemslib/signer/_constants.py | 2785 |
| securesystemslib/signer/_crypto_signer.py | 15772 |
| securesystemslib/signer/_crypto_utils.py | 566 |
| securesystemslib/signer/_gcp_signer.py | 7303 |
| securesystemslib/signer/_gpg_signer.py | 7619 |
| securesystemslib/signer/_hsm_signer.py | 10326 |
| securesystemslib/signer/_key.py | 20655 |
| securesystemslib/signer/_signature.py | 2962 |
| securesystemslib/signer/_signer.py | 4167 |
| securesystemslib/signer/_sigstore_signer.py | 10860 |
| securesystemslib/signer/_tkey_signer.py | 6281 |
| securesystemslib/signer/_utils.py | 1054 |
| securesystemslib/signer/_vault_signer.py | 4253 |

## 新用途执行前置、停止及后继

| 前置 | 本片结论／后继验收 |
|---|---|
| 精确Python供给 | 四项crypto位于既有六包环境；新源关联已核，原完整供给/许可/安全限制复用。不能从本片文档推导安装或新功能执行许可 |
| 协议/输入守卫 | 新独立计划固定host、name/version/SRI、只读输入位置、JSON重复键/非有限数/大小/深度、base64/PEM与签名数量/长度，拒绝歧义/溢出/额外字段政策 |
| 独立钥与集合 | 只取独立TUF时点keys的npm:signatures记录及预选完整公钥字节，拒缺签/未知钥/错误用途/任一失败；两条同keyid签名不是两位独立root，不能只验第一条 |
| 时间/current | 原TUF成功只在其记录时点有效，未给end不是永久授权；需要当前声明就须独立计划真实refresh。签署时点/真实发布时间不能拿tag时间、metadata自报或2015 fallback填空 |
| 独立预期/实际包 | 复用既有固定metadata和实际archive SRI证据；registry验签只认证版本/SRI声明，不等本次重读了实际tgz、已安装文件或构建/维护者/producer |
| 运行隔离 | 使用已核专用环境/最小清空env、-I/-B和本任务空pycache_prefix；先定OS网络/子进程/文件写入限制及CPU/内存/墙钟/输出上限，验收含完整import/native路径。源码盘点不能替OS限制 |
| 正常/失败验证 | 预期源于npm原规范/独立输入；合成签名仅fixture，覆盖缺签/任一坏签/错钥/曲线/摘要/格式/时间与资源失败，先独立执行前双审再允许实际核验 |
| 接受范围 | 明确只证明选定根/时点下registry name/version/SRI声明的密码真假；不抬升当前全授权、OpenPGP/Google证书、Node或Veronica来源/current |

本片没有新程序/测试/lock、候选导入、registry ECDSA/PGP执行或TUF refresh。
原29/24/50+50/四拒绝与七保护/五false按未受影响范围复用；本次只补
Git/链接/格式/源与供给/API静态检查及精确独立双审，不将文档检查当密码测试。
下一有限切片应先建立仅固定历史输入的薄Adapter、策略和正常/拒绝预期，
核定上述隔离后再决定是否允许有界执行；要声明当前keys授权须另闭实际
refresh，不能复用旧成功冒称当前。任何源/锁/输入漂移或必要finding不闭即停。
完整许可、安全、首仪式/独立current、包维护者/构建、Node与Google前置保持，
目标安装执行及五false继续关闭，不提高Contract/Gate或生产成熟度。
