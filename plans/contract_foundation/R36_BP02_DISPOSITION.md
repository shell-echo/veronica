# r36 BP02 剩余父语义处置

本页记录 CT356 对 BP02 原 996 个父项中尚未由 CT314 处置的 948 个父项的当前语义迁移。
输入是 accepted r36 的 member03、member09、7 个 BP02 ADR 和 4 个 BP02R3 ADR。CT314 的
48 个 Provider 父项作为已存在的直接子范围保留，不能扇出为其余 BP02 父项的覆盖。
本页只表示 C2 当前处置和 C3 缺口登记。

## 范围与表

原父表是 [bp02_obligations.csv](traceability/bp02_obligations.csv)，共 996 行。当前 CT356
处置表是 [r36_bp02_disposition.csv](traceability/r36_bp02_disposition.csv)，共 948 行，
每行保留原 16 列并追加 current owner、phase、applicability、source、work、guard 和状态。
`legacy_predicate`/`legacy_applicability` 是原 predicate/applicability 的逐字副本（含 r29 限定），
用于保留原值；它们不是 r36 重推导。source 的 `context_work_ids` 在部分 unit 包含同 unit 的
direct work；direct 与 context 不是互斥关系，也不保证每个 unit 的 context 覆盖全部 direct work。
对应工作表是 [r36_bp02_work.csv](traceability/r36_bp02_work.csv)，source 表是
[r36_bp02_sources.csv](traceability/r36_bp02_sources.csv)，guard 表是
[r36_bp02_guards.csv](traceability/r36_bp02_guards.csv)。

395 个原 source unit 包含 member03 117、member09 61、DECISIONS 217。当前 source 逐区间
读取 r36 文件，保留原文字和 current_text。该 395 是原 bp02 source 集合；r36 新增的
member03:186-240、member09:98-144、DECISIONS:1217-1271/3481-3527 不重复登记在本表，而由
CT314 的 `r36_provider_sources.csv` 覆盖（见下节 Provider allocation source basis）。member03 与 member09 的新增配置/生命周期内容
按当前行定位。DECISIONS 使用每个 canonical START/END 边界。BP02-004-R2 和 BP02R3-001-R2
的 revision/current identity 变化单列，不能沿用旧 R1 marker。source 表追加 `current_adr_id`：
217 个 DECISIONS 行全部按 canonical block 写入（R2 块 23/13 行），其中 8 个 current edit
包含成员 revision identity 变化和两组 R2 的 marker/identity 行。

## 当前 phase、owner 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| identity/scope/classification/checkpoint | 216 | Capability Port/Profile identity、explicit evolution、classification、scope binding、directed checkpoint 与 alternatives boundary。 |
| artifact/transformation/skill-content | 218 | Artifact identity、promotion/eligibility、Transformation semantic completion、Skill content identity/classification。 |
| module/provider/skill-lifecycle | 150 | Module package/install/enable、Provider definition/projection/binding（Provider Lifecycle Authority sole writer）、Provider configuration/activation、Skill lifecycle、interoperability。 |
| offering/selection/completion | 73 | Offering、deterministic selection/fallback 和 Capability Operation completion。 |
| test/qualification/admission | 111 | Restricted Test Admission、Compatibility Qualification、Formal Module Admission 与 conditional qualification applicability。 |
| common-governed-decision | 22 | member09:13-31 common rule：authority-issued immutable identity/revision、actor/subject/scope/purpose/operation/payload Digest、idempotency、policy/current inputs、one current head per key、replay/conflict。 |
| public-target-baseline | 19 | member09 Explicit initial public-target baseline：zero-member public-extension target；no Port/Profile registered/classified、no compatibility promise、only zero-member extension replacement rows waived。 |
| cross-owner-boundary | 9 | member03 Ownership and deferred surface、member09 Disposition of previously deferred BP02 concerns：BP01/BP03/BP04/BP05 与 Kernel admission 保持独立，不被 BP02 identity 桶吸收。 |
| architecture-cases | 130 | 94 个精确 `source architecture case requirement` 与 36 个 required architecture case；均保持 `case_requirement`/not_executed。 |

