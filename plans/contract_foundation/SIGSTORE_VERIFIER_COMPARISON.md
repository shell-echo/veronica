# 二进制分析与较窄 blob 验证器的路线核定

当前只完成候选比较和sigstore-python 4.5.1的静态供给/输入前置。
**新旧工具执行均未获本片准入；Cosign实际二进制风险排除仍为0。**
分析器、验证器、原发布认证与Veronica来源/current是不同问题，不能相互代证。

## 成熟路线与选择

| 路线/所核版本 | 可以补的证据 | 限制与本次选择 |
|---|---|---|
| [govulncheck v1.9.0](https://github.com/golang/vuln/releases/tag/v1.9.0) | [固定说明](https://github.com/golang/vuln/blob/e672cbe8fbc8c76e28fcb6db0efd9ce354e0dac5/cmd/govulncheck/doc.go)区分源码调用分析与binary符号匹配；[binary入口](https://github.com/golang/vuln/blob/e672cbe8fbc8c76e28fcb6db0efd9ce354e0dac5/internal/scan/binary.go)提取原构建信息/模块/符号；[Mach-O分支](https://github.com/golang/vuln/blob/e672cbe8fbc8c76e28fcb6db0efd9ce354e0dac5/internal/buildinfo/additions_buildinfo.go)存在 | 无binary调用栈，符号缺失可退为全部模块，不能证明命令运行不可达；JSON/SARIF/OpenVEX模式exit0也可能有finding。[go.mod](https://github.com/golang/vuln/blob/e672cbe8fbc8c76e28fcb6db0efd9ce354e0dac5/go.mod)最低Go1.26、x/tools0.52.0，不能据此或Mach-O分支推本次Go1.27.3制品已解析兼容；工具/Go供给、数据库快照与隔离另需准入。本片不运行 |
| [Syft v1.56.0](https://github.com/anchore/syft/releases/tag/v1.56.0) | [Go binary cataloger](https://github.com/anchore/syft/blob/173055c39e9752f7b450ea404cd1801695277426/syft/pkg/cataloger/golang/parse_go_binary.go)从buildinfo形成模块/替换与可选符号信息，可补实际制品清单 | inventory/可选符号不是运行调用图或漏洞认证；原SBOM与actual binary仍须区分。新分析器自身供给/依赖与读取面仍需核，不因较新放行；本片仅比较 |
| 既有nm/otool、OSV模块匹配 | CT228已有实际制品格式/字面串；CT224已有声明版本通告线索，见[原报告](COSIGN_BLOB_SECURITY_APPLICABILITY.md) | 不重跑旧扫描；无串不等无代码，模块匹配不等可利用或实际不可达，不能据此批准Cosign |
| [sigstore-go v1.4.0](https://github.com/sigstore/sigstore-go/releases/tag/v1.4.0) | [固定README](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/README.md)给现代bundle、自定义root与验证API，省去Cosign容器/KMS签名功能 | 原项目称库stable；[示例CLI](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/examples/README.md)不承诺完整CLI稳定性。[go.mod](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/go.mod)仍需Go1.27及独立依赖审查；“无KMS signing”不等所有公钥验证均不支持。本片未审完整API/构建，不选择执行 |
| [sigstore-python v4.5.1](https://github.com/sigstore/sigstore-python/releases/tag/v4.5.1) | 有现成keyless Bundle/TrustedRoot/Identity/Verifier API；实际纯Python wheel可静态对回固定源，目标可复用既有CPython/TUF/crypto的部分已核供给 | 本片选它作**单一keyless后继核查候选**，不选为已准入替代品；完整新增依赖、认证和实际失败验证仍缺，不能按包大小推安全 |
| 自制Go metadata/调用图或Sigstore密码验证 | 可定制本地入口 | 未发现成熟方案不能满足的已明确功能缺口；不实现通用解析器/验证器，也不复制TUF、X509、Rekor或SCT机制 |

govulncheck版本依据[官方Go模块版本记录](https://proxy.golang.org/golang.org/x/vuln/@v/v1.9.0.info)，
固定v1.9.0/原hash与2026-10-11发行记录；GitHub releases/latest可只返回旧
v1.1.4，不能作完整版本清单。比较已按v1.9.0原源核定，未执行分析器。

选择理由是可用成熟API表达既有现代证书bundle/精确publisher预期，并能绕开
Cosign宽CLI的参数/环境/legacy选择面；不再追求用binary符号分析证明整个
Cosign安全。该缩小只针对未来所调用功能，尚未证明Python完整传递导入/
初始化/运行面更小。govulncheck仍可作为后续actual metadata路线，非必需递归
引入的前置工具。原[Cosign选择](COSIGN_VERIFIER_ADMISSION.md)未被本片撤销或批准。

## 实际 wheel 与原源码的关系

读取[原PyPI元数据](https://pypi.org/pypi/sigstore/4.5.1/json)及其精确文件：
[sigstore-4.5.1-py3-none-any.whl](https://files.pythonhosted.org/packages/e1/e7/23dc324a6a5f0c1d8da0dfd8f862b0e3ec88e0b1302fdffd34628cdd6bb2/sigstore-4.5.1-py3-none-any.whl)，
113,192 bytes，SHA256 `02e000197b34980f1d382741d6f83c2fecbcef7debf7304f36a5253f3c892cd9`。
隔离文件0400，仅标准库读取ZIP/JSON/hash/文本；未安装、import、编译或运行。
wheel声明py3-none-any，不代表全部依赖均无原生代码。

所有37个`sigstore/`非目录成员（30个Python文件、6个内嵌JSON及py.typed）
的原字节Git blob均匹配[固定原树](https://github.com/sigstore/sigstore-python/tree/ddc59cf5c30f361cff726e731bc7f6fd062dcc67)。
伴随LICENSE逐字节匹配同树[Apache-2.0原文](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/LICENSE)。
这是原文本对应关系；PyPI HTTPS/hash及Git blob不证明独立发布认证、构建
provenance或依赖许可总闭包，也不将wheel内嵌根自动选为可信输入。

实际METADATA与[固定pyproject](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/pyproject.toml)
均声明Python>=3.10。13条直接Requires-Dist如下；小于3.11的条件项在既有
3.13.16目标上不适用，其余12条**不是已解析/锁定的传递依赖清单**。

| 直接声明 | 范围 |
|---|---|
| cryptography / id / pydantic / pyjwt | >=47 / >=1.1.0 / >=2,<3 / >=2.1 |
| requests / rich / rfc8785 | 无版本界 / >=13,<16 / ~=0.1.2 |
| rfc3161-client | >=1.0.3,<1.1.0 |
| sigstore-models / sigstore-rekor-types | ==0.0.6 / ==0.0.18 |
| tuf / platformdirs | >=6,<8 / ~=4.2 |
| importlib-resources | ~=5.7，仅python_full_version<3.11 |

PyPI与METADATA有specifier顺序/marker引号等文本差异，未误记逐字节相同；
上述固定目标范围一致。未执行resolver。已有TUF7.0.1/cryptography50.0.2满足
这两条直接范围只说明可继续核查，不能覆盖其它依赖/原生wheel/许可/安全。
本次PyPI `vulnerabilities=[]`仅该主包元数据返回，不是完整OSV扫描或安全通过。

## 真实输入形态与固定源调用边界

原两份Cosign3.1.4 bundle大小/SHA与[原锁](COSIGN_VERIFIER_ADMISSION.md)一致；
均为v0.3 messageSignature、SHA2_256，声明摘要等于已锁实际99023586-byte
候选SHA。每份各1条hashedrekord/0.0.1，含promise、proof/checkpoint和1个
RFC3161 timestamp。这里仅标准JSON/base64/字节核对，未调用候选parser或
任何密码验证；不把字段存在视为合法签名、日志或时间证明。

| 原源/入口 | 已核行为、适用性和未关闭项 |
|---|---|
| [models.py Bundle._verify/from_json](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/models.py) | v0.3要求certificate，单一tlog entry及proof/checkpoint等。6699-byte证书bundle具有对应形态，真实解析/验签仍未执行；3889-byte KMS公钥bundle无certificate，按该源守卫应拒绝，不能当直接通用替代 |
| 同源TrustedRoot.from_file / ClientTrustConfig | public API可读显式本地trusted-root；CLI `--trust-config`读的是ClientTrustConfig，不能直接把已有trusted_root.json当同一格式。内含mediaType通过不是CA/key用途认证 |
| [verify/policy.py Identity](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/verify/policy.py) | SAN精确成员匹配；issuer参数可省略，未来必须传独立完整identity与issuer，不用UnsafeNoOp/空issuer。Cosign自身沿原独立Google identity/issuer，OpenBao沿其原GitHub预期，不能从待验SAN反选 |
| [verify/verifier.py Verifier/verify_artifact](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/verify/verifier.py) | 显式TrustedRoot构造后要求Fulcio材料/tlog；正常路径包含已签时间、时间点证书链/SCT/用途、Identity、inclusion/checkpoint/SET、artifact签名/摘要及entry-body一致性。声明digest可缺，未来仍须独立限定v0.3/messageSignature/SHA2_256/实际blob，不调用DSSE或任意预hash替代 |
| 同源时间要求 | 原bundle含非空RFC3161材料：缺TSA配置会拒绝，最多32个且拒重复；但不能通过TSA验签的可解码timestamp可被过滤，另有有效Rekor签名时间时仍可能满足阈值1。坏DER解析失败与“可解码但坏签名”不同。原6787-byte根静态有1个timestampAuthority，数量不证明时间戳可验证、key用途或有效期适合；均未实际验证 |
| [_cli.py](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/_cli.py) / [_internal/tuf.py](https://github.com/sigstore/sigstore-python/blob/ddc59cf5c30f361cff726e731bc7f6fd062dcc67/sigstore/_internal/tuf.py) | CLI注册签名/OIDC/DSSE等并导入相关模块；可接digest/多输入/自动旁文件。offline只限制TUF refresh，仍可建cache及填内嵌targets，之后用未验证cache；不是全进程断网/无写盘承诺。未显式本地trust时有TUF选择；detached路径需网络取log，不纳入候选用途 |

后继若继续此候选，选公开库API组合：显式本地`TrustedRoot.from_file`、
`Bundle.from_json`、完整`Identity`、`Verifier(trusted_root=...)`及
`verify_artifact`；不走CLI、production/staging/from_tuf或detached回取。
这只是选定调用面，不是本片已实施的Adapter、完整导入闭包或网络隔离证明。
[CT227根核验](TRUSTED_ROOT_TUF_VERIFICATION.md)仍仅各自时间点opaque目标字节；
不能据此声称其内含CA/CT/Rekor/TSA可信用途已认证或永久current。

## 验收边界与恢复条件

静态正常场景只支持继续核证书bundle API。当前没有运行，以下不是已通过
的反例：KMS不得混用；缺/坏certificate、错SAN/issuer、错blob/摘要、缺/错
proof/checkpoint、用作Rekor签名时间的SET不匹配、坏SCT、缺TSA配置、无任何受信时间、链在
所验证签名时间无效及无tlog根，须分别核原拒绝路径与实际失败。算法/格式/
固定文件绑定另由未来输入约束验收，不假称任意算法都由现成API自动拒绝。

原SDK的选择性时间语义必须单独验：v0.2+若有其它signed timestamp，promise
可缺；可解码但无效的TSA timestamp被过滤后，有有效Rekor时间仍可能继续。
不能把删SET或坏TSA笼统列为SDK必拒。未来若要求固定原材料完整、或任何
所附时间证明坏即整体失败，这是**额外输入/策略约束，尚未实施或验收**；
须先证明成熟公开API能表达所需语义，不调用私有方法或复制密码机制补洞。
不能满足必要策略时停止候选，不删材料/skip制造通过。陈旧cache、缺根、
非法输入/软链/长度、超时与清理也须实测；offline/主包无通告不开放准入。

下一个有限片应先完成这**一个**候选的目标平台完整wheel依赖解析/固定、
逐制品许可证/通知、安全及独立发布来源核定，保留当前包的精确输入/源预期。
未满足不安装/运行；满足后再另立最小API Adapter及执行前双审，验证实际
正例、上述必要反例和环境/文件/网络/时限/退出清理。若来源/兼容或维护代价
不合要求则停止该候选，比较其它成熟路线，不留两套冗余验证实现。
原Cosign/OpenBao准入false、八资产/根/signers与原机器/领域状态保持。
