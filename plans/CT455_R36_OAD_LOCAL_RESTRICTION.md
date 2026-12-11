# CT455 r36 OAD 同键限制与本地读取

`accepted`（有限 C3）。在发行 OAD 的同一 Operation Authorization
allocation 保存一项明确选定的限制，并提供 exact Ref 的本地状态读取。

## 范围与权威

CT312 选定的 accepted r36 member01 第 27 行、member04 第 481–509、
769–789、838–844 行及 ADR-BP03-002-R2。接续 CT450/452–454，关联
OU36-K03/K11、OA-G39/G40。参考 CT184/185 的 SQLite history 和 exact Ref
读取机制，复用 r36 现有事务、完整日志重放和义务校验。旧 profile 的独立
数据库和 context Digest 不能证明 r36 的共同 allocation，因此不接入其存储。

本片以 independently selected 的本地限制命令和治理分配为前置，核 exact
OAD、原 operation/lineage、该 OAD 自身前驱水位及限制用途。限制只追加一次，
保留原不可变发行记录、历史回执和 grant/reservation 水位。限制、请求
处置、发布及 expected-audit 义务同提交。只读查询核完整当界本地日志，返回
`unknown`、`no-local-restriction` 或 `restricted` 及 cut。

排除 OAD successor、限制主体的真实权限评价、外部审计和投递、受保护
A/B 读取、实际操作消费、跨 owner 顺序、物理持久性和运行 Gate。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`reservation_store.py`、`restriction.py` 和 `tests/test_restriction.py`。

按组件 README 用 CPython 3.13.16 / SQLite 3.53.1 实跑定向套件，核当界
可见限制、相邻 OAD 与原 use 隔离、真实本地事务回滚、旧库兼容、逐 OAD
CAS、分配/命令漂移拒绝及只读恢复。核白名单、链接、工作和 diff check，
两位 fresh-context reviewer 独立审候选。输入漂移、历史不兼容或 P1/P2
未闭时保留差异并停止接受，回滚采用新显式提交。原父和架构案例状态按原表。

## 验收

CPython 3.13.16 / SQLite 3.53.1 定向套件 78/78，含本片 7 项。含既有只读
连接观察后继限制和恢复，原有限额度消费水位和回执保留，审计写入失败整体回滚。
以 CT454 代码生成的混合 OAD 历史，对照同输入的整库字节和原回执一致，
本片代码以只读连接恢复 CT454 生成的数据库。
九路径、五个链接、四个工作引用与 `git diff --check` 通过。

独立语义和结构审查各为 P1/P2/P3 0/0/1。P3 余项为补测正确 Ref 与同分配内
其它 operation 错配，以及把外分配拒绝原因从 `allocation-only` 改为分配
错配。无偏差。原 C3 父与架构案例仍为 `open` / `not_executed`。
