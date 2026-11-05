# 单模块离线构建的 Go 执行前置

[当前发行验签/模块声明输入](GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)补
替代verifier的实际拒绝原因与tools0.44七项require原件。声明图不等
resolved graph或独立Go准入，禁止安装执行/构建/解码的前置保持。

[官方sumdb客户端前置](SUMDB_CLIENT_PREFLIGHT.md)选择固定完整
x/mod Client，模块go1.25.0/x/tools声明与源码import分别核；没有
运行Go或解析完整模块图，本页独立发行/系统/隔离前置继续阻断。

[h1/checkpoint有限核定](SNAPPY_H1_CHECKPOINT.md)不补Go执行前置。
固定两个h1及树签名已经通过，记录包含/一致性及独立发行权/current
仍须分别关闭；本页目标安装、执行、构建和解码继续关闭。

复用[固定Go1.27.3 darwin-arm64 archive](GO_TOOLCHAIN_INTAKE.md)与
[单driver团队/初始化证据](GO_PUBLISHER_COVERAGE.md)，针对
[完整snappy1.0.0模块](SNAPPY_MODULE_SUPPLY.md)的后继gc/noasm构建核
更实际的工具范围。**没有安装、运行Go/编译器/SDK、构建或解码**。
静态数据关系已补，执行准入仍未闭，五项准入false保持。

## 原供给复用与三个新增工具

旧68,196,737-byte archive实际SHA256仍为
dd3908cf20959d798c1e06ebe5b72213f0505ce01373b40ce3110975a6cd99c2。
旧全归档17,373成员/路径/展开检查、driver正反例按相同输入复用，
未全量重跑或重取。仅从原archive增量隔离三工具及核五份源字节，
八个所选成员合计39,564,615 bytes；五源与固定Git文本同字节。
三native保存为平面0400数据，不保持源执行mode0755，没有GOROOT、
PATH或运行环境恢复。

| 原archive成员末段 | 实际bytes / SHA256 |
|---|---|
| pkg/tool/darwin_arm64/asm | 5,360,144；4165876f4b0a389293cd05392c09ef197f36111edf5b6146e870a05dd3c26a90 |
| pkg/tool/darwin_arm64/compile | 27,101,744；4d0bd4c1880e3d575827a72ac66b0f117b31da0aff1fe44f03a54c7ffb3c8ae3 |
| pkg/tool/darwin_arm64/link | 6,897,888；9674eaf9854e44afd7331046d14429f914bf9838f48e9ed77793e0686e45d4b2 |

复用候选外Chromium固定原声明中的Google团队EQHXZ8M8AV，预先固定
Apple generic anchor/Developer ID证书OID/leaf OU要求，不用候选
显示的团队/Identifier/DR反选预期。系统codesign的三原件严格静态
校验均exit0，三个错误团队均exit3；compile等长副本仅翻转offset4096
的一字节，同一原要求exit1。系统工具只读候选数据，未执行候选native。

三工具的otool加载声明均含/usr/lib/dyld、libSystem.B.dylib及
libresolv.9.dylib，minos13.0、SDK26.2；未见LC_RPATH/LC_DYLD_ENVIRONMENT。
这不是实际加载/系统库认证或传递ABI闭包，也不能排除环境加载。
Google静态关系不是Go本版发行委任、整archive认证、公证/撤销或
current信任；没有spctl/在线撤销、Keychain或系统信任修改。

## 固定源码显示的构建边界

原修订仍为2aae1000ea1d4b28923b96db28acf4e3b99d6aff；五份新增源
均与同一archive对应成员匹配，以下是静态条件，不是实际依赖图。

