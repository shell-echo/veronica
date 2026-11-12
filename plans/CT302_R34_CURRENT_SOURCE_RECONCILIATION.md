# CT302 accepted r34 remaining source/current reconciliation

## Scope and objective

`planned / r34-current-source-reconciliation`。本切片承接 CT301 发布后的 C2 首个可派发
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
遇到 source/member 行号漂移、ADR identity 变化、owner/issuer/key/phase 新含义或 scope
变化，保留可审查候选并停止受影响映射，先建立新的 Blueprint 决策计划；不由本切片猜补。

## 交付与验证

建立唯一 `r34_bp05_source_reconciliation.csv`（240 行，一源一行）及本计划的审查记录，
字段至少覆盖 legacy/current member 与行段、ADR、relation、原 disposition/reason/
obligation IDs、当前 source duty、direct/context 反边、C3/case 状态和未决说明。使用标准
CSV parser 做行数/列宽/唯一性、current 行段存在性、原字段保留、direct/context 双向闭合、
UTF-8/LF/往返和 `git diff --check`；语义抽查 positive、single-fault、unknown、replay、
phase 与 Scenario/owner 未决边界。两位未参与作者审精确 candidate，必要 finding 关闭后
才提交并以 SSH 核实际远端一致。

## 所有权、回滚与后继

Root 是唯一 writer，白名单为本计划、`plans/README.md`、新 reconciliation CSV 及对应
review/checkpoint；不改 CT301 已发布文件。回滚用新显式提交，不重写共享历史。该切片只能
交付 source/current 追溯输入；完成后仍须按 closeout 顺序继续 owner 恢复、全域原子双向
覆盖、C3 typed source/current/phase 与后续 C4–C7。
