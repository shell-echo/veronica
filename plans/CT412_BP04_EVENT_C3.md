# CT412 bp04 event append/read/operability limited C3 reference model

`in_progress`。目标：为 bp04 **event append / pre-read / post-read / operability 75 父**建立有限 C3
参考模型与测试：event 不创建 source state、envelope sequence/cursor、pre-read declared cut（允许 replay，拒绝 guessed）、post-read 不回退、operability 非 authority。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_EVENT_C3.md、
spec/contract/reference_models/bp04_event_v1/{bp04_event.py,test_bp04_event.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 与 ADR-BP04-007-R1；bp04 的 event 75 父。

## Model and tests

`EventAppend`：append、envelope、pre_read、post_read、operability。

测试 5 个 case：append、envelope、pre-read、post-read、operability。

## Verification

运行 `python3 spec/contract/reference_models/bp04_event_v1/test_bp04_event.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，75 父全部 out。
Deviations: none beyond the 75 out.

当前候选已生成：`bp04_event.py`、`test_bp04_event.py`、`README.md`，5 个 case 全 PASS；
`R36_BP04_EVENT_C3.md` 记录 75 父矩阵（0/0/75）。独立审查尚未完成，CT412 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,111 父尚无
matrix 入口。
