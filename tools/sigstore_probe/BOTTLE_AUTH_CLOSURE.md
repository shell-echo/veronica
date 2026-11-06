# 三份bottle独立认证的有限闭合判断

**当前已证输入不能闭合安装/执行认证链。** 候选外官方producer源码与
三原run观察支持精确身份的静态选择，未完成bundle密码/证书/root/
current认证、完整builder绑定或首运行准入。本片收口为
blocked / independent-auth-execution-inputs-required，原五false关闭。
见[计划](../../plans/CT267_BOTTLE_AUTH_CLOSURE.md)、
[审查](../../plans/contract_foundation/CT267_REVIEW.md)、
[逐对象选择/闭合表](erofs-bottle-auth-closure.json)与
[原供给边界](EROFS_MAC_SUPPLY_PREFLIGHT.md)。

## 候选外依据与每对象静态身份

预期repo/owner先由Homebrew官方入口固定Homebrew/homebrew-core /
Homebrew，不从新payload自选。GitHub连接器transport失败后，用已有
系统curl无用户认证、默认TLS、无自动跳转及有界输出读取官方公开小
文本。实际main引用为8b7826fff9fba6fc1102757bed44026ce30889e7，
据该固定外部源码读两个workflow，再读固定原run及其实际head源码。
这些HTTP观察不是独立的完整repo控制/密码认证或Veronica来源授权。

