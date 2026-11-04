# CT245 单一 gh attestation 压缩原件的有界供给

## 状态、Scope、适用输入与所有权

`accepted / gh-user-bundle-quarantined-supply`。白名单采用单writer，
两位未参与设计/实施者独立只读审查。执行baseline、会话配置、提交/
PR状态和临时产物记录只在执行/PR上下文，不作为项目输入。

输入：[发行声明与原索引](../tools/sigstore_probe/GH_PUBLISHER_ROOT.md)、
[单一CLI前置](../tools/sigstore_probe/GH_ATTESTATION_PREFLIGHT.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)、
[r34/C1边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。保持gh2.103.3
macOS arm64 ZIP SHA256
d700207eae9ae98fe2b89535c2c087c07823d4628c56364695a5a07ef311c062，
14106091 bytes。既有ZIP/native、根、原源码与静态收据只读复用；不
重取或重扫，不用旧API临时授权冒充有效下载地址。

固定本片数据对象为repo_id212613049、initiator=user，HTTPS host
`tmaproduction.blob.core.windows.net`，精确path
`/attestations/212613049/2026/10/26/60065904.json.sn`。该定位预期来自
既有候选外官方API观察，与待取得压缩内容分开；它只约束读取对象，
不证明发行身份或签名。刷新同一ZIP摘要的一页官方API索引，唯一
匹配此repo/initiator/host/path且临时授权在适用读取时段内才取原件。
其它候选、路径漂移、多匹配或需要认证/跳转均停止，不反选新对象。

比较成熟路线：gh原client及klauspost/compress1.20.3可处理Snappy，
但CLI/Go和该解码器尚未准入；CPython标准库无Snappy解码器，不新增
package/native或自制完整codec。本片只隔离取得压缩字节，以官方
Snappy格式和固定成熟源码核至多5字节的声明长度，不分配展开缓冲、
不解码body或解析bundle。声明长度不是实际展开量，也不证明格式合法。

## 白名单、限额与Non-goals

仅九个tracked路径：`STATUS.md`、`plans/README.md`、本计划、
`plans/contract_foundation/CT245_REVIEW.md`、
`plans/contract_foundation/SOURCE_INPUTS.md`、
`plans/contract_foundation/CONTRACT_CLOSEOUT.md`、
`tools/sigstore_probe/README.md`、`tools/sigstore_probe/GH_PUBLISHER_ROOT.md`、
`tools/sigstore_probe/GH_BUNDLE_SUPPLY.md`。先索引计划再写实质。

原件/派生检查/收据与唯一恢复记录限
`plans/contract_foundation/.checks/ct245-20261104/`。必要原源码/说明最多
12对象、各2MiB/合计10MiB；官方API原响应最多512KiB、一页10项，
只下载上述一个压缩对象、上限1MiB；头部声明展开长度须为1至2MiB。
不下载其它bundle或新工具，不枚举历史/tag/run、不读日志/Secrets或
私密变量。原件0400数据；不在tracked文本或工具输出展示临时查询授权。

优先连接器受支持只读源码能力；已知不支持的attestation API及二进制
采用系统curl首项-q、默认TLS、清空环境仅PATH/LC_ALL、无用户认证或
自动跳转，连接10秒/总30秒。父进程在子进程启动后等待35秒即触发
终止，随后TERM/KILL各最多5秒回收等待；不把它称为总35秒硬墙钟，
未确认回收时停止后继并报告。API版本显式2022-11-28，
Accept为application/vnd.github+json。下载仅identity HTTP编码，压缩
数据不经curl自动解码。curl大小限制外，子进程RLIMIT_FSIZE硬限制
输出文件，禁止core；不改全局限制。临时URL只经stdin配置传给curl，
不放命令参数或日志。只读权限sp=r、spr=https、sr=b及时间/字段结构
须先核；这些检查不验证SAS签名或Azure服务身份。

新鲜API授权须在本机实际UTC读取时有效，至少留120秒，授权窗口至多
3小时、到期距当前至多2小时；拒重复/未知query键、非HTTPS、userinfo/
显式端口/fragment/控制字符与路径变体。新API与对象读取分别保存
状态/大小/摘要/时间和脱敏定位；派生记录不冒充原响应或独立wire观测。
传输临时错误最多一次同policy有界重试；非200、跳转、漂移、超限或
过期不降校验、不自动换源。失败保留最小诊断，停止受影响后继。

不运行gh/brew/Go/sqv/OpenSSL/GPG/SDK/compiler/installer/workflow或
新Snappy库（含候选version探针）；不import候选/加载native/安装或建
runtime，不改执行位/PATH/系统配置/Keychain/信任/凭据。只用已准入
CPython标准库做数据和请求约束，不实现Snappy tags/copy、DSSE、
X.509或密码验证。不改五保护资产、TUF/bao两锁、C1/机器/CSV/
Blueprint/Contract或AGENTS；不刷新TUF或提升平台成熟度。

## 验证、停止条件与Rollback

正常：唯一既定索引与有效只读定位、实际压缩原件大小/hash、头部声明
长度；边界：API定位与内容认证分开，SAS时限不代current，声明长度
不代实际展开或合法Snappy，索引查询不代签名subject匹配。
失败：错repo/initiator/host/path、重复/危险query、过期/过宽权限、
超界文件/长度、截断/溢出prefix、重定向或非200全部停止；失败前置
不得发对象请求。用原格式定义和明确手工向量验证，不以实现自造预期。

至少Git diff/show --check、九路径/UTF8-LF/非软链/本地链接、五保护
资产/两额外锁/五false、原件大小/SHA/0400、URL/时间/长度反例与硬
文件限制的定向本地检查。相关旧原件摘要未变才复用其有效证据；旧
current/export各33输入实际未变才复用50+50/四拒绝回执，不重跑旧
suite/native/归档/系统或全仓。独立审查先列正常/边界/失败预期，再
核精确candidate、实际原材料和断言；必要finding未闭不收口。

输入/范围/验证实变先停并更新计划；源/当前性或执行前置缺失时，
只交付有限隔离供给，不安装、解压/解码或运行候选。Rollback采用新
显式提交/独立切片，不覆盖用户工作或重写历史。按核实清单清理本片
无用中转，必要原件与验证证据保留；Git/清理流水仅在执行上下文。

## 当前结果与剩余风险

已核单一压缩原件供给与元数据边界。完整Snappy解码/bundle语法、
实际subject/证书/签名/根/时间/current认证、完整许可安全及CLI执行
准入仍分别未闭。有限accepted只可覆盖隔离字节与声明长度，不等
bundle验签或Veronica source/current/授权，五false与安装执行关闭。

已取得既定原件13613 bytes/SHA256
a4d262a995b260c11eecf7af0097c0f77fcdac06a1c9a1eeba26391e69412e9b，
头部仅声明13987，无body解码。八原对象38915 bytes、九页1165本地
链接/五保护资产/两额外锁/五false及九项守卫测试通过；内核硬文件
上限与坏API前置阻止对象请求的反例已核。相关旧原件及33+33业务
输入未变，50+50/四拒绝回执仅复用。实质独立双审均P1/P2/P3=0/0/0，
范围保持唯一压缩对象及声明元数据，未扩为codec或密码认证。

读取时SAS及委任key起始均不晚于本机UTC，含未来60秒拒绝与对象
请求不发生的用例；原实际输入也满足严格门槛。审查结论按正常/
边界/失败预期核原件、来源说明、约束与断言，不运行候选或重用旧
通过结果提升成熟度。必要原件和验证证据保留，Git/会话/清理流水
只在执行/PR上下文，不成为项目输入。

管理文档增量检查覆盖六页1143本地链接及格式/Git检查；未变技术
输入的有效证据按覆盖复用，不为管理记录重跑网络、codec或旧suite。
