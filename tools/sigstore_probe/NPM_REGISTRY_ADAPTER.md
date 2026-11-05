# 固定历史 registry 薄 Adapter、测试与 OS 前置

[后继OS/资源核定](NPM_REGISTRY_OS_PREFLIGHT.md)已补loader阶段的精确PID
诊断；启动与总内存前置仍未闭，本页代码/38测试及SDK关闭结论保持。

已实现固定输入的薄库Adapter和成熟SSlibKey绑定。38项标准库策略测试
通过；生产旧metadata/keys的准备通过。OS阶段启动未建立，5项合成
SDK密码测试及完整新用途初始化仍未执行；真实registry验签、候选安装
执行与五false继续关闭。见[独立计划](../../plans/CT259_NPM_REGISTRY_ADAPTER.md)、
[审查](../../plans/contract_foundation/CT259_REVIEW.md)及
[工具](../registry_probe/README.md)。

## 固定输入与时间/current语义

[inputs.lock](../registry_probe/inputs.lock)只锁下列历史对象，不是安装表、
Application lock或授权表。公共入口不允许选择其它版本、host、根、时间或
current模式；测试的private profile是显式合成数据，不扩大生产输入。

| 输入 | bytes | SHA256 |
|---|---:|---|
| openpgp6.3.2 metadata | 5275 | 847016b4cc91ec3d7c98d9f3d0b519ba41593f31ddaa222cee89f5b1a3a96700 |
| registry.npmjs.org/keys.json | 2121 | 160677eb6e1c7083c89b166b20f8fe4e837fb71181506aff1991b80b89184f7d |

name=openpgp、version=6.3.2，原始消息固定为name@version:dist.integrity，
SRI为sha512-wcZTzHz41LV8Y48zH/JlD1JT8YdNmpWOuMAjQ/podvvCwsjBEU37K3znJh4UQcj3hksE5z9TzvhbUbwzsGvlLQ==。
tarball限定原npm URL；不读取实际4.5MB包，旧实际SRI证据继续复用。

钥只取独立快照的npm:signatures用途、预选keyid
SHA256:DhQ8wR5APBvFHLF/+Tc+AYvPOdTpcIDqOhxsBHRwC7U及91-byte
公钥SHA256 fb190a462123443500cbcdb6519623e7179e9f38d84ad4e9362b72d2b68b62c1。
同label的attestation记录不替signature用途；同key两签不是两根/quorum。

参考时点只用原TUF更新开始UTC 2026-11-05T10:08:13.631920Z，
[原bootstrap/委派与快照边界](NPM_TUF_KEYS.md)保持：root10选择、root16/
timestamp826/snapshot166/targets14/npm委派9只是该观察时点证据。
新Adapter没有datetime.now、tag时间或2015 fallback；selected validFor
起点包含、终点排除，拒缺时区/非法UTC/尚未生效/过期钥。
签名本身未认证创建时间，metadata发布时间不在该签名消息里；未给end
不等当前永久授权。结果显式current_authorization=false、
signature_time_authenticated=false，不把历史数学关系变成current结论。

## 薄边界与成熟调用

[adapter.py](../registry_probe/adapter.py)只用stdlib准备：每输入16KiB上限、
深度8、节点512、字符串8192 bytes、整数20位；strict UTF8/JSON重复键、
非有限数/孤立surrogate拒绝。深度扫描只作传输守卫，JSON语法仍由stdlib
处理。先核外部size/SHA，再核固定name/version/_id/SRI/tarball、单一
npm:signatures key、用途/实际公钥字节及完整两签名列表。所有准备失败在
backend之前拒绝。这里只认可pinned字节中的其它非消费metadata字段，
不把它们当已认证publisher事实；signature/key/validFor选择器拒未知字段。

base64必须canonical、无空白；公钥字节固定91，签名DER字节界8–80，
不手工解析DER/r/s。Signature使用DER字节的hex；消息不额外预哈希、
trim、换行、canonical JSON或DSSE封装。
[backend.py](../registry_probe/backend.py)在调用时才公开导入
securesystemslib.signer.SSlibKey/Signature；新dict固定ecdsa/P256，
成熟API读取PEM、检查实际curve并ECDSA(SHA256)验证。任一异常传播，
只允许每项返回None；完整两项均完成后才构造结果。无缺签/错钥/任一
失败fallback，无网络/URI/privateSigner或自动寻找/安装依赖。

公共prepare_fixed对原5275/2121 bytes实际输入已运行：固定消息、公钥及
两条签名准备成功，未导入SDK、未解析公钥/签名ASN.1，也未验任一签名。
公共verify_fixed与backend.initialize在SDK导入前都调用无条件拒绝的
共享require_execution_admission；runner的sdk选择、测试的显式--crypto
也先被同一守卫拒绝，无CLI/env解锁。prepare_fixed仍只做stdlib准备。
这是可信仓库代码中的流程停点，不是防止改写Python或OS的安全边界；
后继须新独立计划/OS与执行前审查后修改代码，本片不准入真实执行。

## 独立正常与拒绝测试：已测与未测

[fixtures](../registry_probe/tests/fixtures.py)的预期消息为独立字面值，
合成公钥为P256 generator的公开测试点，scalar1只作fixture；
未来producer用cryptography直接对该字面值签署，不使用Adapter准备结果
生成预期。没有用户钥或真实签名私钥；fixture不用于真实来源。