所有父项仍 `c3_status=open`、`case_status=not_executed`。94 个 `source architecture case requirement`
父项和另外 36 个 required architecture case 父项组成 130 个 case requirement；这是**原 996 父中**
的 case_requirement 集合。94 个精确 case 的 `current_owner` 取原 `authority_owner`
（BP02 Capability Governance/Artifact/Transformation/Skill/architecture），guard 为
G-architecture-case；36 个 required case 按 ADR owner 组分派（R3-001 Lifecycle、R3-002
Offering/Selection、R3-003 Test/Qualification/Admission、R3-004 Capability Governance+Interop），
guard 为对应域 guard（R3-004 为 G-public-target-baseline|G-module-provider-lifecycle）。
r36 新增的 P1–P7 Provider allocation cases 已在 CT314 的 PV-W104..PV-W110 登记，不属于本片 130。94 个父项对应
95 个 source-unit 引用，其中 O-02-0807 有两个 source。它们登记未来
fixture 的正常、单 fault、unknown、replay 和 phase error 预期，不能转为 C6、Gate 或 runtime
authority。zero-target 是显式零 public-extension target 决策，只约束 extension target rows，
不豁免 Kernel、security、recovery、usage、observability 或其他 BP02 义务。

19 个 public-target-baseline 父除 G-public-target-baseline 外，部分行保留 test/identity/offering
guard：6 行（O-02-0746/0747/0752/0753/0754/0756）的 G-identity 对应 Port/Profile
registration/classification/scope/checkpoint 的实际消费；O-02-0745/0748/0749/0751 的 G-test、
O-02-0748/0749/0757 的 G-offering 记录为该行 predicate 的上下文条件（qualification
applicability、public compatibility promise、operation authorization），不表示 zero-target 扇出
为这些域的义务。若后续 C3 逐行核验发现不消费，则在该行移除，不改变本 C2 分类。

## Provider allocation source basis

32 个 Provider reference/binding 父（O-02-0182..0211、0797/0798；O-02-0212 归 cross-owner-boundary）的 current owner 依据不是本表新增 unit，而是 CT314 已接受的
r36 Provider 源登记 [r36_provider_sources.csv](traceability/r36_provider_sources.csv)：
F-owner/AF-owner（member03:189-195、DECISIONS:1220-1226，Provider Lifecycle Authority sole
writer）、F-commit/AF-commit、F-source/AF-source、F-independent/AF-independent、
F-order/AF-order、C-role/AC-role、C-basis/AC-basis、C-runtime/AC-runtime、C-order/AC-order。
P1–P7 required allocation cases 已在 [r36_provider_work.csv](traceability/r36_provider_work.csv)
的 PV-W104..PV-W110 登记（required_case P1..P7；四处同一规范不重复计 28 case），不属于本表
原 130 case_requirement。CT314 的 48 父子覆盖仍不覆盖这 32 父；本表只借用其 r36 source/case
登记作为 owner 依据，不把 CT314 的 48 父当成本片的 32 父。

## Guard catalog

`G-identity-scope-checkpoint` 约束 exact Port/Profile、ScopeRef、classification、evolution、
Provider definition/projection/binding identity 和三种 directed checkpoint。历史 identity immutable，
compatibility 只接受显式 predecessor/successor。missing、stale、cross-lineage、wildcard、
Provider-derived 或 visibility-derived 输入保持 fail closed。

`G-artifact-skill-content` 约束 Artifact lineage/Digest/source cut、promotion/eligibility、
transformation loss/order/completion 和 Skill content classification。partial bytes、Provider
success、scan、presence 或 matching Digest 不能替代语义完成、eligibility 或 executable safety。

`G-module-provider-lifecycle` 约束 Module、Provider、Skill 的独立 current head、Provider
definition/projection/binding 的 sole-writer、package/configuration/binding/scope/purpose、
installation/enable/activation 和 BP03/BP04 输入。active configuration、heartbeat、cache 或
历史 invocation 不能代 admission、activation、Lease 或 final auth。

`G-offering-selection-completion` 约束 exact candidate sequence、policy、representation、source
cut、current lifecycle、operation authorization 与 semantic completion。possibly-dispatched
fallback 先经 BP04 reconciliation，transport success 不代 semantic completion。

`G-test-qualification-admission` 约束 restricted test、qualification、formal admission、exact
subject Digest、review、isolation、cleanup、Gate/freeze 和 conditional qualification
applicability。test authority 不可转 formal 或 business use，unknown input/cleanup 保持 unresolved。

`G-public-target-baseline` 只约束显式 zero-member public-extension target 选择：exact current
inputs 才可选择，missing file/试验失败不得推空；no Port/Profile registered/classified、no
compatibility promise，只豁免 zero-member extension replacement rows。Kernel/security/recovery/
usage/observability 不被豁免。

`G-cross-owner-boundary` 只约束 BP02 ownership allocation 与 deferred-surface 边界：BP01
execution/Context、BP03 security/data/Credential/scan、BP04 Lease/fencing/delivery、BP05
Witness/freeze 各自保原事实；BP02 lifecycle flag 不得静默填域，cross-scope reuse 只按现行
BP03 grant/share。

