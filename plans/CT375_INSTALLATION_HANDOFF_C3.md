# CT375 installation handoff/handoff-read limited C3 reference model

`in_progress`。目标：为 installation 的 **handoff 17 + handoff_read 15 = 32 父**建立有限 C3 参考
模型与测试：consumer 必须独立核 Lineage/BP03 exact current committed result、durable local closure、
matching terminal claim、publication/expected-audit 收敛；每个 owner 在自身 handoff/handoff_read
独立重验 delegation/material/claim/Lineage/BP03 current；final-read 只允许 mandate 指定 read-only
recipient 与精确 representation，不赋 write/general read。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_HANDOFF_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_handoff_v1/{installation_handoff.py,test_installation_handoff.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的 handoff/handoff_read 32 父。

## Model and tests

`Handoff`：consume（exact consumer、lineage/bp03 current、lineage/bp03 closure、claim、publication
全真、audits 全真非空）、revalidate（owner+boundary、5 维 current、返回绑定 digest）、final_read
（exact recipient/representation、privilege 仅 read）。

测试 8 个 case：normal、wrong consumer、7 类 single-fault、unknown handoff、revalidate boundary/current、
revalidate stale/absent、final-read exact、final-read only read。

## Verification

运行 `python3 spec/contract/reference_models/installation_handoff_v1/test_installation_handoff.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 32 父的部分谓词。

当前候选已生成：`installation_handoff.py`、`test_installation_handoff.py`、`README.md`，8 个 case 全
PASS；`R36_INSTALLATION_HANDOFF_C3.md` 记录 32 父矩阵（3/28/1）。独立审查尚未完成，CT375 仍不能
accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
183 个 installation 父无本片模型覆盖（88 个未被任何 installation limited-model 切片处置、98 个
仍无任何模型覆盖，含本片 1 个 out），8,386 个其他域父仍 open。
