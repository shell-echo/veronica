# CT469 r36 Provider Binding 本地发行

`accepted`（有限 C3）。将五组精确前置的比较和单个 Provider Binding key
的五成员本地发行、后继及历史恢复接起来。

## 范围与权威

采用 CT312 选定的 accepted r36，依据 member01 第 31 行、member03 第
157–178、189–227 行、member09 第 106–131 行及 ADR-BP02-004-R2。
承接 CT442 的 PV-W048、PV-W063–070、PV-W079–083，复用 CT468 准备检查和
CT444/466 的单 key SQLite 事务。对独立 key 比较初始缺席或精确自身前驱，
将经检查的不可变 Binding 字节及前置 checkpoint Digest 绑定到同一事件。
此有限后继 profile 保持 lineage、scope 和 Profile 集合，允许更换已核的
同一逻辑 definition、projection 或 basis 的精确后继。重放保原结果及待发布义务。

各前置为受保护合成观察，真实原源、合法读取、跨 owner 当时适用性及顺序、
物理持久性及实际发布分别验收。正式生命周期使用、运行配置、activation、
dispatch 与 Gate 各保适用 preconditions。

## 所有权、验证、停止与回滚

主会话唯一 writer。十路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `binding_issuance.py`、
`binding_prerequisites.py`、`definition_issuance.py`、
`tests/test_binding_issuance.py` 和 `README.md`。

实跑 Provider 套件。核五成员、对单一成员注入失败、过期前驱和精确后继、
来源缺失、已知源版本的 Digest 冲突和只读恢复、不同 key 拒绝及既有 Definition/Projection
接口和回执兼容。核路径、链接、既有工作和 `git diff --check`。两位独立
reviewer 审精确候选。输入漂移、兼容或证据失效、P1/P2 未闭时保留差异，
停止受影响接受。回滚用新显式提交。原父和案例按原表，偏差和余项随验收记录。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 Provider 套件 149/149，含 7 项
Binding 发行定向测试。核十路径、五链接、14 个既有工作和 `git diff --check`。

独立语义和结构审查均为 P1/P2/P3 0/0/0。只读重开 CT468 的 Definition 和
Projection 历史时原回执逐字段相符。独立检查后继事务四个写入点的逐项回滚，
并验证隔一代复用已知 revision 时拒绝不同 Digest。无偏差或 P3 余项。
原父与原案例保持 `open` / `not_executed`。
