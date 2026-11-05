# 单一 Sigstore 候选的目标 wheel 供给

[单一Go工具链核定](../../tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md)已取
1.27.3实际archive及一个driver静态签名正/反例，只支持有限隔离供给；
完整来源/许可/安全与执行隔离未证，未安装运行，不改本页原Python清单。

[后续替换核定](../../tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md)已对回
tsp-asn1四本地类型/修改，完整权利未闭；比较后选择sigstore-go1.4.0显式
根/证书bundle库API作后续单候选。原Python安装准备停在未证边界，本页
及原29-wheel表保留原材料/风险，不声称Go供给、完整许可或执行已通过。

当前完成固定seed图、DNS叶及Pydantic四包替换的静态核对，**安装、验证器执行、完整许可、
安全及独立发布认证均未获准入**。29个wheel实际字节可核，不代表整个
安全/供应链或验证功能已通过；不提供Veronica来源/current或平台授权。

## 原输入、成熟方法与目标闭包

沿[CT229单一keyless候选](SIGSTORE_VERIFIER_COMPARISON.md)，固定sigstore4.5.1、
CPython3.13.16 traditional GIL及Darwin arm64。比较新pip/uv解析和复用原
resolved graph：原工具环境明确不含pip，执行新resolver另需供给核定；
[uv的通用锁说明](https://docs.astral.sh/uv/concepts/resolution/)也要求区分平台/
markers，不能把所有节点视为运行闭包。本片不新增resolver或自造PEP508/
版本引擎，采用原publisher图的有界目标投影及明确列出的替换，并人工核实际声明。

[固定原uv.lock](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/uv.lock)
365372 bytes，SHA256 `cd9142ad34359a5ff5535a0ad867e1f461c3414a980cc84de94cb5b0c7b2f462`，
原blob `ec2f60bf90cf34332692a9b073c06ea1a69572dc`。root4.5.1的13条直接声明
与原版本pyproject/实际wheel对应；root在lock中为editable，采集时单独绑定
CT229独立PyPI113192-byte wheel，不将源码节点当发布认证。

[同树install/requirements.in](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/install/requirements.in)
及[生成清单](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/install/requirements.txt)
仍锁4.5.0，不能改一行版本冒充4.5.1的解析结果。原[生成流程](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/.github/workflows/pin-requirements.yml)
只能说明其方法，不证明该文件已更新。源码/原输入blob已核，本片没有重跑uv。

原lock90节点含开发组；选入29个wheel、40条声明边中的37条适用边，显式
激活Rekor types要求的pydantic[email]，其email-validator再带入dnspython/
idna。三条Python<3.11边不适用；importlib-resources不选，typing-extensions
仍由其它运行边要求。完整原Requires-Dist、版本、extras和决定见
[候选表](../../tools/sigstore_probe/requirements.lock)，不是新resolver输出或最新解。
当前147条实际Requires-Dist含未启用extra/版本条件，不能当147个独立运行依赖。
原范围/目标外或未知表达式不默认为适用或忽略。

选纯Python charset-normalizer wheel；四个原生wheel分别为cffi cp313、
pydantic-core cp313、cryptography cp311-abi3和rfc3161-client cp39-abi3，
均为macOS arm64标签。实际.so的系统otool读取均见ARM64与libSystem等
系统依赖，未加载库；标签/头不是完整ABI功能或所有链接对象证明。

## DNS 单叶修复与适用范围

[CT231](../CT231_DNS_LEAF_REMEDIATION.md)将dnspython2.8.0替换为2.9.1，
原seed锁仍明确含2.8.0；表中单列override，未重写原锁或冒称publisher已
重新解析图。email-validator2.3.0实际METADATA要求dnspython>=2.0.0；
新wheel要求Python>=3.11，目标3.13.16满足。未启用任何DNS extras，新
Requires-Dist全部带extra条件，没有新增适用依赖。该单叶阶段其余28项保持；
现行另有下述四包替换，DNS叶原字节/override/独立查询时间保持。

比较最小已修复2.9.0与原作者已发2.9.1：2.9.0实际wheel没有命名许可
成员，既有reader按原守卫拒绝，没有靠License-Expression跳过；2.9.1
完整wheel已过同一reader，不自行打补丁/重打包或外补归档来取得通过。
[实际文件](https://pypi.org/project/dnspython/2.9.1/)360364 bytes，SHA256
`7c81caf8de1ed57b8cfc7e0ad4f528a0b8ceace473c7eb946df195dc9def751f`，
166个RECORD成员及162个dns/成员（161 Python）对回
[固定原树](https://github.com/rthalley/dnspython/tree/dddd69c1ca32a94d18d2662a2dc6085c8750dd6d)。
实际LICENSE与原树/旧ISC原文逐字节相同，复用原文，不新增重复文本。

[原修复](https://github.com/rthalley/dnspython/commit/b485e460c266540a1a09ca6d8d1d7b685b1d3023)
为compression pointer累计跳转加上16次上界；新实际wheel的
[name.py](https://github.com/rthalley/dnspython/blob/dddd69c1ca32a94d18d2662a2dc6085c8750dd6d/dns/name.py)
保留hops>16时抛PointerChainTooLong。原
[testCompressionChainLength](https://github.com/rthalley/dnspython/blob/dddd69c1ca32a94d18d2662a2dc6085c8750dd6d/tests/test_name.py)
独立预期是16次得root、17次拒绝；本片仅核源内容，未运行原tests/PoC或
候选代码，不声称性能实测或SDK运行修复。2.9.x还改变解压等其它行为，
声明范围满足不替代运行兼容/失败与隔离验证。

## Pydantic 原生声明修复的必要闭包

[CT232](../CT232_PYDANTIC_NATIVE_CLOSURE.md)选择原作者
[Pydantic2.14.2](https://github.com/pydantic/pydantic/releases/tag/v2.14.2)与
core2.50.2。旧Pydantic2.13.5精确要求core2.46.5，不能只换core；新实际
METADATA又要求typing-extensions>=4.16.0、typing-inspection>=0.4.4，旧
4.15.0/0.4.2不满足，因此选入这四个已发制品，其余25wheel完全保持。
不执行新resolver或自编译Rust；原uv.lock仍是seed，不是原publisher新锁。

| 新版本 | 实际wheel bytes / RECORD | 固定原树对应 |
|---|---|---|
| pydantic2.14.2 | 490403 / 111 | [原树](https://github.com/pydantic/pydantic/tree/aa540acc29960fb394312cf97d888c99f9686814)下107包成员 |
| pydantic-core2.50.2 | 2093995 / 11 | 同树pydantic-core/python下5个Python/类型成员；native不称源码同字节 |
| typing-extensions4.16.0 | 45571 / 5 | [原树](https://github.com/python/typing_extensions/tree/f29cd28d8ed7642cafb1d18daf5aa41be6a5c0aa)下1模块 |
| typing-inspection0.4.4 | 14750 / 9 | [原树](https://github.com/pydantic/typing-inspection/tree/83d4dbb74fc367db4403c76be8c0f83cd4b63fbe)下5包成员 |

四wheel完整RECORD/命名许可均由原reader核，118包成员含类型文件逐项Git blob
对应；四份原许可同字节，复用已有全文。新core是cp313/cp313/macOS11 arm64，
实际Mach-O见ARM64和系统动态依赖，未加载库，不证明ABI功能或构建认证。
其内SBOM的101条registry组件版本/checksum全部对上固定原
[Cargo.lock](https://github.com/pydantic/pydantic/blob/aa540acc29960fb394312cf97d888c99f9686814/pydantic-core/Cargo.lock)，
lru0.18.5、PyO3 0.30.1的声明已在所核旧通告修复区间；SBOM/原Cargo关系
仍不证明实际机器码、运行可达或可利用性排除。

实际四包全部入边共13条，目标下9条适用/4条旧Python条件不适用。
sigstore要求Pydantic>=2,<3，models>=2.12，Rekor types要求>=2,<3且email；
2.14.2均满足。core精确2.50.2、typing两项新增最低界均满足；typing-inspection
自身要求extensions>=4.15.0也满足。目标3.13.16满足新>=3.10/3.9要求；没有
激活timezone或删email，原40图边/37适用边保持。声明关系不是SDK实际兼容测试。

原发布另外列出两项owner通告，不能由新单版本查询空结果替代：
[GHSA-qpmf-fgh3-ff25](https://github.com/pydantic/pydantic/security/advisories/GHSA-qpmf-fgh3-ff25)
影响>=2.13.0,<2.14.2的JSON模式模型extra键类型校验，Python模式不受影响；
[GHSA-3r8g-cqwr-jr29](https://github.com/pydantic/pydantic/security/advisories/GHSA-3r8g-cqwr-jr29)
影响>=2.0,<2.14.2且允许extra的TypedDict/dataclass别名与字段同供场景，BaseModel
不受此项影响。原2.13.5在两原范围内，新2.14.2是owner明确修复版本；没有
实际SDK输入/调用或原tests执行，不把版本处置等同于本机运行风险排除。

## 实际制品、许可与认证边界

实际29文件合计13013662 bytes，符合各自seed锁或显式override的PyPI URL/size/SHA
且未yank；1355个非目录RECORD成员可核（RECORD自身不含自hash）；旧25项
只按原字节未变复用此前结果，四新包用新实际制品核对，未冒称重跑所有采集。
ZIP路径、唯一成员、类型、解压边界/无startup hook、身份及Python要求已核；
标准库与Repository既有静态reader承担读取，不执行候选代码/构建hook。
cryptography的PyPI与METADATA Python约束顺序/空格不同，原三项约束均保留，
显式3.13.16满足；不是文本同字节，也不以任意归一化隐藏差异。

[许可库存](../../tools/sigstore_probe/THIRD_PARTY_LICENSES.md)核实际38个成员、
35份原文：25份在新页，10份按完整SHA引用已保留原文。保留MPL/ISC/Unlicense/
PSF、CC0、Apache/BSD/MIT及Requests NOTICE/libffi等具体文本；空元数据不当无许可。
四个原生wheel另有4个SBOM、186条组件声明，含构建/重复/本地来源；不证明
精确实际编入集合。Rust原source/额外通知与OpenSSL4.0.2及系统动态库仍有
独立义务，不能由wheel根LICENSE或旧cryptography50.0.2库存覆盖本片50.0.1。

[CT234原始许可库存](../../tools/sigstore_probe/RFC3161_NATIVE_LICENSES.md)现覆盖
RFC3161同一45声明来源：43实际registry原包共11497637 bytes，SHA全部对
原SBOM/Cargo checksum，另核两个qualified的原owner/workspace。43归档
91个命名候选、qualified四份根许可及一份完整源许可头，共51份不同原材料；
24份复用可直接重算源SHA的既有正文，27份按原字节存入
[UTF8文本数据](../../tools/sigstore_probe/RFC3161_NATIVE_LICENSE_TEXTS.json)。
vcpkg的两份CRLF原许可无损保留，未将显示缩进/换行变体当同字节原文。
候选数含一个Perl copyright helper源文件，该文件不是独立许可grant。

`openssl-src@300.6.0+3.6.2`实际归档的VERSION.dat自报OpenSSL3.6.2；
wrapper的`MIT/Apache-2.0`原声明、OpenSSL LICENSE.txt、内嵌Text-Template
1.56的GPL版本1或更高/Artistic选项及正文分别保留。不能用wrapper或本次
3.6.2材料消去其它候选中OpenSSL4.0.2等独立义务，也不推断实际编入/排除。

cryptography-x509原VCS manifest继承workspace双许可与原根全文；tsp-asn1
原Cargo/SBOM仍无许可声明，根Apache只是项目级材料，certificate.rs另有
Apache/BSD许可头而固定RFC树无BSD正文。[单文件来源核定](../../tools/sigstore_probe/TSP_ASN1_PROVENANCE.md)
对回原仓库链及早期PyCA块/许可时点；现存本地类型与修改的完整归属/适用
条款仍未闭，不能改写整个crate为单一Apache或自行选AND/OR。所有source
header、实际组成及完整使用/分发条件尚未证明；五项准入和旧安全时点保持。

[PyPI Integrity API](https://docs.pypi.org/api/integrity/)提供发布材料而非验证
结果。逐文件观察为14份200、9份404及6份传输不可用；状态与public publisher
声明保存在表中，旧25项和四新包保各自观察时间。200不等认证，404不证明恶意/无合法发布，其它失败不当
“无attestation”。没有验证任何attestation或从响应反选独立预期publisher，
全部29个独立发布认证仍未证；HTTPS/hash/Git blob不替代该边界。

## 安全来源与实际可达范围

[OSV查询语义](https://google.github.io/osv.dev/post-v1-querybatch/)只作版本匹配。
seed阶段查询29个PyPI版本，其中dnspython2.8.0命中
[原作者GHSA-45c3-73f7-pv4m](https://github.com/rthalley/dnspython/security/advisories/GHSA-45c3-73f7-pv4m)
（CVE-2026-114605）：不可信DNS wire消息可能令name解压耗尽CPU，<2.9.0
受影响、2.9.0起修复。当前仅新增2.9.1的单版本查询，PyPI/OSV返回空；
原28项中的四包已另换：现行保24个seed版本、DNS叶及四新包各自时间快照；
旧2.8.0结果不覆盖新叶，未合成联合当前
扫描。该已知受影响范围不再覆盖选定新版本，不等整个SDK安全或实际风险排除。

这条依赖来自pydantic[email]，不能凭用途意图从表中删掉。实际wheel中
pydantic的EmailStr调用使用check_deliverability=False；这只限定所读callee，
不证明整条Sigstore/native初始化或任意实际输入都不可达DNS解析。没有PoC、
调用图/运行证明或风险排除，不因一个分支未查询DNS而批准候选。

原生SBOM当前覆盖155个唯一、未带来源qualifier的Cargo purl：旧cryptography/
RFC3161的58项保原观察，新core的101项单独查询（4项重叠），新返回空。
不是联合当前扫描；原六ID经主源合为四问题，当前声明与处置如下：

| 声明所在wheel/版本 | 原问题与有限触发条件 | 原修复边界 |
|---|---|---|
| 新core：lru0.18.5（原0.16.3） | [RUSTSEC-2026-0253](https://rustsec.org/advisories/RUSTSEC-2026-0253.html)原pop在key Drop panic、unwind/catch后继续用cache可留下悬空链表。新声明不在原影响区间，不证明实际编入/路径排除 | >=0.18.2先detach再释放/Drop |
| 新core：PyO3 0.30.1（原0.28.3） | [RUSTSEC-2026-0176](https://rustsec.org/advisories/RUSTSEC-2026-0176.html)=GHSA-36hh-v3qg-5jq4；list/tuple迭代器nth/nth_back极端位置运算溢出/越界。RustSec影响>=0.24,<0.29；原GHSA更宽范围差别保留 | >=0.29.0；新声明不在原范围，不证明实际代码排除 |
| 同一新PyO3声明 | [RUSTSEC-2026-0177](https://rustsec.org/advisories/RUSTSEC-2026-0177.html)=GHSA-chgr-c6px-7xpp；new_closure原缺Sync，须真实创建/并发用非Sync闭包。traditional GIL不单独排除交错 | >=0.29.0，原影响>=0.15,<0.29；新声明不在原范围 |
| rfc3161-client：block-buffer0.12.0 | [owner GHSA-qwgh-2vcv-g2f7](https://github.com/RustCrypto/utils/security/advisories/GHSA-qwgh-2vcv-g2f7)；回调panic被捕获后继续用EagerBuffer/ReadBuffer可坏cursor。owner未证攻击者能否触发panic | >=0.12.1加ResetGuard；原影响>=0.11,<0.12.1 |

另外两个SBOM中的PyO3为0.29.0/0.29.2，不能外推0.28.3匹配。原tag源码/
修复只支持库级谓词，未绑定发布crate或实际机器码。10条带本地/VCS/generic身份的声明
未被改写成registry版本；OpenSSL等覆盖仍未完成。SBOM不等实际编入，也
不等运行路径，安全通过保持false，实际风险排除0。旧core三问题移为版本
声明处置，不当当前制品仍匹配旧版本；RFC3161的block-buffer问题继续未闭。

## RFC3161 验证与请求构建的原源码边界

[CT233](../CT233_RFC3161_SOURCE_BOUNDARY.md)核定既有制品，没有替换wheel。
2026-11-03读取的[原latest release](https://github.com/trailofbits/rfc3161-client/releases/tag/v1.0.9)
和PyPI当前都仍为1.0.9，未取得已发布修复版；1.0.9原说明修复了把token内
证书当可信的问题，不能以未核定降级保留该修复。自行换Rust锁/重编译需要
独立工具链/构建与来源供给，本片只核源码边界，不选这些路径或放宽准入。

实际RFC3161 wheel2439706 bytes/SHA仍是原表值，8包成员（7个py/pyi及
py.typed）逐项Git blob对[固定原树](https://github.com/trailofbits/rfc3161-client/tree/0b64b07260532624957e1dce2186a128c97de8aa)，
LICENSE原文也对应；实际Sigstore4.5.1的37包成员与原固定树保持。另核14个
RFC原Cargo/Rust/构建说明文件到同树，未运行构建或原tests。实际SBOM45组件
中43条registry版本/checksum对[原Cargo.lock](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/Cargo.lock)；
cryptography-x509的VCS身份保留原ffde75a2b594822c740a2e4748b56c00548302bf，
tsp-asn1保留原local路径/0.0.1，不伪装registry包。Python发行1.0.9与Rust
workspace的0.0.1是不同版本域。源码/声明对应仍不等于native实际编入认证。

| 已核原入口 | 可由源内容支持的有限关系 |
|---|---|
| [Sigstore `_verify_signed_timestamp`](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/verify/verifier.py#L131) | 从自身TrustedRoot取CA，经RFC VerifierBuilder调用verify_message；这不认证该root或选为Veronica权威 |
| [Bundle时间戳解析](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/models.py#L254)与RFC decode wrapper | decode_timestamp_response转native parse_timestamp_response，所读Rust函数作ASN.1解析；解析也是native边界，不能从digest分支省略 |
| [RFC `_Verifier.verify_message`](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/src/rfc3161_client/verify.py#L180) | SHA256/384/512分支显式调用hashlib，未知算法抛VerificationError，再交verify核status/链及message imprint；没有运行这些分支 |
| [RFC链/签名验证](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/src/rfc3161_client/verify.py#L320)与[native pkcs7_verify](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/src/lib.rs#L733) | Python给证书集合/时间，native用OpenSSL PKCS7/X509 store；未跟踪OpenSSL全部内部路径或证明其安全 |
| [Sigstore请求入口](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/_internal/timestamp.py#L90)、[RFC builder](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/src/rfc3161_client/base.py#L84)与[native helper](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/src/lib.rs#L648) | request_timestamp→build→create_timestamp_request，显式SHA256/SHA512走sha2::Digest；Sigstore签名侧_finalize_sign调用request_timestamp，不能据验证用途删除依赖 |

原[rust/Cargo.toml](https://github.com/trailofbits/rfc3161-client/blob/0b64b07260532624957e1dce2186a128c97de8aa/rust/Cargo.toml)
及实际SBOM都保留sha2 0.11.0→digest0.11.2→block-buffer0.12.0，故原已知
匹配继续保留。上述源helper不是该链实际机器码的证明，也未展开RustCrypto
内部实现。原通告要求compress/gen_block/read_fn回调panic被捕获后继续用
buffer；攻击者能否触发panic原owner未证，不能据此排除。原修复增加退出时
reset的guard；这里只读原通告/修复，没有运行PoC、Miri、原tests或SDK。

可见module源码导入、ABC注册和PyO3导出没有显式调用该请求helper；这不是
Python动态行为、PyO3生成胶水、native载入/初始化或任意扩展的完整证明。
本目录仍无执行driver/隔离边界，没有实际强制的verification-only运行模式。
因此源码路径区分不构成执行准入或全库不可达结论；实际风险排除仍为0，
29wheel/37适用边/五false与旧安全时间点保持，不新增联合当前扫描。

## 验证边界、升级与剩余计划

正常静态场景是固定原图/目标、所有必需extras/边及精确wheel齐备，只支持
核候选清单；错误4.5.0输入、删email-validator/dnspython、换CPU/ABI/版本、
漏/坏hash/RECORD、未核marker或缺许可均停止对应正向结论。原生头/主包
无通告、空metadata或attestation仅存在都不能当通过。此处没有真实SDK
解析/验签/错误identity/时间/网络隔离测试，也没有新venv或Adapter。

采集曾有传输超时，保原失败并仅重试未完成项；TLS、预期字节、版本保持。
已有CPython1646文件/9链接与原归档逐一相同，隔离标准库使用；宿主及系统
curl/otool仅有界读取，无新工具安装。原Contract/TUF环境、锁和用途保持。

后继须先处置这份具体候选的RFC3161/block-buffer及原生许可/来源缺口，
本次所读RFC3161最新原release仍1.0.9，未选出替代已修复wheel；需独立计划
取得可认证目标修复制品，或核定其它有真实证据的处置路径；源条件核定不
代替实际构建/编入/SDK/隔离证明。本次四包声明修复不能代表全闭包安全，
不直接改原lock或补丁native二进制。还须独立publisher预期/认证、
完整通知与必要运行前审查。未关闭前不安装或执行；原来源/current未知仍
不产生Veronica授权，原机器/C1/32CSV及上游输入保持。
