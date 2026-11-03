# CT235 tsp-asn1 单文件来源与许可上下文

## 状态、Scope 与适用输入

`accepted / tsp-asn1-file-provenance-static`。起始三棵树干净，execution
baseline只锁在任务上下文。主会话唯一tracked writer，负责关键核定、整合
和验收；两个未参与设计实施的reviewer复核精确candidate。只处理Repository
候选材料，不产生Veronica领域授权、平台Gate或分发/执行批准。

沿[原材料库存](../tools/sigstore_probe/RFC3161_NATIVE_LICENSES.md)、
[原供给范围](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[既有工具边界](contract_foundation/TOOLCHAIN_ADMISSION.md)及
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，固定RFC3161
1.0.9原wheel/SBOM与原源中的local `tsp-asn1@0.0.1`。以certificate.rs为
中心，仅核两个原路径的创建、改依赖、迁移及EOF关系，原依赖固定PyCA
内容/许可声明与现行四源文件的引用；不把内容相似自动当复制/完整权利证明。

比较成熟GitHub原文件/commit/rename记录及已有hash/字节比较，与cargo-about/
cargo-deny自动许可识别：后两者不能从空Cargo字段或相似header恢复作者
授权，且新工具执行前置未满足。本片使用公开owner原记录、固定原文与既有
隔离标准库，原字节比较仅支持内容关系；不自制SPDX解释器或许可批准规则。
原始upstream修订只作为第三方软件来源，不能成为Veronica架构权威。

## Non-goals、所有权与白名单

先索引本计划，再写实质。主会话仅可写以下十个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT235_TSP_ASN1_PROVENANCE.md`
- `plans/contract_foundation/CT235_REVIEW.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/RFC3161_NATIVE_LICENSES.md`
- `tools/sigstore_probe/TSP_ASN1_PROVENANCE.md`

本片私有来源材料、检查收据与唯一短记录仅`.checks/ct235-20261103/`；旧
证据只读。复用已确认的implementation_agent reviewer配置及实际模型元数据
不可见限制；不再委派，不让参与取证/设计者充当独立reviewer。

不改原Cargo/SBOM、29-wheel候选表、既有notice/原文JSON、其它native来源、
旧安全时点、五false、上游/C1/机器/32CSV、AGENTS及凭据/配置。不安装/
import/运行候选、原tests/PoC、Cargo/Rust、pip/uv、Cosign/OpenBao或新CLI/
服务；不编译/重打包/更换wheel，不联系上游或推定作者身份即合法授权。

只读公开固定HTTPS，优先GitHub connector；需要原字节时用既有系统curl，
默认TLS、无curlrc/继承凭据/重定向、限时限长，单文件最多2MiB。既有
CPython3.13用`-I -S -B`运行标准库读取数据，不执行任何下载文件。

## 验证、停止条件、Rollback

原始预期来自固定wheel/SBOM、原源manifest/header/许可、原文件树及上游
创建/改依赖/迁移记录，不从本片输出反推授权。对当前及关键前身文件记录
owner/path/revision/blob/bytes/SHA，核原字节/唯一差异与实际引用；明确
字段缺失、许可正文适用范围和来源推断的证据限度。已有许可正文同字节则
仅引用；不复制整份原源或添加重复许可文本。

至少git diff/show --check、十路径白名单、变动文档UTF8-LF/非软链/本地
链接、原始支持材料与四保护资产字节核对。独立双审先依据原材料列正常/
边界/失败预期，再核内容与断言；必要finding未闭不收口。旧两树各50测试
及原4反例仅在各33输入不变时复用，不重跑旧suite/全仓保护扫描，不增加
镜像实现的产品测试。最多两轮集中返修；范围/输入/验证变化先更新计划。

新来源或限额/原字节不符时停止其正向结论；需要执行或额外作者授权才能
证明时保留缺口，可交付有限未证核定。必要审查未完成不得记accepted。
回滚以新显式提交实施，不重写共享历史或覆盖旧证据/用户修改。

## 交付、偏差与剩余风险

交付单文件来源/许可支持矩阵及当前源码引用边界；完成验证、精确独立双审
后提交推送、建PR，并核本地与实际远端一致/clean0/0。当前规则PR由人工
亲自合并。未发现材料不等于不存在，header相同不等于同一完整授权；原
Cargo/SBOM空值保持，不无条件把PyCA条款移给RFC派生新增部分。

有限accepted仅指静态来源核定；完整权利/所有源header/实际native编入、
发布认证、安全、SDK和隔离仍未证。未知时安装、执行及全部现有准入保持
关闭。当前无范围偏差；已完成有限实质验证/双审及提交，最终组合和新head
同步/自动审查按Git/PR现场另核，不提前记录未发生的结果。

## 当前验证

十白名单路径/1279本地链接、13条新增原文件记录、8份复用RFC原文件及
359+1822原字节关系、迁移/EOF差异已核；PyCA三份原文直接同字节复用，
四保护资产保持。旧两树各33输入逐项hash不变，复用原各50测试及原4反例，
没有重跑旧suite或全仓扫描。候选安装/import/构建/执行0；精确实质独立
双审各P1/P2/P3=0/0/0，有限交付已提交，完整许可及五项准入仍false。

一轮集中返修仅将Cargo原依赖锚点L16改为实际声明的L14，原材料/其余九
路径保持；原P3已获精确双审关闭，无未关闭必要finding。当前没有范围
偏差，未新增许可原文或执行入口；现存本地类型/修改权利、native组成/
完整通知及其它准入仍未证。最终六管理页只核受影响差异/链接/Git，四份
实质文件保持已审字节，既有来源和测试证据按未变输入复用。
