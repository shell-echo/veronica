# CT238 Go发行身份与最小调用的静态认证范围

## 状态、Scope 与输入

`accepted / go-publisher-static-binding`。起始三棵树干净，execution
baseline仅锁于任务上下文。主会话是唯一tracked writer，负责调查、实现、
整合与验收；两位未参与本片设计实施的reviewer审精确candidate。

复用[单一工具链核定](../tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md)的固定
Go1.27.3 darwin-arm64 archive及0400 driver，不换版本/重取归档。沿用
[SDK选择](../tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md)、
[既有reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)；本片是Repository
软件来源预检，不提供Veronica原source/current、授权或平台Gate。

先核PR43当前head的自动审查与未关闭问题，再核独立Google团队身份依据、
Go公开发行/签名流程能证明的范围，以及拟议首个无文件参数`go version`
路径的native/配置/系统依赖面。区分Google团队身份、Go本版发行授权、
实际文件绑定、系统静态校验及当前撤销；缺失项保留未知。

成熟方法比较：选既有系统codesign及otool只读原数据；Go官方gorebuild
仍需独立构建链且剥离macOS签名，不能证明签名主体；Go自动工具链模块
需已信任Go/bootstrap，不循环用于首次认证；自制CMS/Mach-O/撤销验证器
没有必要，不引入第三方密码实现或安装器。

可只读核官方同一archive的精确`.asc`旁文件URL是否可达，并在200后取得
最多64KiB的普通0400文本，核字节/摘要与外层armoring，不实现OpenPGP解析。
HTTP状态不等签名有效或根已信任，不据此运行新GPG/verifier、从签名中的
keyID反选信任根，或推断所有签名渠道不存在。

取固定修订的Chromium原身份声明作为候选外Google团队依据，仅支持该
组织/团队关系，不将Chrome的产品声明变成Go本版发行委任。Go公开build
接口/源码仅支持可见流程；未取得本版原始发行/当前状态证据不得补造。
原Go Identifier仅作观察，不从候选自报值反选独立要求。

可对旧0400 driver执行预先固定的Apple Developer ID类型/团队requirement
严格静态校验，并以错误团队及旧单字节篡改副本作拒绝反例。系统otool
只读该driver的load commands/动态库声明，不运行目标。系统策略、notary、
在线撤销和完整运行读取集合未实测时明确未证，不放行任何执行。

## Non-goals、所有权与白名单

先索引独立计划，再写实质。只可写九个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT238_GO_PUBLISHER_COVERAGE.md`
- `plans/contract_foundation/CT238_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md`
- `tools/sigstore_probe/GO_PUBLISHER_COVERAGE.md`

私有原响应/检查收据与唯一短记录仅`.checks/ct238-20261104/`；旧证据只读。
独立双审沿用已确认implementation_agent配置与实际模型元数据不可见
限制。reviewer无写入所有权，不再委派调查/实现或创建子代理。

只取必要固定源码/公开说明为普通0400数据；单份最多2MiB，原响应保留，
逐份核UTF8/bytes/SHA/blob。公开非GitHub页用系统curl首项-q、默认TLS、
精确HTTPS/有限超时，不继承凭据/代理配置或自动跟随任意重定向。
读取旧选定源码及必要新增最多十二份Go原源，不重新整归档扫描/解包。

不运行Go/version/env、compiler/gofmt、SDK、原tests/PoC、模块解析/下载、
rebuild或installer；不建GOROOT/runtime，不加执行位，不改宿主PATH/
用户Go/遥测配置、信任/Keychain/凭据/代理配置。不执行spctl、签名或
在线撤销/公证评估，不将系统静态工具结果当运行准入。
不改旧29-wheel表、五false、许可库存/安全旧时点、上游/C1/机器/32CSV或
AGENTS；许可/安全/首运行隔离不是本片的正向通过结论。

## 验证、停止条件与Rollback

先固定候选外身份材料及requirement，再读新校验结果；原件应通过预设
静态要求，错团队与已改一字节数据应失败，失败不得反选/放宽要求。
原driver/归档/原文件与旧已测字节同一；最小命令正常分支、参数/环境
分支及初始化边界须按原源码核，不将源码路径分析冒称实际运行观察。

至少git diff/show --check、九路径白名单、UTF8-LF/非软链/本地链接、五
保护资产和五false。旧current/export各50测试与四反例按各33输入未变
复用，不重跑旧suite/全仓扫描。静态系统校验不是Go/SDK产品运行测试。
两位reviewer先依原任务/材料列正常、边界、失败预期，再审精确candidate。

定向检查已通过：九页UTF8-LF/非软链、1130个本地链接、五保护资产与
五false；十四固定原文本逐项bytes/SHA/Git blob及.asc原字节核定。三新
静态签名例exit0/3/1、两次otool读取exit0，候选/产品运行0。旧current/
export各33输入未变，50+50/四拒绝回执只复用，无旧suite/全仓重跑；
原archive仅重算SHA，未重新TAR扫描。两位独立reviewer先列原预期再审
精确候选；一轮集中修复关闭阶段措辞/下载环境证据边界两项P3，修复
候选两审P1/P2/P3均0/0/0，无未关闭必要finding。reviewer独立核原文本/
driver/篡改/.asc及当前文档，只复核系统收据，没有重跑其系统调用。
收口仅改六管理页，1115个本地链接通过，三份实质文件同字节，最终
增量按实际差异复核。

来源或原材料不符、requirement失效/反例未拒、需新工具/执行/信任配置
才能证明时停止受影响正向结论；可交付已证范围与缺口。范围/输入/验证
实质变化先更新计划；必要finding未闭不收口，最多两轮集中返修。回滚
使用新显式提交，不重写共享历史、覆盖旧证据或清理他人工作。

## 交付、偏差与剩余风险

交付独立身份依据、实际单driver的静态绑定与最小拟议调用的覆盖矩阵，
验证/独立双审后提交推送、建PR，核本地/实际远端/上游一致clean0/0；
按当前协作规则PR人工亲自合并，不预报自动审查结果。

当前无范围偏差。有限accepted只指静态核定；Go本版独立发行委任、当前
信任/撤销、完整适用许可/安全、实际读取/系统依赖及成熟首运行隔离仍
可能缺失。未知保持Go/SDK安装与执行关闭，五false，不提高平台成熟度。
