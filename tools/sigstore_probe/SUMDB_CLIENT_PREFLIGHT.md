# 成熟 sumdb 客户端的供给与执行前置

[后继Go认证与声明图核定](GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)补
固定tools原元数据与七项声明，并明确PGPy替代不满足现有前置。
仍未运行Go/MVS或包含/一致性，不把metadata和较低回引当已选图。

[固定h1/checkpoint结果](SNAPPY_H1_CHECKPOINT.md)只证明两个内容转录
匹配未认证lookup、两份树签名在预选key下成立；record35106684的
包含性和tree70777543→70782496的一致性未执行。本报告选定后继完整
客户端并核精确供给/源码入口，**没有运行任何Go、SDK、密码或Merkle
调用**。安装、执行、构建、解码与五项全局准入继续关闭。

## 成熟路线与固定版本

| 路线 | 对当前任务的适用性和取舍 |
|---|---|
| Go官方命令的modfetch→sumdb | 原Go1.27.3已有完整调用者，核返回的精确hash并拒缺行；同时引入Go主程序/代理选择/真实缓存与配置、遥测和构建链，既有运行前置未闭 |
| 官方x/mod的sumdb.Client + ClientOps | 选定单候选。已有成熟完整日志认证；公开回调可把网络、缓存、key和seed约束在调用方边界，但仍需可信Go及完整初始化/模块图/资源验收 |
| 低层公开tlog/note API | 提供成熟原语，但需要另建lookup/tiles/timeline协议层，当前没有比完整Client更小且已验的通用适配，不选择此路线 |
| 自定义完整客户端/扩薄适配Merkle | 不接受；已有成熟实现，不能因其Go前置未闭自行复制通用验证机制 |

