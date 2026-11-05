# Cosign 单一验证器：版本选择与执行阻断

[CT229路线比较](SIGSTORE_VERIFIER_COMPARISON.md)另选sigstore-python4.5.1作单一
keyless静态核查候选，已核实际wheel/原源及输入边界，尚未安装或执行；其
certificate-only路径不能直接替代KMS公钥bundle。本页Cosign选择未被撤销，
新旧候选均未因比较获准入，不将binary符号或更小依赖面推为运行安全。
CT229有限静态交付已提交，一轮修复核正版本输入及可选签名时间回退，精确
实质双审各0/0/0；实际密码验证、完整依赖/发布认证和隔离仍缺。

[CT228有限安全适用性](COSIGN_BLOB_SECURITY_APPLICABILITY.md)已核五通告原谓词与
固定blob入口/父hook/环境/格式分支、源读取和限时边界。实际candidate调用/
传递init和运行约束未证，实际排除0；安全与执行保持未准入。OpenPGP根模块
range终点仅是包拆分，不能称实现已修复；下方CT224扫描计数不作本次新扫描。

[CT227](TRUSTED_ROOT_TUF_VERIFICATION.md)已于2026-11-03实际核trusted_root.json
的TUF/独立6787-byte快照绑定；它仅验证opaque软件目标，不认证内含CA/日志
key用途或取代许可/安全/完整发布验证前置，Cosign执行仍0。

[CT226的单目标TUF核定](TUF_ARTIFACT_KEY_VERIFICATION.md)已于2026-11-03在
显式root10下实际更新到root16并验证artifact.pub与独立177-byte预期相同。
CT226只补软件key的时间点来源链，CT227另补trusted_root.json目标字节；
内含key用途/撤销、TLog/SCT/keyless及Cosign许可/安全/完整发布信任仍未闭，
执行0的结论保持。

[CT224](../CT224_COSIGN_VERIFIER_ADMISSION.md)选定**Cosign v3.1.4 Darwin arm64**为
下一准入候选，替代先前候选v3.1.3；状态为**selected-not-admitted**。版本选择
完成，执行准入尚未完成，按停止条件不运行候选。原v3.1.3安装不改、不删除。
CT224阶段没有取得3.1.4二进制；[CT225实际文件核查](COSIGN_BINARY_BINDING.md)
已补隔离采集/hash和既选key下文件验签正/篡改负例，尚未执行help/version
或其它候选命令，OpenBao/native也未运行。下方许可/安全仍保CT224快照范围。

## 版本比较及精确制品

