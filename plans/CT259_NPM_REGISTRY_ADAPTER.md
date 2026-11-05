# CT259 固定历史输入的 registry 薄 Adapter 与隔离前置

## Scope、阶段、输入与所有权

accepted / fixed-registry-adapter。主会话独占十八路径；未参与实施的
两位代理只读审精确候选。输入为[成熟入口核定](../tools/sigstore_probe/NPM_REGISTRY_VERIFIER_PREFLIGHT.md)、
[实际包](../tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md)、
[TUF时点](../tools/sigstore_probe/NPM_TUF_KEYS.md)、
[既有六包准入](contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md)、
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。
外部协议/工具只是候选能力；不定义Veronica领域或平台Gate事实。

只实现单一openpgp6.3.2固定metadata、独立keys快照、原SRI/预选全公钥
与完整两签名集合的薄Adapter。成熟SSlibKey承担PEM/P256/SHA256/DER验签，
Adapter只管严格JSON/编码/固定身份、用途/参考时点及全部成功条件，
不自制密码/ASN.1/通用registry客户端。复用原六wheel/CPython供给/许可/
源关联，不安装、升级、删依赖或重跑完整RECORD/runtime哈希。
原metadata5275-byte和2121-byte keys及TUF时点证据继续有效；只补
新输入锁和组合关系，不刷新HTTP或从待验数据反选预期。

时间模式只允许historical-record：参考TUF更新时间
2026-11-05T10:08:13.631920Z，严格区分该时点钥用途/区间与签署时间/
当前委任。拒current模式、缺失/非法时区/过期/未生效钥，无2015fallback，
无metadata/tag时间代填。实际archive SRI证据复用，不重读4.5MB包。
本片不运行真实metadata的registry验签；程序为库，无真实输入CLI。
独立测试使用显式合成profile、独立字面消息和独立producer；不在
production入口添加放宽flag/备用钥或跳过策略。

## 白名单、职责与 Non-goals

仅十八路径：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT259_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、tools/sigstore_probe/README.md、
tools/sigstore_probe/NPM_REGISTRY_VERIFIER_PREFLIGHT.md、
tools/sigstore_probe/NPM_REGISTRY_ADAPTER.md，
tools/registry_probe/{README.md,inputs.lock,adapter.py,backend.py,run_tests.py,
sandbox.sb,tests/test_adapter.py,tests/fixtures.py,tests/os_probe.py}。
代码/文档只由主会话写；reviewer不联网/下载/写入、不执行作者runner/
候选/密码或再委派。精确执行对象只在任务/本片私有检查暂存。

私有证据/合成反例/临时限.checks/ct259-20261105，自有目录0700。
不改AGENTS/原七保护资产/五false、旧工具/测试/锁/环境、系统代理/TLS/
Keychain/权限/共享缓存、Blueprint/Contract/C1/机器/CSV；
不运行Node/npm/pacote/OpenPGP/Go或真实registry/PGP签名，不建新venv，
不取新包/runtime/installer，不重做TUF refresh或同义MacGPG调查。
新输入锁仅本Repository诊断输入，不是安装源、Application lock或授权表。

## 阶段与验证

