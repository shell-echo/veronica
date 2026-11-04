# CT244 gh 发行身份声明与单一 PGI 根输入

## 状态、Scope、适用输入与所有权

`accepted / gh-publisher-root-static-binding`。主会话唯一writer；从
干净三棵树开始，execution baseline只锁在任务上下文。用户已授权
本会话自主处理PR并继续推进，包含本片提交/推送/PR；最终人工合并。
沿用既有implementation_agent/gpt-6-sol/xhigh配置及已接受的实际型号
元数据不可见限制；两位独立reviewer不参与设计/实施，只读、不再委派。

输入：[单一CLI前置](../tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md)、
[旧单目标TUF结果](contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)、
[reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。PR49最新
精确head代码审查无finding/未关闭问题、review/thread为空；安全数量
未知，不作安全通过。PR48仍开放，原分支链不改；不合并或关闭旧PR。

固定gh2.103.3官方macOS arm64 ZIP，14106091 bytes，SHA256
d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062；
源码63837fb778d6a39f02be0ce76ff89f2bc8d74bdc。旧ZIP/native/28原件/
系统收据只读复用，不重取、重扫或重跑。比较Apple团队与PGI attestation
两条成熟发行认证路线：签名脚本从环境取团队，缺候选外精确预期时保留
该缺口；采用官方README给出的PGI/issuer/工作流声明作独立策略预期，
不从待验bundle自选。这里的独立只指候选制品/声明之外的输入来源，
不等该官方来源本身、域名当前控制或完整信任链已通过密码认证。

有限切片：核固定官方README、deployment工作流和签名脚本；只读一个
固定ZIP摘要对应公开attestation响应（若可得，只解声明不验签）；选择
既有候选外固定Sigstore PGI trusted_root.json，6787 bytes，SHA256
6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66，
源2a6060ba53ac854c8ef4062486a1c1d3ff9e3718。核原JSON字段/原字节、
旧dated TUF关系与CLI输入格式的适用/差异，不把JSON元数据有效期当
X.509合法性或current。所有新工具安装/执行继续关闭，五false保持。

## 白名单、限额与Non-goals

先索引计划再写实质。仅九个tracked路径：`STATUS.md`、`plans/README.md`、
本计划、`plans/contract_foundation/CT244_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、
`tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md`、
`tools/sigstore_probe/GH_PUBLISHER_ROOT.md`。

必要原文本/JSON/检查/收据与唯一恢复记录限
`plans/contract_foundation/.checks/ct244-20261104/`。成功新原对象最多12、
各2MiB/共10MiB；只直接相关固定源码、单根及单摘要attestation响应，
最多一页/至多10份声明。不枚举tag/run/全历史/其它制品，不取新binary/
归档或原日志，不读Secrets、环境变量值/后台凭据。

优先连接器受支持只读能力；其attestation endpoint已拒绝不支持，
可用系统curl首项-q、默认TLS、显式PATH/LC_ALL、无用户认证或自动
跳转、连接10秒/总30秒/2MiB上界，读取已固定api.github.com原URL。
其它host、跳转、认证或超界停止；临时传输错误仅一次同policy重试。
连接器返回UTF8按收到内容保存，不冒称wire或隔离观测；原件0400。

不运行gh/brew/Go/sqv/OpenSSL/GPG/SDK/workflow/compiler/installer（含
version探针），不导入候选、加载native、修改信任/执行位/系统配置/
Keychain/凭据/PATH或建runtime。仅复用已准入CPython标准库读JSON/
摘要/格式；不自制X.509/DSSE/透明日志/attestation密码验证器。不运行
TUF探针或重用旧cache冒称本次current，不改变其CT227专属运行边界。
不把pretty JSON重序列化后称原根；不创建可执行JSONL profile或准入。
不改五保护资产、两TUF/bao锁、机器/CSV/C1/Blueprint/Contract或AGENTS。

## 验证、停止条件与Rollback

正常：固定候选外repo/issuer/SAN/PKI声明与原工作流动作，对齐单ZIP
摘要/实际原件关系；根原字节与旧独立预期相同、角色字段/格式准确。
边界：签名job与native builder、原工作流源码与实际运行、官方声明与
密码认证、历史证书与current、pretty根与逐行输入、旧TUF时点均分开。
失败：错digest/repo/路径/根、缺原件/身份/current、source冲突或数量
超界均拒正向认证，保留可审查结果，不以候选反选信任。

至少Git diff/show --check、九路径/格式/本地链接/五保护资产及额外
TUF/bao锁不变、五false、原件大小/SHA/0400与静态声明关联反例。
旧current/export各33输入实际未变才复用50+50/四拒绝回执，不重跑旧
suite/native/归档/系统或全仓。两位独立先据原任务列预期，再审精确
candidate/原材料/断言；不只信作者回执。最终管理增量按实际差异核，
必要finding未闭不收口，最多两轮集中返修。

输入/范围/验证/停止条件实变先停并更新计划。缺材料/认证需新工具执行
或信任变更时，停止受影响后继，可交付有限声明/适用性核定；不提升
CLI或Veronica成熟度。Rollback用新显式提交/独立计划，不重写历史或
用户工作。按核实清单在命令结束后清理本片无用中转，必要证据保留。
提交推送后核本地/上游/实际远端一致、新PR精确head审查；人工亲自合并。

## 交付、偏差与剩余风险

已交付所选发行身份声明、单根适用范围与精确停点。Apple团队预期、
CLI密码来源认证/current、根内CA/日志/时间合法用途、全依赖许可安全/
首运行隔离与原OpenSSL完整builder证据仍各自未闭。静态接受不是执行
准入，不以旧TUF成功代本次当前观察。当前无未记录范围偏差。

已核九原对象68696 bytes，官方声明/固定源码、实际API两索引及原根
字段/格式范围；API没有inline bundle，命中跨域停点而未跟随，不以
索引宣称已取得bundle，无范围偏差。九页1160本地链接/五保护资产/
两额外锁/五false与五静态关联反例通过，旧33+33未变、50+50/四拒绝
回执仅复用，无产品/候选或TUF运行。实质独立双审均P1/P2/P3=0/0/0，
无未关闭必要finding或集中返修，有限实质交付已提交。

两位未参与者先按原任务列正常/边界/失败预期，再核原材料/源码和
断言；没有运行作者写入脚本、候选/密码验证/TUF/native或旧suite。
收口只六管理页，三实质页同已审字节时复用有效证据；最终组合按
实际管理差异独立复核，精确结果在执行证据/PR现场核定，不预报通过。
有限accepted只覆盖声明/静态输入边界，不是验证器或根语义准入。

最终六管理页1139本地链接/格式/Git增量检查通过，三实质页保持已审
字节；原数据/旧证据未因管理收口重跑。相关采集与两位实质审查命令
结束后，已按核实清单清理四个重复transfer/header中转共73381 bytes；
九原件、脱敏索引/根字段与必要检查/收据/恢复记录保留，没有清理
旧证据、用户工作或共享/全局缓存。提交推送及新PR审查按实际现场
核定，PR基于前序分支且只由人工亲自合并。
