# 成熟 Snappy 块解码器的静态前置

本页只选择后续受限解码候选并核源码条件。保持
[唯一13,613-byte压缩原件](GH_BUNDLE_SUPPLY.md)及其SHA256
`a4d262a995b260c11eecf7af0097c0f77fcdac06a1c9a1eeba26391e69412e9b`，
声明13,987仍不是实际展开量。**未运行codec、解码body或解析bundle**；
完整来源/current/安全及执行前置未闭，安装执行关闭、五项准入false。

[完整module供给](SNAPPY_MODULE_SUPPLY.md)已核实际ZIP全23成员原源
关系；[Go构建前置](GO_BUILD_EXECUTION_PREFLIGHT.md)另补三工具静态
关系与未闭执行条件。它们不把本页源码条件或原测试预期提升为实际解码。

## 成熟路线与单候选

| 路线 | 与本次窄目标的关系 |
|---|---|
| gh原Snappy wrapper / compress1.20.3 | 实际转交S2.Decode，可读Snappy但也有S2扩展。直接跑gh还有初始化/认证等宽边界；不能把“兼容Snappy”当仅接受Snappy |
| golang/snappy v1.0.0 | 选为后续单候选。成熟块Decode、原生纯Go/noasm分支、无第三方module require；仍需可信Go与完整供给/许可安全/源码发行认证，不因包小而准入 |
| SnappyJS0.7.0 | [上游包说明](https://www.npmjs.com/package/snappyjs)为纯JS，Node使用要求10+；本用途未有准入JS宿主/包供给。换生态没有消除执行来源前置，未引入或执行 |
| 自制或转译codec | 已有成熟块实现可满足目标，没有采用理由；不实现literal/copy或把源码模拟结果当测试 |

golang/snappy的[原tag](https://github.com/golang/snappy/tree/v1.0.0)解析为
`43d5d4cd4e0e3390b0b645d5c3ef1187642403d8`，以下源码均锁该修订。
[go.mod](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/go.mod)
只声明module路径，无go/toolchain/require指令；这不是任意Go版本兼容
或运行零依赖证明。本选择是候选外的读取策略，不修改gh依赖锁，也不
声称它就是gh2.103.3实际编入的解码器。

## 函数、包和初始化必须分别核

后续拟议目标为darwin/arm64、gc、显式`noasm`，只调用块`Decode`，
不调用framing `Reader`、编码器或CLI。以下是按原目录/文件约束的
**源码选择预期，尚未执行Go构建或go list**：

| 所选同包文件 | 大小 | 直接import/作用 |
|---|---:|---|
| [decode.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/decode.go) | 6431 | encoding/binary、errors、io；头部/分配/块入口与未调用Reader |
| [decode_other.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/decode_other.go) | 3471 | 无import；noasm的literal/copy实现 |
| [encode.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/encode.go) | 9304 | encoding/binary、errors、io；同包参与选择，函数不在拟议调用链 |
| [encode_other.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/encode_other.go) | 8216 | 无import；同包noasm编码实现，不从供给/许可清单漏掉 |
| [snappy.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/snappy.go) | 3954 | hash/crc32；常量、格式说明及包级crcTable初始化 |

五文件共31,376 bytes，直接import去重为四个标准库包。没有第三方
module import、cgo或显式init函数；但包级四个decode错误值、编码器
errClosed以及`crc32.MakeTable`会初始化。只调用Decode不能排除它们，
标准库/Go runtime自身初始化、系统或机器码范围也未因直接import少而闭合。

两个`*_other.go`的旧式build约束以noasm为一个可满足选项；两个
`*_asm.go`及arm64两份`.s`均有`!noasm`约束，因此在上述拟议目标
下排除；amd64汇编另因目标架构不选。测试文件及cmd/misc目录不属于
普通包构建选择，不生成或运行测试binary。这里不自行裁剪/移植源码；
编译、链接、标准库闭包与实际工具链选择须由后继成熟Go机制验证。

## 格式、分配与拒绝边界

依据[既有固定Google块格式](https://github.com/google/snappy/blob/946606459314e55d029c85f9a8c46f8809467f0f/format_description.txt)
及上述原源码，以下仅为静态条件，不是已运行codec的通过结果。

| 正常/边界/失败 | 原条件与后续适配要求 |
|---|---|
| 块与stream | Decode是block入口；NewReader处理framing。不得为同一原件自动尝试多格式/实现来获得成功 |
| 头部与分配 | decodedLen使用binary.Uvarint，核读取成功及值<=uint32；32位另拒大于int32。它没有显式n<=5；须保留现有至多5字节、1至2MiB政策守卫，不能仅调DecodedLen后不设上限 |
| 无重叠输入 | Decode要求src/dst不重叠；dst不足时先按声明分配。后继必须先核固定压缩文件大小/hash和前缀上限，再分配独立目标；不能先Decode再检查输出大小 |
| literal与截断 | 各长度字段先核源界，literal同时核剩余源/目标空间；copy1/2/4先核需要的offset字节。uint32长literal及目标不足不准绕过 |
| offset与copy | noasm分支拒offset<=0、offset大于已输出量和copy超过剩余目标；重叠copy按向前逐字节语义处理，不能替换为普通不等价copy |
| 完成条件 | 循环消费整个body；末尾d必须等于目标长度。少产出被拒，额外输入仍须逐tag检查，不能只读到期望长度便忽略尾部 |

[compress1.20.3的S2纯Go分支](https://github.com/klauspost/compress/blob/b946d41b75cee10ea255ced85179e5224748a023/s2/decode_other.go)
在copy1的toffset为零时保留上一offset并解释repeat扩展；固定Snappy
格式规定offset非零。不能用未调用的S2分支去断言本机gh实际机器码行为，
也不能把golang/snappy在该处的拒绝提升为已排除全部安全风险。

## 原测试预期与未运行范围

[上游snappy_test.go](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/snappy_test.go)
的TestInvalidVarint、TestDecode提供独立原样例：截断/uint64及uint32
溢出、literal源/目标不足、三种copy字段截断、offset0/越界、声明长度
不一致均预期ErrCorrupt；offset1/2的重叠copy分别有明确输出。它也
允许空块，后继适配器可因本片唯一非空对象政策拒空，不能改称库缺陷。

这些原预期可供后继成熟测试机制使用；本片只核它们与对应源码分支的
关系。**没有执行上游测试、生成自制codec或产生“解码成功/失败”回执**。
六字节冗长varint应由外部五字节政策拒绝，不把上游未包含的该用例说成
已有上游测试。现有读取守卫测试只有其原范围，不等codec兼容验证。

## 精确原源与许可范围

连接器返回UTF8原文本按大小/SHA锁定，与固定目录的Git blob身份核对；
这支持有限Git内容关系，不是独立wire字节或发行身份/current认证。
完整module ZIP及其有限原源关系见[供给核定](SNAPPY_MODULE_SUPPLY.md)；
没有执行构建或复现原制品，原tag可达和内容hash不构成签名、sumdb
或独立预期授权。

五个所选Go文件均保留Snappy-Go Authors的版权和根许可指向；
[根LICENSE](https://github.com/golang/snappy/blob/43d5d4cd4e0e3390b0b645d5c3ef1187642403d8/LICENSE)
为BSD三条件式原文：源码保留版权/条件/免责声明，binary分发在文档或
材料中保留，禁止未经许可借Google/贡献者名背书。原AUTHORS和
CONTRIBUTORS一并保留，无本地修改/移植。未选arm64汇编header为
The Go Authors，仍指同根许可；不能把它们归为Snappy-Go Authors。
本片只核这些原文本与所选源码的许可关系，不声称完整module制品/
Go/runtime/最终binary的完整通知、权利或安全审查通过。

## 后继与仍未闭前置

选择golang/snappy1.0.0的Decode/noasm作为单一后继候选，保留外部
五字节及分配前上限；不直接准入它。完整ZIP字节/23成员关系已另核，
仍须补h1/日志及候选外发行来源/当前性，以及[Go构建前置](GO_BUILD_EXECUTION_PREFLIGHT.md)
中的工具/初始化/系统/网络隔离。完整许可/通告适用性和实际
构建、原格式正常/边界/失败验证分别待闭，未知继续关闭安装和执行。

即使后继解码通过，也只产生与原压缩数据绑定的派生内容，不认证
subject、证书/根/签名、透明日志/时间/current或Veronica source/
授权；验签仍须已准入成熟验证入口。本片不提高C1/Contract/
Application/平台成熟度，也不补原OpenSSL builder缺口。