| 原源 | 已核关系与未闭条件 |
|---|---|
| [work/gc.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/work/gc.go) | gc经base.Tool调用compile/asm/link，并可加BuildToolexec；asm还读GOROOT/pkg/include。认证一个go driver不足以覆盖构建 |
| [work/buildid.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/work/buildid.go) | toolID通过exec.Command运行工具的-V=full取得ID；工具ID探针同样是候选执行，不能先探针再决定是否可信 |
| [base/tool.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/base/tool.go) | ToolPath按build.ToolDir与后缀求路径并Stat；Toolexec会影响缺工具分支，必须核实际版本/文件和包装程序，不凭路径名字认定身份 |
| [work/build.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/work/build.go) | -compiler、-tags、-mod、-pgo、-toolexec均会改变范围；PGO默认auto可读default.pgo，off语义才是关闭PGO。readonly/vendor不是“无需校验/绝不联网”的总证明 |
| [work/exec.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/work/exec.go) | 有cgo/外部C工具、cover、vet与缓存/文件相关路径；本片没有运行实际包选择或排除全部分支。不能由选三工具断言完整子进程集合只有三项 |

拟议库noasm只排除其自身对应汇编选择，不排除Go runtime/stdlib汇编。
本片未运行go list、go build -n、go version或工具-V探针；干运行/版本
名称不使Go driver初始化消失。没有手工构建vendor、module cache或
自行裁剪Go源码，后继实际范围须由已准入成熟机制及受限环境验证。

## 执行前必须分别关闭的条件

| 前置 | 当前事实与停止项 |
|---|---|
| module精确供给与认证 | 完整ZIP/23成员原源关系、两个h1及固定默认key下两checkpoint签名已核；记录包含/一致性、根current与发行委任未证，不用checksum或树签名自证记录 |
| Go必要文件覆盖 | driver已有有限团队关系，新增三工具也通过同一静态关系；完整GOROOT数据、stdlib、include、其它可能工具和系统依赖未完成同等供给/许可安全/信任闭包 |
| 本版独立发布与current | 原.asc及候选外根声明存在，成熟verifier/适用根与密码认证未闭。Google团队/原API列出该版本不等本版委任、当前撤销或整树来源 |
| 环境/工作区/副作用 | 旧main/toolchain/telemetry/env源证据继续有效；GOTOOLCHAIN=local、GOENV=off、GOWORK=off各只控对应行为。GOENV=off不关闭遥测，不能仅设GOTELEMETRY同名变量声称已禁用 |
| 拟议离线构建 | 需锁gc/noasm、PGO/cgo/coverage/包装器等选择，并证明实际标准库、子进程与网络范围；GOPROXY/GOSUMDB=off不完成首次module认证或OS网络隔离 |
| 读写与运行限制 | 需成熟且实际验过的配置/缓存/临时目录、输入只读、网络与子进程限制、超时/确认回收及失败恢复；本片没有运行profile或新配置，不用参数记录冒称独立环境观察 |
| 完整许可与安全 | 根LICENSE/PATENTS和此前38个命名入口不等全部vendor/stdlib/工具/fixture通知与权利闭合；精确OSV三个空响应不等全部通告/符号/平台适用性或安全通过 |

[官方发行JSON](https://go.dev/dl/?mode=json)本次返回仍列go1.27.3与
go1.26.10 stable，前者darwin-arm64 tar.gz的大小/SHA与旧原件相同。
这是本次官方渠道声明观察，未换版/重取archive，不提升独立current。
OSV响应、请求和有限安全边界见[模块供给](SNAPPY_MODULE_SUPPLY.md)；
没有govulncheck、重建或实际执行适用性排除。

## 当前结论与后继

本片闭合的是完整module字节/固定原源关系、三个新增Go工具的有限
静态身份关系，以及后继构建范围的明确前置清单。上述任一必要信任/
current/许可安全/隔离未知时，**停止安装、执行、构建和解码**。
后继优先核成熟验证机制下的module/Go独立认证与可审阅首运行边界，
不以连续静态检查或空通告结果凑成执行批准。原attestation/根/签名/
Veronica来源授权与OpenSSL builder缺口仍独立，不提高平台成熟度。
