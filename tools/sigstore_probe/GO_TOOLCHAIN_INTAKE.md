# 单一 Go 工具链的隔离供给与执行前置

[后续身份/调用核定](GO_PUBLISHER_COVERAGE.md)补单driver候选外Google团队
约束与两拒绝反例，并取得原.asc；Go本版独立签名根、旁文件密码验证/
当前信任及首运行隔离仍未证，不提升本页供给到安装/执行准入。

本片固定 **Go 1.27.3 / darwin-arm64 官方 tar.gz**，已核实际归档字节和单个
驱动的有限静态签名关系。**尚未安装或运行Go，安装与执行准入继续关闭。**
对应[独立计划](../../plans/CT237_GO_TOOLCHAIN_INTAKE.md)，不是SDK构建通过、
完整发行认证或Veronica来源/current授权。

## 版本、目标与成熟供给路线

所选sigstore-go v1.4.0的
[固定go.mod](https://github.com/sigstore/sigstore-go/blob/be417d95ee77934bb35e808d4f23728d13c70a72/go.mod)
最低为Go1.27.0。官方[发行历史](https://go.dev/doc/devel/release)及
[本片读取的发行JSON](https://go.dev/dl/?mode=json)列出稳定1.27.3；选择同主
系列补丁版本，不把SDK README的Go1.23+测试说明当最低要求。Go1.27要求
[macOS13及以上](https://go.dev/doc/go1.27)，本机只读观察为Darwin/arm64、
macOS27.0.1；这仅满足声明平台条件，未证明完整依赖最低界、ABI或SDK构建。
宿主PATH有Go程序也不代表它已获准入，本次未调用它。

| 成熟路线 | 原供给与取舍 |
|---|---|
| 官方同版tar.gz | 有精确目标/大小/SHA，选作隔离静态数据；不建立GOROOT或安装目录 |
| 官方同版pkg | 原表列69494908 bytes及独立SHA，属于安装器，未获取或运行；它与archive不是同字节制品 |
| Go自动工具链模块 | [官方机制](https://go.dev/doc/toolchain)需既有可信Go/bootstrap，以golang.org/toolchain特殊模块经proxy/sumdb取得；GOSUMDB=off会使该下载无法验证。模块hash不是本tar.gz的SHA，不用于循环自证首次Go执行 |
| gorebuild源码重建 | [原说明](https://go.dev/blog/rebuild)给出成熟复现机制，但仍需已准入构建链；macOS比较会剥离签名，不能把相等当Google签名认证。本机未运行重建器或将每日网页结果记为本机通过 |

## 实际归档、边界与原文件

官方URL的HEAD为302，明确指向下表dl.google.com目标；未自动跟随任意重定向。
元数据与实际数据均使用系统curl默认TLS，只读公开URL，不使用curlrc或继承
凭据/代理配置。下载表是发行方声明，连接与摘要相同不单独证明完整发行链。

| 固定项目 | 已核值 |
|---|---|
| 原文件 | [go1.27.3.darwin-arm64.tar.gz](https://dl.google.com/go/go1.27.3.darwin-arm64.tar.gz) |
| 实际bytes / SHA256 | 68196737 / `dd3908cf20959d798c1e06ebe5b72213f0505ce01373b40ce3110975a6cd99c2` |
| 原VERSION | go1.27.3，time 2026-10-19T22:20:36Z |
| 归档成员 / 声明内容总bytes | 17373 / 240004670 |
| 实际gzip展开流bytes | 252800000；低于1GiB上限 |
| 原文字段/源码及driver的隔离保存 | 32个成员，全部普通0400数据文件；原执行mode仅记元数据 |
| 未逐个认证的其它native工具 | 8个pkg/tool/darwin_arm64成员，未提取为运行环境 |
| 命名许可/版权/专利入口 | 38个，文件名计数不等于完整license/header/适用性清单 |

路径逐项核规范相对go/前缀、无父级/绝对路径、无规范化冲突；只含普通
文件/目录，没有解引用链接或任意解包。压缩80MiB、实际展开1GiB、50000
成员与单成员128MiB守卫通过；只把一个driver保存成无执行位的.macho数据，
其余所选源码为平面文本，没有可用GOROOT、宿主PATH变更或Go配置写入。

原[Go tag](https://github.com/golang/go/tree/2aae1000ea1d4b28923b96db28acf4e3b99d6aff)
对应go1.27.3。VERSION、LICENSE、PATENTS、go.env、Go主入口、toolchain/select、
telemetry/mode与telemetry/dir八份固定Git原文件与归档成员逐字节相同；
另核同修订envcmd/env.go原blob。它们支持有限源关系，不是完整源重建证明。
HTTP读取十次成功；说明页曾出现一次HTTP/2错误，原失败记录保留，只对
未完成说明页用HTTP/1.1续读，归档未重取。GitHub连接器一次暂时传输失败
后恢复，不将读取失败写作原材料不存在。

## 单个驱动的静态签名及认证限度

| 项目 | 实际观察/校验 |
|---|---|
| 原go/bin/go | 16106304 bytes，SHA256 `aa355b078a81158d418079a3f8c776719eb99cc6f527e39ffa3250c66566aafb` |
| 原mode / 私有数据mode | 0755 / 0400，未运行 |
| 系统显示的签名主体 | Developer ID Application: Google LLC，TeamIdentifier EQHXZ8M8AV，Identifier org.golang.go；只记原签名观察，不从该值反选预期 |
| 系统静态原件校验 | codesign严格校验及预先指定的anchor apple generic要求exit0 |
| 控制反例 | 同大小driver副本仅翻转offset4096的一字节；相同严格/anchor要求exit1，诊断为签名已修改；副本也无执行位 |

[Apple签名说明](https://developer.apple.com/library/archive/technotes/tn2206/_index.html)
区分代码完整性、requirement与具体策略的信任判定。本片没有执行spctl、
notarization、当前撤销或系统策略准入，也未修改Keychain/信任。只校一个
driver不认证另八工具、gofmt或归档数据。旧Go公开样例中的Google身份不是
本版整树/当前发行的独立预期；完整publisher绑定及覆盖范围仍需核定。
正/反例仅支持这份数据的静态签名约束，不能提升安装或Go执行资格。

## 执行前置：原默认值不能当隔离承诺

| 原材料/可见路径 | 已核行为与后继要求 |
|---|---|
| [go.env](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/go.env) | 原默认GOPROXY=https://proxy.golang.org,direct、GOSUMDB=sum.golang.org、GOTOOLCHAIN=auto。未来必须锁定实际工具链/环境与调用范围，禁止未知自动切换；本片未运行Go下载或解析模块 |
| [toolchain.Select](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/toolchain/select.go) | 可读Go配置、当前module/workspace，查PATH或取工具链；GOTOOLCHAIN=local的固定选择不替代其它初始化/副作用隔离 |
| [Go主入口](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/main.go) | 常规入口在命令分派前有telemetry.MaybeChild、counter.Open、toolchain.Select与telemetry.MaybeParent调用；counter/Parent受telemetry off命令特例控制，不声称每个分支均必达。本片没有用go version冒充无初始化的只读证明 |
| [telemetry模式](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/vendor/golang.org/x/telemetry/mode.go)与[模式目录](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/vendor/golang.org/x/telemetry/internal/telemetry/dir.go) | 使用UserConfigDir/go/telemetry/mode；读失败默认local，可有本地写入。on/local/off各自语义不能混用；GOENV=off不是该模式文件的隔离控制 |
| [envcmd派生项](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/envcmd/env.go) | GOTELEMETRY来自telemetry.Mode，GOTELEMETRY/GOTELEMETRYDIR列为不能修改项；不能只设同名变量就声称已证禁用。未来需成熟、实际验过的无上传/无宿主状态污染边界，不能只依赖test hook |
| 未来首个有限probe | 先完成所用文件的认证/许可/安全前置及可审阅的隔离配置，再限定单次命令、目录/文件/网络/子进程范围、超时与清理；本片未准备安装、运行Go或宣称该profile已成立 |

上述是所读源码的路径与风险范围，未实测所有环境分支或证明版本命令零
副作用；不修改宿主遥测模式来取得“通过”。更不能用该工具链的未来能力
覆盖sigstore-go全依赖/原tsp权利或Veronica原来源认证。

## 许可、安全、当前结论与恢复条件

原[LICENSE](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/LICENSE)
保留Go Authors版权、源/二进制通知及非背书条件；
[PATENTS](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/PATENTS)
是另有条件的专利授权。两原文件已与实际归档对应，未新增重复正文；38个
命名入口及其余vendor/源header的适用义务尚未完成，不以根BSD标签覆盖全部。

[1.27.3发行修订](https://go.dev/doc/devel/release)及
[原安全说明](https://go.dev/blog/emudhra-incident)包含x509修订；选择补丁版不
等于当前全stdlib/工具/SDK依赖漏洞已排除。本片未运行govulncheck、重建、
模块解析或SDK测试，没有独立完整发布认证或安全通过结论。

当前已完成单一archive实际供给关系、根原文/默认值与一个driver的静态
签名正/反例。仍缺整套实际会用文件的publisher/当前信任覆盖、完整适用许可/
安全核定及成熟首运行隔离；这些缺口关闭前，Go和SDK的安装与执行继续
关闭，原五项准入false。后继先选单个剩余认证或隔离前置，另立有限计划；
版本或源输入改变必须重新核定，不沿本片自动更新或运行。
