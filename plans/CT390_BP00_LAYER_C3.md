# CT390 bp00 information-layers/eligibility limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **information-layers 20 + eligibility-applicability 24 = 44 父**建立有限
C3 参考模型与测试：Authoritative State sole authority/不可重建，Audit/Recording/Telemetry 按
各自权威边界（Telemetry 非权威）；discover/resolve/dispatch 独立 checkpoint，不
制造上游、不授予下游；unknown/mismatch/conflict fail closed。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_LAYER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_layer_v1/{bp00_layer.py,test_bp00_layer.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01 与 bp00 ADR；CT357 的 44 父（bp00 876 处置中的 information-layers +
eligibility 两节；O-00-0341 属 package-boundary，不在本片）。

## Model and tests

`LayerCheckpoint`：layer、checkpoint、no_grant、fail_closed。

测试 4 个 case：layer authority、checkpoints、no grant、fail closed。

## Verification

运行 `python3 spec/contract/reference_models/bp00_layer_v1/test_bp00_layer.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 31 父的部分谓词、13 父 out。

当前候选已生成：`bp00_layer.py`、`test_bp00_layer.py`、`README.md`，4 个 case 全 PASS；
`R36_BP00_LAYER_C3.md` 记录 44 父矩阵（0/31/13）。

## Acceptance

- 结构 reviewer 在 `97a98ca3` 指出 0342/0339/0338 与层父误判、层语义压平；语义 reviewer 在
  `e4212ce3` 指出 telemetry 非权威、plan 权威输入错误。已修：矩阵 0/31/13、四层 canonical 名、
  Authoritative/Telemetry 边界、fail_closed 增加 unknown Profile/Provider not_applicable。
- 本切片只声明 31 父的部分谓词、13 父 out；876 行 bp00 c3_status/case_status 不变（全 open）。
- P3 residual：层词汇/registry、no_grant 独立性、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,890 父（832 bp00 +
6,058 其他域）仍 open。
