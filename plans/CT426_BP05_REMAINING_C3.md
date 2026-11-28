# CT426 bp05 remaining limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 最后 **93 父**（cleanup/freeze-input/workspace/compatibility/runtime/
adr-normative）建立有限 C3 参考模型与测试：cleanup、freeze-input、workspace、runtime。bp05 至此
805/805 父全部有 matrix 行。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_REMAINING_C3.md、
spec/contract/reference_models/bp05_remaining_v1/{bp05_remaining.py,test_bp05_remaining.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

shape-only fixtures（不从 Blueprint 推导）；参考背景 member11:320、member12:76-77、member08。
bp05 的 93 父。

## Model and tests

`Bp05Remaining`：cleanup、freeze_input、workspace、runtime。

测试 4 个 case：cleanup、freeze_input、workspace、runtime。

## Verification

运行 `python3 spec/contract/reference_models/bp05_remaining_v1/test_bp05_remaining.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，93 父全部 out。
Deviations: none beyond the 93 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_remaining.py`、`test_bp05_remaining.py`、`README.md`，4 个 case 全 PASS；
`R36_BP05_REMAINING_C3.md` 记录 93 父矩阵（0/0/93；16 行 out-no-fixture）。

## Acceptance

- 结构 reviewer 在 `35abf5fb` 判 P1=0；P2 指出 16 行 note 无 fixture、测试缺口。已修：
  compatibility/adr-normative → out-no-fixture、补 cleanup evidence/runtime observable/absent
  负例、权威锚点、未编码清单。
- 本切片只提供无父绑定 fixture；bp05 805 父全部有 matrix 行；8,600 父 C3 全域全 open，本片未
  关闭任何父。
- Deviations: 93 父全部 out；compatibility/adr-normative 无模型路径。
- P3 residual：谓词为自造 premise、累计口径；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；bp05 805 父全部有入口，其他域
3,642 父尚无 matrix 入口。
