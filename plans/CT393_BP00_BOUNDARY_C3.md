# CT393 bp00 boundary-invariants/failure-convergence limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **boundary-invariants 47 + failure-convergence 51 = 98 父**建立有限 C3
参考模型与测试：单 writer/副本非 writer、观察层不写 current、六概念独立、私有身份不控制、六类异常
fail closed、BP00 不选技术/不产生 Gate。范围仅 reference model，不声明真实 source/current、读取、
事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_BOUNDARY_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_boundary_v1/{bp00_boundary.py,test_bp00_boundary.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01 与 bp00 ADR；CT357 的 boundary/failure 98 父。

## Model and tests

`BoundaryInvariant`：single_writer、copy_is_not_writer、layers_separate、concepts_independent、
private_identity_not_control、fail_closed_inputs、no_technology_selection。

测试 7 个 case：writer、layers、concepts、private、fail closed、no tech。

## Verification

运行 `python3 spec/contract/reference_models/bp00_boundary_v1/test_bp00_boundary.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 10 父的部分谓词、88 父 out。

当前候选已生成：`bp00_boundary.py`、`test_bp00_boundary.py`、`README.md`，7 个 case 全 PASS；
`R36_BP00_BOUNDARY_C3.md` 记录 98 父矩阵（0/10/88）。独立审查尚未完成，CT393 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,644 父（586 bp00 +
6,058 其他域）尚无矩阵入口。
