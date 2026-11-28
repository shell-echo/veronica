# CT383 bp02 offering/selection/completion limited C3 reference model

`in_progress`。目标：为 bp02 的 **offering/selection/completion 73 父**建立有限 C3 参考模型与测试：
载体 14 项绑定；offering 不单独授予 execution authorization/fixed modality；outcome 精确为
selected/no-match/unresolved。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_OFFERING_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_offering_v1/{bp02_offering.py,test_bp02_offering.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03/09 等与 bp02 ADR；CT356 的 offering 73 父。

## Model and tests

`OfferingSelection`：bind、select、outcome_is_exact、not_authorization。

测试 6 个 case：normal bind、replaced binding、missing binding、exact outcomes、unknown outcome、
offering not authorization。

## Verification

运行 `python3 spec/contract/reference_models/bp02_offering_v1/test_bp02_offering.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 22 父的部分谓词、51 父 out。

当前候选已生成：`bp02_offering.py`、`test_bp02_offering.py`、`README.md`，6 个 case 全 PASS；
`R36_BP02_OFFERING_C3.md` 记录 73 父矩阵（7/15/51）。独立审查尚未完成，CT383 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
873 个 bp02 父与 7,604 个非 bp02 父仍 open。
