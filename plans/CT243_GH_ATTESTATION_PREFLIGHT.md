# CT243 单一 GitHub CLI attestation 入口的供给与信任前置

## 状态、Scope 与适用输入

`accepted / gh-attestation-static-preflight`。主会话唯一 writer；从干净
三棵树开始，execution baseline 临时锁在任务上下文。提交、推送及留待
人工合并已获本任务授权；两位独立 reviewer 只读，不参与设计或实施、
不再委派，审精确 candidate。沿用既有 implementation_agent 配置与
已接受的实际模型元数据不可见限制，观察到配置不符即暂停受影响委派。

输入：[原 OpenSSL 来源边界](../tools/sigstore_probe/OPENSSL_BOTTLE_PROVENANCE.md)、
[既有 reader 用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[r34/C1 边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。PR48 最新
精确 head 代码自动审查无 finding；安全数量未知，不作安全通过。
固定原 OpenSSL bottle b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69，
11,004,627 bytes。旧 bundle、bottle、原构建材料、系统/TAR 收据只读复用。

先比较 Homebrew wrapper、GitHub CLI、既有 Sigstore 库与自定义实现；
选择 CLI v2.103.3 单一 `attestation verify` 本地文件/本地 bundle/显式
custom root 路线作静态候选。原 tag 指向源码
63837fb778d6a39f02be0ce76ff89f2bc8d74bdc；唯一供给为官方
gh_2.103.3_macOS_arm64.zip，14,106,091 bytes，SHA256
d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062。
版本选择只固定本片输入，不宣称最新、安全或已准入。

核该 CLI 入口到本地 artifact/bundle、策略、Sigstore 根与初始化的直接
源码边界，区分本地 bundle 与离线、签名身份与 predicate、签名 job 与
native builder、历史证书名称与当前 repo/owner。预期身份沿候选外原
Homebrew 入口选择，不从 payload 自选根；原证书、root/current 和 CLI
本体认证未闭时不得执行。只交付可证明的静态范围/供给与明确停点。

## 所有权白名单、限额与 Non-goals

先索引本计划再写实质。仅九个 tracked 路径：`STATUS.md`、
`plans/README.md`、本计划、`plans/contract_foundation/CT243_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、
`tools/sigstore_probe/OPENSSL_BOTTLE_PROVENANCE.md`、
`tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md`。

必要原件、派生收据/检查与唯一恢复记录限
`plans/contract_foundation/.checks/ct243-20261104/`。原文本/JSON 最多40
对象，各2MiB、合计10MiB；仅直接调用链及定向目录，至多一次原 tag/
release 和一个精确候选。不列全仓/历史发布/所有 run，不取日志或原
构建 artifact ZIP，不扩版本、平台或依赖闭包。另允许唯一候选 ZIP
最多20MiB；仅标准库静态核归档边界、选定 gh/许可成员，必要系统静态
Mach-O/签名工具只读，不能加载或执行候选。实际来源不可达可保留停点。

优先 GitHub 连接器的受支持只读能力；保存其返回 UTF8 文本，不冒称
wire/隔离观测。二进制不受支持或必要官方页面不支持时，系统 curl
首项 -q、默认 TLS、显式 PATH/LC_ALL 环境、有限超时/大小，无用户认证。
不自动跳转；仅对本已锁官方 release asset 允许显式检查 HTTPS 跳转至
release-assets.githubusercontent.com 的单个下载地址，不输出带查询的
临时 URL。其它 host/认证/越界停止。一次同 policy 重试仅处理临时
传输故障；新原件0400数据，不执行其中代码。

不运行 gh/brew/Go/sqv/OpenSSL/GPG/SDK/compiler/installer 或原 workflow，
含 version 探针；不装包、导入候选、加载 native、建 runtime/keyring、
改执行位/PATH/系统配置/Keychain/凭据或信任。不自制通用 attestation/
密码验证器，不以新候选自证其来源。不改五保护资产/五false、C1/
Blueprint/Contract 机器/CSV、AGENTS 或旧证据，不产生领域授权。

## 验证、停止条件与 Rollback

正常：固定源码/供给身份与字节，核本地文件摘要/本地 bundle/显式根
及策略的直接路径；边界：root 行数/格式/来源与时点、默认网络/cache/
配置/凭据初始化、repo 名字复用、可控 predicate、签名与构建区别；
失败：错对象/根/身份/摘要、缺材料或当前性未知均不得正向准入。
静态检查反例只验证资料关联/边界，不冒称密码或 CLI 运行测试。

至少 git diff/show --check、九路径、UTF8-LF/非软链/本地链接、五保护
资产/五false、保存原件 size/SHA/0400 与关键源码引用/语义核对。旧
current/export 各33输入实际未变才复用50+50/四拒绝回执，不重跑旧
suite/TAR/native 系统或全仓。本片无产品/候选运行测试。独立双审先
依据原任务/原材料列预期再对照精确 candidate；不得仅信作者收据。
收口只按实际管理增量复核，复用仍有效证据，最多两轮集中返修。

输入/范围/验证/停止条件实质变化先停并更新计划。需安装/执行、信任
变更、新付费设施或缺独立权威才能证明时，停止受影响后继并保留有限
结果；未知保持安装执行关闭。必要 finding 未闭不收口。回滚用新显式
提交/独立计划，不改共享历史、不覆盖用户工作。提交推送后核实际远端/
上游/本地一致与 clean；PR 仅人工亲自合并。

## 交付、偏差与剩余风险

已交付：单一成熟入口静态边界、精确隔离供给与独立信任前置。来源/
当前性未知保持关闭；即使未来 bundle 验签通过，也不能补原工具/JSON/
artifact 到 bottle 的完整 builder 认证。完整许可/安全/系统/初始化/
离线功能/CLI 本体认证仍须各自证明，不提高平台成熟度。
仅在相关进程结束并核实归属后，清理无用途可再生成中转；保留
必要原材料/验证收据/恢复记录。当前无未记录范围偏差。

实际已核28原源码/JSON返回对象214800 bytes、唯一ZIP与原checksum、
238归档成员/单native及主MIT同字节；三次系统静态检查返回0，不代
独立团队/current认证。九页1153本地链接/五保护资产/五false及四项
供给记录反例通过；旧33+33输入实际未变，50+50/四拒绝回执仅复用。
无产品/候选运行测试。custom-root逐行/末行LF、默认TUF/cache及完整
CLI外壳初始化的直接源码已核，未完成依赖init或可运行隔离profile。
实质独立双审均P1/P2/P3=0/0/0，无未关闭必要finding或集中返修。
本片未下载原构建artifact/日志，
原工具/JSON/artifact内容缺口不因所选CLI而关闭。

两位未参与者按原任务先列正常/边界/失败预期，核九文件/直接原源码，
独立重算保存对象/新ZIP及选定成员，核作者静态系统回执；未重跑旧
TAR、native工具、workflow、候选、密码验证或旧suite。有限accepted
只覆盖静态前置核定，不是工具执行准入。最终六管理页1134本地链接/
格式/Git增量检查通过，三实质页保持已审字节、复用有效原证据；最终
组合仅按实际管理差异独立复核，结果在执行证据与PR现场核定。
提交推送后核实际远端/上游/本地一致与新PR审查，结果在Git/PR现场
核定，不预报检查通过。PR基于前序分支，只能人工亲自合并。

相关采集及两位实质审查命令均结束后，已核实并清理四个本片归属
明确的重复transfer/HTTP header中转共248701 bytes。28原对象、ZIP/
checksum、后继需用native/许可数据及必要检查/收据/恢复记录保留；
没有清理旧证据、用户工作或共享/全局缓存。
