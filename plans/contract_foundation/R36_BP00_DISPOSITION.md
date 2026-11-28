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

796 个原 source unit 按 r36 重锚：778 个 literal_equal（189 同位、589 位移）、15 个
blueprint_revision_or_current_edit、3 个 superseded_or_removed。15 个 edit 中：M00-U0003、
M01-U0004、MR-U0043（revision identity 串）；M01-U0017（fact authority 表行新增 OAD/Provider）；
MD-U0027/0033/0089/0095（DECISIONS 本地声明 58→60/replacement）；MR-U0023/0041（README
metadata/local ADR declaration）；MD-U0077/0085/0090/0112/0116（5 个 R1 effective 行在 r36 变为
R2，R1 文本只保留在 inherited comparison 表）。3 个 superseded 是 MR-U0001/0002/0003（README
profile 由 Scoped Cleanup Executor 改为 Owner Allocation/Exact Scenario Source，原 cleanup 文本
在 r36 不存在）。309 个 ADR unit 全在 9 个 BP00 canonical block 内。`legacy_applicability` 是原
applicability 的逐字副本，不是 r36 重推导。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| concept-audit | 227 | member00 Project concept audit：admission set、consumer、authority responsibility、non-goal。 |
| admission-matrix | 145 | member01 Kernel Admission Matrix：Kernel Core、Platform Governance、Post-freeze、Adapter-private-or-removed 四类互斥，无跨 tier 提升。 |
| admission-execution-boundary | 17 | ADR-BP00-009：BP03 只发 admitted/rejected/unresolved；BP01 消费一个 exact current admitted decision 并 co-commit 自己的 WO/root 与 bounded inputs；无 hidden BP03/BP04 transaction/double consume。 |
| fact-authority-matrix | 128 | member01 Logical context and fact authority matrix：每 fact 一个 sole writer。 |
| contract-stability-tier | 54 | ADR-BP00-002 六 Contract Stability Tier：declared consumer、meaning owner、独立版本，无 undeclared consumer/borrow。 |
| failure-convergence | 51 | member01 failure convergence / cross-context consistency：durable knowledge、convergence owner、terminal behavior。 |
| canonical-rules | 46 | member00 Common canonical rules。 |
| case-requirements | 40 | `binding_role=case_requirement` 的 required fixtures/cases，保持 not_executed。 |
| kernel-boundaries | 45 | high-level IO、phase/writer boundaries、Witness boundary 与 ADR-BP00-005 feasibility/TF interface（11）。 |
| boundary-invariants | 47 | system/authority boundary、architectural invariants、revision/contract/snapshot/ownership 与 ADR-BP00-004 GateSubject（19）。 |
| eligibility-applicability | 24 | Discoverability/Resolvability/Dispatchability 与 applicability 独立 checkpoint。 |
| information-layers | 20 | Authoritative State、Audit、Recording、Telemetry 与 rebuildability/retention。 |
| identity-lineage | 16 | Identity spaces、lineage、scope、actor foundations 与 ADR-BP00-001 product isolation（6）。 |
| tf-hypothesis | 16 | ADR-BP00-005 BP04 hypothesis：exact identity、comparison basis、environment、observations、success/failure/inconclusive/veto/cleanup。 |

所有父项仍 `c3_status=open`、`case_status=not_executed`。current_owner 逐值取原
`authority_owner`；876 父的 direct source 全部 literal_equal，r36 新增行的 owner 不在本片，
需后继切片按新原子重推导。BP00 共同边界不被改写成单一 BP00 writer。

## Guard catalog

`G-bp00-admission-tier`（145 父）只约束 Kernel Admission Matrix 四类互斥；不得跨 tier 静默提升。
`G-bp00-admission-execution`（17 父）约束 BP03 admission 与 BP01 co-commit：一个 exact current admitted decision、一次消费、无 hidden BP03/BP04 transaction。
`G-bp00-contract-tier`（54 父）约束 Contract Stability Tier 的 declared consumer、meaning owner、独立版本与合规升降级。
`G-bp00-failure-convergence`（51 父）约束每个 failure point 的 durable knowledge、convergence owner 与 terminal behavior。
`G-bp00-case-requirement`（40 父）只登记 required fixture/case 的 normal/negative/unknown；不提升为 Gate/runtime。
`G-bp00-fact-authority`（128 父）约束每 fact 一个 sole writer，其他 authority 只引用不 co-write。
`G-bp00-identity-isolation`（16 父）约束 Tenant/Principal/ClientApplication/BusinessApplication 身份与 lineage 不跨租户合并。
`G-bp00-gate-subject`（19 父）约束 ADR-BP00-004 GateSubject 的 exact subject、Digest、self-contained locator、canonicalization/version 与 VCS-neutral 要求。

8 个 guard 是 8 类实际消费条件；其余 7 个 phase 的 406 父未建立跨域 guard（6 个零 guard phase 共 378 父 + boundary-invariants 中未挂 G-bp00-gate-subject 的 28 父），按来源条件保留。
guard 是条件索引，不是 phase 覆盖证明。

## 验证范围

CT357 验证 876 = 1093 − 11 `r36_oad_use` − 206 `r34_package`，原 16 列逐值保留，796 source
current_text 与 r36 字节一致（3 个 superseded 除外），309 个 ADR unit 落在 9 个 BP00 canonical
block 内，source/work/parent/guard direct 双向集合一致，40 个 case_requirement 保持
open/not_executed。`context_work_ids` 本片未建模（796 行空），不主张 source-context 双向。
CSV 使用 UTF-8/LF、固定列宽和 round-trip。所有结果只证明本片材料一致性，不证明 C3 case 执行
或真实运行前提。

## 剩余风险

r36 新增内容（member00:160-168、member01:26/28/31/39/67-87/141-152/216-224、README:1-16、
DECISIONS 新增声明/replacement）不在本片 876 的 direct source 中，属新 r36 原子，需后继切片
登记，不能计入本片 876。3 个 superseded README unit 的父（O-00-1035/O-00-0491/O-00-0978）
在 206 仅早期有行内，不在本片 876；本片只把 unit 标为 unknown/superseded，不机械复制。
真实 source/current、合法 ordinary read、持久事务、Module/Skill/Provider producer、物理端点、
runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
