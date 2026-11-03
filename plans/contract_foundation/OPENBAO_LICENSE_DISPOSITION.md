# OpenBao 精确版本许可来源与候选处置

[CT223](../CT223_OPENBAO_LICENSE_DISPOSITION.md)决定：**保留OpenBao v2.7.2 Darwin
arm64原官方制品为后继准入核查候选，继续其它准入检查；没有批准执行。**
新材料使原声明模块`github.com/yeqown/reedsolomon@v1.0.0`的MIT许可来源可以
通过固定、内容相同的作者发布快照追溯。原tag缺LICENSE这一事实保持；不声称
tag原来已带许可，也不作许可追溯生效或全权利链的法律判断。

关闭的是“原声明源码缺少可追溯许可来源”这一资料缺口。实际归档与该源码的
绑定、版权/许可通知的保留与交付、引用来源的适用通知、其它组件许可与全部
安全/发布信任前置仍未闭，工具与[native诊断](OPENBAO_KV_DIAGNOSTIC.md)保持
blocked/未执行。本处置不是Application依赖锁、平台Gate或真实原source/current。

## 精确原对象与新增原始材料

原候选仍为`openbao_2.7.2_darwin_arm64.tar.gz`，发布声明74,010,244 bytes、
SHA-256 `2b4fc131910f4b075b2e1c9a9de67c461489491a8f03fbdc73387294d67d9547`；
原SBOM为469,190 bytes、SHA-256
`444dfcfd06985085a86b2f280347a22faa6e440d2cd1bfc2cb521386f9a6d06b`。原SBOM的
v1.0.0/NOASSERTION及[原审计](OPENBAO_TOOLING_ADMISSION.md)不改写。

