# CT236 tsp-asn1 剩余权利与替换路线

## 状态、Scope 与适用输入

`accepted / timestamp-replacement-static-selection`。起始三棵树干净，
execution baseline只在任务上下文锁定。主会话唯一tracked writer，负责
核定、关键取证与验收；两个未参与设计实施的reviewer审精确candidate。
本片只管理Repository候选，不产生Veronica来源/current、授权或平台Gate。

沿[已核原文件关系](../tools/sigstore_probe/TSP_ASN1_PROVENANCE.md)、
[实际候选供给](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[原验证器功能范围](contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md)、
[既有工具用途](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，复用固定RFC3161
1.0.9/SBOM/local tsp-asn1及早期PyCA的已核原材料。

先按四种现存本地类型逐项核原创建块、改依赖后的内容及许可支持；检查
公开owner后续原文件/许可记录和发行材料。未找到独立归属/条款只记有限
检索范围与未证，不能把作者名、标准相似性、相同header或项目根声明转换
为本片完整权利通过。

缺口不能关闭时，比较继续原候选、成熟Python时间戳库与完整Sigstore SDK
替换：至少核rfc3161ng的精确原版本/许可/API和sigstore-go v1.4.0的原
声明/固定源码。比较真实消费者是否允许直接替换、独立根/identity/时间/
签名输入及失败路径、供给/依赖/升级成本。最多选定一条后续核查候选，
核其相关原生RFC3161读取路径及明确前置，不实施自制ASN.1/密码验证器。

同轮补充原打包/版权评论与README许可补丁，并消费所选Go模块已锁的
protobuf-specs v0.5.2原TimeRange说明，固定原修订
`0342fe5797edd558c58098033220fb27a2542a28`。它只规定第三方候选协议的
时间端点，不能反向定义Veronica领域事实。未来按原协议双闭区间核端点，
不为历史实现排除终点；原对象set去重、Go URI去重及原始材料完整性分别
核定，不假称替换运行等价。读取记录区分原响应和规范化查询摘要。

## Non-goals、所有权与白名单

先索引本计划，再写实质；以下十路径由主会话唯一写入：

- `STATUS.md`
- `plans/README.md`
- `plans/CT236_TSP_ASN1_ALTERNATIVES.md`
- `plans/contract_foundation/CT236_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/TSP_ASN1_PROVENANCE.md`
- `tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md`

私有来源/收据与唯一短记录仅`.checks/ct236-20261104/`，旧证据只读；独立
双审沿用已确认的implementation_agent配置及实际模型元数据不可见限制。
reviewer不写文件、不再委派；主会话不让本片取证/设计者充当独立reviewer。

不安装/import/构建/运行候选、原tests/PoC、新CLI或服务，不调用Go/Cargo/
Rust/pip/uv/Cosign/OpenBao，不申请网络TSA或重跑原验签。不改原29-wheel
表、原native许可库存/原文JSON/notice、旧安全时点/五false、上游/C1/机器/
32CSV、AGENTS、凭据或配置。路线选择不撤销旧证据或虚构已发修复制品，
不修改第三方SDK/复制源码，不为绕过依赖而关闭时间验证或忽略原bundle。

公开原资料优先GitHub connector；其不支持的读取用原服务公开HTTPS。
只有数据读取，默认TLS、无curlrc/继承凭据/重定向、限时限长；原单文件
最多2MiB，源码保持私有数据，不执行。仅既有隔离CPython3.13标准库读取，
不新增许可解释器、通用密码实现、ProjectControl Gate/Schema或环境。

## 验证、停止条件、Rollback

预期来自独立原请求范围、当前SDK原consumer、固定原源/manifest/许可与
公开作者材料，不从本片表格或新实现自证。至少核四类型与原字节差异、
原权利检索限度、三个路线的精确来源/许可/API适用性，以及所选候选真正
调用的时间/独立信任/identity/签名功能；原source须保owner/path/revision/
blob/bytes/SHA。缺失字段/材料及未查完整依赖均明确，不能冒称安全/许可通过。

git diff/show --check、十路径白名单、变动文档UTF8-LF/非软链/本地链接、
五保护资产及原材料关系核对。旧两树各50测试/原4反例只在各33输入不变
时复用，不重跑旧suite/全仓保护扫描；不新增镜像实现的产品测试。双审先
依据原需求与原材料列正常/边界/失败预期，再查精确candidate及证据效力。
必要finding未闭不得收口；初次交付后最多两轮集中返修。

原字节/来源/版本不符、需要执行或额外授权才能证明时停止该正向结论；
可交付有界路线核定及前置缺口。范围/输入/验证实质变化先更新计划；
不得因较少代码、新版本或更成熟项目就放开准入。回滚用新显式提交，不
重写共享历史、不覆盖旧证据或用户工作。

## 交付、偏差与剩余风险

交付现存类型/修改的可证明范围、替换比较及单一路线/后继前置；验证和
必要独立双审通过后提交推送、建PR，核本地与实际远端一致/clean0/0。
当前规则PR由人工亲自合并。输入补充已先更新计划，没有扩大执行或领域
范围，无其它偏差；有限实质交付已提交，最终组合及实际同步另按现场核。

有限accepted仅指静态路线选择；原权利缺口、实际组成、完整许可/通知、
工具/依赖供给、安全、发布认证及运行隔离/SDK可能仍未知。任何未知保持
原安装和执行准入关闭，不把路线替换提升为Application或平台成熟度。

## 当前验证

十路径/1141本地链接、原26读取记录（24原响应/2查询摘要）及18原文件
bytes/SHA/blob和四类型变动关系已核；本轮另核五份版权/协议原记录及一份
TimeRange原文件。输入补充先更新本计划，未改变四类型/有限路线范围。
五保护资产保持。旧两树各33输入逐项hash不变，复用原各50测试
及原4反例，未重跑旧suite/全仓扫描。候选安装/import/构建/执行0，未取Go
工具链或模块归档；精确实质独立双审各P1/P2/P3=0/0/0，有限交付已提交。
完整权利与准入未证。

本轮集中返修已按原源修正NG证书选择/未绑定signer、版权材料遗漏、时间
端点/重复材料差异和读取记录分类；主验三路径/8链接、原协议blob/SHA和
七未改路径/五保护资产通过，原必要finding已获精确双审关闭。原18文件和
旧测试证据按未变输入复用，未重跑旧suite/来源采集或候选；不将两查询
摘要当原始响应。最终六管理页只核受影响增量/链接/Git，四实质文件保持
已审字节；新组合/远端/自动审查按Git/PR现场核，不预报通过。
