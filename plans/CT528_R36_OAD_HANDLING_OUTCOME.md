# CT528 r36 OAD 消费的 Handling 判定

`accepted`（有限 C3）。

## 范围与权威

按 accepted r36 member04 第 469–478、498–508、1010 行与 member06 第
69–103、134–142 行，承接 CT527 和原父 O-03C-0458、工作 BC-W0458。
在本地 OAD 消费入口核对独立选定的单个普通操作 Handling 决定及其当次
观察。观察须绑定同一完整操作边界、主体、用途、载荷摘要和当前输入观察。
BP04 派发准备须核对独立选定的操作用途。
已选定或在 OAD 中声明了 Handling 时，选择缺失、输入冲突和未知均须失败闭合。
显式拒绝也须阻止 BP04 派发准备。既有无 Handling 的有限夹具继续沿其局部范围验收。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 一个普通操作的 Handling 结果及本地 BP04 派发准备校验。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 的 `README.md`、`consumer.py`、
`reservation_store.py`、`dispatch_preparation.py`、`tests/test_consumer.py` 和
`tests/test_dispatch_preparation.py`。

用本机 CPython 3.13.16 默认模式实跑 approval-use，核原表映射、链接、白名单和
`git diff --check`。覆盖 allowed、denied、unresolved、缺失、错作用域、当前观察
或用途漂移、只读与拒绝后的派发状态。两位独立 reviewer 审精确候选。输入漂移、历史不兼容
或 P1/P2 未关闭时暂停验收并保留差异。通过新提交回滚。

## 边界与偏差

本地夹具模拟两份观察。来源认证、真实适用性选择、完整原 predicate、合法读取、
跨 owner 当前性、实际效果、正式案例和 Gate 按原阶段验收。GitHub SSH 当前无法
完成启动拉取。本地从已验收 CT527 开展候选验证，远端同步前重新核对分支漂移。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 106/106。
原义务、处置和工作双向映射，11 条白名单路径、6 处 CT528 本地链接和
`git diff --check` 均通过。已验证原历史可以按原检查点恢复。

初审定位 BP04 请求和独立输入可能共同偏离 Handling 用途。修正后，三方用途
必须一致，新增回归可捕捉缺失校验。独立语义及结构终审均无 P1/P2，分别定向
通过 22/22。结构终审指出的进度表测试计数已同步。

P3 余量为已协调重试中的 Handling 缺失、拒绝、未知和恢复，以及单侧自洽的当前
观察 Ref 漂移尚待持久回归。独立内存探针已核拒绝时双方状态保持和补齐允许观察后的
重试。原父及当前工作仍为 `open`，原案例仍为 `not_executed`，全域 C2/C3 仍进行中。
