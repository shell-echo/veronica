# CT412 bp04 event append/read/operability limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **event append / pre-read / post-read / operability 75 父**建立有限 C3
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
`R36_BP04_EVENT_C3.md` 记录 75 父矩阵（0/0/75）。

## Acceptance

- 结构 reviewer 在 `1c53c504` 判 P1=0；P2 指出 ADR 引错（005→007）、pre_read 拒绝合法 replay。
  已修：ADR-BP04-007-R1、pre_read declared cut 允许 replay、envelope/post-read/operability 措辞、
  未编码补 append binding 9 字段、白名单去掉未改文件、5 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 75 父全部 out。
- P3 residual：-O 假绿、摘要丢维度；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,111 父尚无
matrix 入口。