| 项目 | 原候选v3.1.3 | 新候选v3.1.4 |
|---|---|---|
| [官方发布](https://github.com/sigstore/cosign/releases/tag/v3.1.3) / [新发布](https://github.com/sigstore/cosign/releases/tag/v3.1.4) | 2026-08-06；修复旧bundle公钥替换绕过 | 2026-10-20；更新构建Go，修复无hash bundle panic/非默认摘要等 |
| SBOM package条目 | 260 | 262（含主程序/stdlib/二进制条目，不称262个独立第三方依赖） |
| SBOM声明构建版本 | Go1.26.4 | Go1.27.3 |
| sigstore-go / go-jose/v4 | 1.2.2 / 4.1.4 | 1.3.0 / 4.1.6 |
| LicenseRef / 使用它们的模块 | 24 / 15 | 25 / 16 |
| 执行准入 | 未准入 | 未准入 |

选择依据为原发布说明的修复和明确的新组件版本，不以“更新”推无漏洞。
[GHSA-fx35-mq7g-6g98](https://github.com/sigstore/cosign/security/advisories/GHSA-fx35-mq7g-6g98)
只说明旧格式绕过已在3.1.3修复，不能据此担保全部3.1.4功能。
GPG需新增工具/许可/信任准入，自制crypto/TUF不采用；成熟Cosign已提供目标
blob机制，当前未发现需要复制通用验证实现的功能缺口。

原tag为annotated tag，API解析到源码快照
`0e48502cf5ef34e2e60bbd3617aa19945712f705`；GitHub的verified字段不是本地验签。
[同tag主LICENSE](https://raw.githubusercontent.com/sigstore/cosign/v3.1.4/LICENSE)为
Apache-2.0，与[固定源码LICENSE](https://raw.githubusercontent.com/sigstore/cosign/0e48502cf5ef34e2e60bbd3617aa19945712f705/LICENSE)
逐字节相同，不能代全部组件/通知闭包。新候选4个固定制品如下，完整URL也在
[采集表](../../tools/bao_probe/artifacts.lock.json)，全部executable_admitted=false。

| 文件 | bytes | SHA-256 | 当前采集 |
|---|---:|---|---|
| [cosign-darwin-arm64](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64) | 99023586 | `9f9b8cd557cf2e5b3df3373a00baa005a86b02391e3e06dd0ce37b3a1533d3a4` | CT225已隔离取得并核实际字节，未准入 |
| [cosign-darwin-arm64-kms.sigstore.json](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64-kms.sigstore.json) | 3889 | `9d3eb91d2cb1b3d08ea6f7c18a4c7e16dfbf71860f50030b6cee1136da797fbe` | 是，实际大小/SHA匹配 |
| [cosign-darwin-arm64.sigstore.json](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64.sigstore.json) | 6699 | `aa0370256b42e2a510d98cc48a66f2bdb801885c4a0f0079d612803dd9427dc4` | 是，实际大小/SHA匹配 |
| [cosign-darwin-arm64_3.1.4_darwin_arm64.sbom.json](https://github.com/sigstore/cosign/releases/download/v3.1.4/cosign-darwin-arm64_3.1.4_darwin_arm64.sbom.json) | 449199 | `2a2a0919be64cb2e07e4d9ccebe27b24802bea027437626e0465e8982d464261` | 是，实际大小/SHA匹配 |

原v3.1.3实体的139,618,946 bytes及原hash/KMS局部验签只保[原审计](OPENBAO_TOOLING_ADMISSION.md)
范围，不作为99,023,586-byte新候选的字节证据。新SBOM内二进制摘要与发布声明
相同；实际取得及hash另由CT225实物核查证明，不能仅凭SBOM的同值声明。

## 许可来源分类：25项不是25个“未知独立许可证”

25个extractedText均为NOASSERTION，16个package的licenseConcluded表达式引用
它们；不能自动丢弃这些项或把NOASSERTION当无许可。只读调查逐项读取原版本
seeAlso对应文件及所属模块根许可；主会话另抽查Azure/randfill/PSF/TUF测试许可/
alibaba/Go根文本。以下前8位在本SBOM内唯一，完整ID和原定位器保留在实际
SBOM中；原Go代理ZIP片段不等于已读取ZIP，本片未下载这些源ZIP或证明其字节。

| LicenseRef唯一前缀 | 原模块/实际读取源 | 分类与仍需保留的范围 |
|---|---|---|
| `04e4a15b` | [go-openapi/spec v1.0.1](https://github.com/go-openapi/spec/blob/v1.0.1/license_test.go) | Apache标头；许可证API测试对象 |
| `188cc0c8` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/license_templates.go) | Apache标头；模板API |
| `599d2ea0` | [go-github/v88 v88.0.0](https://github.com/google/go-github/blob/v88.0.0/github/licenses.go) | BSD根许可标头；API客户端 |
| `69b2d8ca` | [randfill v1.0.0](https://github.com/kubernetes-sigs/randfill/blob/v1.0.0/NOTICE) | 捐赠/第三方贡献者与CLA说明；须保留来源边界，不据缺CLA判无许可 |
| `6b7630a5` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/testing/license_templates_mock.go) | 生成测试mock；无文件标头，未见另立许可 |
| `779a8565` | [go-openapi/spec v1.0.1](https://github.com/go-openapi/spec/blob/v1.0.1/license.go) | Apache标头；API类型定义 |
| `86ce5e2b` | [go-tuf/v2 v2.4.2](https://github.com/theupdateframework/go-tuf/blob/v2.4.2/NOTICE) | Apache版权/归属通知 |
| `99b8cc6b` | [kube-openapi 43fb72c5454a](https://github.com/kubernetes/kube-openapi/blob/43fb72c5454a/pkg/validation/spec/license_test.go) | Apache标头；测试文件 |
| `9b53bf46` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/license.go) | Apache标头；许可证API |
| `a3b549bc` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/testing/license_mock.go) | 生成测试mock；无文件标头，未见另立许可 |
| `a6e83017` | [aws-sdk-go-v2 v1.47.3](https://github.com/aws/aws-sdk-go-v2/blob/v1.47.3/NOTICE.txt) | AWS/Stripe归属；不是完整许可条件 |
| `a881eb72` | [rekor-tiles/v2 v2.3.0](https://github.com/sigstore/rekor-tiles/blob/v2.3.0/.github/workflows/license_check.yml) | Apache标头/CI流程，不证明依赖闭包 |
| `a8c869fb` | [docker/cli v29.7.2](https://github.com/docker/cli/blob/v29.7.2/NOTICE) | Docker归属和creack/pty MIT通知；实际包含未证 |
| `ae295456` | [Azure SDK v68.0.0](https://github.com/Azure/azure-sdk-for-go/blob/v68.0.0/NOTICE.txt) | 第三方许可差异/LGPL调试保留条款；不证明含LGPL组件 |
| `af99833f` | [json-canonicalization 19d51d7fe467](https://github.com/cyberphone/json-canonicalization/blob/19d51d7fe467/python3/src/org/webpki/json/LICENSE.PSF) | Python子目录PSF v2文本；Go制品适用性未证 |
| `b3196843` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/license_templates_test.go) | 无文件标头；模拟API数据 |
| `c2382787` | [grpc-gateway/v2 v2.30.0](https://github.com/grpc-ecosystem/grpc-gateway/blob/v2.30.0/protoc-gen-openapiv3/internal/genopenapi/testdata/license_missing_name.prototext) | 负面测试夹具API字段，不是模块许可授予 |
| `cc25584f` | [GitLab client-go/v3 v3.13.0](https://gitlab.com/gitlab-org/api/client-go/-/raw/v3.13.0/license_test.go) | 无文件标头；API测试对象 |
| `cd657211` | [go-tuf v0.7.0](https://github.com/theupdateframework/go-tuf/blob/v0.7.0/client/python_interop/testdata/LICENSE.txt) | 测试数据包含TUF MIT类/Thandy BSD类条款；制品适用性未证 |
| `d4290ed6` | [smithy-go v1.28.5](https://github.com/aws/smithy-go/blob/v1.28.5/NOTICE) | Amazon归属 |
| `d64678da` | [OPA v1.20.2](https://github.com/open-policy-agent/opa/blob/v1.20.2/internal/providers/aws/NOTICE.txt) | 内部AWS provider的AWS/Stripe归属 |
| `d90552fb` | [go-github/v88 v88.0.0](https://github.com/google/go-github/blob/v88.0.0/github/licenses_test.go) | BSD标头；API测试 |
| `dccd26c6` | [go-oidc/v3 v3.21.0](https://github.com/coreos/go-oidc/blob/v3.21.0/NOTICE) | CoreOS归属 |
| `e5ca5674` | [go-github/v88 v88.0.0](https://github.com/google/go-github/blob/v88.0.0/test/integration/licences_test.go) | BSD标头；集成测试 |
| `f19d6aac` | [aws-sdk-go-v2 v1.47.3](https://github.com/aws/aws-sdk-go-v2/blob/v1.47.3/.github/workflows/license-check.yml) | CI检查流程，不是许可授予 |

根声明中，Azure为MIT，go-github/旧go-tuf/grpc-gateway为BSD-3-Clause，其余表内
模块为Apache-2.0；这些一般声明不抹去第三方NOTICE或逐文件例外。PSF文本位于
Python子目录不证明编入Go二进制，测试文件名也不单独证明其内容不会通过
生成/嵌入进入制品。Azure提及LGPL不证明实际含LGPL；randfill的CLA说明不证明
无许可。须保持各原事实与实际适用性，不能由扫描推断换成整个二进制许可。

`alibabacloud-go/cr-20160607@v1.0.1`仍为双NOASSERTION；[原README](https://raw.githubusercontent.com/alibabacloud-go/cr-20160607/v1.0.1/README.md)
声明Apache-2.0并链接正文，是版本许可线索，不称该tag内有LICENSE文件。
[Go1.27.3根LICENSE](https://github.com/golang/go/blob/go1.27.3/LICENSE)为Go Authors
BSD风格正文，也不覆盖逐文件例外。SBOM各package的filesAnalyzed=false，只有
一个二进制file记录；25项来源分类不单独证明实际制品组成、版权/通知适用及
交付符合。其余package完整许可审查亦未完成，执行前许可条件未闭。

## 精确版本安全线索与未证适用性

对本新SBOM的261个不同组件/版本查询公开OSV，排除二进制hash条目；没有
UNKNOWN查询。返回4个组件版本、5个通告ID。没有命中也不证明安全，不把本次
与旧两制品联合489查询快照混成同一个统计或覆盖范围。

| 本次匹配组件 | 原通告线索 | 原主源所述范围与本片限制 |
|---|---|---|
| docker-credential-acr-env `82a0ddb27589` | [GO-2026-6225](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6225.json) | ACR registry识别/凭据发送；未证该计划中的blob命令调用适用性 |
| go-chi/chi/v5 `v5.3.2` | [GHSA-j6qf-3m9c-vwj3](https://github.com/go-chi/chi/security/advisories/GHSA-j6qf-3m9c-vwj3) | ClientIPFromXFF服务端代理头；主源列<=5.3.2、修复5.4.0，未判该未运行命令可利用 |
| x/crypto `v0.58.0` | [GO-2026-5932](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-5932.json) | openpgp子包；原range终点为包拆分，非OpenPGP实现修复；实际包族调用未证 |
| x/net `v0.61.0` | [GO-2026-6860](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6860.json)、[GO-2026-6866](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6866.json) | HTML解析/渲染；主源列0.62.0修复，实际调用链未判 |

四份Go主源published/modified为0001-01-01占位，不能据此判当前发布时间或
发布有效性。正文/范围与原报告/修复仍需联合核定；chi主源给出2026-10-12的
发布说明。计划的窄用途并无意使用registry/HTML/PGP/HTTP服务端，但这里没有
完成实际制品调用链/隔离验证，不凭意图宣称这些线索已排除。安全准入未通过。

## 发布信任：实际文件补证与仍未闭合的完整链

本次两份bundle为现代v0.3格式。KMS bundle的SHA2_256摘要等于已锁发布
声明。用系统OpenSSL pkeyutl、原独立预选的官方Sigstore公开artifact key，
对该32字节声明摘要验签成功；改错摘要负例失败。未实现密码算法，也未从
bundle自选根。首审发现旧采集记录将本地追加一个LF后的178-byte文件
（SHA-256前缀f4cea466）误锁为固定官方原字节。本片重新取得同一固定来源的
177-byte原文件，SHA-256为`59ebf97a9850aecec4bc39c1f5c1dc46e6490a6b5fd2a6cacdcac0c3a6fc4cbf`，
修正采集表并用原字节重做正/错摘要负例，两者仍分别通过/拒绝。旧派生文件
及结果保留用于审查，不冒称旧记录准确；PEM公钥内容相同，独立预选来源未变。
trusted_root.json的原字节锁及其它公开根保持，不能据换行纠正声称TUF验证。

该CT224正/负例只证明签名与所选key和声明摘要的关系；CT225另补实际文件
hash/签名正负例。CT226已补该key的时间点TUF核验，CT227补另一目标字节；全域撤销和透明
日志/SCT/keyless仍未验，不能称
完整发布信任或工具已准入。[官方安装流程](https://docs.sigstore.dev/cosign/system_config/installation/)
先用成熟TUF客户端取得artifact key、OpenSSL验实际文件，再用已验证Cosign
核bundle/log inclusion；不能由一个HTTPS根快照代替这些步骤。

Cosign自身keyless发布预期依据同页独立选择：identity为
`keyless@projectsigstore.iam.gserviceaccount.com`、issuer为`https://accounts.google.com`，
不是读取待验SAN反选。它与原OpenBao的GitHub Actions issuer/identity不同，
不修改原OpenBao expected signer。两者实际keyless验证本片均未执行。

[3.1.4 verify_blob源码](https://github.com/sigstore/cosign/blob/v3.1.4/cmd/cosign/cli/verify/verify_blob.go)
及[共同配置](https://github.com/sigstore/cosign/blob/v3.1.4/cmd/cosign/cli/verify/common.go)
支持显式本地trusted-root；[官方配置说明](https://docs.sigstore.dev/cosign/system_config/custom_components/)
允许独立分发的root文件。该模式不自动认证root原始来源，不等TUF协议验证，
也没有实测HOME/缓存/网络隔离。不得沿用旧sigstore-go版本内部实现假定。

## 执行停止与恢复

CT224完成版本比较、固定3个实际元数据、25原许可引用分类、261版本查询及
主源线索/声明摘要KMS正负核查。CT225仅补实际候选的隔离字节/hash/签名正负
例，**执行准入仍未完成**。不进入执行附录或写空probe，不运行Cosign/
OpenBao/Go/Syft/server，无token/委任或真实源请求。

恢复须先核实际候选来源/组成与原通知/许可条件、完成上述5通告的窄用途
适用性/限制判定，并选择可证明的成熟发布根引导/验证路径；原key快照不能
自行升级成已验证TUF根。若需要新工具或改变输入/Scope，先更新独立计划并
完成相应供应链/失败验证与执行前双审。之后另核实际blob的签名/identity/
TLog/SCT、隔离/失败清理，才可消费验证结果。没有靠ignore/skip选项降验证。

软件候选/发布信任、原组织source/current和Veronica成熟度分别管理。OpenBao
其它实际制品/notice/安全前置和真实commissioning缺口保持，未知不授权。
