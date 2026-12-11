# CT394 bp00 admission-matrix limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **admission-matrix 145 父**建立有限 C3 参考模型与测试：四互斥类别
精确边界、跨类移动需 ADR、消费者集合、组合值不合并 writer、schema 不在此冻结。范围仅 reference
model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_ADMISSION_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_admission_v1/{bp00_admission.py,test_bp00_admission.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01 与 bp00 ADR；CT357 的 admission-matrix 145 父。

## Model and tests

`AdmissionMatrix`：classify、move_requires_adr、consumers、writers_not_merged、evidence_only。

测试 5 个 case：四类、跨类 ADR、消费者/writer、schema。

## Verification

运行 `python3 spec/contract/reference_models/bp00_admission_v1/test_bp00_admission.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，145 父均为 partial。

当前候选已生成：`bp00_admission.py`、`test_bp00_admission.py`、`README.md`，5 个 case 全 PASS；
`R36_BP00_ADMISSION_C3.md` 记录 145 父矩阵（0/145/0）。

## Acceptance

- 结构 reviewer 在 `8090494b` 指出 30/115 为 ID 前缀截断、四类互斥未编码、consumers 空集、writer/ADR
  未绑定。已修：矩阵 0/145/0、concept→class registry、BP00-owned ADR、allow-none consumers、
  merged writer 拒绝、5 个 case。
- 本切片只声明通用前置覆盖，145 父全部 partial；876 行 bp00 c3_status/case_status 不变（全 open）。
- P3 residual：-O 假绿、evidence_only 同义反复、头部措辞；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,499 父（441 bp00 +
6,058 其他域）尚无矩阵入口。