1. stdlib实现/测试：固定bytes大小/SHA、strict UTF8/JSON重复键/非有限数/
深度/字符串/集合界，身份/SRI/host、签名完整集合与canonical base64、
固定keyid/npm:signatures/完整公钥/算法；所有准备失败在backend调用前拒绝。
同keyid两条签名不算两根，任一错误不返回成功。
2. OS前置只先运行自有stdlib探针：系统sandbox-exec的弃用边界如实记录，
限定最多三次配置/启动尝试，不改系统。只用已审Python与自有合成文件、
本机自建短期loopback listener；核允许读源/运行时/合成input，拒绝其它
合成文件读写、网络连接、fork和其它exec。profile默认deny，不能放宽成
allow-default、无sandbox或新权限求通过；失败留现场，SDK阶段关闭。
3. 当前SDK共享守卫无条件关闭、无CLI/env解锁；runner/显式crypto
fixture/公共verify_fixed/backend初始化均在SDK导入前拒绝。后继须新
独立计划、OS与执行前双审后修改代码；下列仅为未运行的合成SDK设计：
完整import（含日志、GNUPG、vendored Ed25519预计算及native）
在同一sandbox/清空env/-I/-B/新空pycache_prefix内，父进程CPU/墙钟/
输出及内存观察；原六包闭包/专用runtime约束保持。
使用成熟cryptography独立producer对字面name@version:SRI签署合成
样例，SSlibKey验证，正常与拒绝预期不从Adapter输出反推。
不得以合成成功开放真实输入执行。
4. 文档/代码定向核：Git diff --check、实际十八白名单/链接/UTF8-LF、
原有效旧证据复用、stdlib与条件SDK测试、OS负例与资源/完整初始化收据；
执行后精确双审，无必要finding才可有限accepted。

外层原生sandbox仅exec所选Python，拒fork/其它exec/network，文件内容读取
只限runtime/venv/新工具/显式fixture及系统依赖，写入拒绝；stdout/stderr
pipe受限。父进程独占新process group，CPU15秒、单次墙钟45秒/清理5秒、
输出每stream64KiB，RSS采样上限512MiB；采样不是内核硬内存界，缺口保持，
不将Python audit/最小env当OS隔离。环境仅PATH=/usr/bin:/bin、LC_ALL/LANG=C、
本片TMPDIR及当前UID合法CF编码，不继承proxy/auth/CA/GNUPG。
限额/环境/源/锁或输入漂移先停止受影响阶段。OS未支持/探针失败/
闭包漂移或审查未关闭时，SDK测试不执行，不能用无隔离重跑“通过”。

## 停止、Rollback、偏差和风险

输入/Scope/限额变化先停更新本计划。以新显式提交回滚，不改共享历史
或用户工作；必要审查finding均关闭，当前约束为：
本片SDK无条件关闭守卫同时覆盖runner、显式crypto fixture与公共验签/
backend初始化，无CLI/env解锁；后继须新计划审查后修改代码。
sandbox只另授权原六包requirements.lock的固定单文件读取，不放宽目录；
父控无论组长是否退出均回收自己创建的process group并确认组已结束。
补纯stdlib门禁/清理控制流拒绝测试，模拟不当OS证明；不再启动OS/SDK。
已完成OS尝试使用旧profile，新锁literal尚未运行，保留原源收据。
OS/真实current/签署时点/完整发行身份/
许可安全/候选运行任一未闭，都保持真实目标安装执行和五false关闭。
有限accepted只可表示固定输入Adapter、已完成的测试与如实边界；
不等真实registry验签、Current/producer/Node/Google或平台成熟度。
若SDK阶段受阻，必须报告已测/未测及恢复条件，不以模拟替代密码测试。

收尾确认本任务进程/listener/reviewer停用，清理明确自有、可再生且无用途的
合成fixture/空tmp/cache；保留源/失败/OS与测试/审查/恢复收据和必要固定
输入，不动旧/共享缓存。

## 已完成与受阻阶段

库/单一历史输入锁及公开SSlibKey薄绑定已实现，38纯stdlib策略测试通过；
5275/2121-byte实际旧输入准备通过，未导入SDK/验任何签名。
OS三次启动均SIGABRT/无marker，不能证明隔离，根因未知；第二原生对照
缺literal read/map，第三在同意图内修正仍失败，未放宽deny-default。
SDK阶段blocked，5真实密码fixture测试/完整初始化未执行，不再尝试。
内存仅父RSS采样非硬界。两份独立实质复审各0/0/0，18路径/定向
文档和代码检查通过；38项收据及未影响的旧证据按范围复用。
有限accepted覆盖代码/已测策略/准确受阻记录，不开放
真实registry/候选安装执行，不把spy或策略测试提升为密码通过。
