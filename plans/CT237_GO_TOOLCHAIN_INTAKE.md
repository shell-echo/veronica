# CT237 单一 Go 工具链的隔离供给与执行前置

## 状态、Scope 与适用输入

`accepted / go-toolchain-quarantined-intake`。起始三棵树干净，execution
baseline只锁在任务上下文。主会话唯一tracked writer，负责关键核定、
整合与验收；两位未参与本片设计实施的reviewer审精确candidate。
本片管理Repository候选，不产生Veronica来源/current、授权或平台Gate。

沿[已选SDK路线](../tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md)、
[原候选供给](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[既有工具用途](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，复用固定
sigstore-go v1.4.0原go.mod的最低Go1.27.0；不把README测试Go1.23+代入。
依据官方发行表/修订说明，选单一Go1.27.3 darwin-arm64 tar.gz；不跟latest
执行，不选择较新主版本或把根最低界当完整依赖的构建资格。

比较官方archive、同版pkg安装器、Go自动工具链模块及gorebuild源码重建：
archive可用既有静态reader隔离读取；pkg会进入安装面，自动下载需已信任
Go/bootstrap和sumdb，重建也需独立工具链且macOS签名不按原字节重建。
采用单份官方archive的实际字节/SHA与有限静态来源核定，不自制密码验证器。

核官方原JSON与下载重定向、实际68196737-byte归档/SHA、归档边界、原
VERSION/LICENSE/PATENTS/go.env和与切换/telemetry/启动副作用相关的有限
源码。区分发布表声明、实际字节、原签名观察/校验、完整来源认证、许可/
安全与执行资格；官方每日rebuild报告不冒称本机重建或签名认证。

可将唯一go/bin/go成员保存为私有0400数据文件，用既有系统codesign只读
显示原签名并检查Apple anchor；不得把候选自报TeamID/DR反选为预期，
旧Go样例中的Google身份也不自动成为本版独立授权。该单文件结果不认证
其它工具、数据或整套发行/current；缺独立预期/完整证据时保持未知。
对同一driver可增加一次同大小单字节篡改数据副本，保持0400，只做同一
系统静态签名拒绝反例；不运行副本，不更换原候选或放宽验证要求。

## Non-goals、所有权与白名单

先索引本计划，再写实质；只可写以下十个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT237_GO_TOOLCHAIN_INTAKE.md`
- `plans/contract_foundation/CT237_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/TSP_ASN1_ALTERNATIVES.md`
- `tools/sigstore_probe/GO_TOOLCHAIN_INTAKE.md`

私有归档/原文/检查收据与唯一短记录仅`.checks/ct237-20261104/`；旧证据
只读。独立双审沿用已确认implementation_agent配置及实际模型元数据
不可见限制；不让本片取证/设计者作独立reviewer，不再委派写任务。

禁止运行任何候选Go命令（包括version/env）、compiler/gofmt、SDK、原
tests/PoC、gorebuild、pkg安装器或模块获取；不创建可用GOROOT/runtime，
不加执行位、不改PATH/用户Go配置/遥测模式/系统信任/Keychain/凭据。
codesign仅静态读取唯一数据文件，不调用spctl/安装/签名/信任修改。
不改旧29-wheel表、许可/通知库存、五false、安全旧时点、上游/C1/机器/
32CSV或AGENTS，不通过禁用时间验证或发行认证绕过执行前置。

默认TLS、curl首项-q、不继承凭据/代理配置、不自动重定向；精确公开URL，
小元数据每份2MiB，archive最多80MiB；超时/失败保留记录，不无限重试。
归档0400，仅既有隔离CPython3.13标准库读；实际展开流最多1GiB、50000
成员、单成员128MiB，唯一相对go/路径；只接受普通文件/目录，不任意解包。
文本最多8MiB，唯一driver最多64MiB，单独写0400数据，所有原执行mode只记
作元数据。新工具/源码只作为隔离读取对象，不成为运行依赖。

## 验证、停止条件、Rollback

原预期来自已锁SDK go.mod、官方原发行JSON/修订/平台/工具链/重建说明、
实际归档与有限原源，不从本片结果或候选自报身份反选。至少核实际byte/
SHA、VERSION/目标/原路径/原mode、archive读边界、原许可支持和自动切换/
配置/遥测等执行面；未知不冒称认证/安全/SDK或完整许可通过。

git diff/show --check、十路径白名单、变动文档UTF8-LF/非软链/本地链接、
五保护资产和原资料关系；独立reviewer先依原需求/材料列正常/边界/失败
预期，再看报告及断言。旧两树各50测试/原4反例只按各33输入不变复用，
不重跑旧suite/全仓扫描，不增加镜像实现的产品测试。

本片定向检查已通过：十页UTF8-LF/非软链、1137个本地链接、五保护资产
同字节与五false；旧current/export各33输入未变，复用此前各50测试及四
拒绝回执。本片产品/Go/SDK运行测试0；另有系统静态签名原件exit0、
单字节篡改exit1，不计为候选运行。两位独立reviewer审同一精确实质
candidate均P1/P2/P3=0/0/0，无未关闭必要finding，无集中返修；各自只读
重算归档SHA/原成员/固定源码/篡改差异，不重扫归档、不重跑系统签名或
旧suite。收口仅改六管理页，1111个本地链接通过，四份实质文件同字节；
最终增量按实际差异复核。

来源/大小/SHA/原版本不符、归档限制超出或需新工具/执行才能证明时停止
该正向结论；可交付隔离读取结果及未证前置。实质输入/范围/验证变化先
更新计划；必要finding未闭不得收口，最多两轮集中返修。回滚用新显式
提交，不重写共享历史、覆写旧收据或清理他人工作。

## 交付、偏差与剩余风险

交付单一archive/driver的实际供给关系及认证/执行前置矩阵；验证和独立
双审后提交推送、建PR，核本地与实际远端一致/clean0/0，PR人工亲自合并。
当前无范围偏差；实际结果按完成补记，不预报远端/自动审查通过。

有限accepted仅指隔离供给核定；安装/执行、完整来源认证、许可/安全、
实际SDK构建/依赖和初始化隔离可能仍未证。任何未知保持Go及SDK安装和
执行关闭，原五项准入false；不能用只读签名或版本符合代替执行资格。
