# r36 bp00 Package/ADR 剩余父语义处置

本页记录 CT366 对 bp00 的 206 个仅早期父（`r34_package_disposition.csv` 的 206 个 O-00-*）的 r36
当前处置。源 unit 复用 accepted CT357 的 `r36_bp00_sources.csv`（252 个被 206 父引用的 unit，
250 有非空 r36 锚点 + 2 superseded/context）。本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、
读取、事务、fencing 或 runtime/Gate。

## 范围与表

处置表是 [r36_bp00_package_disposition.csv](traceability/r36_bp00_package_disposition.csv)，206 行，
保留 `bp00_obligations.csv` 原 16 列并追加 current owner、phase、phase rule、applicability、
source、work、guard 和状态。工作表是 [r36_bp00_package_work.csv](traceability/r36_bp00_package_work.csv)，
source 表是 [r36_bp00_package_sources.csv](traceability/r36_bp00_package_sources.csv)（252 行，
复用 CT357 映射），guard 表是 [r36_bp00_package_guards.csv](traceability/r36_bp00_package_guards.csv)。

252 source 均来自 r36_bp00_sources：250 个有非空 r36 锚点（236 literal + 14 edit），2 个
（MR-U0002/MR-U0003）为 superseded/removed、仅 context、不 direct；影响 O-00-1035/0491/0978。
current_owner 取 BP00 architecture authority（201 行 snapshot packaging scope + 5 行 Contract scope），
current_applicability 逐父记录 phase/binding_role/subject；applicability 段为固定 legacy 标记，
实际原父值读第 8 列 applicability（6 个值，未重推），不是 r36 新推导。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| adr-metadata | 141 | BP00 ADR Decision/Consequences/Context 规范内容；不是 metadata-only。 |
| fixtures | 38 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| package-boundary | 27 | Package/snapshot/revision/portable-resolution 边界保 exact content 与 trust record；规范本身不授予 acceptance。 |

全部 206 行仍 `c3_status=open`、`case_status=not_executed`。206 与 CT357 的 876、CT315 的 11
（O-00-0404–0414）互斥，876+11+206=1093。

## Guard catalog

`G-pkg-adr-metadata`（141 父）、`G-pkg-fixtures`（38）、`G-pkg-package-boundary`（27）。

3 个 guard 覆盖 206 父；各自有 family 专属 owner/normal/single_fault（ADR content、fixtures、package boundary）；
7 个 source 同时出现在 adr-metadata 与 package-boundary guard，guard source 索引非 phase 互斥。

## 验证范围

CT366 验证 206 父集合、原 16 列逐值保留、250 个非空 source current_text 与 r36 字节一致
（另 2 superseded/context）、ADR canonical
边界、source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/固定列宽/round-trip、
路径与 `git diff --check`。所有结果只证明本片材料一致性，不证明 C3 case 执行或真实运行前提。

## CT447 当前包选择与接受原子追溯

以下 32 行关联 35 个 CT366 工作。原规范由 BP00 architecture authority
制定，由显式选择的 verifier 和 C1 消费者执行。生命周期接受依独立授权与包外
预期验证。`MR-U` 和 `MD-U` 均在原来源表定位，表中附相应工作
用于双向追溯。原 206 父和原 case 保持 `open` / `not_executed`。
[所选 README](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md) · [本地 ADR 声明](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L129) ·
[BP00-008-R4](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L504) · [独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)

### 显式选择与当前元数据

| 适用阶段 | r36 原子要求及拒绝条件 | 既有工作及对应来源 |
|---|---|---|
| 显式选择 | 消费者提供准确的 revision identity、预期 Blueprint Digest 和 export root。缺项或从上下文自选时拒绝 | PK2-W0009 (MR-U0027) |
| 读元数据 | 元数据块只出现一次，重复 marker 拒绝 | PK2-W0037 (MR-U0021) |
| 读元数据 | 精确八个键按规定顺序，字段缺失、交换或重复拒绝 | PK2-W0039 (MR-U0031) |
| 读元数据 | 精确匹配现行 metadata protocol。不同版本阻完整性确认 | PK2-W0043 (MR-U0023) |
| 读元数据 | 精确匹配现行 canonicalization。不同协议阻完整性确认 | PK2-W0044 (MR-U0023) |
| 读元数据 | physical representation 为 standalone_snapshot。base/delta 声明拒绝 | PK2-W0041 (MR-U0023) |
| 读元数据 | digest_algorithm 为 sha-256。不同算法声明拒绝 | PK2-W0042 (MR-U0023) |
| 匹配选择 | r36 opaque identity 与包外选择精确相等。即使 Digest 相同，所选 identity 与 metadata 不同也须拒绝。逐字节相同的包可在另一 export root 的相同规范路径验证 | PK2-W0011 (MR-U0027) / PK2-W0175 (MR-U0025) |
| 匹配选择及完整性 | 声明 Digest 等于独立预期，且按完整成员复算相符。只改预期或只改包内声明均不足 | PK2-W0012 (MR-U0027) |
| 解析成员 | 按 metadata identity 原样定位 r36 路径，成员使用完整规范 key。移包、suffix 猜配或另传 package locator 均拒绝 | PK2-W0021 (MR-U0027) / PK2-W0022 (MR-U0027) / PK2-W0186 (MR-U0027) |
| 解析成员 | 读取 15 个唯一成员，保声明顺序和其中恰一个 README 与 DECISIONS。遗漏、重复或错序时拒绝 | PK2-W0045 (MR-U0023) |
| 绑定不可变内容 | README 仅排除唯一 Digest 自引用。改其余 canonical bytes 或成员声明须独立新 revision，已发行身份不重绑 | PK2-W0113 (MR-U0025) / PK2-W0177 (MR-U0023) |

