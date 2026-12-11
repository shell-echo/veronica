# CT396 bp00 concept-audit limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **concept-audit 227 父**建立有限 C3 参考模型与测试：五处置精确、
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
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，172 父 partial、55 boundary 父 out。

当前候选已生成：`bp00_concept.py`、`test_bp00_concept.py`、`README.md`，5 个 case 全 PASS；
`R36_BP00_CONCEPT_C3.md` 记录 227 父矩阵（0/172/55）。

## Acceptance

- 语义 reviewer 在 `5a66a9b4` 指出 inherits 未编码、55 boundary 行应 out、canonical/merge/remove 浅；
  结构 reviewer 指出 inherits 未比较处置一致。已修：inherits 查审计表并比较处置、canonical 入 digest、
  merge 需 canonical、remove 绑定 term、矩阵 0/172/55。
- 本切片只声明 172 父的部分谓词、55 父 out；876 行 bp00 c3_status/case_status 不变（全 open）。
- P3 residual：空白名/NFC、-O 假绿、字段分离布尔门；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,144 父（86 bp00 +
6,058 其他域）尚无矩阵入口。
