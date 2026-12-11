# CT457 r36 OAD 同键后继关系

`accepted`（有限 C3）。在发行 OAD 的同一 Operation Authorization
allocation 记录明确选定的后继关系。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member01 第 27 行、member04 第
119–140、489–507、781–789、838–844 行及 ADR-BP03-002-R2，关联
OU36-K03/K11、OA-G39/G40。接续 CT455，参考 CT184 的 exact Ref、显式
后继及历史保留逻辑，复用当前 SQLite 同键事务和完整历史重放。

本片限同一 exact lineage/operation 下已经独立发行的两个 OAD。比较两项
exact Ref 及各自本地水位，要求后继晚于前驱发行、当前无本地限制或后继关系，
并且尚未被其它前驱选为后继。允许原受限 OAD 留下后继关系，原限制仍可见。
同提交请求处置、待发布和 expected-audit，保留原发行与限制回执及批准额度。
只读查询区分 superseded、restricted 与无本地限制。

完整原始授权评价、由后继关系发行新 OAD、不同 operation 下的关系、真实来源、
合法读取、实际消费、外部审计投递、物理持久性和运行 Gate 按各自条件验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下 `README.md`、
`reservation_store.py`、`restriction.py`、`tests/test_successor.py`。

用组件 README 入口跑 CPython 3.13.16 / SQLite 3.53.1 定向套件，验证正常、
原限制保留、两侧水位变化、冲突和回环、事务回滚及只读历史取回。核实际
旧库兼容、白名单、链接、工作和 `git diff --check`，交两位独立 reviewer
审精确提交。输入漂移、兼容失效或 P1/P2 未闭时保持差异并停止接受，
回滚采用新显式提交。原父和架构案例状态按原表，偏差和余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 定向套件 84/84，含本片 6 项。
以 CT455 代码生成含限制的原 SQLite 库，核同输入库字节和回执一致，
并用本片代码只读恢复该旧库的限制及回执。
九路径、五个文档链接、四个工作引用和 `git diff --check` 通过。

独立语义和结构审查各为 P1/P2/P3 0/0/1。P3 余项为补三项独立拒绝断言：
后继已受限、已有自己的后继，以及同分配下后继属于不同 operation。
无偏差。原 C3 父及架构案例仍为 `open` / `not_executed`。
