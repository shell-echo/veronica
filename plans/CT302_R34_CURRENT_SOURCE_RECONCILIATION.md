# CT302 accepted r34 remaining source/current reconciliation

## Scope and objective

`accepted / r34-current-source-reconciliation-static-closed`。本切片依赖 CT301 的静态处置，承接 C2 首个可派发
工作，处理 closeout 所列“全域当前源核定”中尚未形成独立当前桥接的 BP05 240 个源单位：
member10、member11、member12 与四份有效 BP05 ADR。目标是把 legacy source unit、accepted
r34 current member/line span、revision/identity 关系、source kind/disposition/reason、
原 obligation 反边和当前仍未决的语义/C3 边界放进自包含、可审查的 source reconciliation
记录；不把相同字节、定位或记录格式提升为当前语义、可信来源或 Contract/Gate 通过。

## 权威输入与依赖

- accepted r34 `BLUEPRINT_INPUT_SCOPE.md`、member10/11/12、完整有效 BP05 ADR 及
  `bp05_sources.csv`/`bp05_obligations.csv`；
- CT150 BP05 有限来源分解、CT283 Scenario 语义提案、CT284–286 当前局部处置及
  CT301 已发布的验证与双审方法，仅按已证明范围复用；
- `CONTRACT_CLOSEOUT.md`、`C2_C3_COMPLETION_PATH.md` 与 `ATOMIC_TRACE.md` 作为仓库计划
  边界，不定义 Blueprint 含义。

## Non-goals 与停止条件

不改 accepted Blueprint、C1、原始 bp05 表、机器/锁/实现、owner 决策或 Scenario current
语义；不执行领域 case、Conformance、Gate、安装、真实 source/effect、SDK/VM 或外部副作用。
行号移动本身可在同一章节、同一有效 ADR identity 与逐行相同的版本 diff 等值块内核定；
若无法唯一定位、ADR identity/内容变化、出现 owner/issuer/key/phase 新含义或 scope
变化，则停止受影响映射，先建立新的 Blueprint 决策计划；不由本切片猜补。

## 交付与验证

交付两张规范化表与 `contract_foundation/CT302_REVIEW.md`：
- `r34_bp05_source_reconciliation.csv`：240 行，一源一行，保留原 source 全部十列（含 reason），
  增加 r29/r34 路径与 current 行段、关系、定位依据、direct/context edge 引用及未决状态。
- `r34_bp05_source_work_edges.csv`：按 source、关系种类、disposition 文件、work 文件与 ID
  唯一，逐项保存经原父项的 direct/context 关联、父项集合、反查字段、实际 work scope、
  applicability 与 phase_error。文件+ID 才是 work 身份；关联不是 source 本身 governing
  work 的证明，更不把 work 全部条件或 case 扇出给每个 source。

比较基线为 CT150 明定的完整 accepted r29，当前为完整 accepted r34。member10/12 全文
相同；member11 的增加段及四个 BP05 ADR 的位移按完整版本 diff、section/ADR 边界和逐行
相同文本核定，不用相似度或最近命中猜配。79 个无原父 source 保留原 reason，逐行记录
对现有 14 个 r34 work/gaps 表 source 字段的有界负向查询；不据空关系推 N/A 或 C2 完成。
不更改现有 disposition/gaps、原 bp05 表或其机器消费。

使用标准
CSV parser 做行数/列宽/唯一性、current 行段存在性、原字段保留、direct/context 双向闭合、
UTF-8/LF/往返和 `git diff --check`；语义抽查 positive、single-fault、unknown、replay、
phase 与 Scenario/owner 未决边界。先提交本地可审查 candidate，再由两位未参与作者审精确 candidate；必要 finding 关闭后
收口审查结果并按授权发布，以 SSH 核实际远端一致。

## 所有权、回滚与后继

Root 是唯一 writer，白名单为本计划、`plans/README.md`、两张新 CSV 与
`plans/contract_foundation/CT302_REVIEW.md`；不改 CT301 已发布文件。回滚用新显式提交，不重写共享历史。该切片只能
交付 source/current 追溯输入；完成后仍须按 closeout 顺序继续 owner 恢复、全域原子双向
覆盖、C3 typed source/current/phase 与后续 C4–C7。

## 当前依赖与剩余风险

CT301 已提供有限静态处置；本切片只依赖其已证明范围。CT302 当前未证明全域来源穷尽、
owner/current/phase 语义闭合或真实 source。Repository 的 PR 与合并进度不作为内容权威；
实际集成依赖在任务上下文核对，未满足前不声称已独立基于 main 接续。
CT302 当前候选分支堆叠在 CT301 分支上，不是从当前 main 直接分支；当前 main 尚未
含 CT301。保留此集成依赖，不改写历史。CT301 进入 main 前，只可提供候选或以
CT301 分支为 base 的依赖 PR，不能将其发布为已满足依赖的 main-based 候选；最终合并由人工执行。

## 验证、审查与偏差

两表 240 source / 1381 edge 静态检查通过：原十列逐行保持、81 个 current 位移、
section/canonical ADR、860 原父反边、975 direct / 406 context 经父关联、79 个无父
来源有界负向、UTF-8/LF/CSV 往返与实际路径均核对。两路未参与作者的精确候选只读
审查均 P1/P2/P3=0/0/0，无必要 finding。具体覆盖与限制见
`contract_foundation/CT302_REVIEW.md`。仅有限静态核定 accepted；C3 和全部领域 case
状态仍为 open/not_executed。没有运行旧 suite 或 CT301/领域 case。

实施前已把补充关系表和有限负向查询纳入计划；没有修改上游含义或扩大到真实来源证明。
CT301 未进入 main 的集成依赖保持；发布候选不代表该依赖已解除。后续仍须核定 79 个
无父来源的实际语义适用、owner 恢复、全域原子双向覆盖与 typed source/current/phase。
