# CT390 bp00 information-layers/eligibility limited C3 reference model

`in_progress`。目标：为 bp00 的 **information-layers 20 + eligibility-applicability 24 = 44 父**建立有限
C3 参考模型与测试：四层 sole authority/不假设可重建；discover/resolve/dispatch 独立 checkpoint，不
制造上游、不授予下游；unknown/mismatch/conflict fail closed。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_LAYER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_layer_v1/{bp00_layer.py,test_bp00_layer.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member02/03/09 等与 bp00 ADR；CT356 的 44 父。

## Model and tests

`LayerCheckpoint`：layer、checkpoint、no_grant、fail_closed。

测试 4 个 case：layer authority、checkpoints、no grant、fail closed。

## Verification

运行 `python3 spec/contract/reference_models/bp00_layer_v1/test_bp00_layer.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 20 父的部分谓词、24 父 out。

当前候选已生成：`bp00_layer.py`、`test_bp00_layer.py`、`README.md`，4 个 case 全 PASS；
`R36_BP00_LAYER_C3.md` 记录 44 父矩阵（0/20/24）。独立审查尚未完成，CT390 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,890 父（832 bp00 +
6,058 其他域）仍 open。
