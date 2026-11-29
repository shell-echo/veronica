# CT448 r36 OAD 与 approval-use 分配绑定

`in_progress`（有限 C3）。按独立选定的现行 BP03 治理分配，核对 reservation
与有限额度 OAD 各自保留原 grant 的 exact authority identity 和 allocation。

## 范围与权威输入

使用 CT312 选定的 accepted r36 member01 第 27 行、member04 第 761–796、
817–826 行及有效 ADR-BP03-002-R2。承接 CT443 的 OU36-K01–K04、K07、K08、
K12。已有 CT16 r27 事务和 r31 OAD journal 保持各自原版本 scope。新增 r36
私有输入关系独立比较治理选择与实际观察、原 grant 与其永久分配，以及每个
阶段的同 key 引用。以完整 lineage 和 operation 识别适用边界，分别检查
reservation 创建前置、有限额度 OAD 的 reservation 引用及无有限额度分支。
匹配结果是内部检查点，保留未决与不可使用。独立治理、真实原 grant/current、
可用额度与消费的原子事务、合法读取、实际 dispatch 和 Gate 各自待验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下的 `allocation.py`、
`tests/test_allocation.py` 和 `README.md`。

本机 CPython 3.13.16 跑独立定向 suite，核双 allocation、错 lineage 或
operation、治理缺失/重叠/未知、跨 key 的 grant/reservation/OAD、无有限额度
分支、换原 refs 和重放无新权限。核路径、链接、work 引用及 `git diff --check`。
两位独立 reviewer 复核精确候选。遇输入漂移、权威或适用性缺口、P1/P2 未闭
时保留差异，停止接受。回滚用新显式提交。原父与 A1–A15 保持原状态。

## 候选交付

本机 CPython 3.13.16 定向测试 13/13。含 exact lineage/operation、独立治理选择、
双 allocation 的同 grant、reservation 与 OAD 分别错 key、旧 grant 或错误事实
类型、终态 reservation 及无有限额度分支。比较结果无发行或授权效果。
独立复审待完成。
