# CT366 bp00 Package/ADR 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 bp00 的 206 个仅早期父（`r34_package_disposition.csv`
的 206 个 O-00-*），覆盖 ADR Decision/Consequences、Required fixtures、Explicit selection/portable
resolution、Standalone snapshot、Revision/snapshot packaging 等 package 边界。全部行保持 C3 open 与
case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_PACKAGE_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp00_package_sources.csv,
r36_bp00_package_disposition.csv,r36_bp00_package_work.csv,r36_bp00_package_guards.csv,
r36_parent_disposition_inventory.csv}。其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 BP00 成员与 ADR。源 unit 复用 accepted CT357 的 `r36_bp00_sources.csv`（252 个
被 206 父引用的 unit；250 有当前锚点、2 superseded）；不再新增成员读取。206 父按 **第一个 direct source 的 section family** 归一：Required fixtures → fixtures；
Package/snapshot/revision/portable-resolution 边界 → package-boundary；其余 ADR Decision/
Consequences/Context → adr-metadata。206 与 CT357 的 876、CT315 的
11 互斥，876+11+206=1093。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 从 r36_bp00_sources 取被 206 父引用的 252 unit：250 有非空 r36 锚点（236 literal +
  14 edit），2 superseded/context（MR-U0002/MR-U0003）。
- 206 父按 semantic family 分 3 phase；每父一条 work；guard 按 family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 bp00 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 206 父集合、原 16 列逐值保留、250 source current_text 与 r36 字节一致（另 2 superseded/context）、ADR canonical 边界、
source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/round-trip、路径与
`git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 206 行×27 列、work 206 行×21 列、source 252 行×22 列、guard
3 行×14 列；3 phase（adr-metadata 141、fixtures 38、package-boundary 27）；206 行全
open/not_executed；source 复用 r36_bp00_sources；source↔work↔parent↔guard direct 列对、CSV
UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `5637928c`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（MR-U0003/MR-U0002 被重新 direct）已修复：改 context 且 context_work_ids 按 unit 纠正
  （MR-U0002=PK2-W0174；MR-U0003=PK2-W0008|PK2-W0138）。
- 最终 candidate：206 父、16 列、252 source（250 有锚点 + 2 superseded/context）、3 phase、
  3 guard、206 行全 open/not_executed；206+876+11=1093。
- P3 residual：applicability 为固定 legacy 标记（读第 8 列）、adr-metadata 命名、guard unknown/replay
  模板、inventory 沿革。均不改变集合/字节/C2。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
