# CT458 r36 OAD 消费前置的本地复核

`accepted`（有限 C3）。复用 CT455/457 的完整日志，在内部消费检查入口比较
本地 OAD 状态、不可变内容和本次消费选择。

## 范围与权威

以 CT312 选定的 accepted r36 member04 第 119–140、489–507、781–789、
838–844 行、member08 第 60–64 行与 ADR-BP03-002-R2 为准。关联
OU36-AT-W09/W11、OU36-K11 和 OA-G42。在同一只读事务中针对精确
OAD Ref 核当前日志状态、原结果、已绑定 actor、lineage、operation、payload，
以及本次 independently selected 的 current inputs 和排序观察。选定输入只覆盖该
OAD 本地 profile 所绑定的角色。比较结果只用于该读取切点的本地检查。
生产 consumer 的原 source/current、合法读取、跨 owner 顺序、最终 side effect
关口、fencing、物理持久性及 Gate 继续按原前置验收。

## 所有权、验证、停止与回滚

唯一 writer 为主会话。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`consumer.py`、`reservation_store.py` 及 `tests/test_consumer.py`。

按组件 README 跑本机 CPython 3.13.16 / SQLite 3.53.1 定向套件。
核首次复核、限制和后继后重验、非正向与未知结果、命令及现值错配、只读快照
和原回执。核范围、原文、工作及 `git diff --check`，精确候选交独立语义和
结构审查。输入漂移、历史不兼容或 P1/P2 未闭时保留差异并停止接受。
回滚采用新显式提交。原父和架构案例状态按原表，偏差与余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 定向套件 91/91，含本片 7 项。核有限
及无有限额度正向记录、受限与被替代后重新读取、错配及未知输入、非正向结果、
义务损坏和原 use 水位保留。既有历史编码沿用 CT457。
九路径、五个链接、四个工作引用及 `git diff --check` 通过。

独立语义和结构审查各为 P1/P2/P3 0/0/1。P3 余项为仅替换单个 current
input 的 observation，以及保持 subject identity 而改变 revision 或 Digest
时的独立回归断言。无偏差。原 C3 父与架构案例仍为 `open` / `not_executed`。
