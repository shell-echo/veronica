# CT410 bp01 remaining carriers limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 最后 **101 父**建立有限 C3 参考模型与测试：identity、fields、transition、
no implicit inheritance。bp01 至此全部父进入 matrix 入口。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_REMAINING_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_carrier2_v1/{bp01_carrier2.py,test_bp01_carrier2.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 101 父。

## Model and tests

`Carrier`：identity、fields、transition、no_implicit_inheritance。

测试 4 个 case：identity、fields、transition、inheritance。

## Verification

运行 `python3 spec/contract/reference_models/bp01_carrier2_v1/test_bp01_carrier2.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只提供无父绑定的通用 fixture，101 父全部 out。
Deviations: none beyond the 46 out.

当前候选已生成：`bp01_carrier2.py`、`test_bp01_carrier2.py`、`README.md`，4 个 case 全 PASS；
`R36_BP01_REMAINING_C3.md` 记录 101 父矩阵（0/0/101）。

## Acceptance

- 结构 reviewer 在 `6d3c6db8` 判 P1=0；P2 指出 6 父过度分类、partial 判据不可复现。已修：
  矩阵改 0/0/101（Carrier 无父绑定）、fields 入值、transition phase 词汇、docstring、入口口径。
- 语义 reviewer 指出“bp01 全部父有入口”过称：实际 bp01 remaining 793 有本套 C3 矩阵行；312 个
  bp01 原父（CT309 297 + Memory 15）仍只有 disposition 入口。
- 本切片声明 101 父全部 out（仅通用 fixture）；8,600 父 C3 全域全 open，本片未关闭任何父。
- bp01 793 remaining 全部有本套 C3 矩阵行；312 个 bp01 原父（CT309/Memory）仍只有 C2 disposition；
  5,265 余额中 312 属 bp01、4,953 属其他域。
- Deviations: no implicit inheritance 仅覆盖 reuse，未覆盖 renewal/retargeting/holder transfer。
- P3 residual：-O 假绿、fields 存在性；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；bp01 至此全部父有入口，其他域
5,265 父尚无 matrix 入口。
