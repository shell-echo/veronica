# CT232 Pydantic 原生修复的必要闭包

## 状态、Scope 与适用输入

`accepted / pydantic-native-closure-static`。起始三棵树干净，execution baseline
仅锁在任务上下文；主会话唯一writer，独立topic，双reviewer只读精确候选。
本片只管理Repository软件候选，不定义Veronica架构、领域来源/current或Gate。

沿[当前供给核定](contract_foundation/SIGSTORE_WHEEL_SUPPLY.md)、
[keyless边界](contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md)、
[工具边界](contract_foundation/TOOLCHAIN_ADMISSION.md)与
[r34输入范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。原通告的lru pop
panic/unwind和PyO3迭代器/闭包谓词保持，不由版本号、SBOM或源码推实际可达。

比较原作者发布制品、独立core升级和本地Cargo重编译：pydantic2.13.5实际
METADATA精确要求core2.46.5，不能仅换core。原作者
[2.14.2发布](https://github.com/pydantic/pydantic/releases/tag/v2.14.2)精确要求
core2.50.2，固定源Cargo声明lru0.18.5、PyO3 0.30.1；目标wheel均已列出。
RFC3161最新已发版仍为1.0.9，不能假称另有已修复wheel；自行改Rust锁/编译
还需工具链/构建与来源核定，本片不选。采用原作者现成制品，不自制通用机制。

新实际PyPI声明要求typing-extensions>=4.16.0、typing-inspection>=0.4.4；
旧4.15.0/0.4.2不满足。因此有限范围是四包：pydantic2.14.2、core2.50.2、
typing-extensions4.16.0、typing-inspection0.4.4；保持29节点及其它25项，
不伪装两包或单叶替换。保持sigstore4.5.1、CPython3.13.16 traditional GIL/
Darwin arm64及pydantic[email]，核全部入边、必需版本与marker，不能删email链。

## Non-goals、所有权与白名单

仅下列10个tracked路径，主会话唯一writer，先索引后改实质：

- `STATUS.md`
- `plans/README.md`
- `plans/CT232_PYDANTIC_NATIVE_CLOSURE.md`
- `plans/contract_foundation/CT232_REVIEW.md`
- `plans/contract_foundation/SIGSTORE_WHEEL_SUPPLY.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/sigstore_probe/README.md`
- `tools/sigstore_probe/requirements.lock`
- `tools/sigstore_probe/THIRD_PARTY_LICENSES.md`

公开metadata/固定源/下载与唯一短续办记录仅本片`.checks/ct232-20261103/`；
旧记录/环境只读。标准库隔离读取JSON/ZIP/hash/文本，系统curl仅精确公开
HTTPS、禁curlrc/继承凭据/重定向、默认TLS、限时限长；可复用既有静态reader。
候选文件0400只作数据，系统otool只读Mach-O，不加载库。禁止安装/import/
执行新旧候选、原tests/PoC、pip/uv/Rust/Go/Cosign/OpenBao/help/version/
server/KV；不新建venv，不改通用reader或借旧工具准入扩大用途。

不改其余25wheel、DNS override、旧原生事实/旧查询时间、资产/根/signers/
上游/C1/机器/32CSV/旧计划与AGENTS。五项admission全部false，不处置所有
native风险、重建二进制或宣称完整来源认证、安全/许可/ABI/性能/SDK兼容。

## 验证、审查与停止条件

实际四wheel核PyPI size/SHA/未yank、METADATA/完整RECORD、命名许可/通知及
完整可对应Python源；core内嵌SBOM与固定原Cargo声明逐项核关键组件，原生
payload只作格式/架构读取，不把声明当实际编入或代码证明。原许可证同字节
则复用全文；变动须保存完整文本，不靠metadata许可名或忽略vendored通知。

独立预期来自原parent/目标、原作者发布/固定源与原通告/修复；按其受影响
边界核新声明，不以本次库存自证。四新PyPI版本及新core内registry Cargo
声明单独查询，分别记时间和范围；其它旧快照仅按制品未变复用，不合成
全图当前扫描。空结果不等安全，attestation存在不等独立发布认证。

核其它25条目/运行边、全部入边范围/extra/目标、所有false及原source输入
保持；坏hash/错误core配对/漏两个必需typing升级/漏email边/其它项漂移/
准入翻转都停止选入。只作静态输入与关系检查，不冒称真实消费者运行测试。
至少git diff/show --check、白名单、变动文件UTF8-LF/非软链/本地链接核对。
旧两树各50测试/4反例仅按33输入未变复用，不重复全仓保护扫描或旧suite。
双reviewer先据原输入列正常/边界/失败预期，再审精确candidate；不参与实施、
不写入或再委派，沿用已确认实际模型元数据不可见限制，不称跨模型盲审。

必要依赖超四包、目标/入边不满足、原生/许可/源与实际字节不符、输入/方法/
范围实变时先停止受影响写入并更新计划；新finding未关闭不收口。若上游没有
可用修复制品，可交付有界阻断核定但不得假称修复或放宽未知。最多两轮集中
返修；普通调试不算交付返修。Rollback使用新显式提交，不重写共享历史或
清理用户工作。

## 交付与剩余风险

沿用提交/push/PR授权；完成验证/精确独立双审后提交推送，核实际远端/本地
0/0及干净状态。PR按当前协作规则待人工亲自合并，不动保护/额度或自动合并。
阶段accepted仅指选定静态闭包交付；安装/执行、完整原生许可/独立发布认证、
实际SDK/隔离及其它native问题继续阻断，不提前记录新head的自动审查通过。
当前无Scope偏差，验证、审查与必要输入改选随实质结果更新。

原2.14.2发布另列两项JSON/extra验证通告，已读原owner页面；新单版本查询
空结果不能覆盖这些直接原来源。它们只补本次同四包的安全输入，不扩大
实现范围；记录原适用条件/修复版本，不声称SDK已走相应路径或实测通过。

## 当前有限交付与验证

四包闭包已提交，精确实质独立双审各P1/P2/P3=0/0/0；一轮集中返修关闭
发布材料计数P3，当前14份200/9份404/6份不可用，全部仍未独立认证。
实质验证通过10路径/1115本地链接、136新RECORD/118源成员/101原Cargo
registry checksum、13入边9适用与8静态反例；其它25缓存size/SHA/0400已
补核一致，37适用边/DNS override/五false保持。没有运行候选或原tests。

原32CSV/机器/C1保持，旧两树各50测试与4反例仅按各33输入未变复用；
未重跑旧suite或全仓保护扫描。最终六管理页只补查受影响链接/差异/Git
标准检查，四实质保持已审字节，复用未变制品/源与原生证据。

原生声明版本处置不证明机器码或SDK修复；RFC3161/block-buffer、完整原生
许可/来源、独立发布认证与隔离仍需后继独立计划。有限accepted不提高
Veronica成熟度或执行准入；最终组合/实际远端/新head自动审查在任务/Git/
PR现场另核，不提前记未发生的验证通过。
