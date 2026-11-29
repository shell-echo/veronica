# CT441 r36 Memory cut 发布连续性

`in_progress`（有限 C3）。精确重放已登记的 Memory cut 时，在同一 owner-local
SQLite 事务内核对 cut manifest、原请求结果和发布意图。发布写入失败须整体回滚，
重开后的重放须保留原发布知识。

## 范围与权威

以 CT312 选定的完整 accepted r36 为输入。member02 第 110–115 行及 M2、
有效 ADR-BP01-004-R2 的 Memory allocation、member01 第 26 行和发布故障收敛
规定原 owner 与义务。使用 CT313 的 MM-W25–MM-W28、MM-W45，承接 CT440
记录的验证缺口。

复用现有 Registry、SQLite 事务和请求编码。重放核对同 allocation 下原切片
及原意图的内容和已存状态，缺失或冲突须拒绝。沿用 pending/published 作为
私有模型状态。完整 Outbox、投递确认、合法读取、真实 source/current、物理事务
与运行 Gate 继续按各自退出条件验收。

## 所有权、验证与停止

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_MEMORY_DISPOSITION.md`，以及
`spec/contract/source_inputs/memory_r36/` 下的 `memory_tx.py`、
`tests/test_memory_tx.py` 和 `README.md`。

用独占仓库临时 SQLite 测重开、cut 重放和意图状态。注入发布写入失败并核对事务
回滚及精确重试。验证缺失或冲突的历史失败关闭，核对工作引用、白名单和
`git diff --check`。两位独立 reviewer 只读复核精确提交。拒绝接受失效证据
或未关闭的 P1/P2。回滚用新显式提交。
