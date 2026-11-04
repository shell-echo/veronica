# gh 发行身份声明与单一 PGI 根输入

固定gh2.103.3/macOS arm64 ZIP SHA256
`d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062`，
14,106,091 bytes。[既有供给/入口](GH_ATTESTATION_PREFLIGHT.md)继续有效，
不重取或重扫ZIP/native。本片新增候选外官方发行身份/PKI声明、实际
单摘要API索引及一个既有根的静态适用范围，**没有完成密码认证**。
所有目标安装/执行关闭，五项准入仍false。

## 候选外官方声明与两条认证路线

[固定CLI README](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/README.md)
在二进制验证说明中明确：自2.50.0生成provenance，采用Sigstore Public
Good PKI；给出repo `cli/cli`、OIDC issuer
`https://token.actions.githubusercontent.com`、精确SAN
`https://github.com/cli/cli/.github/workflows/deployment.yml@refs/heads/trunk`。
该例制品是2.62.0，不是本版验签回执；它支持预选发行策略，不能证明
2.103.3实际证书/签名已符合。自2.93.0 immutable release说明也不代验签。
候选外只描述与待验制品/其声明分离，不表示官方HTTPS来源自身已获
独立密码认证、当前控制或Veronica领域权威。

| 路线 | 本片核定与选择 |
|---|---|
| Apple Developer ID/公证 | [固定sign脚本](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/script/sign)取DEVELOPER_ID_CERT_IDENTIFIER；[原deployment](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/.github/workflows/deployment.yml)从vars.MAC_APP_SIGNING_IDENTITY供给。公开代码没有该值，不能据候选显示的VEKTX9H2N7反选预期；不查询私密变量或凭据 |
| PGI attestation | 沿官方README独立选择repo/issuer/SAN/PKI预期，再核实际bundle与独立根。成熟Cosign/gh/库应承担密码验证，工具准入仍有缺口；本片只推进其来源声明/输入边界 |
| 当前新gh验证自己/自制验证器 | 不采用；不能以未准入工具、自己的输出或自制密码机制填补来源信任 |

固定deployment的macOS job在production环境取签名配置并调用
script/release、script/sign；release job合并各平台artifact，再调用
`actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6`，subject-path为
`dist/gh_*`，条件production且非dry_run，随后创建release。签名/公证/
attestation是不同步骤；原源码不证明这些步骤在本版真实运行时的值、
成功或完整原builder链，未执行这些外部写入逻辑。

