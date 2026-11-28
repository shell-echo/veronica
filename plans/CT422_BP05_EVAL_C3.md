# CT422 bp05 subject-branches/evaluation limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 **subject-branches 86 + evaluation 59 = 145 父**建立有限 C3 参考模型与
测试：evaluation 三结果、branch subject、aggregate 边界。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_EVAL_C3.md、
spec/contract/reference_models/bp05_eval_v1/{bp05_eval.py,test_bp05_eval.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member10:241-248 (EvaluationDecision) + member11:103-130 (subject branches) +
ADR-BP05-004-R1/002-R1；bp05 的 145 父（CT367 disposition）。

## Model and tests

`Evaluation`：evaluate、branch_subject、no_aggregate。

测试 3 个 case：evaluate（三 token + evidence 语义）、branch_subject、coverage_sanity。

## Verification

运行 `python3 spec/contract/reference_models/bp05_eval_v1/test_bp05_eval.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，145 父全部 out。
Deviations: none beyond the 145 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_eval.py`、`test_bp05_eval.py`、`README.md`，3 个 case 全 PASS；
`R36_BP05_EVAL_C3.md` 记录 145 父矩阵（0/3/142）。

## Acceptance

- 结构 reviewer 在 `b1e52dc8` 判 P1：权威不含 evaluation 三态；P2：token/分支/aggregate 名实。
  已修：member10/ADR-004-R1 权威、not-satisfied token、九分支封闭集合、coverage_sanity 更名、
  3 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 142 父 out；evidence schema、aggregate-override 规则、branch-specific digest 未编码。
- 语义 reviewer 指出 evidence None 拒绝 unresolved；已改 valid/missing/invalid，unresolved 不允许 valid。
- P3 residual：evaluate digest 不绑 evidence、测试窄；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 4,033。
