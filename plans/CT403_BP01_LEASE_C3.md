# CT403 bp01 lease-use/merge/transition limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。范围限定：Begin-termination/await 仅取
transition-matrix phase（不含同 subject 的 case-requirement 行）。目标：为 bp01 的 **Lease-use admission 13 + live protected Workspace profile 11 +
active assignment 10 + AgentRun.await 10 + Workspace.merge 9 + WorkOrder.begin-termination 9 = 62 父**
建立有限 C3 参考模型与测试：lease one-shot、merge 授权/tenant/app/cross-workspace、transition
from/to、await current。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_LEASE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_lease_v1/{bp01_lease.py,test_bp01_lease.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 62 父。

## Model and tests

`LeaseMergeTransition`：lease_use、merge、transition、await_dependency。

测试 5 个 case：lease、merge auth、cross tenant、transition、await。

## Verification

运行 `python3 spec/contract/reference_models/bp01_lease_v1/test_bp01_lease.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试证明 14 父的部分谓词、48 父 out。

当前候选已生成：`bp01_lease.py`、`test_bp01_lease.py`、`README.md`，5 个 case 全 PASS；
`R36_BP01_LEASE_C3.md` 记录 62 父矩阵（0/14/48）。

## Acceptance

- 语义 reviewer 在 `ca6a6a6c` 指出 47 父无路径、merge cross-workspace fail-open、0134 replay 反向。
  已修：矩阵 0/14/48、merge 缺键 fail closed、lease replay 返回历史、from 侧测试、5 个 case。
- 本切片只声明 14 父的部分谓词、48 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：transition 调用方自证、await 布尔、note 模板；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,805 父尚无
matrix 入口。
