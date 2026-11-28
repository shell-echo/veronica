# CT400 bp01 context content/WorkOrder.create limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 的 **Context Engineering opaque content 20 + WorkOrder.create 19 = 39 父**
建立有限 C3 参考模型与测试：content 存在不是权限权威、transition from/to、admitted current 未消费、
planned identity。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_CONTEXT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_context_v1/{bp01_context.py,test_bp01_context.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 39 父。

## Model and tests

`ContextWorkOrder`：content_not_authority、transition、admitted_decision、planned_identity。

测试 4 个 case：content、transition、admitted、planned。

## Verification

运行 `python3 spec/contract/reference_models/bp01_context_v1/test_bp01_context.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试证明 11 父的部分谓词、28 父 out。

当前候选已生成：`bp01_context.py`、`test_bp01_context.py`、`README.md`，4 个 case 全 PASS；
`R36_BP01_CONTEXT_C3.md` 记录 39 父矩阵（0/11/28）。

## Acceptance

- 语义 reviewer 在 `3370b62a` 指出 28 父无路径、content/transition/绑定过称。已修：矩阵 0/11/28、
  content 维度收窄、closed absorbing、过渡 fixture 改 open→closing、8,561 拆分、4 个 case。
- 本切片只声明 11 父的部分谓词、28 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：truthiness、-O 假绿、note 模板；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，其中 8,561
父无本片矩阵入口。
