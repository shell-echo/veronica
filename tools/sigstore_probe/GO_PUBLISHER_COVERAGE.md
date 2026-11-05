# Go发行身份与最小调用的静态认证范围

[旁签名后续核定](GO_ASC_TRUST.md)补官方主指纹/Go原tar.gz渠道声明及
sqv1.5.0原源/配方；实际公钥身份/子钥/current与.asc验签仍未证，native
verifier未获取/准入，不将本页静态团队关系提升为完整发行认证或运行。

本片复用Go1.27.3 darwin-arm64固定archive和0400 driver，完成候选外
Google团队约束及拟议无文件参数`go version`的有限源码/加载声明核定。
**没有安装或运行Go/SDK，五项准入仍为false。**
见[独立计划](../../plans/CT238_GO_PUBLISHER_COVERAGE.md)及
[原供给核定](GO_TOOLCHAIN_INTAKE.md)。Google团队、Go本版发行授权、整套
文件认证、当前信任与执行资格分别处理，不由本片互相替代。

## 独立身份依据与成熟验证路线

[Chromium固定原分析器](https://github.com/chromium/chromium/blob/7f9b94cf197baa197678101d7cca2c9d0cd13aca/chrome/browser/safe_browsing/incident_reporting/binary_integrity_analyzer_mac.cc)
明确将EQHXZ8M8AV用于Google的Developer ID Application团队。原文6389
bytes，SHA256 `0a839135abd6839d56bc382aff99054f7ccd4a77553633575f98365468cc42f3`。
它独立于待验证Go文件，但产品范围是Chrome，不是Go1.27.3的发行委任。
同修订branding.gni公开分支为Chromium/PLACEHOLDER；未用旧搜索片段中的
Google branding替代当前原文件，也未把Chrome Identifier套给Go。

| 成熟路线 | 本片选择与未证前置 |
|---|---|
| 系统codesign静态requirement | 采用Apple锚、Developer ID Application类型和候选外Google团队约束；只认证一份driver的该静态关系 |
| 官方archive旁文件 | 精确[原.asc](https://dl.google.com/go/go1.27.3.darwin-arm64.tar.gz.asc)的HEAD/GET均200；取得833-byte ASCII armored签名，SHA256 `49cdba96f89bc9b8f39851992a2cdb81b595bdfb92eb9a8e4a422c1701c32640`。尚未核独立发行密钥/适用范围或用已准入验证器验证，不能从其keyID反选信任根 |
| gorebuild | [原机制](https://go.dev/blog/rebuild)需要独立构建链，并剥离macOS签名作比较；不是签名主体或本机重建证明，本机未运行 |
| Go自动工具链模块 | [原机制](https://go.dev/doc/toolchain)需可信Go/bootstrap及sumdb；不能循环证明首次Go供给/执行，未调用 |
| 自制密码/文件格式验证器 | 不采用；不为本片实现CMS/OpenPGP/Mach-O/撤销验证器或增加密码依赖 |

旁文件使用系统curl首项-q、默认TLS读取精确公开HTTPS，不自动重定向。
作者保留的执行参数记录显示父进程显式传入的环境仅PATH/LC_ALL，其余
继承项省略；这不是独立子进程环境抓取或网络隔离观测。
最多64KiB，实际普通0400数据。外层armoring存在不等
密码验证、整archive认证或独立根已信任，未运行GPG或其它候选verifier。

Go公开[签名服务接口](https://github.com/golang/build/blob/f3f2a8c6a9ad80562844990a5a769ae8ffc2a5fa/internal/relui/sign/sign.go)
有macOS/GPG等类型及私有GCS请求/状态，
[PKG读取原实现](https://github.com/golang/build/blob/f3f2a8c6a9ad80562844990a5a769ae8ffc2a5fa/internal/task/darwin.go)
选择bin/pkg/tool下的普通可执行成员。当前公开代码不是本版实际签名任务
回执或原密钥委任，不能据接口能力推断本archive已完成适用签名链。

## 同一driver的实际正反校验

原件仍为16106304 bytes，SHA256
`aa355b078a81158d418079a3f8c776719eb99cc6f527e39ffa3250c66566aafb`，
源mode0755，私有数据0400；不是一次安装。原件/篡改副本与旧收据同字节。

在新调用前固定候选外团队材料及requirement：Apple generic anchor、
Developer ID中间/叶证书OID存在、leaf subject.OU等于EQHXZ8M8AV。
显式requirement不含从Go原件观察反选的Identifier/CN或候选DR。

| 系统严格静态校验（含all-architectures） | 实际结果 |
|---|---|
| 原件＋独立Google团队要求 | exit0 |
| 同一原件＋错误团队AAAAAAAAAA | exit3；文件完整/自身DR通过，显式团队要求不满足 |
| 旧等长单字节篡改副本＋原Google团队要求 | exit1；code/signature已修改 |

三例是系统读取数据，不是Go/SDK运行测试。

依据[Apple原说明](https://developer.apple.com/library/archive/technotes/tn2206/_index.html)，
静态签名关系不代替特定策略。未运行spctl、公证或强制在线撤销评估，未
更改Keychain/信任；不能由exit0宣称当前Go发行委任、当前撤销或安全通过。
本片新增的是独立Google团队约束，不是完整Go发行认证。

## 最小拟议调用的文件与边界

目标仅为后继可能的`go version`无文件参数调用，本片不建立运行profile。
已读源码支持以下范围，**不是完整包初始化、实际文件访问或进程闭包证明**。

| 对象/路径 | 原依据、已知关系与缺口 |
|---|---|
| go/bin/go | 唯一完成上述团队约束的候选native文件；包含已编入代码。固定源分析不等完整源到二进制重建证明 |
| /usr/lib/dyld及四个系统依赖 | 系统otool实际load commands列出dyld、libSystem.B.dylib、libresolv.9.dylib、CoreFoundation、Security；均为声明路径，不是实际解析/系统文件认证或其传递闭包。未见LC_RPATH/LC_DYLD_ENVIRONMENT，不据此排除DYLD环境或其它加载行为 |
| 原平台声明 | 同一otool观察LC_BUILD_VERSION为macOS13.0、SDK26.2；不是本机ABI/执行通过 |
| GOROOT与go.env、GOENV指向配置 | 原归档cfg的EnvFile/initEnvCache/findGOROOT可读用户go/env及GOROOT/go.env，探测路径/pkg/tool目录；main还检查GOROOT目录。不能把一个裸driver当可用GOROOT，或把目录探测当编译器已执行 |
| 版本handler | [同修订version.go](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/version/version.go)无file时取runtime.Version/GOOS/GOARCH，另有TestVersion分支；不会沿该handler的有file分支递归扫描/读buildinfo。显式-m/-v/-json无file有错误路径，GOFLAGS来源有特例，不视为通用任意参数命令 |
| handler前的调用/环境 | 原main先做telemetry、toolchain.Select、telemetrystats.Increment，再invoke；invoke有buildcfg.Check、envcmd.MkEnv、GOFLAGS处理及可选trace写入。无参数handler简单不抹去此前路径；未声明这些可选trace在本命令必达 |
| workspace/模块观察 | [原telemetrystats](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/telemetrystats/telemetrystats.go)会调用WillBeEnabled/FindGoWork；[原modload](https://github.com/golang/go/blob/2aae1000ea1d4b28923b96db28acf4e3b99d6aff/src/cmd/go/internal/modload/init.go)按GO111MODULE/GOWORK分支处理，默认workspace查找向父目录做Stat，GOWORK=off分支返回空。不是声称该统计路径读取go.work内容；GOTOOLCHAIN=local单独不能排除这种查询 |
| telemetry与运行时/系统面 | 复用已核mode/dir/start路径，配置/计数/sidecar及系统依赖仍需实际隔离；原Unix统计另有uname查询。未测试所有包init、环境变量、传递系统库、文件/网络/子进程范围 |
| gofmt与pkg/tool下八个native工具 | 没有新取出/校验或运行；上述handler分析不是SDK编译/链接或这些工具的认证准入，也不证明整个初始化闭包绝不触达其它对象 |

因此“只需认证一个文件即可运行”尚不成立。后继即使限制GOTOOLCHAIN、
GOENV、GOWORK，也仍需原发行认证、适用许可/安全和实际验过的独立首运行
隔离，不能用变量名称或源码分析代替验证。

## 当前交付与后继

新增十四份固定原文本（Go七、build四、Chromium三）核bytes/SHA/Git blob，
目录元数据保存为原选行摘要；另保留.asc原文本及两次HTTP收据。原许可
及Chromium/build原LICENSE只支持所读材料上下文，不形成工具链全许可
或安全结论。没有新增第三方源码/许可全文到tracked内容，也未改变旧库存。

已证单driver候选外Google团队约束、错误身份/篡改拒绝、原.asc可达及有限
调用覆盖。仍缺Go本版独立签名根/适用性与原.asc密码验证、当前信任/撤销、
完整许可/安全及成熟首运行隔离。后继优先核**该精确.asc的独立信任根与
成熟离线验证器前置**，不从旁文件自选根，不立即运行Go。未知保持安装/
执行关闭，原五false；本片不产生Veronica来源/current或提高平台成熟度。
