# CT251 成熟OpenPGP入口、独立供给与运行前置

## Scope、输入、状态与所有权

`accepted / openpgp-entry-supply-static-preflight`。主writer独占九份
文档；两位未参与设计/实施者审精确candidate，必要finding未闭不收口。
依据[既有根声明](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[被拒绝的直接替代](../tools/sigstore_probe/GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)、
[Go运行前置](../tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md)及
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。

有限目标：比较已有sqv、PGPy与完整GnuPG成熟入口，核单一MacGPG2
原构建路线能否提供独立于Homebrew/待验证Go的供给和运行依据。
固定原dev观测b138f31faa80c26f86edc3ebe09c03389061b347，选读原
Readme、Version.config、libs.json、create_gpg.sh及直接引用的必要
包装/安装声明；上游仅核该声明版本GnuPG2.2.45的原文档/条款与
公开detached验证/状态语义。不把dev、tag或GitHub verified当发行
认证/current。官方发行入口不可达就记录缺口，不改源求通过。

## Non-goals与白名单

不获取installer/DMG/完整依赖源码包，不安装、解包为可运行树、执行
构建或任何候选，含version/dry-run/import；不运行Go/gh/GPG/gpgv/
sqv/PGPy/新SDK，不解析OpenPGP包/导入key/验.asc，不自制密码、
key管理或status验证器。旧Go/archive/.asc/Google根与旧模块只按
未变摘要复用，不重取、不跑旧密码/Merkle/TUF/full suite。
不修改环境/缓存/凭据/Keychain/AGENTS/锁、七保护资产/五false、
Blueprint/Contract/机器/CSV/C1，不自动扩展模块图或选别的版本。

九白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT251_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/GO_ASC_TRUST.md、
tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md。
恢复/原件唯一位置.checks/ct251-20261105。Git/会话/发布流水仅留该处，
不写入tracked当前项目含义。外部源仅核工具，不定义Veronica权威。

## 供给、验证与停止条件

仅原GitHub连接器读取固定commit/tree/blob、必要公开refs和原源；
每原件1MiB、最多32件/总8MiB，只保存普通0400数据、来源/大小/
SHA/Git内容关系。官方网页只取文本，系统curl首项-q、默认TLS、
无凭据/跳转/解压，连接10秒/总20秒、每件1MiB；失败不反复重试。
候选签名团队/根须来自候选外原官方声明，未知不得从候选反选。

验证至少Git diff/show --check、九路径/格式/本地链接、固定源内容
关系、声明版本/直接供给与构建副作用、原许可范围、上游公开验证
入口/机器状态/根子钥绑定与过期撤销边界、七保护资产/五false及
精确独立双审。只用已存在系统Python标准库/Git静态读数据，不加载
新代码。复用原结果须核相关输入与回执指纹，文档新增不使旧测试
全失效。当前源/实际制品/独立认证/完整许可安全/运行隔离任一未知
均阻断安装执行；来源不符、资源超限或范围实变先停止并更新计划。

## Rollback、偏差与剩余风险

Rollback用新显式提交或独立切片，不重写共享历史或用户工作。
候选路线不足时保留可复核否定/未知，不用自编OpenPGP或忽略状态
得到成功。无已知偏差。有限静态accepted不认证Go发行、当前证书、
原builder、Veronica来源/授权或平台Gate；运行/适用完整依赖和
当前安全仍须后继独立计划。命令/审查结束后清理自有无用中转，
必要原件、收据及恢复记录保留。

## 当前验证状态

九文档1204本地链接、26原件366567 bytes/0400、七原树/十四源blob、
两commit/一tag原生内容哈希及对象关系核对通过，七保护资产和五false
保持。旧Go三输入/上片原件、既有受限测试代码/四输入/回执及旧
current/export各33输入未变；此前24和50+50/四拒绝仅按原范围复用。
实质独立双审均P1/P2/P3=0/0/0，无必要finding或集中返修。
有限交付已提交，未获取或执行installer/新候选，没有Go/OpenPGP/
密码运行。无已识别的无用中转或任务缓存；必要原件/失败获取收据/
恢复记录保留，用户/共享环境未改。静态accepted不开放安装执行。
