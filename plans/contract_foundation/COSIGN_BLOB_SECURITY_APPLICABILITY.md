# Cosign 本地 blob 验证的安全适用性

当前已核四个声明组件、五条原通告的谓词，以及固定Cosign源码中的拟用入口/
父hook/现代分支；精确独立双审各0/0/0，有限交付已提交。**实际binary不可达排除数为0，安全与
执行准入仍未通过**。本页不是通用漏洞扫描结果、可执行启动指令或平台Gate。

## 精确对象与方法边界

对象保持Cosign v3.1.4 Darwin arm64，99,023,586 bytes，SHA256
`9f9b8cd557cf2e5b3df3373a00baa005a86b02391e3e06dd0ce37b3a1533d3a4`。
本次重核实际文件及0400模式，未赋执行位或运行。原SBOM的262条记录与
261版本查询是声明/模块线索，不是262个独立实际运行依赖或完整调用图。

读取[固定Cosign源码](https://github.com/sigstore/cosign/tree/0e48502cf5ef34e2e60bbd3617aa19945712f705)，
15个源文件/模块声明与该树的原Git blob相符；这里绑定源文本，不把GitHub
源码或发布标签自动绑定到实际机器码。另读SBOM所列go-containerregistry
v0.22.1、sigstore-go v1.3.0的相关公开源文件与五原主源。读取和分析均不
导入/编译/执行候选；没有重新跑OSV或宣称CT224快照是本次全量扫描。

比较OSV模块匹配、成熟govulncheck与人工来源核查：[govulncheck原说明](https://github.com/golang/vuln/blob/master/cmd/govulncheck/doc.go)
区分binary符号观察与需要源码的调用栈。它不是运行时可达性证明，若采用
还须另审工具供给；当前未运行Go shim或新增工具。本片选择有限源审，不
自制buildinfo/Go调用图/通用扫描器；也不把未安装govulncheck解释为漏洞排除。

## 已核入口与尚未实施的约束

以下均为固定源码事实和拟用条件；不是已经实施的安全隔离器。

| 层次 | 原来源与已核行为 | 本片结论/后继约束 |
|---|---|---|
| 入口/注册 | [main.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/main.go)先有AWS/Azure/GCP/Hashivault空白导入，随后cli.New().Execute；[commands.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/commands.go)构造全部子命令及crane auth-login | 不能只检查verify-blob叶函数；未完成全部传递init/构造器闭包及实际binary绑定，保持未知 |
| 父hook/环境 | [options/root.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/options/root.go)的BindViper先调用父hook，再自动绑定COSIGN环境；未显式改变的flag可被环境覆盖。root hook允许output-file写盘 | 将来须清空继承环境、限制额外选项/输出路径/凭据来源；当前尚无该launcher或环境证明 |
| 注册到Exec | [VerifyBlob](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/verify.go)要求一个位置参数，将Key/Cert/Bundle/TrustedRoot/Offline/IgnoreTlog/Identity等选项送入VerifyBlobCmd.Exec | private-infrastructure可令IgnoreTlog=true；不能接受其环境/flag注入，也不能把宽泛identity regexp替代独立精确identity/issuer |
| 模式/默认 | [options/verify.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/options/verify.go)的new-bundle-format默认true；offline默认false且已弃用，说明仍可能取服务key | offline不是全局断网保证；未来须明确本地bundle/root/输入与网络边界，不用skip/SCT/TLog关闭来制造通过 |
| 现代判定 | [verify_blob.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/verify/verify_blob.go)以NewBundleFormat且checkNewBundle成功决定现代分支；[helper](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/verify/verify_bundle.go)实际尝试LoadJSONFromPath | flag=true不等强制现代成功；格式失败可转入旧分支判定。须预检精确现代格式并拒绝fallback，不能只看配置意图 |
| 根/输入读取 | [common.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/verify/common.go)显式root走NewTrustedRootFromPath；省略可走TrustedRoot()。payloadBytes支持stdin及[LoadFileOrURL](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/pkg/blob/load.go)的HTTP(S)/env引用；读取失败还可能解释为digest输入 | 将来须固定已有regular本地文件、大小/hash，拒绝URL/env/stdin/digest替代及其它key/KMS/证书选择；当前没有实现这些调用边界 |
| 摘要/策略 | [signature_digest.go](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/cmd/cosign/cli/options/signature_digest.go)的signature-digest-algorithm默认空并返回0；它传给key/cert加载。现代分支将artifact交[VerifyNewBundle](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/pkg/cosign/verify_bundle.go)，按[verificationOptions](https://github.com/sigstore/cosign/blob/0e48502cf5ef34e2e60bbd3617aa19945712f705/pkg/cosign/verify.go)配置identity、SCT、TLog与时间策略 | 不能仅凭摘要flag称现代bundle已强制SHA-256；还须独立核artifact与bundle摘要/格式，保持identity及日志策略，不据传参片段证明整条验证成功 |
| 限时 | CLI建立context超时，但VerifyNewBundle不使用传入context，LoadFileOrURL的HTTP读取也未接该context且使用ReadAll | CLI timeout不是完整进程/输入上界；另需自有进程墙钟、文件长度、网络及清理证据，当前均未执行 |

sigstore-go v1.3.0的[LoadJSONFromPath](https://github.com/sigstore/sigstore-go/blob/v1.3.0/pkg/bundle/bundle.go)
在所读路径使用本地ReadFile/UnmarshalJSON，现代[Verifier](https://github.com/sigstore/sigstore-go/blob/v1.3.0/pkg/verify/signed_entity.go)
消费所配策略；这只限定已读callee，不是整个程序无网络、无PGP/HTML或无
初始化副作用的证明。当前也没有穷尽全部传递依赖/构造器/init，不能把
此表当完整源码调用图。真实publisher identity/issuer仍按[既有独立预期](COSIGN_VERIFIER_ADMISSION.md)
选择，不能从待验certificate SAN反选。

## 五条原通告与有限适用性

四份GoVulnDB原记录的published/modified为0001占位，不能充当有效发布时间、
发布有效性或漏洞不存在证据。chi owner页有2026-10-12发布记录。下表既不
把模块匹配直接写成此命令可利用，也不据源码片段/意图写成实际binary不可达。

| 原通告/原声明版本 | 已核原谓词及版本含义 | 拟用路径与尚未闭合的实际条件 |
|---|---|---|
| [GO-2026-6225](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6225.json)；ACR helper `82a0ddb27589` | [原helper](https://github.com/chrismellard/docker-credential-acr-env/blob/82a0ddb2758901b711d9d1614755b77e401598a1/pkg/credhelper/helper.go)的isACRRegistry未锚定，Get取得AAD token后把伪ACR主机交[exchange](https://github.com/chrismellard/docker-credential-acr-env/blob/82a0ddb2758901b711d9d1614755b77e401598a1/pkg/registry/registry.go)。原模块未列fixed；另一组织fork修复不等原版本修复 | 所审现代blob分支未发起registry解析；但[Keychain.Resolve](https://github.com/google/go-containerregistry/blob/v0.22.1/pkg/authn/keychain.go)可调helper.Get，默认keychain涉及HOME/Docker/Podman等来源。实际candidate可见相关字符串，registry输入/credential获取/请求链是否可达仍未知，不能排除 |
| [GHSA-j6qf-3m9c-vwj3](https://github.com/go-chi/chi/security/advisories/GHSA-j6qf-3m9c-vwj3)；chi/v5 `v5.3.2` | [ClientIPFromXFF](https://github.com/go-chi/chi/blob/v5.3.2/middleware/client_ip.go)未先验证RemoteAddr。触发需该middleware、非可信peer可直达origin、XFF及派生IP参与有影响决定；<=5.3.2，5.4.0修复 | 所审blob叶路径不注册该middleware或listener；但未穷尽全部init/构造器及实际candidate调用，不能把“不是服务端命令”当完整排除 |
| [GO-2026-5932](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-5932.json)；x/crypto `v0.58.0` | 警告针对openpgp及其子包族，非所有x/crypto函数。根模块range终点是[拆分提交](https://github.com/golang/crypto/commit/2f1f834330b2d36ab3db8bfb33aaa1ac16794588)，只新增openpgp/go.mod；旧版与该提交read.go的blob相同。独立openpgp模块仍无fixed，不能称代码修复 | 所审现代bundle/root/证书分支不是PGP接口；KMS/其它selector及传递init/binary绑定未闭，不能仅据原根模块版本终点或无字符串命中判已修复/不适用 |
| [GO-2026-6860](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6860.json)；x/net `v0.61.0` | [html.Parse族/addText/fosterParent](https://github.com/golang/net/blob/v0.61.0/html/parse.go)合并相邻短文本时重复复制，可二次复杂度；须不可信HTML到达解析器，0.62.0改为累计后一次成串 | 所审本地bundle读取为JSON/二进制blob，不主动把blob当HTML解析；未证明完整实际导入/初始化/动态输入闭包，不能排除 |
| [GO-2026-6866](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6866.json)；同一x/net版本 | [html.Render/childTextNodesAreLiteral](https://github.com/golang/net/blob/v0.61.0/html/render.go)未检查完整foreign namespace祖先转换；特定树被回渲染后再按HTML消费可改变含义；0.62.0补完整祖先检查 | 与HTML解析通告是不同谓词；所审blob分支不生成/消费此HTML树，但没有实际binary/环境排除证据，保持未知 |

OpenPGP关键关系另有直接核对：旧read.go与拆分后原字节相同，Git blob
`28905a90736c9fcf2a92fb5d34a91cc4e11a4bee`；[该提交](https://github.com/golang/crypto/commit/2f1f834330b2d36ab3db8bfb33aaa1ac16794588)
只加嵌套go.mod并明示不维护/不安全，不改实现。此观察不声称整个模块
所有历史代码相同，也不将版本数据库中的范围变化解释成漏洞实现修复。

## 实际candidate的静态覆盖

系统nm/otool只读均exit0，候选大小/hash/mode保持。原字节中可见ACR helper
包名、Get/isACRRegistry及go1.27.3字符串；未检出ClientIPFromXFF、openpgp或
所查html.Parse/Render字面串。**无字面串不等无代码，出现字面串也不等调用**。
没有解码完整Go buildinfo、建立实际binary的完整Go调用图、证明可复现构建
或执行任何候选路径。本次没有把源码声明/扫描器语义当实际制品安全证明。

## 边界场景与恢复要求

下列是原来源交叉核对结论，不是已运行攻击或工具端到端测试：

- 符合全部拟用本地现代参数：只支持继续核实际source/build/依赖与环境，不产安全approved。
- offline=true但省略本地root或blob为URL：源允许网络/根回取，拒绝“已离线”声明。
- 环境注入key/private-infrastructure/skip、额外输出路径：源可改分支/策略，未实施launcher不得排除。
- malformed现代bundle：仅flag=true不足，须拒绝格式fallback及stdin/env/digest等替代输入。
- 同一x/crypto根模块升级到range终点：嵌套openpgp风险仍需核，不能称实现已修复。
- 仅模块/SBOM匹配或strings未命中：不足以判可利用/不可达；保持未知。
- ACR Get+可用token+伪主机、chi origin+middleware、HTML解析/回渲染谓词成立：不能用blob用途意图覆盖它们。
- 原日期占位、缺源码/actual绑定或限时/清理证据：停止相应安全/执行结论，另立受控切片。

后继应先决定用成熟工具补实际source/build/符号证据还是重新比较更窄的成熟
验证器；任何新工具均需独立供给准入，不自制缺失的通用解析器。继续原候选
还须完整许可/通知、足够的发布信任和实际受控输入/初始化/网络/时限/失败
清理验证。本片不提供可运行的Cosign launcher或空probe，不关闭任何执行门。
原八资产/两目标各自时间点TUF结果/预期signer保持，旧50+50/4按两树各33
输入未变复用；没有新跑suite/TUF/Cosign/OpenBao/KV诊断，真实原source/current
仍未知，不产生Veronica授权。
