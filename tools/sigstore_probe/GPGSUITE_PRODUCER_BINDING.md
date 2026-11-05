# Suite3633n manifest／producer绑定：当前受阻

**本片目标为blocked**：没有取得能把Suite2026.1/3633n本版制品、
MacGPG/native实际成员、对应源和补丁维护连起来的原manifest及
producer证据。新增公开更新/诊断线索和有界读取已核，不能补这条边；
受阻记录的验证、双审或发布不表示绑定目标通过。见
[独立计划](../../plans/CT254_GPGSUITE_PRODUCER_BINDING.md)及
[前片组件/对应源](MACGPG_COMPONENT_SOURCE_PREFLIGHT.md)。

## 已有证据按原覆盖复用

官方Hotfix的2026.1/3633n、日期与摘要声明，以及候选外GPGTools
发行主指纹和Apple团队线索沿[发行前置](MACGPG_DISTRIBUTION_PREFLIGHT.md)
保留。subject候选SHA256仍为
`16fa6c1dfa6b440e900632618a6ebaac7d974c3faed3a0e14ce3d1ee6826c9c5`；
它没有升级为已取得制品、密码认证或current证明。

新MacGPG2.5分支、十三行版本/源URL/SHA、两个核心上游与31项补丁
库存仍只覆盖其固定原源，不是3633n内组件锁。旧Installer版本/
示例CI没有变成真实producer记录。未重复旧代码查询、旧raw哈希/
测试或旧主站TLS失败；也没有把最新分支自动当本版实现。

## 新查原入口的实际含义

