# CT454 r36 无有限额度的非正向 OAD

`accepted`（有限 C3）。在已独立选定的 Operation Authorization 分配下，
记录无需有限额度的 `denied` 或 `unresolved` OAD 和原发布义务。

## 范围与权威

沿用 CT312 选定的 accepted r36。依据 member01 第 27 行、member04 第
119–140、769–789、807–815、838–844、862 行和 ADR-BP03-002-R2，
接续 CT452–453。关联 OU36-AT-W04、OU36-K03/K06/K11/K12 及 A13。
独立选择并比较治理分配、明确无有限额度的当前适用性、原请求、结果及其
专属原因。本片适用于明确无需额外 expected-audit 的合成记录。
沿用同一 OAD claim 和 identity、独立 current 引用、同提交发布、
历史回执恢复。Grant 和 reservation 的原水位保留。

其它适用性、授权评价、OAD restriction/current 变化、真实来源和读取、
外部投递、实际消费、物理持久性和运行 Gate 各有后续验收条件。

## 所有权与验证

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`nonpositive.py`、`standalone.py`、`reservation_store.py` 和
`tests/test_standalone.py`。

按组件 README 在 CPython 3.13.16 / SQLite 3.53.1 跑定向套件。核两种结果、
空库和原 use 水位、独立观察漂移、错分配和错原因、共用 claim/identity、
发布失败回滚、混合历史只读恢复和原正向事件兼容。核白名单、原工作引用、
链接及 `git diff --check`，交两路新上下文独立 reviewer 审精确候选。

## 停止、回滚与剩余风险

输入漂移、历史兼容失效或 P1/P2 未闭时保留差异并停止接受。回滚使用新的
显式提交。偏差及测试余项在验收时记录。原父与 A1–A15 按原状态。

## 验收

CPython 3.13.16 / SQLite 3.53.1 定向套件 71/71，含本片 6 项。
使用已接受 CT453 代码生成 SQLite 样例，与新代码生成的同输入数据库整库
字节和回执一致。新代码以只读连接从该 CT453 数据库恢复原回执。
核对十路径、五个文档链接、六个工作和场景入口及 `git diff --check`。

独立语义和结构审查的 P1/P2/P3 分别为 0/0/2 和 0/0/1。P3 余项为测试
应独立指定 denied/unresolved 原因类型，以及组件 README 的 CT453 正向段
应明确其描述范围。无偏差。原 139 父、43 工作及 A1–A15 的 C3 或架构执行
状态按原表，仍为 `open` / `not_executed`。
