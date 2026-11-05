# CT250 Go独立验签路线与必要模块声明图

## Scope、输入、状态与所有权

`accepted / go-auth-module-graph-static-preflight`。主writer独占十一份
文档；两位未参与设计/实施者独立审精确candidate，必要finding未闭不
收口。依据[Go原独立根/验签前置](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[Go运行前置](../tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md)、
[固定完整sumdb SDK](../tools/sigstore_probe/SUMDB_CLIENT_PREFLIGHT.md)及
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。

有限目标：核Go独立OpenPGP验签的非Go候选能否在现有受限runtime
成立；比较既有sqv/GnuPG/PGPy公开API，核固定PGPy0.6.0原源的兼容和
key管理能力，不能用裸签名数学替代根/子钥绑定和current。复用Go1.27.3
archive、原.asc与Google主指纹/公钥声明，不重取Go/archive/公钥，不
换根、回拨时钟或依赖待验证Go自证。候选不能满足前置就明确拒绝，
不加shim/回退runtime/私有fork或自制OpenPGP。

并补x/mod伪版本→x/tools v0.44.0的固定原声明图输入：x/tools的.mod/
.info、原commit/go.mod/go.sum/LICENSE及该go.mod直接require的七份
精确版本.mod。回引的较低x/mod只作声明输入，不自动替换已锁版本。
按官方图裁剪/懒加载规则及固定Go1.27.3源界定能说什么，**不实现
MVS/解析器、不执行解析、不把声明库存称为resolved graph**。其它
模块的递归声明/完整ZIP供给、main module/适配代码仍待独立计划。

## Non-goals与白名单

不安装/import/执行任何新候选、Go/gh/GPG/sqv/PGPy/SDK，含version、
go list/mod graph/build -n；不签名/生成私钥、解析公钥/OpenPGP包或
验证.asc，不运行旧密码/Merkle/TUF，不构建/解码/解析bundle。
不扩Snappy薄适配为新h1/图解析器，不改已有runtime/环境/缓存/根/
凭据/AGENTS/锁/通知、Blueprint/Contract/机器/CSV/C1与五false。

十一白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT250_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/GO_ASC_TRUST.md、
tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md、
tools/sigstore_probe/SUMDB_CLIENT_PREFLIGHT.md、
tools/sigstore_probe/GO_AUTH_MODULE_GRAPH_PREFLIGHT.md。
唯一恢复/取证位置.checks/ct250-20261105，Git/会话/发布流水不写入
tracked项目含义。外部原源只核工具候选，不定义Veronica架构或权威。

## 输入供给、资源与验证

固定PGPy原tag解析为a0e56ff79df37652208002dba9f37e29f451c8ac，
x/tools v0.44.0为3dd188df80fd3563559f02e4eeb10ba1043cce55；原
源码/commit/条款优先GitHub连接器。额外.mod/.info仅固定官方module
proxy公开HTTPS，系统curl首项-q/默认TLS、PATH/LC_ALL允许环境，无
凭据/跳转/自动内容解压；连接10秒/总30秒，父等待35秒后TERM/KILL
各5秒并确认结束。每对象1MiB/总8MiB/最多32原件，只写新自有目录、
保留普通0400数据/大小SHA/来源及收据；RLIMIT_FSIZE1MiB/core0。
超限/非200/版本或来源不符停止，不换版本求通过。无新package ZIP/
sdist获取、build hooks、模块缓存或可用源码树。

只用现有系统Python标准库/Git读源码/元数据和对象哈希；必要时从
原Go archive增量读最多四份modload/MVS相关源，不全量重跑归档或
native验证。至少Git diff/show --check、十一文档格式/真实路径/链接、
原件大小/SHA/0400、x/tools固定commit/tree/go.mod关系、proxy与原源
字段一致、直接声明七版本及Go版本、PGPy公开API静态边界与未实现
检查/兼容证据、七保护资产/五false及精确独立双审。

原Go/archive/.asc/公钥、CT249模块及源、CT248代码/四输入/收据未
漂移才按原范围复用静态/24测试/两h1/两签名；旧current/export各33
实际输入未变才复用50+50/四拒绝。只做受影响补查，不重跑旧全套或
以之前结果冒称本次真实签名、运行或MVS验证。

## 停止条件、Rollback、偏差与剩余风险

未知源码/版本/证书current、未闭兼容/自签/撤销、未准入runtime/
verifier/Go/完整适用许可安全与隔离时，停止受影响安装执行。没有
可靠成熟入口就保留拒绝结论，不通过自定义密码/补丁/忽略warning
取得成功。声明图或HTTP校验和不补独立发行授权，图裁剪不能由想要
的结果反推；main module/输入/范围实变先改计划并重审受影响证据。
Rollback用新显式提交或独立切片，不重写共享历史/覆盖用户工作。
命令结束后清理已核实无用任务中转，必要原件/收据/恢复保留。
当前无未记录偏差；有限静态accepted不开放运行、不提高平台Gate，
原builder、Veronica来源/current/授权缺口独立保持。

## 当前验证状态

十一文档1209本地链接、26原件242390 bytes/0400、两原commit内容
哈希/三tree/八选读blob关系和九GET收据核对通过，七保护资产及
五false保持。旧签名材料/CT249原件、CT248代码/四输入/收据与
current/export各33输入未变；此前24及50+50/四拒绝仅按原范围复用。
实质独立双审均P1/P2/P3=0/0/0；没有新SDK/Go/密码或图解析执行。

有限交付已提交，必要finding已关闭；无可清理的一次性中转或任务
缓存，必要原件/收据/恢复证据保留，用户/共享环境未改。