当前没有已准入的其它完整sumdb客户端；定向搜索结果不证明其它语言
不存在实现。选[官方源码](https://github.com/golang/mod/tree/8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69)
固定修订8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69，与Go1.27.3原
vendor/modules.txt声明的v0.36.1-0.20260813213634-8569e2639ca1一致。
不更新Go/x/mod、不称此版为当前最新、安全或具独立发行授权。

## 完整模块字节与来源关系

| 原件 | 实际大小 / SHA256 / 字段 |
|---|---|
| [固定ZIP](https://proxy.golang.org/golang.org/x/mod/@v/v0.36.1-0.20260813213634-8569e2639ca1.zip) | 188443 bytes；1c72c1f4d7e0261353984d2654ce277643735c805905a476686ec58424e75b0f |
| [.mod](https://proxy.golang.org/golang.org/x/mod/@v/v0.36.1-0.20260813213634-8569e2639ca1.mod) | 86 bytes；5972ad5e59d297086ecad5b2d2c802798682bbd5ff4d5af2702261d1aec79665 |
| [.info](https://proxy.golang.org/golang.org/x/mod/@v/v0.36.1-0.20260813213634-8569e2639ca1.info) | 194 bytes；f868d267b2bdbf7859dbcbdd26ac902f4540639f17af11f025acf57920c7e599；Version为固定版本，Time=2026-08-13T21:36:34Z，Origin.Hash为固定修订 |
| 全成员原树关系 | 133个普通成员，实际展开501592 bytes，完整集合及全部Git blob逐一匹配预先固定树；133份数据又以成熟Git hash-object交叉核对 |
| 原Go archive复用 | 旧archive SHA未变；只选12份SDK生产源、LICENSE及Go调用方sumdb.go共14成员/144208 bytes；其中13份SDK源/条款全部等于本ZIP，没有重跑全归档/native签名 |

.info的Origin.URL为https://go.googlesource.com/mod，VCS=git；固定
GitHub镜像同修订树关系分别核，不将渠道URL或Time当签署/发行时点。
固定[Git commit对象](https://api.github.com/repos/golang/mod/git/commits/8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69)
指向根tree f5d284b9a5e9cbaef59b68d8cbd767be3de72683；已按原对象
内容重构commit并以成熟Git hash-object核得固定commit SHA，同时核
根与21子tree的原生对象哈希。递归tree API顶层sha返回commit参数
别名，不能当根tree SHA；实际关系以该commit→root→各blob链核对。
该commit元数据标unsigned，内容地址关系不形成publisher签名认证。
只有隔离数据，无module缓存、GOROOT/安装或可执行源码树。ZIP读取
核路径/完整成员集/类型/加密/压缩方法、大小/CRC，未extractall。
源归档与Git内容相等仍不证明独立发布权、根current或安全。

原[go.mod](https://github.com/golang/mod/blob/8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69/go.mod)
声明go1.25.0及require golang.org/x/tools v0.44.0（tagx:ignore是注释，
不是Go解析器禁用依赖的指令）。固定SDK生产源import闭包只见stdlib
及x/mod自己的六包，不等完整构建/模块解析闭包；x/tools及可能需要的
模块图元数据/校验和未在本片供给或运行解析，不能称可离线构建。
旧Go1.27.3版本号高于声明下限也不证明已准入或实际能成功构建。

## 真实公共入口和认证顺序

[client.go](https://github.com/golang/mod/blob/8569e2639ca10cf2c77d73ec4eb87a6b8e15ed69/sumdb/client.go)
的NewClient只存ops；首次Lookup才initWork，ReadConfig("key")由调用方
返回预选验证key，ReadConfig("sum.golang.org/latest")返回已知签名树。
成熟库允许空seed作为未签空时间线；本任务后继政策必须拒空seed，
不能丢掉CT248精确checkpoint或从响应反选key。库本身不读取GOSUMDB/
GONOSUMDB环境；Go命令的调用方会读取配置，两条路线不可混称。

Lookup固定module/version后依次：ReadCache或ReadRemote取得lookup→
tlog.ParseRecord→mergeLatest（note.Open/ParseTree和历史检查）→
checkRecord→认证后才WriteCache→只从已认证record正文筛选返回行。
checkRecord使用与当前latest绑定的TileHashReader、StoredHashIndex和
RecordHash比较。TileHashReader校长度、重构树根/父子tiles，全部认证
后才SaveTiles；不以lookup中附树签名直接认证前面的record。

checkTrees通过绑定newer树的TileHashReader计算older.N前缀树根，与
older.Hash比较；分叉时SecurityError并返回ErrSecurity。正常路径
不是简单直接调用CheckTree；ProveTree/CheckTree在该函数的错误证据
生成分支中。不能把API名字存在或错误报告形成当作本任务已验一致性。

**nil error不足以确认目标hash。** Lookup对指定module/version筛行后
可能返回空slice及nil；原TestRejectUnauthenticatedLines特意验证
未认证地附于树正文的其它module hash不会被返回。后继必须要求两个
版本各恰好一条精确预期行并匹配CT248已算h1，拒空/缺/重复/错行。
原Go调用方checkSumDB也核完整期望行，匹配不到时报checksum missing，
不把“SDK返回无错误”归一化为目标记录/供给已认证。

## 两个精确checkpoint如何进入公开API

ClientOps.ReadRemote只用于lookup和tile路径，**Client.Lookup不主动
GET /latest**；ServerPaths含/latest不等客户端会取它。后继需要验证
两个固定checkpoint时，应在独立计划锁定两次隔离实例的ReadConfig：

1. seed为旧lookup内tree70777543的精确note，读取同一固定lookup；
   成熟库对record35106684核该树下包含性。
2. seed为CT248的tree70782496精确/latest，仍读取旧lookup；成熟库将
   旧树检查为newer时间线的前缀，再在当前newer树下认证record。

这是源行为所支持的最小拟议输入映射，不是已实现或已验运行profile。
必须使用已固定key、两note/lookup原件大小SHA和两个明确预期hash行；
不能只给旧seed而声称另一个未进入API的新树已验。没有取tiles，没有
自行推导或实现tile/proof算法，也没有为发现请求先偷偷运行Go。

## 回调、同包初始化与执行前置

ClientOps七回调均是外部责任。ReadRemote无context参数；适配须有
固定origin/path、拒非200/重定向/超限、请求/并发/字节预算及进程回收。
只设Go环境变量不提供OS网络或子进程隔离。ReadCache任意错误均被当
miss并可能触发ReadRemote；partial tile还会尝试full tile，不能声称
一次请求或“缓存错即停止”。ReadTiles每tile起goroutine，库未给本任务
资源预算。WriteCache无error返回；适配若有失败必须以外部sticky失败
状态停止验收，不把缓存写失败藏掉。WriteConfig须原子CAS，冲突可
重试；本任务须独占配置及有界失败恢复。SecurityError必须阻断当前
验收，不吞ErrSecurity、继续用旧成功或允许全局进程副作用。

保守同包源检查覆盖六包/12份生产Go源：sumdb四份cache/client/server/
**test.go**，module两份、internal/lazyregexp一份、tlog三份、note一份、
semver一份。test.go不是_test.go，服务器及签名TestServer API确在同包；
后继不调用NewServer/NewTestServer或签名方法，但不能据此删源或当其
不参与构建。server.go导入net/http/os并有全局lazyregexp；lazyregexp
初始化读取os.Args判断.test，New在测试名下可即时编译。六包未见
显式func init/go:build/go:linkname/go:generate；这是所选源的静态范围，
不证明stdlib传递初始化、网络、entropy或完整系统依赖没有行为。

[Go独立执行前置](GO_BUILD_EXECUTION_PREFLIGHT.md)仍未闭：整archive
发行认证/current、完整GOROOT/工具/stdlib/模块图供给、适用许可安全、
明确构建选择/缓存/网络/子进程和首运行隔离。五false、安装执行关闭；
不运行version/go list/build -n来试可信，也不创建vendor或裁剪源绕过。
原x/mod BSD-3-Clause LICENSE1453 bytes/SHA256
911f8f5782931320f5b8d1160a76365b83aea6447ee6c04fa6d5591467db9dad
与原源保留；所选Go源指根BSD条款。完整模块含测试资产，库存与源
header/条款关系不等所有fixture/stdlib/native/最终binary完整权利
通知闭合。未新增漏洞运行/解析器或安全current判断；新版本/根/能力
需独立索引计划并重核受影响依赖/证据，不自动升级，未来退出可换
已准入完整成熟客户端而不改变Veronica Contract。

## 已证范围与后继

当前只闭合单一成熟路线的精确module字节/源码关系、公共入口/回调/
初始化和停止条件。原五项Client测试的正常lookup、坏tile/起始树、
分叉、GONOSUMDB和拒未认证附行预期仅静态核查，**没有执行**。
真实record包含/两树一致性、独立publisher/current仍未证，既有24测试/
两h1/两树签名只按未变输入复用，不重跑，不提升平台Gate或来源授权。
后继应先关闭可验证的独立Go运行前置和必要模块图/有界输入供给，再
做上面两实例真实验证；不能把此片静态accepted当执行许可或再扩
自制算法。Snappy独立发行授权始终是另一个待闭义务。
