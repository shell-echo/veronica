# CT453 r36 无有限额度批准的 OAD 同键记录

`accepted`（有限 C3）。在 same allocation 公共 OAD claim 空间记录显式选择的
无有限额度 authorized OAD，保存自己 current 和适用义务。

## 范围与权威

使用 CT312 的 accepted r36 member01 第 27 行、member04 第 119–140、
781–789、807–815、838–844、A13 及有效 ADR-BP03-002-R2。接续 CT448–452，
关联 OU36-K03/K06/K11/K12。以 exact 原请求/lineage/operation、独立治理、
批准适用性和原 policy/current 顺序观察为前置。保持独立 OAD current、幂等、
发布和适用审计义务，验证不会生成或推进 approval-use 状态。共享本地 OAD
claim 与 identity 去重，并保持早期事件可读。

片内只接受以独立合成观察选定的无 finite approval 正向分支。原始来源、
授权评估、非正向无有限额度分支、跨 owner 顺序、合法读取、实际发布、物理
持久性、运行 Gate 继续按各自条件验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 及
`spec/contract/source_inputs/approval_use_r36/` 下 `standalone.py`、
`reservation_store.py`、`tests/test_standalone.py` 及 `README.md`。

本机 CPython 3.13.16 / SQLite 3.53.1，验证同 allocation 下无 use 写入、
错误分配和批准适用性拒绝、原 source 顺序未决拒绝、共同 claim、失败回滚、
原回执恢复和早期历史兼容。核路径、链接、工作及 `git diff --check`，
双独立 reviewer 审精确提交。输入漂移或 P1/P2 未闭时保留差异并停止接受，
回滚采用新显式提交。原父及 A1–A15 按原状态。

## 验收

CPython 3.13.16 / SQLite 3.53.1 定向套件 65/65，含本片 7 项。
验证空库无 use chain、原 use 水位、错配及未知输入拒绝、共同 claim 和
OAD identity、义务写入失败的整体回滚以及只读原回执恢复。
OU36-K03/K06/K11/K12 与 A13 按工作表及 accepted r36 原文定位。
九路径、链接及 `git diff --check` 通过。

独立语义和结构审查各为 P1/P2/P3 0/0/1。两路同一 P3 为缺一条观测侧
单独漂移的回归测试。应保持原预期，修改观察的 source-order Revision 或审计
适用性并重算 Digest，验证两侧各自有效时仍拒绝提交且库快照相同。
无偏差。原 139 父、43 工作及 A1–A15 的 C3 或架构执行状态按原表，仍为
`open` / `not_executed`。实际消费与真实来源仍待独立验收。
