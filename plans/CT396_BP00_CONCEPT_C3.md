# CT396 bp00 concept-audit limited C3 reference model

`in_progress`。目标：为 bp00 的 **concept-audit 227 父**建立有限 C3 参考模型与测试：五处置精确、
列名继承、rename 需 canonical name、remove 禁 normative 使用、字段/生命周期下游审计。范围仅
reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_CONCEPT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_concept_v1/{bp00_concept.py,test_bp00_concept.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01 与 bp00 ADR；CT357 的 concept-audit 227 父。

## Model and tests

`ConceptAudit`：dispose、inherits、remove_prohibits_normative_use、downstream_fields_separate。

测试 5 个 case：五处置、冲突、继承、remove、字段分离。

## Verification

运行 `python3 spec/contract/reference_models/bp00_concept_v1/test_bp00_concept.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，227 父均为 partial。

当前候选已生成：`bp00_concept.py`、`test_bp00_concept.py`、`README.md`，5 个 case 全 PASS；
`R36_BP00_CONCEPT_C3.md` 记录 227 父矩阵（0/227/0）。独立审查尚未完成，CT396 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,144 父（86 bp00 +
6,058 其他域）尚无矩阵入口。
