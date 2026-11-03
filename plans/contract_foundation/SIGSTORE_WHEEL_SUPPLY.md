# 单一 Sigstore 候选的目标 wheel 供给

当前完成固定seed图及显式DNS单叶替换的静态核对，**安装、验证器执行、完整许可、
安全及独立发布认证均未获准入**。29个wheel实际字节可核，不代表整个
安全/供应链或验证功能已通过；不提供Veronica来源/current或平台授权。

## 原输入、成熟方法与目标闭包

沿[CT229单一keyless候选](SIGSTORE_VERIFIER_COMPARISON.md)，固定sigstore4.5.1、
CPython3.13.16 traditional GIL及Darwin arm64。比较新pip/uv解析和复用原
resolved graph：原工具环境明确不含pip，执行新resolver另需供给核定；
[uv的通用锁说明](https://docs.astral.sh/uv/concepts/resolution/)也要求区分平台/
markers，不能把所有节点视为运行闭包。本片不新增resolver或自造PEP508/
版本引擎，采用原publisher图的有界目标投影及单叶替换，并人工核实际声明。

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

当前[CT231](../CT231_DNS_LEAF_REMEDIATION.md)将dnspython2.8.0替换为2.9.1，
原seed锁仍明确含2.8.0；表中单列override，未重写原锁或冒称publisher已
重新解析图。email-validator2.3.0实际METADATA要求dnspython>=2.0.0；
新wheel要求Python>=3.11，目标3.13.16满足。未启用任何DNS extras，新
Requires-Dist全部带extra条件，没有新增适用依赖；其余28项深比较保持。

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
声明范围满足不替代运行兼容/失败与隔离验证。原生替换路线需重核上层wheel
及ABI/声明闭包，本片不连带升级或删改那些依赖。

## 实际制品、许可与认证边界

实际29文件合计12823525 bytes，符合各自seed锁或显式leaf的PyPI URL/size/SHA
且未yank；1354个非目录RECORD成员已核（RECORD自身不含自hash）；旧28项
只按原字节未变复用此前结果，新叶用新实际制品核对，未冒称重跑所有采集。
ZIP路径、唯一成员、类型、解压边界/无startup hook、身份及Python要求已核；
标准库与Repository既有静态reader承担读取，不执行候选代码/构建hook。
cryptography的PyPI与METADATA Python约束顺序/空格不同，原三项约束均保留，
显式3.13.16满足；不是文本同字节，也不以任意归一化隐藏差异。

[许可库存](../../tools/sigstore_probe/THIRD_PARTY_LICENSES.md)核实际38个成员、
35份原文：25份在新页，10份按完整SHA引用已保留原文。保留MPL/ISC/Unlicense/
PSF、CC0、Apache/BSD/MIT及Requests NOTICE/libffi等具体文本；空元数据不当无许可。
四个原生wheel另有4个SBOM、188条组件声明，含构建/重复/本地来源；不证明
精确实际编入集合。Rust原source/额外通知与OpenSSL4.0.2及系统动态库仍有
独立义务，不能由wheel根LICENSE或旧cryptography50.0.2库存覆盖本片50.0.1。

[PyPI Integrity API](https://docs.pypi.org/api/integrity/)提供发布材料而非验证
结果。逐文件观察为13份200、9份404及7份传输不可用；状态与public publisher
声明保存在表中。200不等认证，404不证明恶意/无合法发布，其它失败不当
“无attestation”。没有验证任何attestation或从响应反选独立预期publisher，
全部29个独立发布认证仍未证；HTTPS/hash/Git blob不替代该边界。

## 安全来源与实际可达范围

[OSV查询语义](https://google.github.io/osv.dev/post-v1-querybatch/)只作版本匹配。
seed阶段查询29个PyPI版本，其中dnspython2.8.0命中
[原作者GHSA-45c3-73f7-pv4m](https://github.com/rthalley/dnspython/security/advisories/GHSA-45c3-73f7-pv4m)
（CVE-2026-114605）：不可信DNS wire消息可能令name解压耗尽CPU，<2.9.0
受影响、2.9.0起修复。当前仅新增2.9.1的单版本查询，PyPI/OSV返回空；
原28个未变版本保原时间快照，旧2.8.0结果不覆盖新叶，未合成联合当前
扫描。该已知受影响范围不再覆盖选定新版本，不等整个SDK安全或实际风险排除。

这条依赖来自pydantic[email]，不能凭用途意图从表中删掉。实际wheel中
pydantic的EmailStr调用使用check_deliverability=False；这只限定所读callee，
不证明整条Sigstore/native初始化或任意实际输入都不可达DNS解析。没有PoC、
调用图/运行证明或风险排除，不因一个分支未查询DNS而批准候选。

原生SBOM还查询158个唯一、未带来源qualifier的Cargo purl，6个返回ID经
原主源合为4个问题，不能当6个独立漏洞或实际调用结论：

| 声明所在wheel/版本 | 原问题与有限触发条件 | 原修复边界 |
|---|---|---|
| pydantic-core：lru0.16.3 | [RUSTSEC-2026-0253](https://rustsec.org/advisories/RUSTSEC-2026-0253.html)标unsound；pop在key Drop panic、unwind/catch后继续用cache时可留下悬空链表。不证明本wheel有该key或恢复路径 | >=0.18.2先detach再释放/Drop |
| pydantic-core：PyO3 0.28.3 | [RUSTSEC-2026-0176](https://rustsec.org/advisories/RUSTSEC-2026-0176.html)=GHSA-36hh-v3qg-5jq4；list/tuple迭代器nth/nth_back极端位置运算溢出/越界。RustSec影响>=0.24,<0.29；GHSA范围更宽，不能略去原差别 | >=0.29.0改检查加减及边界 |
| 同一PyO3声明 | [RUSTSEC-2026-0177](https://rustsec.org/advisories/RUSTSEC-2026-0177.html)=GHSA-chgr-c6px-7xpp；new_closure缺Sync约束，须真实创建/并发使用非Sync闭包。traditional GIL不能单独排除detach交错 | >=0.29.0补Sync，所核影响>=0.15,<0.29 |
| rfc3161-client：block-buffer0.12.0 | [owner GHSA-qwgh-2vcv-g2f7](https://github.com/RustCrypto/utils/security/advisories/GHSA-qwgh-2vcv-g2f7)；回调panic被捕获后继续用EagerBuffer/ReadBuffer可坏cursor。owner未证攻击者能否触发panic | >=0.12.1加ResetGuard；原影响>=0.11,<0.12.1 |

另外两个SBOM中的PyO3为0.29.0/0.29.2，不能外推0.28.3匹配。原tag源码/
修复只支持库级谓词，未绑定发布crate或实际机器码。10条带本地/VCS/generic身份的声明
未被改写成registry版本；OpenSSL等覆盖仍未完成。SBOM不等实际编入，也
不等运行路径，安全通过保持false，实际风险排除0。

## 验证边界、升级与剩余计划

正常静态场景是固定原图/目标、所有必需extras/边及精确wheel齐备，只支持
核候选清单；错误4.5.0输入、删email-validator/dnspython、换CPU/ABI/版本、
漏/坏hash/RECORD、未核marker或缺许可均停止对应正向结论。原生头/主包
无通告、空metadata或attestation仅存在都不能当通过。此处没有真实SDK
解析/验签/错误identity/时间/网络隔离测试，也没有新venv或Adapter。

采集曾有传输超时，保原失败并仅重试未完成项；TLS、预期字节、版本保持。
已有CPython1646文件/9链接与原归档逐一相同，隔离标准库使用；宿主及系统
curl/otool仅有界读取，无新工具安装。原Contract/TUF环境、锁和用途保持。

后继须先处置这份具体候选的剩余原生通告与许可/来源缺口，
选一个可验证的原生修复路径并建立独立计划；本次DNS单叶不能代表全闭包
安全，亦不直接改原lock或补丁native二进制。还须独立publisher预期/认证、
完整通知与必要运行前审查。未关闭前不安装或执行；原来源/current未知仍
不产生Veronica授权，原机器/C1/32CSV及上游输入保持。