### r36 本地有效 ADR 与五项替换

| 适用阶段 | r36 原子要求及拒绝条件 | 既有工作及对应来源 |
|---|---|---|
| 解析声明 | 按本地 inherited、effective、replacement、canonical payload 顺序读取。借旧包或历史补缺时拒绝 | PK2-W0064 (MR-U0040) / PK2-W0181 (MR-U0040) |
| 本地比较输入 | inherited 恰 60 项，原位 targets 仅用于本地比较。r29 的 58 项保留为原义务历史值 | PK2-W0085 (MR-U0041) |
| 本地有效输入 | effective 恰 60 项、五次原位替换、无 append。r29 原来 58 加 2 的规则实例不适用于 r36 | PK2-W0086 (MR-U0041) / PK2-W0082 (MD-U0404) |
| 本地替换 | BP01-004-R2 精确替换 R1。使用 DECISIONS 第 132 行双方 identity/Digest，混入旧 R1 或调位拒绝 | PK2-W0078 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地替换 | BP02-004-R2 精确替换 R1。使用 DECISIONS 第 133 行双方 identity/Digest，混入旧 R1 或调位拒绝 | PK2-W0078 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地替换 | BP03-002-R2 精确替换 R1。使用 DECISIONS 第 134 行双方 identity/Digest，混入旧 R1 或调位拒绝 | PK2-W0078 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地替换 | BP02R3-001-R2 精确替换 R1。使用 DECISIONS 第 135 行双方 identity/Digest，混入旧 R1 或调位拒绝 | PK2-W0078 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地替换 | BP05-001-R2 精确替换 R1。使用 DECISIONS 第 136 行双方 identity/Digest，混入旧 R1 或调位拒绝 | PK2-W0078 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地有效序列 | 其余 55 项身份、Digest、canonical payload 与位置保留。有效序列与本地原位计算不符时拒绝 | PK2-W0081 (MD-U0404) / PK2-W0082 (MD-U0404) / PK2-W0086 (MR-U0041) |
| 本地 payload | 完整有效序列中每身份只有一份 canonical payload。未声明或遗漏内容拒绝 | PK2-W0181 (MD-U0403) |

### 独立接受与回退

| 适用阶段 | r36 原子要求及拒绝条件 | 既有工作及对应来源 |
|---|---|---|
| 完整性消费 | 完整性、helper、Git、仓库审查及 ProjectControl 均不授 acceptance。适用 accepted 消费时继续核独立记录和包外预期 | PK2-W0087 (MR-U0043) / PK2-W0087 (MR-U0044) |
| 接受记录位置 | 单独授权发行非规范记录，r36 使用选定 revision 路径的 ACCEPTANCE_RECORD。旧 r29 locator 不适用，记录不进入包 Digest | PK2-W0088 (MR-U0043) / PK2-W0178 (MR-U0043) |
| 记录身份绑定 | 记录绑定所选 r36 identity。其它 revision 的记录不可沿用 | PK2-W0089 (MR-U0043) |
| 记录 Digest 绑定 | 记录绑定相同 Blueprint Digest。换包或替换 Digest 拒绝 | PK2-W0090 (MR-U0043) |
| 记录 ADR 绑定 | 记录绑定完整 60 项 ordered effective identity/Digest。缺一项、旧 R1 或重排拒绝 | PK2-W0091 (MR-U0043) |
| 包外预期 | 独立选择 acceptance authority identity。仅记录自述不能授信 | PK2-W0094 (MD-U0406) |
| 包外预期 | 独立选择 AcceptanceRecord identity。重复或跨包记录不能匹配 | PK2-W0095 (MD-U0406) |
| 包外预期 | 独立选择预期 record Digest。不能从待校验记录自行读取作为预期 | PK2-W0096 (MD-U0406) |
| 接受消费顺序 | 先核 Blueprint 与 ADR 完整性，再核恰一份接受记录的全部绑定，最后同独立包外三元逐项比较。记录缺失或重复、任一绑定遗漏或不匹配均拒绝 accepted 消费 | PK2-W0097 (MD-U0221) / PK2-W0098 (MD-U0406) |
| 回退选择 | 回退须获授权并显式另选、独立验证不可变包。可变 current、自动回退及重建均不能代替 | PK2-W0102 (MR-U0044) |

CT311 的实际记录与包外预期已经接受，CT312 消费明确选择的 r36 包。
README 的 candidate 边界说明只约束原候选内容。当前已发行记录在单独的
接受路径中核对。相关工作已存在包完整性和独立接受路径的精确验证证据。
`parse_metadata`、`parse_adrs`、`digest_blueprint`
和 `parse_record` 仅在所选包范围使用。CT433 fixture 仍保留原登记状态。
全部成员与有效 ADR 的语义分解、领域来源或运行证据按各自原验收继续。
[现有 verifier](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/verify_revision.py) · [CT312 输入改选](../CT312_R36_CONTRACT_INPUT_SELECTION.md) ·
[CT433 矩阵入口](../CT433_BP00_PACKAGE_C3.md)

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case 字段，不是逐父 C3 oracle。真实 source/current、
合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产
成熟度另行治理。
