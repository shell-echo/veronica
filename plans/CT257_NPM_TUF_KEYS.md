# CT257 npm registry TUF keys 的单目标前置

## Scope、状态、输入和所有权

accepted / npm-tuf-keys-preflight。主会话独占白名单；独立双审只读精确
候选。输入是[实际npm包/成熟入口](../tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md)、
[既有TUF核定](contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)、
[工具](../tools/tuf_probe/README.md)、[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。
只核 registry.npmjs.org/keys.json：候选外官方根/实际目标、时间/用途/当前
授权和成熟客户端前置；不将外部机制变成Veronica权威。

先固定sigstore/root-signing公开main观察所指原源及必要README/metadata/
keys，核原生内容关系和独立预期。原源commit
27393dedcebbc1ca793e62df49343f5a913a3e5e、root
fc90acf71063e579a3354d871dbc21568f403925；keys blob
19c1346c576836e4696a3d4f7a02d73230557da4、声明2121 bytes。
另固定npm/provenance bf300d53e3d6b24ebe03f576f49030ad6a3aff17 README，
用于角色/用途依据；不是对包/.asc或维护者签名的认证。
新固定Git/官方JSON最多20份，各2MiB/共8MiB；相同旧根/SDK原件复用。

比较已准入Python TUF7.0.1与npm自带TUF5/新增Go客户端及自制机制。
优先复用原六wheel/CPython，只在独立target预期和安全执行边界能建立时，
扩原探针的精确allowlist及本任务cache路径，补相应正常/失败测试；
不重新安装/升级。执行前必须精确独立双审关闭必要finding。若前置不闭，
只交付静态结果/恢复条件，保持新目标执行关闭，不绕私有接口。

## 白名单与 Non-goals

仅十三路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT257_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、tools/sigstore_probe/README.md、
tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md、tools/sigstore_probe/NPM_TUF_KEYS.md、
tools/tuf_probe/README.md、tools/tuf_probe/requirements.lock、
tools/tuf_probe/probe.py、tools/tuf_probe/tests/test_probe.py。
TUF锁只可加精确第三目标，不改wheel/runtime/seed/bootstrap/伴随许可等。
私有原件/证据/恢复只在.checks/ct257-20261105；主会话唯一writer。
两位reviewer未参与实施，只读本地精确候选/必要原件，不联网/下载/写入、
运行作者脚本/新公网路径或再委派；本地适用既有SDK测试可按风险复用。

不运行或安装Node/npm/Go/OpenPGP/pacote/Sigstore候选，不做ECDSA registry/
PGP验签、不读Go archive/.asc/证书、不取新包/runtime/installer；不自制TUF/
密码/canonical JSON/轮换/撤销机制。不刷新旧OpenPGP版本或重查MacGPG。
不改AGENTS/环境/凭据/系统TLS/代理/信任/权限/共享缓存，不联系厂商。
七原保护资产中仅TUF锁允许新增目标，其余及旧目标/五false保持；
Blueprint/Contract/C1/机器/CSV和Veronica来源/current/授权不改。
旧原件、runtime完整性/许可与旧测试按未受影响范围复用，不全量重哈希。

## 验证、执行与停止条件

先核实际目标/根角色/委派及时间声明、与既有registry key的公钥字节关系；
JSON只标准库读，文本存在/日期/身份或GitHub verified不等密码/当前授权。
接受原已审的显式官方HTTPS root10 bootstrap选择，首仪式root1→10链仍
未证；不能用npm包seed15或metadata自报root代替候选外输入。
若旧bootstrap选择不适用、原源预期/代码/部署布局未闭或目标/所需钥
不匹配/失效，停止受影响后继，保留审查diff和有界结果。

如可运行，仅已准入Python TUF公开Updater在新0700 cache读取单目标：
官方metadata https://tuf-repo-cdn.sigstore.dev/ 与既有targets/，默认TLS、
显式直连、清空环境、固定PATH/locale、当前UID CF编码约束；-I/-B，
本任务TMPDIR/新空pycache_prefix，防旧bytecode优先；不改旧cache。
保留120秒总墙钟/10秒socket/32根轮换/8delegations及原metadata上界，
父等待125秒后只终止本任务子进程并确认结束。成功须真实refresh、
委派/expiry/hash验证、独立预固定size/SHA及下载实际字节；无fallback/
skip/回拨时钟或用新下载反选预期。该工具有限执行不开放目标安装执行。

验证：Git diff --check、实际十三白名单/格式/新增链接；相关原生Git关系、
独立预期和JSON政策；若实现变化则跑受影响TUF测试（共享边界变动可跑原
22加新增，不能当原样未变复用）；精确执行前双审、实际有界读取和执行后
精确双审。新的拒绝预期来自原需求/规范/精确路径和独立锁，不从实现
输出反推。无必要finding且所选有限目标完成后才accepted；未证当前授权
或其它准入仍保持未知/关闭，不能把记录发布升级为认证通过。

## Rollback、偏差与剩余风险

输入/Scope/限额实变先停更新计划；根/依赖漂移、原预期不符、验证/审查
失败或副作用不收敛时停止受影响后继。Rollback用新显式提交，不重写共享
历史/用户工作。当前无已知偏差；升级任何新SDK或信任政策需独立切片。

TUF target字节即使通过也不自动认证registry钥当前委任/使用、包构建/
维护者、Node或Google根；不替完整许可、安全与隔离。
确认命令/reviewer结束后只清本片自有、归属明确且不用的空tmp/cache/
可再生合成反例，保留唯一实际源/目标/metadata/失败/审查/恢复证据；
不触旧/共享缓存。

## 当前静态结果

独立预期2121 bytes/SHA256
160677eb6e1c7083c89b166b20f8fe4e837fb71181506aff1991b80b89184f7d已建立；
新钥字节与旧独立registry响应摘要对应，npm签名/attestation用途分别记录。
原源委派9/到期2027-03-14及上层委派范围已静态核；尚非密码验证。
原22+新7共29本地测试通过。
执行前精确独立双审各P1/P2/P3=0/0/0后，一次实际单目标读取exit0；
root10→16、timestamp826/snapshot166/targets14/npm委派9通过，2121-byte
目标与独立原件逐字节相同。执行后双审均0/0/0；有限结果不等完整当前
授权或候选准入，安装执行/五false继续关闭。
十三路径/17新增本地链接、固定原源关系及29项本地测试通过；
执行前和执行后精确独立双审各P1/P2/P3=0/0/0，无未关闭必要finding。
有限accepted仅指所选bootstrap下单目标时点分发/客户端扩展，首仪式、
完整current/发行认证及候选运行未闭，安装执行与五false保持关闭。
