# OpenBao 候选工具准入：阻断审计

[CT221 计划](../CT221_OPENBAO_TOOLING_AND_KV_DIAGNOSTIC.md)的实际结论为
**blocked / tooling-execution-preconditions**。截至2026-11-02，许可证、安全
候选与发布信任链未闭，Cosign/OpenBao均未准入或执行，原生诊断未启动。
本报告和[候选采集表](../../tools/bao_probe/artifacts.lock.json)只管理Repository
工具核查，不是Application依赖锁、平台Gate或真实source认证。

## 已核事实及证明范围

候选固定为OpenBao **v2.7.2**、已有Cosign **v3.1.3**，均Darwin arm64，不选
SDK。版本/8份制品URL/大小/SHA及两份公开根快照在采集表中完整列出。
[OpenBao发布API](https://api.github.com/repos/openbao/openbao/releases/tags/v2.7.2)
与[Cosign发布API](https://api.github.com/repos/sigstore/cosign/releases/tags/v3.1.3)
是声明入口；发布摘要不代替实际下载或签名验证。

| 对象 | 本次实际检查 | 未完成的部分 |
|---|---|---|
| 已安装Cosign实体 | 只读普通文件，139,618,946 bytes，实际SHA-256为`5cf948c2f4dfe59687bdd0b8523709067383e03982cc543475c8a7dc70e92a76`，匹配发布声明及KMS bundle消息摘要 | 未执行/复制/升级或改mise配置 |
| 6份公开元数据 | 两个Cosign bundle、两个SBOM及OpenBao归档/SBOM bundle均已下载到自有隔离目录；实际大小/SHA匹配表中值 | 元数据字节一致不证明其所有声明成立 |
| Cosign KMS签名 | 系统OpenSSL在预选官方公开key下实际验签成功；翻转签名一字节的负例非零退出 | 未验TLog、SCT、keyless certificate/identity或完整发布链 |
| OpenBao归档 | 固定发布声明74,010,244 bytes，SHA-256为`2b4fc131910f4b075b2e1c9a9de67c461489491a8f03fbdc73387294d67d9547` | 未下载、提取、验签或执行；SBOM中bao文件摘要也只是发布声明 |

实际签名检查复用系统`/usr/bin/openssl dgst -sha256 -verify`，只解析bundle、
解码签名字节并比较摘要，不自制crypto/TUF。Cosign的预存安装不等于本任务
准入；没有为查看help/version而运行它。公开元数据在隔离目录作静态读取，
没有导入其中代码，也没有启动provider、容器或server。

## 发布信任选择与未闭边界

公开根来自官方Sigstore root-signing仓库：先独立读取官方源，再比较固定
源码快照的相同字节。采集表固定`artifact.pub`（178 bytes）和
`trusted_root.json`（6,787 bytes）的各自HTTPS URL/SHA。这里固定的是外部
工具源码快照，并非Veronica的Git历史或领域输入。它们并非从待验bundle
提取后自选的根，但**没有执行TUF协议**：阈值签名、根轮换、元数据有效期、
新鲜度、当前target及撤销均未证明，HTTPS和摘要不能替代这些证明。

OpenBao预期issuer为`https://token.actions.githubusercontent.com`，identity为
`https://github.com/openbao/openbao/.github/workflows/release.yml@refs/heads/release/2.7.x`。
独立依据为[官方安装说明](https://openbao.org/docs/install/)、
[该tag发布脚本](https://github.com/openbao/openbao/blob/v2.7.2/scripts/release/sign.sh)
及[官方成功发布run](https://github.com/openbao/openbao/actions/runs/40388661873)，
不是从待验证书反选identity。预期选择不代表证书已经验过。

[Cosign v3.1.3验证入口](https://github.com/sigstore/cosign/blob/v3.1.3/cmd/cosign/cli/verify/verify_blob.go)
支持显式本地bundle/root及精确issuer/identity；未来须用成熟已准入工具完成
透明日志/SCT/证书及签名验证，禁止skip/ignore绕过。默认TUF客户端可能写
用户目录，不能通过改HOME或默认initialize污染用户状态。本次没有运行这条
路径，也没有将本次HTTPS根选择提交为完整发布信任接受结论。

## 许可证核查：不能由根LICENSE包办全部组件

[OpenBao主LICENSE](https://raw.githubusercontent.com/openbao/openbao/v2.7.2/LICENSE)
为MPL-2.0，[Cosign主LICENSE](https://raw.githubusercontent.com/sigstore/cosign/v3.1.3/LICENSE)
为Apache-2.0。两份SPDX 2.3 SBOM分别有291/260个package条目；包括容器/主程序/
stdlib等条目，不能直接说成291/260个独立第三方依赖。23/24项LicenseRef的
`extractedText`为`NOASSERTION`，部分指向许可证语料、NOTICE或测试来源，尚未
逐项核定实际包含及分发义务；不将聚合表达式直接推成整个二进制的许可证。

- `github.com/yeqown/reedsolomon@v1.0.0`：该版本[完整树](https://api.github.com/repos/yeqown/reedsolomon/git/trees/v1.0.0?recursive=1)
  无LICENSE/COPYING/NOTICE，[README](https://raw.githubusercontent.com/yeqown/reedsolomon/v1.0.0/README.md)
  及源码未找到可核定许可声明。**版本许可证仍未知**，不能以后来master的
  LICENSE回填；需要原版本有效的权利证据或另选可合法准入的候选。
- `github.com/alibabacloud-go/cr-20160607@v1.0.1`：原树无LICENSE正文，但
  [该版本README](https://raw.githubusercontent.com/alibabacloud-go/cr-20160607/v1.0.1/README.md)
  声明Apache-2.0并链接文本。只能记录此版本声明，不能说该tag内有LICENSE文件。
- Go [go1.26.4](https://github.com/golang/go/blob/go1.26.4/LICENSE)与
  [go1.27.3](https://github.com/golang/go/blob/go1.27.3/LICENSE)根许可证有Go Authors
  三条件BSD风格正文；根文本不替代逐文件例外核查。

## 安全筛查：版本匹配尚非实际可利用性结论

两份SBOM去重后通过公开[OSV查询接口](https://google.github.io/osv.dev/api/#operation/OSV_QueryBatch)
作489个组件/版本查询，仅发送公开组件名/版本。四项版本为`UNKNOWN`：
`github.com/boltdb/bolt`、`github.com/openbao/openbao/api/auth/kubernetes/v2`、
`github.com/openbao/openbao/api/v2`、`github.com/openbao/openbao/sdk/v2`。
原返回14个匹配行含SDK的无效UNKNOWN查询，剔除后485个有效版本查询中有
13个组件/版本匹配候选。没有匹配的行也不能据此证明安全。

| 组件/版本 | 返回的候选ID（未完成主源/可达性判定） |
|---|---|
| `github.com/go-jose/go-jose/v3@v3.0.5` | GHSA-4w3g-jfj2-cw2q, GHSA-mgcc-cww5-fp2q, GHSA-vvm8-gf78-28g4 |
| `github.com/go-jose/go-jose/v4@v4.1.4` | GHSA-4w3g-jfj2-cw2q, GHSA-mgcc-cww5-fp2q, GHSA-vvm8-gf78-28g4 |
| `golang.org/x/crypto@v0.58.0` | GO-2026-5932 |
| `golang.org/x/net@v0.61.0` | GO-2026-6860, GO-2026-6866 |
| `github.com/chrismellard/docker-credential-acr-env@v0.0.0-20230304212654-82a0ddb27589` | GO-2026-6225 |
| `github.com/go-chi/chi/v5@v5.3.0` | GHSA-j6qf-3m9c-vwj3 |
| `github.com/klauspost/compress@v1.18.6` | GHSA-259r-337f-4rfw, GO-2026-5841 |
| `golang.org/x/crypto@v0.53.0` | GO-2026-5932, GO-2026-6303, GO-2026-6354, GO-2026-6355 |
| `golang.org/x/mod@v0.37.0` | GO-2026-6179, GO-2026-6180 |
| `golang.org/x/net@v0.56.0` | GO-2026-6603, GO-2026-6610, GO-2026-6611, GO-2026-6612, GO-2026-6617, GO-2026-6860, GO-2026-6866 |
| `golang.org/x/text@v0.38.0` | GO-2026-5970, GO-2026-6629 |
| `google.golang.org/grpc@v1.82.0` | GHSA-2v4p-qf9q-27wj, GHSA-hrxh-6v49-42gf, GHSA-qc2q-p7wx-3px3, GHSA-vp52-pcj8-j9qc, GO-2026-6061, GO-2026-6348, GO-2026-6441, GO-2026-6443 |
| `stdlib@1.26.4` | GO-2026-4970, GO-2026-5026, GO-2026-5856, GO-2026-5942, GO-2026-5972, GO-2026-6088, GO-2026-6089, GO-2026-6090, GO-2026-6091, GO-2026-6218, GO-2026-6599, GO-2026-6600, GO-2026-6603, GO-2026-6604, GO-2026-6605, GO-2026-6607, GO-2026-6608, GO-2026-6609, GO-2026-6610, GO-2026-6611, GO-2026-6612, GO-2026-6613, GO-2026-6617, GO-2026-6809 |

上述是本次查询快照，不是13个已确认可利用漏洞。未完成全部主源发布时间、
适用版本、调用可达性、窄用途影响及修复/替代判定。已核的Go主源
[GO-2026-5932](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-5932.json)
和[GO-2026-6809](https://raw.githubusercontent.com/golang/vulndb/master/data/osv/GO-2026-6809.json)
均有`0001-01-01`的published/modified占位；前者涉及openpgp包而非整个x/crypto
所有调用，不能只凭模块版本就报告本实验可利用或当前发布状态。安全准入未通过。

## 恢复、升级与退出

1. 先关闭原版本许可/LicenseRef及UNKNOWN组件识别；未知授权不得默认允许。
2. 对选定具体制品逐项核原安全通告、实际窄用途可达性及修复，形成可审阅的
   接受或换版本依据；不得把OSV空结果或版本升级直接当安全接受。
3. 独立选择适用成熟信任机制并完成发布链验证。若改工具/版本/根选择/验证
   Scope，先更新独立计划及锁定元数据，再作相关双审；不自制密码或TUF实现。
4. 上述前置及执行前双审齐备后，另建有限切片实现探针/失败清理并单次启动。
   这份阻断报告不自动授予重试或复用旧启动材料。现有Cosign安装保持不变；
   本次新增内容只有文档/静态表和隔离公开元数据，无运行依赖需卸载。

制品发布签名、真实源服务认证、原designation/material/current三层分别核定。
即使后继工具实验通过，真实组织原资料/合法读取/独立current仍需原owner供给，
未知时不产生授权；C2/U2/C3–C7、Gate和Application均未据此退出。
