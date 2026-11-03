# OpenBao 本地替换模块：声明来源与未证归属

[CT222](../CT222_OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)仅核定固定工具的原声明。
**4个UNKNOWN均已映射到v2.7.2原根配置声明的本地源码位置；实际归档中的
replacement内容/构建来源仍未认证，原SBOM的UNKNOWN不改写成已知版本。**
[工具准入](OPENBAO_TOOLING_ADMISSION.md)和[原生诊断](OPENBAO_KV_DIAGNOSTIC.md)
继续blocked/未执行。本文不定义Veronica来源事实、机器锁、Gate或授权。

## 精确输入与证明范围

对象是Darwin arm64的`openbao_2.7.2_darwin_arm64.tar.gz.sbom.json`，实际大小
469,190 bytes、SHA-256为`444dfcfd06985085a86b2f280347a22faa6e440d2cd1bfc2cb521386f9a6d06b`，
[官方发布入口](https://github.com/openbao/openbao/releases/tag/v2.7.2)。SPDX 2.3
自报Syft 1.51.1生成；4条均为`versionInfo: UNKNOWN`、`filesAnalyzed: false`、
`sourceInfo: acquired package info from go module information: bao`，并有共同
`evident-by`关系指向`SPDXRef-File-bao-b5598af470433531`。这仍是尚未完成
发布信任验证的SBOM声明，不是本次重新扫描或已验证实际二进制。

[原tag引用](https://api.github.com/repos/openbao/openbao/git/ref/tags/v2.7.2)解析到
源码快照`9e0a0d3c3504a0a00b45e61355afac5e35c78379`。下列5个go.mod固定快照内容
与先读tag内容逐字节一致；stub源码/根LICENSE按同快照读取。外部源码快照
是工具provenance锁定，不是Veronica仓库提交链或领域authority。所有输入
只读隔离；没有导入源码、执行Go/Syft、编译、下载/提取归档或执行OpenBao。
HTTPS/固定摘要/tag一致不能证明发布二进制就用这些字节构建；构建工作树、
外部GOWORK/go.work、GOFLAGS/-modfile、vendor/生成物及发布链尚未核定。

## 根require与local replacement逐项映射

根[go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/go.mod)同时声明下表的require和未限定版本的本地
replace；目标go.mod首行与对应完整module路径一致。require栏只记录原
声明，不是本地内容的版本，更不作为替换后的OSV查询版本。

| SBOM完整module路径（版本均UNKNOWN） | 根require声明 | 根replace目标 | 原目标module声明 |
|---|---|---|---|
| `github.com/boltdb/bolt` | `v1.3.1` | `./internal/helper/stubbolt` | [internal/helper/stubbolt/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/internal/helper/stubbolt/go.mod)：`github.com/boltdb/bolt` |
| `github.com/openbao/openbao/api/auth/kubernetes/v2` | `v2.0.1` | `./api/auth/kubernetes` | [api/auth/kubernetes/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/api/auth/kubernetes/go.mod)：`github.com/openbao/openbao/api/auth/kubernetes/v2` |
| `github.com/openbao/openbao/api/v2` | `v2.7.0` | `./api` | [api/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/api/go.mod)：`github.com/openbao/openbao/api/v2` |
| `github.com/openbao/openbao/sdk/v2` | `v2.6.2` | `./sdk` | [sdk/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/sdk/go.mod)：`github.com/openbao/openbao/sdk/v2` |

四条原SPDXID保持完整，便于对回原SBOM；不生成新的平台identity：

- `github.com/boltdb/bolt`：`SPDXRef-Package-go-module-github.com-boltdb-bolt-63e30cf9e61c46d4`。
- `github.com/openbao/openbao/api/auth/kubernetes/v2`：`SPDXRef-Package-go-module-github.com-openbao-openbao-api-auth-kubernetes-v2-809bb0e33bc4ee83`。
- `github.com/openbao/openbao/api/v2`：`SPDXRef-Package-go-module-github.com-openbao-openbao-api-v2-8c9316c4715fb8f8`。
- `github.com/openbao/openbao/sdk/v2`：`SPDXRef-Package-go-module-github.com-openbao-openbao-sdk-v2-e0c4d25bdc2dba2d`。

[Go Modules replace规范](https://go.dev/ref/mod#go-mod-file-replace)规定local
replacement使用本地module内容，右侧不填版本，目标须有匹配module声明；
replace本身不把模块加入图，仍需require。以根为唯一main module时，依赖
子模块内的replace不生效；多main workspace的规则另适用。`api/auth/kubernetes`
自己的`api/v2 v2.1.0`和`../../`、sdk的`../api`不能反向覆盖本根声明。
[workspace规范](https://go.dev/ref/mod#workspaces)允许外部工作区/配置影响选择；
原tag根目录只见go.mod/go.sum而无go.work，不代表发布环境没有外部workspace。
因此这里报告原根图的声明关系，不声称已重建实际build list或可重现构建。

## 许可证推断与原声明差异

SBOM对bolt条目推断`MIT`，另三条推断`MPL-2.0`，但这四条的
`licenseDeclared`均为`NOASSERTION`。同名module和上游require不够决定本地
替换代码的许可或安全适用性。

特别是[stubbolt.go](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/internal/helper/stubbolt/stubbolt.go)
明确标注`SPDX-License-Identifier: MPL-2.0`和OpenBao版权。其注释称它替代
raft-boltdb迁移旧bolt功能，且OpenBao不使用该迁移；这只是原源码解释，
**不是本次实际调用可达性分析或安全豁免**。不能把SBOM的MIT结论或上游
bolt v1.3.1许可直接赋给该替换文件，也不能据注释排除所有bolt通告。

[根LICENSE](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/LICENSE)为MPL-2.0，是其余OpenBao
本地子模块的许可线索；没有完成这些目录逐文件例外/再分发义务核查，不能
宣称全部许可闭包已核。原SBOM保持不变，这里单独记录推断与源声明差异及
需复核的归属，不覆盖发布者原记录或自动给制品发新license结论。
`reedsolomon@v1.0.0`许可证未知、其它LicenseRef和全部安全候选仍未关闭。

## 固定源码读取结果

以下是本次实际读到的7份公开输入大小/SHA-256；无需Git object database或
私有scratch才能理解这些来源。摘要只固定读取字节，不能认证实际制品来源。

| 原文件 | bytes | SHA-256 |
|---|---:|---|
| [go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/go.mod) | 16740 | `0772108dc0425cf85c3d381af93c98c0b4e8098650ba137d142bb60b4a4d5ecb` |
| [api/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/api/go.mod) | 1561 | `485c89174a13cc617b8ba78c692304b590417d9fa72986d82e6f1e77794c74e9` |
| [api/auth/kubernetes/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/api/auth/kubernetes/go.mod) | 1031 | `186881ec3092a68f5b0a16fd5cb249504ad3619f6f231dd056e4fa354f7d7afe` |
| [sdk/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/sdk/go.mod) | 4857 | `8c4dae238654e0e52c35f6ba528cf0a04a0eeff0d4a6ab66ad97abf5732ddf73` |
| [internal/helper/stubbolt/go.mod](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/internal/helper/stubbolt/go.mod) | 41 | `499d18c33116c7dc7eef3826284345521d42bd38435a7c7d331e94fa3c8d1aa2` |
| [internal/helper/stubbolt/stubbolt.go](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/internal/helper/stubbolt/stubbolt.go) | 1075 | `131d32c4b23d36ad69a96b0f93086344ae33c4f24b4a5473d3ed1e62f2e19e3e` |
| [LICENSE](https://raw.githubusercontent.com/openbao/openbao/9e0a0d3c3504a0a00b45e61355afac5e35c78379/LICENSE) | 15958 | `d6b1a865f1c8c697d343bd4e0ce61025f91898486a1f00d727f32e8644af77d3` |

## 安全查询与后继消费

CT221原489查询/485有效版本/13匹配只保持原快照和适用范围；四个UNKNOWN
仍不作semver结论，不用根require四版本回填并重扫，也不把本地目录或发布
v2.7.2自动改装成各独立module版本。尤其SDK UNKNOWN的原命中不是当前实际
SDK漏洞成立证据；本次没有重新查询OSV、关闭通告或认定不可利用。

后继先以已准入工具和合法信任链核实际归档/二进制构建信息、所用源与
replacement内容及环境；再按这些实际内容核逐文件许可和各通告的主源、
补丁/符号/调用可达性。若无法把声明绑定到制品，保持未证，不能以source
路径/文件名/hash给运行准入。四个原声明已从“来源待定位”收敛为上述固定
目标，余下“实际制品归属”和“安全/许可接受”分别开放。

[原工具审计](OPENBAO_TOOLING_ADMISSION.md)的其它许可、安全与TUF/TLog/SCT/
identity前置保持；本片没有执行Cosign/OpenBao/Go/Syft/server，没有产生token
或委任，真实组织的designation/material/current仍缺，不产生授权或成熟度提升。
