# 完整 Snappy 模块的隔离供给

[后继有限h1与checkpoint核定](SNAPPY_H1_CHECKPOINT.md)单列当前
两转录/两签名范围及发行元数据覆盖；受限用途执行前双审、24测试、
两h1及两树签名通过，执行后实质独立双审均0/0/0。以下
隔离供给证据仍有效，不能用HTTP或GitHub verified补完整认证。

保持[静态单候选](SNAPPY_DECODER_PREFLIGHT.md)：github.com/golang/snappy
v1.0.0，固定Git修订43d5d4cd4e0e3390b0b645d5c3ef1187642403d8。
已取得完整module ZIP并核全部成员，**没有安装/import/执行模块、
解码Snappy body或解析bundle**。完整供给只是字节与有限原源关系，
不等发行认证、完整许可安全或执行准入；五项准入false保持。

## 成熟供给路线与精确原件

选择[官方module proxy协议](https://go.dev/ref/mod#module-proxy)的
固定ZIP/.info/.mod；GitHub源码archive是另一制品，不能代该module
分发格式或checksum。手工裁剪五个Go文件不构成完整模块。成熟Go
下载/校验机制仍需已准入Go，不能为首次执行循环自证；本片不实现
通用sumdb、透明日志或密码验证器；固定h1薄适配及成熟密码用途
范围单列在当前核定。

| 原件 | 实际大小 / SHA256或固定字段 |
|---|---|
| [v1.0.0.zip](https://proxy.golang.org/github.com/golang/snappy/@v/v1.0.0.zip) | 79,639 bytes；d712fef567e361d17e879f80ea53ebfdf529185a6bc74a2aa1996133ddd0a930 |
| [v1.0.0.mod](https://proxy.golang.org/github.com/golang/snappy/@v/v1.0.0.mod) | 32 bytes；f56debc9765b8492979fefa31209b67c9627d90e2469c6159c940daf6d249905；只声明module，无require/go/toolchain指令 |
| [v1.0.0.info](https://proxy.golang.org/github.com/golang/snappy/@v/v1.0.0.info) | 190 bytes；Version=v1.0.0，Time=2023-12-25T22:57:46Z，Origin.Hash等于固定修订 |
| 原源关联 | ZIP的23个普通文件，实际展开212,025 bytes，逐一等于固定Git树blob；另用成熟Git hash-object对23份数据交叉核对 |

`.info`的Origin.VCS为git、URL为github.com/golang/snappy，**Ref为
refs/heads/master，并非发行tag**。Version/Hash与候选外已锁原tag的
内容关系分别核对，不把master当前HEAD当发行授权或自动跟随它。
Time是返回的元数据，不称签署/发行时点。完整成员集合与固定Git树
相同，不由新ZIP内容反选预期树；没有下载或执行另一版本。

## ZIP读取边界与已有源码复用

[Go ZIP规范](https://go.dev/ref/mod#zip-files)与本片精确对象政策分别
适用：这里只接受既定23个普通文件，目录条目也停止；这是更窄的
读取政策，不是通用Go模块ZIP合规判定。核固定module@version前缀、
规范相对路径、重复/大小写冲突、链接/加密/压缩方法、声明与实际长度，
由成熟CPython zipfile读取并校CRC；输入8MiB、4096成员、单成员16MiB/
实际合计64MiB上限。没有extractall、可用module目录或Go缓存写入。

十项本地守卫测试覆盖正常/完整集合、错误前缀/危险路径、重复或大小写
冲突、链接/目录/不支持方法、字节/成员/单文件/总量边界、CRC破坏、
固定源不匹配、原始NUL/加密标志，以及rawsnappy文件仍是不透明字节。
这些是ZIP读取与来源关系检查，**不是codec、Go或产品运行测试**。

旧五个noasm同包Go文件以及go.mod/LICENSE/AUTHORS/CONTRIBUTORS与
ZIP对应成员逐字节相同，原格式/调用/初始化的静态证据按覆盖复用。
库原三十个TestDecode预期没有执行；本片未解码module中的rawsnappy
fixture，更未触碰[原attestation压缩body](GH_BUNDLE_SUPPLY.md)的认证边界。

## checksum声明与独立信任缺口

[sum.golang.org单版本lookup](https://sum.golang.org/lookup/github.com/golang/snappy@v1.0.0)
返回以下声明：

- module：h1:Oy607GVXHs7RtbggtPBnr2RmDArIsAefDwvrdWvRhGs=
- go.mod：h1:/XxbfmMg8lxefKM7IXC3fBNl/7bRcc72aCRzEWrmP2Q=

h1是Go模块内容校验机制中的值，**不是ZIP原SHA256**。当前有限适配
已计算两个h1并与这些未认证记录匹配；在请求外固定Go官方默认key，
成熟公开Ed25519接口核两份checkpoint签名通过，具体前置见当前核定。
未运行成熟Go客户端，未验证记录包含/树间一致性，不能称“模块已获
sumdb认证”。TLS、API200、Git blob相等或版本字段也不提供源码发行
委任/current；不把候选元数据自选为独立根或预期。

## 完整供给中的许可与未选内容

完整23成员包括十五份Go/汇编/C++源、六份根元数据/条款及两份fixture。
九份Go源header标Snappy-Go Authors，四份汇编header标Go Authors，
均指根BSD式LICENSE；cmd/snappytool/main.go与misc/main.cpp无独立
版权header，保留根LICENSE/README上下文，不因缺header断言无许可证，
也不补造单文件作者。CLI和C++参考程序不在拟议Decode调用中，不执行
其工具说明、无界stdin读取或C++/libsnappy构建。

testdata/Isaac.Newton-Opticks.txt保留Suzanne Lybarger、steve harris、
Josephine Paolucci及pgdp制作署名；另一.rawsnappy只核原字节关系，
没有解码以推断其内容/条款。根BSD标签不能自动覆盖外部作品/转录权利。
本片核原条款、header/署名与适用范围库存，不把完整字节取得提升为
整module、fixture、Go/runtime或最终binary的完整权利/通知审查通过。

## 当前安全观察与后继

依[OSV精确版本查询接口](https://google.github.io/osv.dev/post-v1-query/)
对Go生态github.com/golang/snappy v1.0.0、stdlib1.27.3及toolchain1.27.3
各一次只读POST，三响应均为{}，未返回条目或分页令牌。保存请求、
原响应和UTC/状态/摘要；这只表示本次指定数据库/版本查询结果，
不等完整通告覆盖、调用适用性、独立current或安全通过。未运行
govulncheck或从空结果排除所有风险；Go canonical数据库/符号与平台
适用性的规则见[原说明](https://go.dev/doc/security/vuln/database)。

下一步须在[Go构建执行前置](GO_BUILD_EXECUTION_PREFLIGHT.md)保持
关闭的条件下补成熟校验/独立发行信任、完整适用许可安全及实际隔离。
即使未来模块解码成功，也只产生与原压缩字节绑定的派生内容，不认证
subject、证书/根/签名或Veronica source/current/授权，不提高平台成熟度。