[固定actions/attest说明](https://github.com/actions/attest/blob/1e69f48acb82d1966a394da916b4c1698aa569d6/README.md)
区分public repo使用PGI与private/internal使用GitHub实例。它支持所选
PKI路线的公开机制说明，不是本次bundle实际issuer或签名链的证明。
不能把GitHub私有实例root与PGI root互换，也不把旧OpenSSL发行SAN
填入本CLI验证条件。CLI源码63837fb…与原bottle run ec2789…分别治理。

## 实际API只返回索引，未取得bundle

2026-11-04一次无认证、有界HTTPS读取
[固定ZIP摘要的官方API](https://api.github.com/repos/cli/cli/attestations/sha256:d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062?per_page=10)
返回200，原JSON1,075 bytes，SHA256
`70caa004d5dfd0d9c8d2ff977322bd3a1a48ad4796fcf972f395731eaaadbc19`。
连接器明确不支持该endpoint，改用系统curl首项-q、默认TLS、显式
PATH/LC_ALL、无认证/自动跳转、连接10秒/总30秒/2MiB上界，无第二请求。

| 返回索引 | 观察与停点 |
|---|---|
| 第一项 | repository_id212613049、initiator=github、bundle=null、对象路径末段60066569.json.sn |
| 第二项 | 同repository_id、initiator=user、bundle=null、对象路径末段60065904.json.sn |
| 两个bundle_url | 指向tmaproduction.blob.core.windows.net的临时读取定位；有查询授权与时限，非稳定制品身份或信任根。不在tracked文档/展示索引中保留查询串，未跟随、下载或解压 |

该响应只证明一次按已选摘要查询返回了上述索引，响应内没有subject/
证书/predicate/signature可核；不把查询参数、repo_id、发起类型或
临时地址当bundle字节、发行者认证、当前身份或授权。原响应按收到
字节0400保留，展示使用明确标注的脱敏派生索引，不冒充原响应。

[固定API client](https://github.com/cli/cli/blob/63837fb778d6a39f02be0ce76ff89f2bc8d74bdc/pkg/cmd/attestation/api/client.go)
支持bundle_url；有URL时走externalHttpClient.Get，再io.ReadAll、
snappy.Decode、protojson.Unmarshal与NewBundle。无URL才用inline bundle。
这说明成熟入口能处理该供给形态，不代表已证明整条HTTP/解码路径的
host、跳转、读取长度、展开量或时间隔离；本片未运行它。
`verify`的在线分支预置Initiator=user，client在每页中过滤该值；当前
两索引不能默认选第一项或把github/user两种声明合并作一次通过。
后继若获取单bundle，需先为精确对象/跨域来源/临时URL与压缩及展开上限
建立独立计划和只读供给约束；不可直接跟随API返回的任意URL。

## 单一既有PGI根的原字节与角色边界

根对象选择来自旧独立预期和[固定root-signing快照](https://github.com/sigstore/root-signing/blob/2a6060ba53ac854c8ef4062486a1c1d3ff9e3718/targets/trusted_root.json)，
未从本次API或新下载target自选。原JSON6,787 bytes、126行、SHA256
`6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66`，
与旧reference及实际CT227 target逐字节相同。mediaType为
`application/vnd.dev.sigstore.trustedroot+json;version=0.1`。

| 原JSON角色 | 原字段内容；不是密码/合法用途核定 |
|---|---|
| tlogs：2 | rekor.sigstore.dev与log2025-1.rekor.sigstore.dev；各有publicKey、logId、validFor声明 |
| ctlogs：2 | ctfe.sigstore.dev/test与/2022；test的validFor结束于2022-10-31，不能当本版签发仍有效的证明 |
| certificateAuthorities：2 | subject声明sigstore.dev/sigstore、Fulcio URI；旧条目validFor到2022-12-31，新条目自2022-04-13、未列end；原证书DER数组各1/2成员 |
| timestampAuthorities：1 | subject声明sigstore.dev/sigstore-tsa-selfsigned，自2025-07-04；原证书DER数组2成员 |

标准库只读取JSON/base64并锁原key/certificate DER字段摘要；没有解析
X.509、验根链/签名/用途/时点/SCT/透明日志或撤销。字段未列end不等
永久有效。原log2025-1的logId与其raw publicKey字节SHA256不同，二者
分别保留，不以自行算出的指纹替换协议标识，也不据差异判定根损坏。

[旧CT227结果](../../plans/contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)
只在2026-11-03T09:01:46.862654Z至09:01:50.843581Z，以显式root10
更新至16核单目标；其首次仪式链未证和内含角色未准入限制保持。本片
没有refresh TUF、没有用旧cache冒充本次当前观察；metadata未到expires
也不能证明服务在本次仍指向相同target或内含key没有新撤销。

原根是pretty JSON；CLI custom-root在每个完整LF行解析一个JSON对象，
不能把此126行原文件原样作为其JSONL输入。将来若生成单行+LF，必须
区分不可变原根、派生表示摘要和对象语义关系；该转换本身不认证根，
也不得把同issuer多根自动合并。本片不生成或准入可执行profile。
sigstore-go1.3.0对整对象/各role/key类型的实际接受、根内Issuer组织与
密码策略的对应仍须由已准入成熟库证明，不能拿JSON subject声明代替
证书Issuer字段。本片只证明输入来源/格式边界，不称已兼容或已信任。

## 当前结论与后继

共保存9个必要原文本/JSON对象68,696 bytes；连接器原内容大小/hash
锁其返回UTF8，不能冒称wire/运行环境隔离观测。有限交付关闭候选外
发行身份/PKI声明、单摘要索引可达形态与一个原根的静态输入边界。
实际bundle、密码发行认证/current、Apple团队独立预期、根内角色用途/
时间、完整依赖许可安全和CLI首运行隔离仍未闭，安装执行保持关闭。

下一步优先**单一initiator=user bundle的受限原供给**，先锁官方API/
固定CLI的下载形态、目标host/path、时限、大小/压缩/展开边界；source/
当前性或字节关联未证仍不能执行。成熟验证器和根语义准入另核，不以
索引成功填补原OpenSSL工具/JSON/artifact到bottle的完整builder缺口。
[压缩原件供给](GH_BUNDLE_SUPPLY.md)已取得既定user对象的13,613-byte
原数据，头部只声明13,987；未解码body或核subject/密码认证/current，
所有目标安装执行继续关闭，不把实际字节供给当bundle验证通过。
本页不提供Veronica source/current/授权，不提升C1/Contract/Application/
平台成熟度。
