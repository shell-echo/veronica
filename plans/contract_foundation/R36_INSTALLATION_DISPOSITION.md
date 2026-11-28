# r36 原安装 214 父当前语义处置

本页记录 CT358 对原安装（`r34_installation_obligations.csv`）214 父的 r36 当前处置。输入是
accepted r36 的 member00/01/04/11 与 DECISIONS；原安装 88 个 source unit 在 r36 中 87 个逐字
存在、1 个表行改写（IN34-S026 → member01:27）。本页只表示 C2 当前处置与 C3 缺口登记，不表示
C3 执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [r34_installation_obligations.csv](traceability/r34_installation_obligations.csv)，共 214 行，
17 列。本片处置表是 [r36_installation_disposition.csv](traceability/r36_installation_disposition.csv)，
214 行，保留原 17 列并追加 current owner、phase、phase rule、applicability、source、work、guard
和状态。对应工作表是 [r36_installation_work.csv](traceability/r36_installation_work.csv)，
source 表是 [r36_installation_sources.csv](traceability/r36_installation_sources.csv)，guard 表是
[r36_installation_guards.csv](traceability/r36_installation_guards.csv)。原安装 226 个 case 见
[r34_installation_cases.csv](traceability/r34_installation_cases.csv)，全部保持 not_executed。

88 source：87 literal_equal、1 blueprint_revision_or_current_edit（IN34-S026 从 member01:26 映射
到 r36 member01:27；r36 该 Operation Authorization 行原位改写，新增的是 member01:26 Memory、
:31 Provider 与 :39 Witness 行）。DECISIONS source 按 current_adr_id 的 ADR block + 行号定位；S039/S041 的
`### Context`/`### Decision` 重复出现，已按 ADR-BP03-001-R6 block 定位到 1483/1493。current_owner
取 fact_owner，current_phase 取原安装 phase，current_applicability 逐父记录 phase/binding_role/
subject/required_when。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| before_seed | 66 | seed 前必须有 exact external commissioning mandate/authority/designation 与验证/currentness 路径。 |
| owner_closure | 20 | 各 owner 关闭自己的 fact/boundary，并独立重验其适用 current 输入（五项 current），不代写或推断他人。 |
| handoff | 17 | handoff 携带 exact refs/current context，无隐藏 cross-owner commit。 |
| lineage_write | 15 | Lineage 只写 canonical actor/identity/lineage roots。 |
| handoff_read | 15 | handoff read 认证 currentness 与 disclosure，不扩权。 |
| bp03_write | 13 | BP03 只写 authorization/root policy facts。 |
| actual_consumption | 11 | actual consumer 只用其 exact current boundary，不预称 effect；含 leaf-current（旧签名/token/PID/cached claim 不替 current）与 leaf-continuity（clone/empty replacement 不是新 installation）。 |
| input_read | 9 | input read 保 exact source/currentness/disclosure boundary。 |
| resume | 9 | resume 使用 exact current inputs；stale/unknown 阻断。 |
| review | 8 | review 只记录观察，不转移 authority；含 leaf-maturity（fixture/review 不升级为 installation/maturity）。 |
| audit_append | 8 | audit append 只追加，不写被审计状态。 |
| recovery | 7 | recovery 保 committed facts/exact current，不重放 effect。 |
| bp03_prepare | 6 | BP03 只准备自己的 policy/root inputs，不 seed。 |
| after_handoff | 5 | handoff 后原 owner facts 保留，不重写。 |
| rotation | 4 | rotation 使用 exact current custody，不静默转移。 |
| claim_terminal | 1 | terminal claim 一个 exact immutable result，不二次 claim。 |

全部 214 行仍 `c3_status=open`、`case_status=not_executed`。

## Guard catalog

guards 按 case_family 条件族挂载（226 case 的 case_family 与 single_fault/expected_oracle 决定）：

`G-installation-external-mandate`（56 父；leaf-mandate/origin/profile/actor）约束 external mandate/origin/profile/actor 与验证/currentness。
`G-installation-lineage-bp03`（25 父；leaf-lineage/bp03）约束 Lineage roots 与 BP03 policy/root 各自写入，不共享 writer。
`G-installation-handoff`（28 父；leaf-handoff/disclosure）约束 handoff/disclosure 的 exact refs、current 与 lawful disclosure。
`G-installation-claim-current`（70 父；leaf-claim/current/closure/continuity）约束 one claim、current boundary、owner closure 与 continuity。
`G-installation-recovery-retry`（20 父；leaf-recovery/retry）约束 recovery 独立 current mandate 与 retry exact current inputs。
`G-installation-audit-maturity`（15 父；leaf-audit/maturity）约束 audit append-only 与 review/fixture 不升级为 installation/maturity。

6 个 guard 是 6 类 case_family 条件，覆盖 214 父；它们是条件索引，不是 phase 覆盖证明。work 的
normal/single_fault 逐父取自对应 case 的 expected_oracle/single_fault（26/162 distinct），不是通用模板。

## 验证范围

CT358 验证 214 父集合、原 17 列逐值保留、88 source current_text 与 r36 字节一致（87 literal/1 edit）、
24 个被 work 引用的 source 与 work/parent/guard direct 双向一致（64 个 metadata/dependency source 无 work 链接，空集）；226 case 全部 not_executed、work normal 26 distinct/
single_fault 162 distinct、CSV UTF-8/LF/固定列宽/
round-trip、路径与 `git diff --check`。所有结果只证明本片材料一致性，不证明 C3 case 执行或真实
运行前提。

## 剩余风险

真实 source/current、合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；
C4–C7 与生产成熟度另行治理。安装表 214 父与 226 case 的 C3 机器定义、protected-input 验证关系
和实际 consumer 仍待。
