# CT365 r31 OAD 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 r31 OAD（`r31_oad_obligations.csv`）379 父，
覆盖 member01/04/06/11 与 ADR-BP03-001-R6/BP03R2-001-R2 的 OAD 边界。全部行保持 C3 open 与
case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R31_OAD_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_r31_oad_sources.csv,r36_r31_oad_disposition.csv,
r36_r31_oad_work.csv,r36_r31_oad_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member01/04/06/11 与 ADR-BP03-001-R6、ADR-BP03R2-001-R2。原 162 source unit
（r31 基线）中 157 个在 r36 逐字存在、5 个改写（member01 OA 行、member11 R3→R6 段、ADR R3→R6 的
marker/revision/END）。379 父按 phase 组合归一为 classification、handling、provision、
own-disposition、original-proof、ordinary-operation、retained-grant、initial-create、disclosure、
trace-proof、c3-meta。

## Required behavior and completion criteria

- 保留原 17 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：157 literal、5 edit；DECISIONS 按 ADR block + 行号定位。
- 379 父按 semantic family 分 phase；每父一条 work；guard 按 family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 r31 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 379 父集合、原 17 列逐值保留、162 source current_text 与 r36 字节一致、ADR canonical 边界、
source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/round-trip、路径与
`git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 379 行×28 列、work 379 行×21 列、source 162 行×22 列、guard
10 行×14 列；11 phase（disclosure 145、classification 53、ordinary-operation 43、handling 41、
provision 34、original-proof 30、own-disposition 16、retained-grant 11、initial-create 2、
trace-proof 3、c3-meta 1）；379 行全 open/not_executed；157 literal/5 edit；source↔work↔parent↔
guard direct
列对、CSV UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `74ef95c7`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（5 个 source 锚点落到 ADR-BP03R1-001-R1、trace-proof guard source 错拷）已修复：
  S130/S132/S145/S150/S151 → 2287/2294/2395/2406/2407；G-trace-proof source=OR31-S053。
- P2（c3-meta/S053、initial-create 规则、applicability、owner、计数）已修复。
- 最终 candidate：379 父、17 列、162 source（157 literal/5 edit）、11 phase、10 guard（378 父；
  c3-meta 1 未挂）、379 行全 open/not_executed。
- P3 residual：22 个未解析 owner、43 个参数化 role owner、guard 为 phase 级索引、work 模板、
  R6 新增段由 IN34/OP33 覆盖。均不改变集合/字节/C2。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