已跑[38项policy测试](../registry_probe/tests/test_adapter.py)，含多组拒绝子例：

- 独立字面消息、DER/hex传输和完整两项调用、第二项失败不可返回成功、
  非None返回拒绝、重复keyid只计一个独立钥；
- 固定输入大小/同长篡改/name/version/_id/SRI/host、缺失/额外签名、
  未知keyid/用途/重复选定key、错全公钥字节/长度/编码/算法；
- reference与metadata自报时间分离、current模式、UTC/start/end边界；
- 重复JSON key/非有限数/UTF8/surrogate、深度/字节/节点/整数/字符串界；
- 失败/不完整/非布尔OS收据不能启动SDK action，实际生产入口拒fixture
  在SDK导入之前，policy进程未导入SDK；
- 即使显式选择crypto或直接调用公共库/backend，当前关闭守卫也先拒绝，
  runner无启动；模拟组长已退出但组仍在时仍TERM，无法确认组停止则失败。

其中结构正常与backend异常传播使用明确spy，不证明密码真假。
38项exit0，0.293秒，采样峰值36928 KiB；这是父采样而非准确峰值/
硬内存界。原29、24/50+50/四拒绝及原完整供给/许可/源关联未受影响复用，
未跑旧全量、未重装/改原环境。

另有5项CryptoTests已实现但**未执行**：独立producer两签名、任一坏签、
消息变更、DER错误、实际P384误标P256。它们预期精确成熟验证异常，不能
将任意异常/import失败算数学拒绝成功。没有本次密码通过或真实registry
端到端通过结论。

## 完整初始化与 OS 核定受阻

[原33模块核定](NPM_REGISTRY_VERIFIER_PREFLIGHT.md)复用；SDK阶段设计
把整个public signer导入（日志/GNUPG、GPG/KMS实现、vendored Ed25519
模级表预计算及native）纳入受控子进程。不是只计P256方法或私有import
绕过。实际SDK阶段没启动，初始化耗时/内存/副作用未作新用途验收。

系统本地sandbox-exec手册明示DEPRECATED；
[Apple的现行App Sandbox说明](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox)
说明的是App Sandbox能力，不能当本CLI profile的可运行/兼容证据。
本地/usr/bin/sandbox-exec codesign --verify --strict exit0，只支持所用
系统工具文件的本地完整性观察，不保证profile、内核行为或未来支持。

本片最多三次受限启动，均已结束、无超时/stdout/stderr或完整检查结果：

| 尝试 | 目标与界限 | 实际结果 |
|---|---|---|
| 1 | 选定Python -I/-S/-B＋stdlib探针，deny-default | -6 / SIGABRT，未获得探针JSON，进入程度未知 |
| 2 | 同profile仅换单一/bin/echo作原生对照 | -6；该对照初版未另给echo literal read/map，限制已记录 |
| 3 | 修正对照的单一exec literal read/map，保持deny-default及网络/fork/write拒绝 | -6 / SIGABRT，无对照marker |

空输出也不能证明解释器/探针完全未进入。不能从这些失败推导“OS限制已生效”；网络、读写、fork/exec负例本体
未取得结果，是否进入这些检查未知；失败根因未知，也不声称整个系统sandbox功能不存在。
[sandbox.sb](../registry_probe/sandbox.sb)仍是未通过的候选配置，不批准用途。
未放宽成allow-default/无sandbox，未改系统/代理/TLS/权限，未继续同义尝试。

[runner](../registry_probe/run_tests.py)只在新的同profile stdlib探针
六个布尔检查全部成功、无超时/错误时才可能进入SDK；失败exit78，无
无隔离fallback。本片已耗尽三次调查限额，未实际调用sdk阶段重试；当前共享关闭守卫
还在任何新OS启动/SDK导入之前拒绝该阶段。审查静态修正原六包版本锁
的单一literal读取（同路径精确参数），此新profile未运行。
父控无论组长是否已退出都清理自有group；只有组/组长均结束才报ended。
两项新增策略测试用mock验证关闭/清理控制流，不是额外OS负例结果。
kernel CPU15秒、父wall45秒/清理5秒、输出各64KiB和RSS512MiB采样
是候选资源政策；RSS采样不是内核硬内存限额。policy阶段明确未作OS
confinement声明，仅执行本仓库stdlib策略测试，不加载候选SDK。

## 状态、恢复与后继

当前代码/38项策略测试/固定准备可审查，SDK与真实registry执行阶段blocked。
独立实质双审各P1/P2/P3=0/0/0，必要finding已闭；十八路径/文档/代码
定向检查通过。有限accepted仅代码/已测策略/准确受阻记录，不能把OS
失败、未测5项或spy结果记为密码通过。
恢复需能解释启动失败并完成新的独立OS方案/范围/负例与资源验收，
含完整初始化和执行前精确双审；不要先换环境/放权或直接运行真实输入。

当前模式始终historical-record；若要声明current，另行独立计划真实TUF
refresh及适用授权/轮换/撤销知识，不从旧timestamp尚未到期推导current。
真实签署时间、首仪式/完整发行身份、包producer/Node/Google及Veronica
来源/current/授权缺口保持。目标安装执行及五false继续关闭，不提高
Contract/Gate或生产成熟度。
