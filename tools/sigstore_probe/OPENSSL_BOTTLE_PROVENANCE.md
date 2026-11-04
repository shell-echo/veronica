# 单一 OpenSSL bottle 的原构建／发布来源

固定OpenSSL4.0.2/revision0/rebuild0 arm64_golden_gate，bottle SHA256
`b5aecb6ee8b8fcac159d78f928979b6b2a648cf039f799148913757c88b31d69`，
实际11,004,627 bytes。沿[原依赖声明与供给](SQV_OPENSSL_DEPENDENCY.md)
复用既有原件，不重取/重扫TAR或重跑native校验。本片新增的是单次
运行关联、非bottle配方文本对应与发布机制解释，**没有完成密码认证**。
所有目标安装/执行关闭，原采集表五false保持。

已核：原bundle的invocation/head与原run元数据相符；run head的配方
去掉bottle block后，与实际包内配方同字节。原producer的keep-old
分支会沿用旧index全局source/revision，可解释新目标带旧source的机制。
未核：该次上传的实际工具快照、artifact内bottle JSON及完整构建链；
不能据机制推断已经证明本次上传的全部输入，也不等来源/current认证。

## 精确原记录与阶段区别

原repo预期沿候选外Homebrew公式/原入口固定为Homebrew/homebrew-core，
不从待信任bundle自选信任根。旧bundle只解JSON声明，未验证其签名。

