# CT385 bp02 architecture-cases limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **architecture-cases 130 父**建立有限 C3 参考模型与测试：显式
classification（internal/experimental/remove/defer/target_public_candidate）、canonical pair、discoverability 不推出
resolvability、resolvability 不推出 dispatchability、BP03 predicate fail closed。范围仅 reference
model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_ARCHITECTURE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_architecture_v1/{bp02_architecture.py,test_bp02_architecture.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member02/03/09 等与 bp02 ADR；CT356 的 architecture-cases 130 父。

## Model and tests

`ArchitectureCase`：classify、pair、discoverability、dispatchability、bp03_guard。

测试 7 个 case：classify explicit、absent dimensions、unknown classification、canonical pair、resolvability not inferred、
dispatchability not inferred、bp03 fail closed。

## Verification

运行 `python3 spec/contract/reference_models/bp02_architecture_v1/test_bp02_architecture.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 14 父的部分谓词、116 父 out。

当前候选已生成：`bp02_architecture.py`、`test_bp02_architecture.py`、`README.md`，7 个 case 全 PASS；
`R36_BP02_ARCHITECTURE_C3.md` 记录 130 父矩阵（0/14/116）。

## Acceptance

- 结构 reviewer 指出 encoded/partial 与代码不符、同义父状态不一；语义 reviewer 指出 classification
  域应为五类。已修：CLASSES 五类（public 拒绝）、矩阵 0/14/116、7 个 case（含 absent）。
- 本切片只声明 14 父的部分谓词、116 父 out；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：浅层谓词、-O 假绿、重复父规则、member02 引用；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
632 个 bp02 父与 7,604 个非 bp02 父仍 open。
