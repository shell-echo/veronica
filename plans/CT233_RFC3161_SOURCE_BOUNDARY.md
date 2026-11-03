# CT233 RFC3161 / block-buffer 源码边界核定

## 状态、Scope 与输入

`accepted / rfc3161-source-conditions-static`。起始三棵树干净，execution
baseline仅在任务上下文锁定；主会话唯一writer，独立topic，双reviewer只读。
沿[当前候选核定](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[单一keyless入口](contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md)、
[工具边界](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，仅Repository软件
来源/调用条件核定，不定义领域事实或平台Gate。

本次原release/PyPI仍为RFC3161 1.0.9，原Cargo与实际SBOM均含
sha2 0.11.0→digest0.11.2→block-buffer0.12.0；原通告修复为0.12.1。
比较原作者新wheel、降级、本地Rust重编译和原入口源核定：尚无新已发
wheel；降级不能据此声称保留1.0.9原证书信任修复，未核定安全替代；自编译
需要独立工具链/构建/来源供给。本片选既有制品的原入口源核定，不自制替代。

核实际Sigstore4.5.1与RFC3161 1.0.9包成员到固定原树，RFC原Cargo到其
实际SBOM的registry版本/checksum及VCS/local身份；核已选验证入口、解析/
message imprint/native验证路径、时间戳请求构建及module初始化的区别。
原通告的回调panic、捕获后继续使用及原修复谓词独立保留；没有源调用
证据不称不可达，源分支结论不提升为实际机器码/SDK风险排除。

## Non-goals、所有权与白名单

先索引再改实质，仅以下8个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT233_RFC3161_SOURCE_BOUNDARY.md`
- `plans/contract_foundation/CT233_REVIEW.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`

公开固定源/元数据与唯一短记录仅`.checks/ct233-20261103/`；旧证据只读。
用隔离标准库作ZIP/hash/JSON/文本读取，复用原静态reader；公开HTTPS只读，
限时限长、默认TLS，无凭据/重定向。候选文件仅0400数据；不安装/import/
运行候选/原tests/PoC，不执行Rust/Go/pip/uv/Cosign/OpenBao或服务，不新建
环境。保持29-wheel清单、notice、版本/图/五false、上游/C1/机器/32CSV和
旧查询时间；不改AGENTS或引入新验证器/Adapter/通用机制。

## 验证、审查与停止条件

预期来自原作者通告/修复、固定原Cargo/入口与真实wheel，reviewer先据
原输入列正常/边界/失败场景，再审精确candidate。核原制品size/SHA/0400、
完整相关包源对应、实际SBOM/原Cargo/被引用源码blob；仅补核本次引用，
复用无变动旧证据。核各已命名入口及异常/初始化边界；不以无文本命中
证明完整不可达。没有运行行为测试，不新增镜像文档/实现的产品测试。
至少白名单、UTF8-LF/非软链/本地链接、git diff/show --check；旧两树各
50测试与原4输入反例按各33未变输入复用，不重扫全仓或重跑旧suite。

输入/范围/原预期变化先停受影响写入并更新计划；源/制品不符、必要
finding未关闭或需新工具/执行才能证明时停止对应正向结论。沿用已确认
实际模型元数据不可见限制，不称跨模型盲审；最多两轮集中返修。
Rollback用新显式提交，不重写共享历史、改旧证据或清理用户工作。

## 交付与剩余风险

验证与精确双审后提交/push/PR，核实际远端一致及clean0/0；PR依当前规则
待人工亲自合并。有限accepted只覆盖源条件核定，真实修复制品仍缺；保持
实际风险排除0与全部准入false。发布认证/完整许可/构建/SDK/隔离未知不
放行；自动审查/最终组合与同步按现场核，不预记未发生的通过。

## 当前有限交付与验证

源码条件核定已提交，精确实质独立双审各P1/P2/P3=0/0/0，无集中返修或
Scope偏差。实质验证通过8路径/1109本地链接，两实际wheel size/SHA/0400、
45包成员/14 RFC原文件/43 registry checksum及两qualified身份已核；6个
Python命名上下文只记录显式call，不能当完整运行图或新行为测试。

候选表/notice原字节、29项/37边/五false及旧安全时点保持；C1/机器/32CSV
未变，旧两树各50测试与原4反例只按各33未变输入复用，未重跑旧suite或
全仓保护扫描。最终六管理页仅补查受影响diff/链接/Git检查，两个实质页
保持已审字节，复用原源/制品证据；最终组合/远端/自动审查按现场核。

真实修复制品、native实际编入/初始化/SDK/隔离、完整许可和独立发布认证
仍未证明；本片无候选/原tests/PoC执行，实际风险排除0，不提高执行准入。