| 原始材料 | 本次核到的事实 | 证明范围与限制 |
|---|---|---|
| [v1.0.0原tag](https://api.github.com/repos/yeqown/reedsolomon/git/ref/tags/v1.0.0)和[完整树](https://api.github.com/repos/yeqown/reedsolomon/git/trees/5441098c575e61f884a016a3398726d2295fa995?recursive=1) | 指向源码快照`5441098c575e61f884a016a3398726d2295fa995`；10个文件，无LICENSE/COPYING/NOTICE | 原tag源码树中未找到许可文件，不据此证明任何许可从未存在 |
| [作者新增许可的单一提交](https://github.com/yeqown/reedsolomon/commit/c5f4bc9af094852b52e593a5f964647c43028c51)和[固定LICENSE](https://raw.githubusercontent.com/yeqown/reedsolomon/c5f4bc9af094852b52e593a5f964647c43028c51/LICENSE) | 2026-03-08，作者账号yeqown；父快照恰为上述tag，只新增MIT LICENSE | 后续固定快照的作者许可声明，未把原tag改成不同字节 |
| [原作者公开确认](https://github.com/yeqown/reedsolomon/issues/2#issuecomment-4018829361) | 返回的author_association为OWNER，确认添加MIT | 不是他人提交的未合并PR，也没有明确写出法律追溯生效措辞 |
| [发布方的精确问题及回复](https://github.com/openbao/openbao/issues/4369#issuecomment-6531559732) | issue询问v2.7.2 Linux amd64内v1.0.0；MEMBER账号cipherboy指向master MIT | 发布方解释是支持材料；问题范围为Linux，本片未比较Linux制品/SBOM，不借它认证Darwin归档或替代原权利人的许可 |

旧[PR #1](https://github.com/yeqown/reedsolomon/pull/1)为他人提出后未合并的
LICENSE提案，不能作为已发行授权；本片依据的是作者后来实际发行的固定
许可快照。当前master当次解析到同一新增许可快照，但报告使用固定URL和
内容比较，不依赖以后master继续指向它。公开检索未返回其它结果不作不存在证明。
pkg.go.dev的本版本网页未能读取，Go模块发布zip未下载；本片未借这些未读
对象判定模块归档内容或补许可，以上结论以明确列出的作者源码和公开材料为限。

## 原10文件的实际内容绑定

本次只读取得原快照10文件与许可快照的对应10文件，逐文件比较实际UTF-8
字节/大小/SHA-256，全部相同；另读固定LICENSE，共21份文件。Git compare也
只列新增LICENSE。这里的SHA固定实际读取字节，外部Git identity仅定位工具
provenance，不是Veronica领域authority，也不等于实际发布二进制来源验证。

两份源码固定根分别为
[原v1.0.0源码](https://github.com/yeqown/reedsolomon/tree/5441098c575e61f884a016a3398726d2295fa995)与
[带许可的内容相同快照](https://github.com/yeqown/reedsolomon/tree/c5f4bc9af094852b52e593a5f964647c43028c51)。
下表各行是两侧相同的实际内容摘要，不是将一个移动master标签直接赋给旧版本。

| 原文件（两侧内容相同） | bytes | 两侧相同SHA-256 |
|---|---:|---|
| `README.md` | 27 | `9c61f7b8f1bc0af04c6f2b546514303f48d2c7cbaf91ff8c4e18191b8008728c` |
| `binary/binary.go` | 5480 | `8b9cb759c02c011a0b1b40c482dc6f0f917a99b855f18498b36522421e942e88` |
| `binary/binary_test.go` | 12461 | `710eefcb168caac3ab8dd560be0270bd2397badec7ed635846e613dd287ed77e` |
| `galois_field.go` | 1181 | `b8984e643ac441511af6e173ec7e3753c9155a3c69c0d54ef80c06b40fbe8e9d` |
| `galois_field_test.go` | 1677 | `b3786009fb03ae10395f7ef15f3514062d4d399521482ac4c196b0e2addaca64` |
| `go.mod` | 37 | `23974aad79e4df8a121d9801933d992863e00af4f52080e656611a46cd5ebc07` |
| `polynomial.go` | 1794 | `25e74e0c4f204e67f9b8f5b96f0b3221aeb56365eaabee14121a9642329ff9ec` |
| `polynomial_test.go` | 1520 | `329efcf6777854b60236cb6a62db12bbf4b14b1b0b6b5b5f3d643ee5691714b6` |
| `reedsolomon.go` | 792 | `b4fdd14871c3bc0deb767bfa62231b540fe768ec61a111d3837358b1ca15a0f7` |
| `reedsolomon_test.go` | 1648 | `c480fdc34f1b4295dace595d93741492ba3c6247ca3b98268d7766134c8d994d` |

新增LICENSE为1062 bytes，SHA-256 `58fb0c85bfc183bad46c47dd38ac17e3372d86c1fcb65bce880fa1d964424f69`，声明MIT及
2026 yeqown版权。原10文件与这份作者许可的精确内容关系，使许可来源资料
达到本片继续核查的要求；这不是从扫描器NOASSERTION推MIT，不改变原tag的
许可文件缺失，也不把作者声明升级为完整版权/再分发符合证明。

原[reedsolomon.go](https://raw.githubusercontent.com/yeqown/reedsolomon/5441098c575e61f884a016a3398726d2295fa995/reedsolomon.go)
含对skip2/go-qrcode/reedsolomon的引用。引用本身既不能认定复制关系，也不能
证明上游通知不适用；后继必须核原引用来源、实际复制/派生情况及所需通知，
不能只保新MIT就宣称整条权利/notice闭包。本文没有重许可别人代码。

## 三条成熟路线的有限比较与选择

| 路线与固定候选 | 本片可核事实/成本 | 本片处置 |
|---|---|---|
| 原OpenBao v2.7.2 Darwin arm64官方制品；源码声明快照`9e0a0d3c3504a0a00b45e61355afac5e35c78379` | 已有KVv2机制候选与采集元数据；本次补得内容相同作者许可快照和发布方解释。实际制品/notice/其它许可、安全与完整发布链仍未证 | **优先继续准入核查**，不执行、不声称已准入 |
| [Vault v2.2.1](https://github.com/hashicorp/vault/releases/tag/v2.2.1)，原源码快照`0e7c41b936218bd2401ab0f891c93bec10e2e8e4` | [同tag LICENSE](https://raw.githubusercontent.com/hashicorp/vault/v2.2.1/LICENSE)为BSL 1.1，含非生产使用、Additional Use Grant、通知及商业边界；[KVv2文档](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2)给出机制候选。未核该制品的全部许可、发布链、安全和实际适配 | 保留替代候选，未导入/准入；本片不替其作完整使用范围判断 |
| 受控构建OpenBao同一v2.7.2源码，拟将该依赖显式固定为带MIT的`c5f4bc9af094852b52e593a5f964647c43028c51` | 仍复用成熟KV实现；需要新依赖锁/构建工具链准入、完整输入/产物来源、SBOM/安全/许可/行为验证，不能复用官方原二进制Digest | 仅后备路线，未写patch/构建/发行新制品，未把新revision当已验证可用版本 |

选择继续原候选的理由是新增的原作者固定材料与完整10文件内容关系已经
支持补齐这一来源资料，而原KV机制没有已证实需要替换的功能缺陷。此决定
不要求更换框架或自制KV/认证/crypto，也不以任何替代的根LICENSE代其整体
准入。Vault/源码构建均需各自完整供应链与适用性评估，不能当现成绕过路径。

## 当前缺口与后继顺序

1. 先核一个可合法使用的成熟发布验证器：原Cosign v3.1.3尚有自身许可/
   安全与完整发布信任前置，系统OpenSSL的局部KMS正/负例不替代整链。
2. 用已准入机制绑定实际OpenBao归档/二进制/源码/本地替换及notice材料，
   核原引用来源和全部实际组件许可；原4个UNKNOWN仅有声明来源映射。
3. 按实际内容判安全通告与窄用途可达性，并完成剩余发布链/隔离/失败清理
   前置和执行前双审；齐备后另建计划单次native，不自动续用旧启动材料。

本片没有下载/提取候选可执行归档、运行Cosign/OpenBao/Go/Syft/server、
生成token/委任、写外部issue或接入真实source。MIT源码声明、发布者解释、
服务认证与领域commissioning/current各自独立，真实资料未知时仍不产生授权。
