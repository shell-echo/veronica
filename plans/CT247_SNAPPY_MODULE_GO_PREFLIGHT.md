# CT247 完整 Snappy 模块供给与 Go 构建执行前置

## 状态、Scope、适用输入与所有权

`accepted / snappy-module-go-build-preflight`。主writer独占十路径，
两位未参与设计/实施者独立只读审查精确candidate；Git/会话/发布流水
只在执行上下文。当前目标是核实际完整module供给和执行前置，不是
批准运行。[单候选静态选择](../tools/sigstore_probe/SNAPPY_DECODER_PREFLIGHT.md)
保持golang/snappy v1.0.0、原修订43d5d4cd4e0e3390b0b645d5c3ef1187642403d8，
Go保持[已隔离的1.27.3 darwin-arm64](../tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md)。
另读[团队/最小调用范围](../tools/sigstore_probe/GO_PUBLISHER_COVERAGE.md)、
[原旁签名根声明](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)及
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。

比较官方module proxy ZIP、GitHub源archive和手工裁剪源码；选择固定
module proxy供给，不把五个Go文件组装当完整module，不自制h1/sumdb
或密码验证器。获取唯一ZIP/.info/.mod及单一sum.golang.org lookup
声明；核归档完整成员、实际解压字节/CRC/大小/hash与固定Git树逐成员
关系、元数据和许可/header/fixture边界。h1声明与ZIP原SHA分别记录，
未运行成熟Go校验机制时不宣称h1或透明日志验证。

针对后继darwin/arm64、gc、noasm单模块离线构建，核固定Go五份新源：
work/{build.go,gc.go,exec.go,buildid.go}及base/tool.go。复用仍有效的
旧初始化/telemetry/env证据；从同一旧archive只隔离新asm/compile/link
三native作静态数据，核原成员、加载声明和预先指定Google团队的系统
严格签名/错误团队及一份篡改反例。不从候选显示反选身份，不把静态
Google关系当Go发行委任、整archive/current或完整执行闭包。缺口
须形成明确停止项，不用环境变量名称冒充已实现隔离。

另做三个精确OSV只读版本查询：Go生态github.com/golang/snappy1.0.0、
stdlib1.27.3、toolchain1.27.3，及一页官方Go当前发行JSON。返回条目
只作本次数据库观察，未返回不等安全通过；有分页/超限/失败即标未闭，
不扩成全库扫描或自动换版。

## 白名单、资源与Non-goals

仅`STATUS.md`、`plans/README.md`、本计划、
`plans/contract_foundation/CT247_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、`tools/sigstore_probe/SNAPPY_DECODER_PREFLIGHT.md`、
`tools/sigstore_probe/SNAPPY_MODULE_SUPPLY.md`、
`tools/sigstore_probe/GO_BUILD_EXECUTION_PREFLIGHT.md`。先索引计划后实施。
原件/派生核对/唯一恢复记录仅在本片`.checks/ct247-20261104/`。

新源/元数据最多24对象，每个2MiB、合计16MiB；module ZIP另限8MiB，
4096成员、单成员16MiB/实际展开64MiB。固定完整Git树无截断方可用，
仅接受既定普通文件，目录条目也停止；全成员逐项核路径/重复/大小/
CRC/Git blob关系，不解包为可用module，不宣称通用Go ZIP合规验证器。
旧Go archive实际SHA须仍为dd3908cf20959d798c1e06ebe5b72213f0505ce01373b40ce3110975a6cd99c2；
只读选定三native和五源的增量提取，单成员32MiB/合计64MiB，普通
0400平面数据，无GOROOT或可运行目录。旧全归档/driver结果按覆盖复用，
不重做旧全量归档/native/系统验证。

优先GitHub连接器读固定源；公开二进制/proxy/OSV采用系统curl首项-q、
默认TLS、仅PATH/LC_ALL环境、无凭据/自动跳转或内容自动解压。固定
HTTPS host/path，非200/跳转/漂移/超限停止该读取，不换源；临时传输
错误最多一次同policy重试。curl连接10秒/总30秒，父工作等待35秒，
随后TERM/KILL各最多5秒回收，未确认回收停止后继；不称总35秒硬墙钟。
curl体积约束加子进程RLIMIT_FSIZE/core0；OSV只POST固定三查询JSON，
不是外部写入。请求/状态/实际大小/hash/UTC分别留收据；HTTP/SHA/查询
不是独立身份、日志/current或全进程网络隔离证明。

只用既有准入CPython3.13.16标准库读ZIP/TAR/元数据；系统codesign/
otool仅静态读数据。禁止Go/gh/compiler/codec/SDK/package manager/
installer执行（含version/工具ID探针）、import候选、安装、构建、
解析/解码任何Snappy body或bundle。不改PATH/全局缓存/凭据/信任/
Keychain/遥测配置；不运行spctl、公证或撤销刷新。五项准入false、
五保护资产/TUF与bao两锁、机器/CSV/C1/Blueprint/Contract/AGENTS不变。

## 验证、停止条件与Rollback

正常核精确版本完整供给/同源成员、原许可/头部、五源边界和三native
数据关系；边界核完整ZIP与所选build文件、原SHA与h1、声明与认证、
noasm与stdlib汇编、函数与初始化/构建链、静态签名与current分别独立。
失败核错prefix/绝对或父路径/重复或大小写冲突/链接/加密/不支持方法/
大小/CRC/成员缺失或源漂移、元数据不符、错误团队/篡改；预期依据
固定原树、Go模块规范及明确资源政策，不能由实现输出自造。

至少Git diff/show --check、十路径/UTF8-LF/非软链/本地链接、实际
原件大小/hash/0400、ZIP守卫正常/边界/失败本地用例、同源关系和
系统静态正反例、五保护资产/两锁/五false。相关旧原件/守卫及各33
current/export实际输入摘要未变才复用旧50+50/四拒绝/九守卫；不重跑
旧suite/native/网络全套。独立双审先列原正常/边界/失败预期，再审
精确candidate与断言来源；必要finding未闭不accepted。

输入/Scope/验证实变先停并更新计划。读取失败只保最小诊断；publisher/
current/安全/许可/执行或隔离前置未知时停止安装/执行/解码，仍可交付
已核供给和明确未闭条件。静态requirement失败不改预期来求成功。
Rollback用新显式提交/独立切片，不覆盖用户工作或重写共享历史。
命令停用后按核实清单清理本片无用中转/测试副本，保留必要证据。

## 偏差与剩余风险

十页1187本地链接、十七原对象39,673,767 bytes、全23源成员/212025
ZIP展开字节、十项ZIP守卫、三工具静态正例/三错团队/一篡改反例及
五保护资产/两锁/五false核对通过。旧相关原件/守卫及current/export
各33实际输入未变，旧50+50/四拒绝/九守卫仅复用，无旧全套重跑。
实质独立双审均P1/P2/P3=0/0/0；三十个codec原预期未运行。审查按
原正常/边界/失败预期核原件、断言与有限结论；管理文档增量按覆盖
核对，未变技术输入继续复用有效证据，不提升任何执行或平台前置。

当前无范围偏差。完整ZIP供给不自动补齐独立发行认证、h1/日志验证、
fixture/工具链全部许可或安全；三native并非整Go/runtime/系统闭包。
未闭前置保持安装执行关闭，不提高Veronica来源/current/授权或任何
Contract/Application/平台成熟度，原OpenSSL builder缺口保持。
