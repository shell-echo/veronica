# CT527 r36 OAD 必需当前输入复核

`accepted`（有限 C3）。

## 范围与权威

按 accepted r36 member04 第 469–478、489–508、1010 行与 member06 第
88–103、134–142 行，承接 CT526 的 F5 原父 O-03C-0458、工作 BC-W0458。
在 CT458 本地 OAD 消费和 CT465 派发准备入口比较调用方独立选定的必需原输入
完整引用。即使已提交 OAD 与当次观察一致，缺少必需成员仍须失败闭合。
用普通操作的 DataHandlingDecision 夹具核正例、缺失、未知和版本错配。
适用范围为必须进入该 OAD 的原输入。依赖 OAD 的后置决定在各自阶段验收。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 一个本地 OAD/Handling 组合的消费及派发准备验证。 |

## 所有权与验证

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，
以及 `spec/contract/source_inputs/approval_use_r36/` 的 `README.md`、
`consumer.py`、`reservation_store.py`、`tests/test_consumer.py`、
`tests/test_dispatch_preparation.py`。

本机 CPython 3.13.16 默认模式实跑 approval-use 套件。核既有记录兼容、
独立选定、缺失与未知、完整 Ref、拒绝后不写入及证据范围。核原表、链接、白名单
及 `git diff --check`。两位独立 reviewer 审精确候选。输入漂移、历史
不兼容或 P1/P2 未关闭时停止接受并保留差异。通过新提交回滚。

## 待验边界

本片从调用方接收适用输入的选择。真实选择来源、完整 Handling 证据、合法读取、
跨 owner 当前性、实际效果、同版 Conformance 和正式 Gate 按各自阶段验收。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 102/102。
新增断言验证本地检查的必需 Handling Ref、完整版本与摘要、当次观察缺失或未知，
以及已选 OAD 和观察一致但缺少必需输入时阻止派发准备。原表映射、10 条白名单、
5 个本地链接和 `git diff --check` 均通过。

独立语义及结构审查均为 P1/P2/P3 0/0/1。语义审查另核受影响类 18/18，
并以内存探针验证观察 Ref 的版本与摘要错配、选定 Handling 的派发准备正例和
观察未知的重试拒绝。上述场景的持久回归为 P3 余量。无实施偏差。
原父及当前工作为 `open`，原案例为 `not_executed`，全域 C2/C3 仍进行中。