| 原材料 | 本次核定 |
|---|---|
| [唯一原run尝试](https://github.com/Homebrew/homebrew-core/actions/runs/34444118161/attempts/1) | run34444118161、attempt1、workflow_dispatch、main，API报告success；不是本项目测试或独立构建认证 |
| workflow/head | `.github/workflows/dispatch-build-bottle.yml`，head `ec2789fa03ecc51b4351fa5326fefef213b46e6d`，与旧bundle resolvedDependencies声明相同 |
| [固定原workflow](https://github.com/Homebrew/homebrew-core/blob/ec2789fa03ecc51b4351fa5326fefef213b46e6d/.github/workflows/dispatch-build-bottle.yml) | 保存原文本10,859 bytes，SHA256 `539c20f58a163795c0644768b14ad10d81d30a47baec19aba2a0d08db3629ea9` |
| jobs | 原API共4项：prepare、27-arm64 bottle、upload报告success，comment报告skipped；只记录其阶段与返回状态 |
| artifacts | 原API共2项：bottles与logs；只读元数据，没有下载ZIP/日志或读取事件环境 |
| bottles artifact | id10139710532，名bottles_27-arm64-34444118161-dispatch，10,997,920 bytes，ZIP摘要声明`f4705968b29f9bc577e1ce669ad9d593d64a4c7badc002e563aac4585c1dafab` |

ZIP容器的大小/摘要不是其内部tar.gz的大小/摘要；未读容器内容，不能
从artifact名字、reported success或ZIP摘要直接推出包含精确b5aec…原件。
旧bundle subject与已取得blob相符只是已有声明关联，不补上这个缺口。

共保存16个必要原文本/JSON对象、350,967 bytes；连接器返回UTF8文本
按收到的内容保存0400，大小/摘要用于这些保存对象的完整性，不冒称
独立HTTP wire或连接器传输环境观测。两份官方说明另以系统curl首项-q、
默认TLS、显式PATH/LC_ALL子环境、无用户认证/自动跳转/有限超时读取；
父进程输入也不等独立子环境或网络隔离证明。未取新binary/source归档。

## 构建、签名、发布由不同步骤完成

固定workflow的prepare会更新core并生成runner矩阵；bottle阶段调用
带keep-old、only-json-tab的test-bot；post-build按runner名保存bottles
artifact。upload另在ubuntu-latest中下载bottles_*，对tar.gz生成
provenance，再checkout发布分支并调用带keep-old的pr-upload。
原job元数据的相应步骤顺序/报告结果与该设计对应；没有运行这些代码。

[固定Homebrew actions](https://github.com/Homebrew/actions/tree/3cdb78d0f62ad29dd32de765782654f4eedea607)
被workflow按精确提交引用；setup action经main.mts调用main.sh，原脚本
包含按GITHUB_SHA取得core的路径。与此同时，prepare另做brew update，
upload另从origin/HEAD创建发布分支，Linux容器引用brew:main。它们不能
单凭workflow head消去；未用如今HEAD补作当时实际工具/checkout证明。

原bundle的github-hosted声明对应生成attestation的job；这里upload
记录使用ubuntu-latest，而native构建job标签是27-arm64-34444118161-dispatch。
**签名job的hosted属性不证明native builder同属该环境、被认证或全链
隔离。** 未因run success、原workflow中的测试或签名步骤报告而提升
本项目运行测试、builder可信度或独立发布认证。

## 非 bottle 配方差异与 source 字段的机制

[run head原配方](https://github.com/Homebrew/homebrew-core/blob/ec2789fa03ecc51b4351fa5326fefef213b46e6d/Formula/o/openssl@4.rb)
保存4,544 bytes，SHA256
`4132d64682faacd1090cbc4f601e5a31307d7fbe93ce98c33fdbbfd72e66a1cf`。
仅除去bottle block后的文本，与已取得包内`.brew/openssl@4.rb`逐字节
相同（包内3,967 bytes，SHA256
`77d686c3f02a95d5e1e0747e34503af267434dc839c20a1d1e84e788e1591ae0`）。
它包含`if build.bottle?`的test条件，解释了与旧source快照的该处文本
差异；仍没有把去掉身份字段后的相同当完整配方/精确checkout认证。

旧child/index全局source都指向[0bfe原配方](https://github.com/Homebrew/homebrew-core/blob/0bfe60623eef56f79960bc5982fad1395eaa0c9a/Formula/o/openssl@4.rb)：
同4.0.2，bottle block为rebuild2且没有golden_gate，test条件不同。
这些字段保持原样，不拿它替换已选rebuild0制品。

原tab报告brew6.0.22-263-g983dcdc。本次把该前缀解析到
`983dcdc52c45614c2a75fb25f468e3ba7f022277`，只读其直接producer代码：

| 原实现 | 可核的字段含义 |
|---|---|
| [bottle.rb](https://github.com/Homebrew/brew/blob/983dcdc52c45614c2a75fb25f468e3ba7f022277/Library/Homebrew/dev-cmd/bottle.rb) | bottle JSON的tap_git_revision取当时tap.git_head；keep-old取原bottle spec的rebuild。字段来自制作阶段，不能以workflow head替代缺失的JSON |
| [pr-upload.rb](https://github.com/Homebrew/brew/blob/983dcdc52c45614c2a75fb25f468e3ba7f022277/Library/Homebrew/dev-cmd/pr-upload.rb) | 读取/合并bottle JSON，将keep-old继续传给GitHubPackages |
| [github_packages.rb](https://github.com/Homebrew/brew/blob/983dcdc52c45614c2a75fb25f468e3ba7f022277/Library/Homebrew/github_packages.rb) | keep-old下载既有index，保留其formula annotations；新目标合并descriptor的digest、ref、tab等，source/revision不由这些descriptor字段覆盖 |

因此在这版**原源码机制**中，旧index全局source/revision可以出现在新
child上；观察到的全局/child相同0bfe指向与此机制一致，并非自动证明
新目标按0bfe完整配方构建。tab的brew版本自述也不证明upload job用了
同一版工具；其容器浮动、原bottle JSON与上传前index内容尚未核定。
结论止于机制解释和内容对应，**没有把该推断升级成这次发布的已认证
事实，也没有认定差异为恶意篡改或可忽略。**

## 来源认证前置与成熟入口比较

| 入口 | 范围与准入前置 |
|---|---|
| 公开GitHub run/API与Homebrew producer | 可核关联/机制；原JSON、源码和成功状态不提供bundle密码认证或完整builder证明 |
| Homebrew brew verify／既有gh调用机制 | 可复用的成熟入口；brew/gh本体、精确版本/供给、独立身份与根、策略/初始化仍须先准入，不能用新下载工具自证 |
| GitHub CLI attestation verifier | 后继可比的成熟候选，本片只读[官方手册](https://cli.github.com/manual/gh_attestation_verify)，未选择/安装/运行某CLI版本，不建立可运行profile |
| 自制验证器／本地模拟workflow | 不采用；摘要、JSON读取和源码机制说明不替代成熟密码验证或一次真实构建 |

官方手册区分artifact、签名actor与predicate；repo/workflow/issuer/root
约束应独立选择，不能只信payload自述。离线bundle也不能发现repo/owner
名称此后变更或复用；成功验签不自动证明其全部predicate或真实native
构建过程。上述只是核对前置，未调用gh、导入根或更改任何信任。

本项目后继需预先固定所选对象/完整摘要、预期repo与签名工作流/身份、
独立信任根/时间及适用当前知识；再锁定成熟工具版本和字节，核来源/
许可/安全与初始化边界，运行正反例并审查验签后的身份/内容条件。
[Homebrew供应链说明](https://docs.brew.sh/Homebrew-Security-and-Supply-Chain)
仅作其公开机制说明，不代此精确对象认证。来源或当前性未知仍不授权。

## 当前结论与后继

已关闭的是单次run/head/声明的关联核对，以及非bottle配方同字节与
keep-old继承source的机制说明。实际入参JSON/原工具快照、artifact
内容到精确bottle的认证连接、签名链/独立根/身份/日志时间/current仍
未证，安装执行关闭。完整许可安全、minos27系统实际供给、provider/
配置/策略初始化、重定位/重签与Go.asc验签不在本片完成范围。

后继优先**单一成熟attestation验证入口的供给与独立信任前置**，同时
明确本次artifact/producer证据缺口是否可恢复；未齐时只读保留停点。
[单一CLI静态前置](GH_ATTESTATION_PREFLIGHT.md)已固定2.103.3实际ZIP及
直接入口边界；独立发行身份/根/current与完整许可安全/执行仍未准入，
不补本页实际上传工具/JSON/artifact认证连接，所有目标安装执行关闭。
本页不产生Veronica source/current/授权，不改变C1/Contract机器或
提高Application/平台成熟度。原workflow中的外部写入/合并逻辑只是
被读的代码，未在本仓库或外部服务执行。
