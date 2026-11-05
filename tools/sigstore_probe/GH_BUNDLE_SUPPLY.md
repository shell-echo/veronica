# 单一 gh user attestation 压缩原件供给

固定gh2.103.3/macOS arm64 ZIP SHA256
`d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062`，
14,106,091 bytes。[候选外发行声明与原索引](GH_PUBLISHER_ROOT.md)继续
作为独立于待取内容的读取预期。现已取得唯一选定的压缩对象作为0400
隔离数据；**没有解码body、解析bundle或密码验签**。所有目标安装/
执行继续关闭，采集表五项准入保持false。

## 精确对象与已证明范围

| 输入或原件 | 本片核定 |
|---|---|
| 既定选择 | repo_id212613049、initiator=user；不选同页initiator=github，也不把两种声明合成一次通过 |
| 固定host/path | `tmaproduction.blob.core.windows.net`；`/attestations/212613049/2026/10/26/60065904.json.sn`，来自既有候选外API观察，不从新内容反选 |
| 新鲜API索引 | 一页两项；1,067 bytes，SHA256 `4636e80a903281bc3a3efccdf41562612913fb818b9d675b80bf449cf0378f34`；只按同一ZIP摘要查询，不作为签名subject匹配证明 |
| 实际压缩原件 | 13,613 bytes，SHA256 `a4d262a995b260c11eecf7af0097c0f77fcdac06a1c9a1eeba26391e69412e9b`；这是实际字节指纹，不是候选外预先认证的内容摘要 |
| 长度前缀 | 前两字节`a3 6d`，按选定Snappy块格式解释为声明长度13,987；没有分配该大小缓冲或证明实际展开长度/格式合法 |

源API为
[固定ZIP摘要入口](https://api.github.com/repos/cli/cli/attestations/sha256:d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062?per_page=10)，
版本显式2022-11-28、Accept为application/vnd.github+json。索引与原
对象分别一次GET返回200，没有重定向或重试，没有取得另一blob。
对象原件与原API按收到字节保存；临时SAS查询授权只留在0400原响应，
不写入tracked文本/展示索引或curl命令参数，不将派生脱敏记录冒充原文。

本片闭合的是一次受约束定位到实际压缩字节的供给。API查询、repo_id、
SAS有效时段、HTTP200与本次SHA都不证明发布者/工作流/证书/内容可信，
也不能证明压缩内容的subject就是该ZIP。没有因为路径末段相同或API
成功而提高current、来源授权或完整构建链结论。

## 请求与资源边界

系统curl使用首项-q、默认TLS、显式PATH/LC_ALL子环境，无用户凭据、
自动跳转或HTTP自动解压；临时URL通过stdin配置提供，未放入argv或
展示日志。对象请求前固定scheme/netloc/path，拒userinfo、显式端口、
fragment、控制字符、路径编码变体、重复/未知query键。只接受只读
blob权限sp=r、spr=https、sr=b、sks=b及既定时间/字段约束。

SAS字段依据[Azure原说明](https://learn.microsoft.com/en-us/rest/api/storageservices/create-user-delegation-sas)
作读取约束，不验证其签名、委任者身份或存储服务当前授权。读取时
须有至少120秒余量，到期距本机UTC不超过2小时、访问窗口不超过3小时；
委任key时段须覆盖访问窗口且不超过24小时。HTTP Date与本机接收UTC
差值限制5分钟，仅作本次传输守卫，不构成可信时间服务或PKI current。

API上限512KiB、对象上限1MiB；curl文件上限外，子进程RLIMIT_FSIZE
硬限制每个输出文件并禁core。连接10秒、curl总30秒；父进程在子进程
启动后等待35秒即触发终止，随后TERM/KILL各最多5秒回收等待，只
作用于本次自有进程组；这不是总35秒硬墙钟，未确认回收须停止后继。
HTTP Content-Length须匹配实际
文件（若存在），HTTP编码必须identity；非200、跳转、漂移和超限不
写成功。这里描述实际调用输入与回执，不冒称独立子进程/网络隔离观测。

两次实际取得的长度均匹配各自HTTP Content-Length，exit0；9项本地
定向测试覆盖选择、坏host/path/权限、query重复/未知、过期/过宽时段、
前缀截断/溢出/超限、只读头部不校验body及内核文件硬上限。内核反例
只运行既有CPython，64-byte文件上限下128-byte写入被拒、落盘不超64。
这些是读取守卫测试，**不是gh/codec、签名、bundle兼容或产品运行测试**。

## 格式范围与成熟解码路线

[Google固定格式说明](https://github.com/google/snappy/blob/946606459314e55d029c85f9a8c46f8809467f0f/format_description.txt)
给出little-endian varint、最大uint32/5字节，以及64和2097150的直接
示例。本片只读这个前缀，测试预期取自原示例和明确的资源政策，不
实现literal/copy tags或构造通用Snappy解码器。1至2MiB只是本片声明
长度门槛，不能保证未知body符合该声明或实际展开量受控。

[固定Snappy wrapper](https://github.com/klauspost/compress/blob/b946d41b75cee10ea255ced85179e5224748a023/snappy/decode.go)
表明compress1.20.3的Decode处理块格式并转交s2.Decode；
[对应s2源码](https://github.com/klauspost/compress/blob/b946d41b75cee10ea255ced85179e5224748a023/s2/decode.go)
用Uvarint核n<=5/v<=uint32，随后可能按声明长度分配目标缓冲。本片
没有运行这些代码，没有把S2的全部支持范围或字节前缀当成实际机器码
兼容验证。[framing说明](https://github.com/google/snappy/blob/946606459314e55d029c85f9a8c46f8809467f0f/framing_format.txt)
另定义stream；本片排除其标准identifier，不将块格式前缀读取当成
完整stream或块的格式验证。

成熟gh client已有Get/Snappy/protojson路径，但其本体与初始化/解码器
尚未准入；直接运行它下载会一并运行更宽的代码。标准库没有Snappy
decoder，所以采用“有界原字节+声明元数据”的窄读取，不引入package、
Go/native或另写codec。独立成熟codec的精确供给/许可/安全/来源与
限制若未闭，不能仅凭头部小于门槛而开始完整解码或解析证书。

## 当前结论与后继

共保存8个必要原对象、38,915 bytes（六份固定原说明/源码、一个新
API响应和一份压缩原件）。连接器文本按其返回UTF8保存并锁大小/hash，
不冒称wire字节或官方来源已获独立认证。既有CLI原件/静态收据、根、
旧33+33业务输入按相关摘要核未变才复用其既有证据，不重跑旧suite/
归档/native或TUF，不提高C1/Contract/Application/平台成熟度。

实际原件供给与受限头部观察已完成；完整解码/bundle语法、subject/
签名/证书/独立根/透明日志/时间/current、完整许可安全及CLI运行仍
分别未证。[成熟codec静态前置](SNAPPY_DECODER_PREFLIGHT.md)已选
golang/snappy1.0.0/noasm单候选并核源码/许可边界；未运行或解码。
下一步须先闭该候选完整供给/发行信任与既有Go执行前置，再独立限定
实际解码；必须保留原压缩字节、派生内容摘要及二者的关系，验签
由已准入成熟验证入口承担。所有来源/current未知继续关闭安装执行，
不产生Veronica source/current/授权，不补原OpenSSL builder缺口。
