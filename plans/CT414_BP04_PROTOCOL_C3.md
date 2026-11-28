# CT414 bp04 common protocol/pending Context limited C3 reference model

`in_progress`。目标：为 bp04 **common type-specific protocol 62 + pending Context assignment 62 = 124
父**建立有限 C3 参考模型与测试：protocol scope、owner-only 写、context assignment 四字段、pending
不可复用。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或
成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_PROTOCOL_C3.md、
spec/contract/reference_models/bp04_protocol_v1/{bp04_protocol.py,test_bp04_protocol.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 与 ADR-BP04-002-R1/009-R1；bp04 的 124 父。

## Model and tests

`Protocol`：scope、owner_writer、context_assignment、pending_no_reuse。

测试 4 个 case：scope、owner、assignment、pending。

## Verification

运行 `python3 spec/contract/reference_models/bp04_protocol_v1/test_bp04_protocol.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，124 父全部 out。
Deviations: none beyond the 124 out.

当前候选已生成：`bp04_protocol.py`、`test_bp04_protocol.py`、`README.md`，4 个 case 全 PASS；
`R36_BP04_PROTOCOL_C3.md` 记录 124 父矩阵（0/0/124）。独立审查尚未完成，CT414 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,840 父尚无
matrix 入口。