[dispatch源码](https://github.com/Homebrew/homebrew-core/blob/8b7826fff9fba6fc1102757bed44026ce30889e7/.github/workflows/dispatch-build-bottle.yml)
先按matrix构建bottle，upload job另在ubuntu-latest/container brew:main
中汇集tar并生成provenance。[publish源码](https://github.com/Homebrew/homebrew-core/blob/8b7826fff9fba6fc1102757bed44026ce30889e7/.github/workflows/publish-commit-bottles.yml)
在upload job拉PR瓶后生成provenance，两者均有id-token/attestations
write及固定actions/attest1e69f48acb82d1966a394da916b4c1698aa569d6。
subject分别来自BOTTLES_DIR或pr-pull输出的tar glob；不能从upload
job或github-hosted字段推出native builder和原工具、配置、输入已认证。

| 固定制品 | 官方原run/attempt1观察 | 静态选择的精确workflow路径 |
|---|---|---|
| erofs1.9.4/golden_gate，52f583… | [34686599850](https://github.com/Homebrew/homebrew-core/actions/runs/34686599850/attempts/1)，success，head80ce0d484d6566f248b3c3dead7550e6084bad91 | .github/workflows/dispatch-build-bottle.yml |
| lz41.11.0/Tahoe，f25384… | [41908234886](https://github.com/Homebrew/homebrew-core/actions/runs/41908234886/attempts/1)，success，head3de0d61de246a439a96765b1b03460cdca31ce3e | .github/workflows/publish-commit-bottles.yml |
| xz5.8.4/golden_gate，b2b5d6… | [34718601482](https://github.com/Homebrew/homebrew-core/actions/runs/34718601482/attempts/1)，cancelled，heada01e39a4cb32c74ef8c9ef13d9cbcaecc33c24ec | .github/workflows/publish-commit-bottles.yml |

原API各repo_id52855516、owner_id1503512、main/workflow_dispatch及
attempt1与已存声明的head/path相符。完整制品digest/大小与JSON中的
逐对象要求继续固定，不重取或重哈；run链接来自既有声明，仅作被查
定位，不能因独立API能返回该run就证明精确artifact确由其产生。

在上述候选外正式producer类别与run观察下，逐对象选择将来须满足的
精确SAN为https://github.com/Homebrew/homebrew-core/加该路径及
@refs/heads/main，OIDC issuer预期为https://token.actions.githubusercontent.com，
predicate为provenance/v1。JSON逐对象给完整字面值，不用宽regex/
owner-only，也不把原dispatch-only要求直接扩成接受所有publish。
这只是未来要求选择，**不是可执行allowlist、已验签证书身份或本版
artifact到历史producer的独立绑定**；需要实际密码结果和候选外授权
依据才能关闭后者。API/DSSE head相同不把resolvedDependencies变成
certificate source/signer digest约束，证书字段语义另须核定。

[Homebrew供应链说明](https://docs.brew.sh/Homebrew-Security-and-Supply-Chain)
描述checksum、GitHub attestation与透明日志各自作用，brew wrapper还
依赖gh；其GitHub-hosted层不是完全独立信任边界。一般机制说明不能
作为这三制品的验证回执或新的root/身份/current授权。

## XZ总状态与步骤必须分开

新观察是xz run整体cancelled。为限定判断，只补该attempt的一页jobs
元数据：4/4项完整返回，check与upload success、bump-portable-ruby
skipped、update-command-not-found-db cancelled；upload内Generate
build provenance及Upload bottles to GitHub Packages均报告success。
未读日志或artifact ZIP，未执行任何外部workflow/写入/合并步骤。

因此整体cancelled不能抹去API报告的upload/provenance步骤，也不能
将这些步骤成功升级成bundle验签、全run成功或真正native build通过。
此结果只缩小状态解释；没有对所有run做全量jobs调查或复现CI。

## 复用证据后的闭合判断

| 必要项 | 目前可用证据 | 仍须取得的独立恢复输入 |
|---|---|---|
| 三对象身份/producer | 正式workflow源码、原run API与声明关联、原subject SHA | 实际已验签证书issuer/SAN/repo字段、当时身份/当前知识及精确制品到原builder/输入关系 |
| 成熟verifier本体 | 固定gh2.103.3 ZIP/native/直接源码范围及官方PGI发行策略 | 真实独立发行认证、候选外Apple Team/current或适用PGI回执、完整初始化/许可系统图 |
| 根/时间/current | 原单根6494e21e…字节、root10→16的旧TUF目标关系 | bootstrap授权、CA/log/TSA角色/用途/时点、当前撤销/目标状态和成熟库实际接受 |
| 首运行/资源 | CLI配置/HTTP/扩展面，旧OS loader失败和总内存缺口 | 已准入的独立执行起点、专用target、完整正常/拒绝用例、网络/写/exec/device与group硬资源限制 |
| 源/许可/native绑定 | 原精确三bottle/静态链接、source-only SPDX、发布机制 | 原实际builder/source/patch/config/系统图/完整许可维护与重定位后字节关系 |

[gh供给/入口](GH_ATTESTATION_PREFLIGHT.md)与
[原发行/根边界](GH_PUBLISHER_ROOT.md)已明确：未准入gh不能验证自己；
Apple Team候选显示不能反选预期；pretty root不能无条件当JSONL，
旧root/TUF目标相等也不认证各key角色、真实签发/日志时间或本次current。
本片没有再取gh/Go/PGP/Snappy/root/TUF元数据，没有清/改cache、制造
派生root或执行任何密码路径。原bundle字节存在不等这些义务成立。

[OS前置](NPM_REGISTRY_OS_PREFLIGHT.md)仍无已准入方案，四次旧启动
失败没有本片重跑；512MiB总内存硬界及[独占target](DOCKER_DESKTOP_FIXED_SUPPLY.md)
均未证明。原Darwin六包不自动变成Linux环境，现有Docker供给/guest
源码核定不等VM/隔离已准入。本片没有分配机器、使用用户daemon/
凭据或创建付费/共享设施。

这里的推断只限当前所选路线：如果继续把尚未准入Docker当唯一验签
执行目标，其guest完整性依赖reader，reader供给认证依赖verifier，
verifier首运行又等待该目标；现有输入未打断这个条件性等待环。
这不证明所有成熟方案都不可行，也不授权自制密码/通用sandbox框架。

## 本片停止与恢复条件

当前判断为**不能从现有已证输入直接闭合**。此路线到达运行停止点，
本片不自动生成另一轮同义“获取工具/解码/换runtime”调查，也不原样
重试CT266 OCI child404。继续需要明确新的独立输入：已准入的成熟
verifier/执行target、适用root/身份/时间/current依据，或真正producer/
原builder/source/制品绑定证据；不是把另一个未准入候选加入等待链。
有新输入时以独立有限计划恢复，先检查其适用范围再谈密码正常/拒绝
测试或真实guest读取；不会因这些文档/双审/发布而解除执行关闭。

kernel7.0.14-linuxkit与sealed Ubuntu标签反证、CT265记录更正及CT266
minos拒绝/替代的原范围不变。完整Docker、三bottle、原bundle、native/
许可/有效38项均复用，5密码/完整SDK仍未跑，原代码/锁/profile/
环境/SDK守卫、C1/机器与五false不改。本片十一条/新链接、JSON与定向关系验证通过，独立双审各0/0/0；有限
判断不等独立认证、完整供给或平台成熟度通过。
