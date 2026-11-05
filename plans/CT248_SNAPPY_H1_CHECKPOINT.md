# CT248 Snappy h1、checkpoint 与发行认证范围

## 状态、Scope、输入与所有权

`accepted / snappy-h1-checkpoint-observation`。主writer独占十三路径；
两位未参与设计/实施者独立核精确执行前candidate，关闭必要finding后
才使用新SDK用途/测试；执行后与最终增量按影响复核。Git/会话/发布
状态仅在执行上下文，不作为项目输入。

输入：[固定完整module](../tools/sigstore_probe/SNAPPY_MODULE_SUPPLY.md)、
[Go执行前置](../tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md)、
[已准入CPython用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[受限TUF环境](../tools/tuf_probe/README.md)及其固定lock/伴随许可、
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。Snappy保持
v1.0.0/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8，ZIP79,639 bytes/
d712fef567e361d17e879f80ea53ebfdf529185a6bc74a2aa1996133ddd0a930、mod32 bytes/
f56debc9765b8492979fefa31209b67c9627d90e2469c6159c940daf6d249905；复用原字节，
不重取ZIP/模块索引或Snappy body，不更新版本/Go/TUF。

比较成熟Go dirhash/sumdb客户端、其它需新运行栈的客户端与薄适配。
Go/构建链尚未准入，直接使用会违反本片先决安全要求；未有已准入的
其它完整sumdb客户端。允许一项**有限归一化适配例外**：依固定官方
Hash1/HashZip及goModSum规则，使用成熟SHA256形成此ZIP23成员及mod
的两个可审阅转录，不实现任意目录/模块客户端。记录取舍和正常/边界/
失败向量；未来可信Go客户端就绪后优先替换，不能把本适配当通用h1/
sumdb库或平台Contract。

签名仅复用现有同字节cryptography50.0.2的公开Ed25519验签API，
不是直接扩大TUF工具授权。新用途先核原六wheel/安装payload/通知/
CPython3.13.16未漂移、无新启动hook，明确验证专用环境与输入/副作用。
不恢复环境、装包或执行TUF Updater。通过精确执行前双审后，以成熟
原语核旧lookup中的checkpoint和一次新/latest checkpoint的签名；
key在请求外固定自Go1.27.3原key.go，不从响应选择信任根。

只核checkpoint签名，**不实现Merkle包含性/一致性**，不把lookup
记录认证、日志当前性或发行授权设为true。新鲜HTTP观察不等可信
时钟/签名新鲜度，两个有效checkpoint不等同一日志历史。另核固定
v1.0.0 tag/commit/release API的具体签名与发行覆盖，保留独立授权缺口；
API verified字段只是该服务声明，不替代本地OpenPGP或publisher授权。

## 白名单、资料与运行边界

仅`STATUS.md`、`plans/README.md`、本计划、
`plans/contract_foundation/CT248_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、`tools/sigstore_probe/SNAPPY_MODULE_SUPPLY.md`、
`tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md`、
`tools/sigstore_probe/SNAPPY_H1_CHECKPOINT.md`、`tools/sumdb_probe/README.md`、
`tools/sumdb_probe/probe.py`、`tools/sumdb_probe/tests/test_probe.py`。
先索引再写实质。新原资料/收据/唯一恢复记录仅在本片
`.checks/ct248-20261104/`，最多24对象、单个2MiB/合计16MiB；普通0400
数据。固定Go2aae1000ea1d4b28923b96db28acf4e3b99d6aff的key/dirhash/
note/goModSum及x/mod8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69原测试、
原LICENSE与固定PyCA50.0.2 API说明只作原规范/实现背景，不执行源码。

公开GET只限既定sum.golang.org/latest、固定GitHub原源/tag/commit/
release及必要固定文档。优先连接器；不支持的公开文本用系统curl首项
-q、默认TLS、仅PATH/LC_ALL环境，无凭据/自动跳转/内容自动解压；
连接10秒/总30秒，父工作等待35秒，随后TERM/KILL各最多5秒回收，
未确认回收停止；不称总35秒硬墙钟。latest上限64KiB，输出文件
RLIMIT_FSIZE/core0；非200/漂移/超限停，不换源，临时传输错误最多
一次同policy重试。保留原响应/大小/hash/UTC，不称独立wire或全进程隔离。

新probe使用既有准入CPython3.13.16、-I -S -B和显式允许环境，先用
标准库核只读TUF六wheel/安装内容/NOTICE与原lock，再加入该已核site
路径，只导入Ed25519公开验证接口。原六包版本/字节和限制沿用既有
受限准入，不把它升级为通用SDK/生产安全。拒任意新包/根/服务器/
版本/模块、旧目录覆盖、未知环境、符号链接/漂移。输入只读，有界
ZIP8MiB/mod4KiB/两note64KiB；结果/测试子树限自有新目录，显式
TMPDIR，父60秒工作等待与确认回收、子CPU30秒/单输出2MiB/core0。
这是调用约束，不冒称已完成OS网络/子进程隔离；probe不含网络调用。

禁止Go/gh/compiler/Snappy/完整sigstore SDK/候选verifier执行（含
version探针）、安装/解码body/解析bundle、签名或私钥生成、TUF刷新、
证书/撤销验证与自制密码/Merkle算法。不改TUF环境/锁/seed/通知、
PATH/全局缓存/凭据/Keychain/信任/遥测，五保护资产/两锁/五false、
机器/CSV/C1/Blueprint/Contract/AGENTS保持。未闭前置继续阻断目标
安装、执行、构建及解码；SDK新用途的前置未闭时同样不使用。

## 验证、停止条件与Rollback

原预期取自固定Go转录/Note规则、原测试和RFC8032验证向量/固定PyCA
API，不由本次输出自造。正常核两h1和两checkpoint签名；边界核
ZIP编码无关/名称与内容参与、mod特定名称、原SHA≠h1、key来源与
响应分离、签名与包含/一致性/授权分离。失败覆盖内容/名称/转录
顺序、过长/重复/不规范note、错名/错key/错keyhash/签名或正文篡改、
backend/package/env漂移与边界、旧workdir/链接/超限；失败不换根。
尤其验证“替换记录而保留有效checkpoint”不能得到记录认证。

至少Git diff/show --check、十三路径/UTF8-LF/非软链/本地链接、
原件大小/hash/0400、backend静态漂移检查、精确执行前双审、运行后
真实结果/失败原因与独立复核、五保护资产/两锁/五false。旧相关原件/
33+33实际输入未变才复用50+50/四拒绝及相关守卫，不重跑旧suite/
native/TUF/ZIP全套。脚本或输入实变先停，更新计划及受影响证据再执行。

必要finding、backend前置或输入不符时停止SDK/后继；保留有限资料与
失败证据，不降校验/回拨时钟/改根求成功。Rollback用新显式提交或
独立切片，不覆盖用户工作/重写共享历史。命令停用后只清理核实自有
无用中转/测试产物，保留必要原件/转录/结果/恢复证据。

## 偏差与剩余风险

当前无范围偏差。薄适配例外不是成熟Go客户端/日志认证；默认软件
key的官方HTTPS选择保留bootstrap/轮换假设，不证明根仪式/current。
独立发行授权、完整许可安全和目标运行隔离仍未闭；结果不提供
Veronica source/current/授权，不提高平台成熟度或补原builder缺口。

父进程与CLI子进程读取后分别核固定lookup365 bytes与latest188 bytes
的原件SHA256；CLI只处理这两份精确note，实际结果绑定所读原件SHA。
下层record替换反例只证明签名不认证记录，不扩大CLI可接受输入。

运行前由现有系统/usr/bin/python3父进程以标准库逐一比对既有固定
CPython原archive与现安装1643非pyc普通文件/9原链接、mode和venv解释器/
配置；不执行待核runtime来证明其自身。复用原固定archive/旧安装许可，
此次仅补当前漂移核查，不重取重装。旧生成pyc保留但不信任；子启动
加-X pycache_prefix指向自有空目录，-B阻写入，避开旧cache读取。

原archive还含3个encodings pyc；现有三份不同于原archive，来源不作断言，属于未信任
cache，另有79个生成pyc。保留这些共享已有文件而不消费它们，不对
其内容声明未漂移；新-X前缀使包括启动encodings在内的缓存读取转向
自有空树，-B禁写。前置核对针对所有可消费的原源码/native/数据与链接/
配置，不用版本/路径或子进程自证替代外部原件比较。该边界须执行前
独立复核；不能确保空前缀/原执行文件同字节时停新用途。

缓存重定向行为依据[CPython sys.pycache_prefix](https://docs.python.org/3.13/library/sys.html#sys.pycache_prefix)；
原3.13.16标准库缓存路径实现随固定runtime字节核对，不提升runtime准入用途。

## 当前验证结果

执行前独立双审均0/0/0后，24定向测试与真实两个h1/两checkpoint
签名通过；父子命令exit0、无超时并已回收，未开放目标安装执行。
十三路径1197本地链接/十三原件102516 bytes/七保护资产/五false和
旧33+33输入核对通过，旧50+50/四拒绝按未变字节复用。执行后实质独立双审均0/0/0；结果及未闭发行/日志义务见[报告](../tools/sigstore_probe/SNAPPY_H1_CHECKPOINT.md)。

当前必要finding已关闭；有限交付已提交，命令停用后清理重复中转与
空任务目录，必要原件/转录/日志/恢复证据保留，共享旧cache不动。
