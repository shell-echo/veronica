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

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case 字段，不是逐父 C3 oracle。真实 source/current、
合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产
成熟度另行治理。
