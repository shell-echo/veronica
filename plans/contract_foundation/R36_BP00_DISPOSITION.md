# r36 BP00 剩余父语义处置

本页记录 CT357 对 BP00 原 1093 父中尚未有显式当前行的 876 父的 r36 当前处置。输入是
accepted r36 的 member00、member01、README.md 与 9 个 BP00 ADR。已由 CT143 处置的成员
与已由 `r36_oad_use`（11）/`r34_package`（206）处置的父不计入本片。本页只表示 C2 当前
处置和 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp00_obligations.csv](traceability/bp00_obligations.csv)，共 1093 行。本片处置表是
[r36_bp00_disposition.csv](traceability/r36_bp00_disposition.csv)，共 876 行，每行保留原 16 列
并追加 current owner、phase、source、work、guard 和状态。对应工作表是
[r36_bp00_work.csv](traceability/r36_bp00_work.csv)，source 表是
[r36_bp00_sources.csv](traceability/r36_bp00_sources.csv)，guard 表是
[r36_bp00_guards.csv](traceability/r36_bp00_guards.csv)。

796 个原 source unit 按 r36 重锚：783 个 literal_equal（189 同位、594 位移）、10 个
blueprint_revision_or_current_edit、3 个 superseded_or_removed（README profile 由 Scoped
Cleanup Executor 改为 Owner Allocation/Exact Scenario Source；原 cleanup 文本在 r36 不存在）。
309 个 ADR unit 全在 9 个 BP00 canonical block 内。`legacy_applicability` 是原 applicability
的逐字副本，不是 r36 重推导。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| concept-audit | 227 | member00 Project concept audit：admission set、consumer、authority responsibility、non-goal。 |
| admission-matrix | 145 | member01 Kernel Admission Matrix / negative fixtures：Kernel Core、Platform Governance、Post-freeze、Adapter-private-or-removed 互斥。 |
| fact-authority-matrix | 128 | member01 Logical context and fact authority matrix：每 fact 一个 sole writer。 |
| package-adr-metadata | 123 | BP00 ADR identity、canonical payload、declaration/replacement grammar 与 Digest。 |
| failure-convergence | 51 | member01 failure convergence / cross-context consistency：durable knowledge、convergence owner、terminal behavior。 |
| canonical-rules | 46 | member00 Common canonical rules。 |
| case-requirements | 40 | `binding_role=case_requirement` 的 required fixtures/cases，保持 not_executed。 |
| kernel-boundaries | 34 | high-level IO、phase/writer boundaries、Witness/TF interface。 |
| boundary-invariants | 28 | system/authority boundary、architectural invariants、revision/contract/snapshot/ownership。 |
| eligibility-applicability | 24 | Discoverability/Resolvability/Dispatchability 与 applicability 独立 checkpoint。 |
| information-layers | 20 | Authoritative State、Audit、Recording、Telemetry 与 rebuildability/retention。 |
| identity-lineage | 10 | Identity spaces、lineage、scope、actor foundations。 |

所有父项仍 `c3_status=open`、`case_status=not_executed`。current_owner 取原
`authority_owner`（BP00 内容除 README profile 外与 r29 相同），不把 BP00 共同边界改写成
单一 BP00 writer。

## Guard catalog

`G-bp00-admission-tier`（145 父）约束四个互斥 admission 类；不得跨 tier 静默提升。
`G-bp00-failure-convergence`（51 父）约束每个 failure point 的 durable knowledge、
convergence owner 与 terminal behavior；unknown 保持 unresolved。
`G-bp00-package-identity`（123 父）约束 Blueprint/ADR identity、canonical payload、
declaration/replacement grammar 与 Digest；不读 earlier package/Git/registry。
`G-bp00-case-requirement`（40 父）只登记 required fixture/case 的 normal/negative/unknown；
不提升为 Gate/runtime。

guard 是父项实际消费条件的索引，不是 phase 覆盖证明；无 guard 行按来源条件保留。

## 验证范围

CT357 验证 876 = 1093 − 11 `r36_oad_use` − 206 `r34_package`，原 16 列逐值保留，796 source
current_text 与 r36 字节一致（3 个 superseded 除外），309 个 ADR unit 落在 9 个 BP00 canonical
block 内，source/work/parent/guard direct 与 context 双向集合一致，40 个 case_requirement
保持 open/not_executed。CSV 使用 UTF-8/LF、固定列宽和 round-trip。所有结果只证明本片材料
一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

r36 新增内容（member00 initial-installation boundary、member01 Memory、WorkOrder grants、
Provider original references、Witness Scenario、initial-installation、OAD 行）不在原 796 unit
中，属新 r36 原子，需后继切片登记，不能计入本片 876。README profile 3 个 superseded unit
只在本 source 表登记为 unknown/superseded，不机械复制。真实 source/current、合法 ordinary
read、持久事务、Module/Skill/Provider producer、物理端点、runtime/Gate 与全域 C2/C3 仍未闭；
C4–C7 与生产成熟度另行治理。