| 固定原源 | 新核到的边界 |
|---|---|
| [Libmacgpg GPGUpdateController.m](https://github.com/GPGTools/Libmacgpg/blob/8e1ef2f1e551bdce22ef87636ffaf11c3081dda7/Source/GPGUpdateController.m) | 原commit日期2022-10-23、提交信息Version1.5.1；checkForUpdates检查本机Updater路径后，以LSOpenFromURLSpec/异步标志和gpgsuite-updater://checknow启动它，并非静态返回本版manifest的远端接口 |
| [GPGPreferences Info.plist](https://github.com/GPGTools/GPGPreferences/blob/2960a7a76ae7a169e07fc7677271f455b1fce870/Resources/Info.plist) | 原commit同日、提交信息Version2.6.1；BuildNumber、CFBundleShortVersionString、CFBundleVersion、CommitHash全为AUTOFILL；bundle标识是org.gpgtools.gpgpreferences，界面显示名GPG Suite不能作为整套Suite身份或本版值 |
| [GPGReportController.m](https://github.com/GPGTools/GPGPreferences/blob/2960a7a76ae7a169e07fc7677271f455b1fce870/Source/GPGReportController.m) | 从已安装应用/框架或本机MacGPG的share/gnupg/Version.plist收集版本；不是本版制品成员或对应源的独立认证 |
| 原部署目录引用 | 沿旧源复用的DEPLOY_RESOURCES_DIR/versioning.sh及生成Version.plist机制仍缺其本次实际输入/快照、执行、签名与上传到3633n subject的对应 |

原GPGReportController对Suite还可能采用Updater旁version.plist的
CFBundleVersion；commit可来自版本串的第二段，或直接取CommitHash，
build会移除a/b字符。这里核的是原逻辑，**没有读取本机这些路径、
启动任何Updater/诊断程序或采集机器信息**。这些是展示/诊断字段；
仅有版本/commit字符串不证明它是完整Git revision、已验内容摘要、
构建输入或3633n认证成员，也不能覆盖全部native库、patch或维护。
用户目录和系统目录中的已安装资产还可能混合，不等同一个发行包。

以上固定原源是旧接口线索，不声称当前3633n一定执行相同实现。
新增源的Git内容关系已核；没有验证其OpenPGP签名。GPGPreferences
原LICENSE.txt保留1712-byte原文，其中明确其它分发部分可能另有
许可证；不从这份辅助来源推出Suite/native/SDK许可闭包或运行准入。

## 三个原声明appcast与读取结果

原Info.plist声明如下，不追加机器/用户参数，不跟随其中下载链接：

| 原明确URL | 本次可证明范围 |
|---|---|
| [普通appcast](https://gpgtools.org/releases/gpgpreferences/appcast.xml) | web工具未能读取；本机主站旧TLS失败直接复用，不重试，不把工具错误当原站404 |
| [nightly appcast](https://releases.gpgtools.org/nightlies/gpgpreferences/appcast.xml) | web工具未能读取；一次有界系统curl返回404、text/html及236-byte错误body，未跟随跳转；HTTP头150 bytes与回执保留，错误body在子进程结束后清理 |
| [prerelease appcast](https://gpgtools.org/releases/gpgpreferences/pre-appcast.xml) | 新见的第三原URL已纳入范围；web工具未能读取，未重试主站curl或跟随其它位置 |

curl使用默认TLS、明确环境/上限且进程已结束；这些是调用/返回
记录，不冒称独立传输环境或发行认证。没有取得任何本版appcast
正文/manifest。一个命名资源的404不能推出所有服务或本版资料
不存在；appcast有更新选择用途也不自动成为构建/来源证明。

另外，当前连接对两个猜测的公开仓库路径返回404；有界仓库名称/
描述搜索只见Sparkle更新框架候选，默认分支代码搜索只给旧appcast、
Updater/部署目录或无关历史文本。没有沿无关结果扩展，没有证明
穷尽、更没有证明私有producer或厂商对应源不存在。未登录私有
服务、改权限/代理/TLS/凭据、运行Updater、提交遥测或联系厂商。

成熟静态源/Git元数据与明确XML入口已足以核定这些线索的范围；
本片不写通用获取器、manifest schema或自制attestation验证器，也
不运行未准入的gh/GPG/Go来填补输入。缺的仍是原本版证据。

## 缺失绑定与恢复所需输入

下表是恢复核查的必要材料范围，不定义平台Evidence Schema/Gate，
也不要求厂商采用本项目自造格式。材料须能定位原发布者与本版
subject，不能从待信任材料内反选根。

| 需补的边 | 恢复时应有的本版原材料 |
|---|---|
| 3633n → manifest/producer | 原manifest、构建/发布记录或对应源包索引，能核本版名称/版本/subject摘要及真实producer身份、源码/构建输入和输出关系；仅发布页名称/摘要或成功状态不足 |
| subject → 实际组件/native | 本版完整成员/版本/架构/内容摘要与适用依赖关系，能分辨整套Suite、MacGPG及必要dylib/helper/system输入；不是直接拿十三行源码声明作实际SBOM |
| 组件 → 对应源/补丁/构建 | 精确源tar/Git revision、vendor patch字节/顺序、外部部署版本输入及构建工具/配置等，能与本版组件关联；AUTOFILL或诊断CommitHash不能单独完成 |
| 组件/补丁 → 维护覆盖 | 适用于实际版本/用途/期限的原厂维护与补丁覆盖，包含前片已列后续钥签名/撤销更正等问题；维护族活跃或Support Plan不等fixed patch覆盖 |
| 材料 → 独立信任 | 沿既有候选外GPGTools根/Apple团队等适用角色核来源、签名覆盖与新鲜度；Google的Go发行根另核，不互相授权，不用Repo双审替代密码/发行认证 |

本片尚未取得上述原输入，也未发送厂商请求。恢复需要
新到达的原manifest/producer/对应源与维护材料，或另行明确范围的
取证方案及其前置；**不自动追加同义网页/分支查询切片**。新输入
到达时先核来源、范围和安全读取边界，再补差异及独立审查。

## 验证、状态与保留

十一份新Git文本/JSON原件77760 bytes均普通0400数据；五tree、
四源blob及两个带签名原提交的原生内容关系已核，不等签名认证。
另保留150-byte原HTTP头/失败回执和有界来源观察。九文档定向验证
与[审查记录](../../plans/contract_foundation/CT254_REVIEW.md)只证明受阻描述/
证据覆盖准确，不证明本版绑定通过。

原raw、七保护资产/五false及旧24、50+50/四拒绝无相关变化信号，
直接按未影响差异复用，不重算旧全量。没有DMG/installer/源tar/
CI artifact下载链接读取、挂载、安装、新候选/Go/SDK/PGP/密码执行。
安装执行、精确制品后继继续关闭；C1/机器、原builder及Veronica
来源/current/授权缺口保持，不提高Contract或平台成熟度。
