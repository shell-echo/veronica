# Go独立验签路线与必要模块声明图

[固定Go1.27.3](GO_TOOLCHAIN_INTAKE.md)的独立发行认证及运行准入继续
关闭。本片补非Go成熟验签候选的实际阻断和sumdb SDK上游声明输入，
不验证.asc、不解析OpenPGP包、不运行Go/SDK/候选/密码或MVS。
五项准入保持false，未形成安装、执行、构建或解码批准。

## 独立Go发行认证：当前能走到哪里

[已有原根声明](GO_ASC_TRUST.md)固定候选外主指纹
EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796。旧Go archive68196737 bytes/
dd3908cf20959d798c1e06ebe5b72213f0505ce01373b40ce3110975a6cd99c2、
原.asc833 bytes/49cdba96f89bc9b8f39851992a2cdb81b595bdfb92eb9a8e4a422c1701c32640、
原Google公钥19640 bytes/54dea5f6c2a26091578cf52a999cebc6b64df478d37ad4dce96376b711e3b27c
当前字节与既有记录相同，未重取/导入/解析或验签。先前官方Active
声明不等现在证书/子钥/撤销知识健康，不从.asc issuer或UID反选根。

| 成熟路线 | 当前判断 |
|---|---|
| sqv1.5.0 | 保留既有候选；原bottle与OpenSSL原依赖静态关系有效，独立构建/发行认证、完整适用许可安全、策略及运行前置仍未闭，见原报告；不为验Go先执行未知sqv |
| full GnuPG | 原功能可覆盖更广的证书治理，但没有已准入入口；home/config/keyring/agent/实际依赖和运行边界未闭，不另装或运行版本探针 |
| gpgv | [原手册](https://gnupg.org/documentation/manuals/gnupg-devel/gpgv.html)明确将keyring内键视为可信，不检查过期/撤销。exit0不能代完整主指纹、合法子钥和当前性验收，既有结论复用 |
| PGPy0.6.0公开PGPKey.verify | 本次检查的非Go替代，按下述确切原源拒绝直接采用；未安装/import/解析key/运行API，未选它替代sqv |
| 自制OpenPGP/仅用RSA原语/忽略warning | 不接受；成熟签名数学不能替代证书自签/子钥绑定/撤销政策，不用自制解析器把已有JSON reader升级为OpenPGP验证器 |

本片没有解锁独立Go发行认证。需要一个功能足够且自身已获准运行的
成熟OpenPGP入口，在完整预选主指纹/合法签名子钥/时间和当前撤销条件
下核精确.asc与整archive；工具或证书前置未知时继续阻断。

## PGPy0.6.0的明确拒绝边界

版本由原refs/tags/v0.6.0指向修订a0e56ff79df37652208002dba9f37e29f451c8ac。
固定[constants.py](https://github.com/SecurityInnovation/PGPy/blob/a0e56ff79df37652208002dba9f37e29f451c8ac/pgpy/constants.py)、
[pgp.py](https://github.com/SecurityInnovation/PGPy/blob/a0e56ff79df37652208002dba9f37e29f451c8ac/pgpy/pgp.py)、
[包入口](https://github.com/SecurityInnovation/PGPy/blob/a0e56ff79df37652208002dba9f37e29f451c8ac/pgpy/__init__.py)
及原LICENSE文本已只读取得；原commit/tree/所选blob内容地址
分别核，未做PGP publisher签名认证。固定原commit内容哈希为该修订，
root tree为dac6232782607f559421ab083f22914d4463ae3f，pgpy子tree为
460ab866df3bacf0d9ccc842b74a8a30f3917c11；不消费master替换版本。

1. constants顶层import imghdr，包入口经pgp导入constants。
   [Python官方说明](https://docs.python.org/3.13/library/imghdr.html)确认
   3.13已移除该标准库；现有准入CPython3.13.16及既有包集合没有提供
   这个依赖。Requires-Python下限不是3.13兼容证明；本片不加shim、
   新runtime/包或私有fork使import侥幸成功。
2. 原PGPKey.self_verified发出未完成提示后直接返回SecurityIssues.OK；
   后续自签验证分支没有因读取该property而执行。check_management
   虽检查is_expired并按列举revocation_signatures置位，仍明确保留
   撤销及disabled等管理检查未完成提示。不能把这些局部处理说成
   完整自签/撤销验证，也不能把verify的成功转成Go发布根授权。
3. PGPKey.verify公开支持detached输入，涉及签名筛选、子钥路径和
   SignatureVerification；但能力存在、bool成功或primitive检查
   不补上述管理和外部身份/current要求。未执行该API，不补造成功。

原LICENSE1503 bytes为三条件BSD风格文本，第三条件仍含字面
`{organization}`占位符；不补填或仅据项目BSD标签认定标准SPDX授权，
其权利解释未闭，原文随资料保留。源码静态拒绝不是完整依赖许可证/
安全审查或对全部PGPy版本的判断。未获取sdist、运行setup/build hooks，
未调查或改用未选的fork/补丁版，也不通过迁移Python避开结论。

## x/mod→x/tools：精确输入与内容关联

[固定sumdb SDK](SUMDB_CLIENT_PREFLIGHT.md)仍为
v0.36.1-0.20260813213634-8569e2639ca1。新增x/tools v0.44.0由
[原tag](https://api.github.com/repos/golang/tools/git/ref/tags/v0.44.0)
指向3dd188df80fd3563559f02e4eeb10ba1043cce55，原commit→root tree
1716fa00806547e9bb649386014f404147cc3144的原生内容哈希已核。
该commit API标unsigned，内容地址不形成发行认证或current。

| 资料 | 实际字节 / SHA256或关系 |
|---|---|
| [tools v0.44.0.mod](https://proxy.golang.org/golang.org/x/tools/@v/v0.44.0.mod) | 301；4bc7376e5cff94258ff855efcca582622fce0e0a8ca3cd56c3276e3bc89ef028；等于固定commit的go.mod/blob f3f1ee0bb92ae8886ca25e13946fa025187d341b |
| [同版.info](https://proxy.golang.org/golang.org/x/tools/@v/v0.44.0.info) | 192；a8d6479c5bea0a211da53fe23a3a9462f9aee28d090ff76901ffcc1d0c018e5d；Origin.Hash为上述修订、Ref=refs/tags/v0.44.0、Time=2026-04-09T21:00:41Z |
| 原go.sum | 1169 bytes；固定blob d8cc2ec212a0263d2ea34c754b424e395fb964f5；仅发布者校验和声明，未用Go/dirhash/sumdb核验 |
| 原LICENSE | 1453 bytes；固定blob 2a7cf70da6e498df9c11ab6a5eaa2ddd7af34da4，Go BSD条款原文保留，不扩大为完整依赖/fixture权利闭合 |

固定root tree和八份所选原blob（两项目合计）已用成熟Git交叉核，
不是只比API给的SHA字段。为使Git的tree检查能读取.gitattributes，
另保留固定345-byte属性blob；只存Git对象/平面数据，无checkout，
没有应用过滤器/属性规则。两份新Go modload原源共84973 bytes从旧
Go archive增量读取，不重跑全归档/native检查。

## 七项直接声明及它们暴露的边界

下表只读对应固定版本的原.mod，**不是已选build list、完整递归图或
代码供给**；没有下载这些模块的ZIP。go.mod的间接标记不自动排除
图参与，tagx:ignore也不是Go解析器的排除指令。

| x/tools原require | 原.mod字节 / go声明 | 该原件还声明什么 |
|---|---|---|
| github.com/google/go-cmp v0.6.0 | 41 / 1.13 | 未声明require；不能因此推广所有旧版模块均可裁剪 |
| github.com/yuin/goldmark v1.4.13 | 41 / 1.18 | 未声明require |
| golang.org/x/mod v0.35.0 | 86 / 1.25.0 | 回引x/tools v0.43.0；未据此降级已锁的x/mod伪版本或tools0.44 |
| golang.org/x/net v0.53.0 | 157 / 1.25.0 | x/crypto0.50.0、x/sys0.43.0、x/term0.42.0、x/text0.36.0；这些递归.mod/ZIP未取 |
| golang.org/x/sync v0.20.0 | 36 / 1.25.0 | 未声明require |
| golang.org/x/telemetry v0.0.0-20260409153401-be6f6cb8b1fa | 133 / 1.25.0 | x/mod0.35.0、x/sync0.20.0、x/sys0.43.0 |
| golang.org/x/sys v0.43.0（indirect） | 35 / 1.25.0 | 未声明require |

这些文件连同tools.mod/.info共九次有界公开GET均exit0/200、无跳转
并已回收。只有tools.mod额外完成固定Git原源blob配对，其余七.mod
仅按精确URL/返回module及版本请求、实际大小/SHA记录；没有认证其
h1、publisher/current或全源。Time是元数据，非签署时点。

## 必要图与运行准入不能相互代证

[官方模块图规则](https://go.dev/ref/mod#graph-pruning)与固定Go1.27.3
的modload/buildlist.go、modfile.go表明：裁剪/懒加载依赖main module
的go版本、roots、包加载及各依赖go声明。原代码按pruning模式加载
显式require，必要时扩展未裁剪子图；源码import闭包不是模块图，
声明图也不是实际导入、网络/缓存请求或最终MVS选择。循环/较低回引
不能用手写版本比较、删require或“全部升级最新”处理。

本片没有实现解析器/MVS，也没运行go mod graph/list/download；是否
需要某份.mod或ZIP须由后继精确main module/构建选择及获准的成熟
Go实测，而不是为了凑齐库存提前下载全部依赖。固定原goModSummary
在适用readonly情形还要求依赖go.mod已有go.sum项，否则返回缺和
错误；把GOSUMDB/GOPROXY设off或预放metadata不等已完成独立认证。

Go版本下限满足、原公钥/签名存在、静态Developer ID关系、空OSV
响应和本片metadata都不解锁Go。仍须独立验签、完整预选主/子钥和
current、适用许可安全、明确main module/模块图/实际stdlib工具集、
首运行网络/子进程/写入/缓存隔离与确认回收。没有调用Go探可信。

## 当前已证范围

本片只闭合PGPy0.6.0不可直接采用的具体原因、x/tools固定metadata/
直接声明库存及Go裁剪输入的边界。Go独立发行认证、当前证书/子钥、
运行准入、真实MVS/离线构建和记录包含/一致性仍未证；安装执行及
五false保持。既有CT249/CT248结果按未变输入复用，不因静态结论
把Veronica来源、原builder、授权或平台成熟度提升。