`G-architecture-case` 只登记未来 architecture consistency case。case 结果不能选择基础设施、
创建架构含义、满足 Gate 或建立成熟度。

guard 是父项实际消费的跨领域条件索引，不是 phase 覆盖或父项完备性证明。同一规范序列内只有
实际消费条件的父项挂 guard；未挂 guard 不表示该 phase 无约束，挂 guard 也不表示其他父项
自动继承。

## 既有子覆盖和剩余风险

CT314 Provider 48 父仍是独立有限处置。余下 43 个 Provider reference/binding 父中，32 个
（O-02-0182..O-02-0211、O-02-0797/O-02-0798）当前归 Provider Lifecycle Authority / module：
其中 O-02-0182..0190 共 9 个 identity separation 行挂 G-identity-scope-checkpoint，
O-02-0191..0211 与 0797/0798 共 23 个 binding-use 行挂 G-module-provider-lifecycle
（O-02-0208 同时挂两者，故 9/23 非互斥划分）；
O-02-0212（Provider ownership boundary）归 cross-owner-boundary；10 个
（O-02-0818..O-02-0822、O-02-0874..O-02-0878）保持 architecture-cases。其子覆盖不适用于
Capability、Artifact、Transformation、Skill、Offering、Selection、Completion、Test、
Qualification 或 Formal Admission 父项。
另有 12 个原 BP01/BP03/BP04/BP05 父保留非 BP02 current_owner（O-02-0002..0005、O-02-0241/
0242、O-02-0273、O-02-0282..0284、O-02-0954、O-02-0977），不改为 BP02 owner。
source 表保留 5 个只承载 CT314 父链接的原 unit（M03-U0035、M09-U0012..U0014、MD-U0610）作为输入背景；
它们没有 BP02 direct/context work，不表示 CT314 子覆盖扇出到本片。

所有 948 父的 `implementation_ref` 仍为 `none`，`definition_gap` 逐值保留；3 个
`blueprint_blocked`（O-02-0759..0761）属于 CT314 的 48 Provider 父，不在本表。真实
issuer/source/current、合法 ordinary read、持久事务、Module/Skill/Provider producer、物理端点、
runtime/Gate 和全域 C2/C3 仍未闭。C4 到 C7 和生产成熟度另行治理。

## 验证范围

CT356 验证 948 父集合等于 996 原父扣除 CT314 48 父，原 16 列逐值保留，395 source range 与
r36 实际字节一致，217 个 DECISIONS 行的 `current_adr_id` 落在 11 个 canonical block 内，
source/work/parent/guard direct 与 context 反向集合一致，94 architecture source case 对应
95 个 source-unit 引用，另有 36 个（4 组 BP02R3 ADR 各 9 类）required architecture case，
130 case requirement 保持开放。phase 为 identity 216、artifact 218、module 150、offering 73、
test 111、common-governed-decision 22、public-target-baseline 19、cross-owner-boundary 9、
architecture-cases 130；guard 8 行。CSV 使用 UTF-8/LF、固定列宽和
round-trip。5 个 CT314-only unit 是 source→parent 闭包的已知例外（217/395 unit 有父、222/395 有 obligation_ids、5 例外）；
work 的 replay/phase_error 是全局生命周期模板，不是逐父场景推导。本片是 C2 处置：
work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure；
stale/conflict/cross-lineage/wrong-Digest/wrong-current-head 只在 36 required case 与 94 fixture
的原文/ADR 文本中登记，未逐父重推导。逐父场景重推导属于 C3，保持 open/not_executed，不作为
本片 accepted 的已完成声明。所有结果只证明本片材料一致性，不证明 C3 case 执行或真实运行前提。

phase 按当前 r36 owner 与来源主题定位：32 个 Provider reference/binding 父归 Provider Lifecycle
Authority / module（O-02-0212 归 cross-owner-boundary）；19 个 zero-target 父归
`public-target-baseline`（Capability Governance Authority）；2 个 interop 父归
Interoperability Mapping / module；22 个 member09 common rule 父单列 common-governed-decision；
9 个 ownership/deferred-boundary 父（O-02-0411/0412/0413、O-02-0740..0744、O-02-0212）归
cross-owner-boundary；4 个 alternatives 仍归 identity/scope/classification。94 个精确
`source architecture case requirement`（非平台 case owner，G-architecture-case）与 36 个
required architecture case（original_type_scoped_requirement，域 guard 与 exact BP02 owner）
合计 130 个 case_requirement：计数相同但模型不同，不能合并语义。独立审查的 P1/P2 已按此
重做并复核；C3 仍 open。
