# CT582 C5 自包含内容闭包与无 Git `ContractManifest` 生成/校验器（`contract_closure_r36`）

`accepted`（阶段 D / C5 自包含内容闭包引擎）。承接 [CT581 B02 `admission_r36`](CT581_R36_C4_BP03_WORKORDER_ADMISSION_STORE.md) 与 [C4 选定报告](contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md)，依据 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md) C5 退出条件与根 `AGENTS.md` 无 Git 自包含要求，新建第 20 个 `r36_canonical` 包 `spec/contract/source_inputs/contract_closure_r36/`，提供确定性、无 Git 可独立解析的 `ContractManifest` 候选生成与 fail-closed 完整性校验器，为 C6 同版本 Conformance 运行器与 C7 正式 `ContractArtifactGate` 奠定内容闭包底座。

## 范围与权威

依据 accepted r36（15 成员 / 60 有效 ADR，经 `contract_subject_r36.subject.accepted_blueprint` 独立验签）、[CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A01–A08`、精确零 `public_extension_stable` 目标）与 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md) C5。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/contract_closure_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx` 的 `canonical_json` 与 `sha256_digest`，零裸写 `BEGIN`）：
     - `closure_manifest.py`：
       - `build_closure_manifest(root)`：独立验证 accepted r36 Blueprint（15 成员 / 60 ADR / `ACCEPTANCE_RECORD`），按 `r36_c4_source_inputs_inventory.csv` 精确收集全部 `r36_canonical` 包的规范文件（`.py`/`.json`/`.md`，排除 `__pycache__`、拒绝符号链接逃逸），计算逐文件 SHA256 与字节长度、逐包摘要及全局 `manifest_digest`，显式记录 `public_extension_stable_targets=[]`、`application_facing_surfaces=['A01'..'A08']`、`c4_migration_summary` 及不可变负向成熟度标志（`contract_issued=False`、`gate_passed=False`）；
       - `verify_closure_manifest(root, manifest)`：fail-closed 校验自摘要、负向成熟度标志、零 `public_extension_stable` 目标、独立 r36 Blueprint 一致性、精确包集合与逐文件 SHA256/长度（拒绝篡改、缺件、多余文件与路径逃逸），完全不依赖 `.git` 或 `spec/contract/candidates/`。
     - `test_closure_manifest.py`：验证确定性构建、**无 `.git` 且无 `candidates/` 隔离副本的逐字节同摘要解析**，以及 6 类负例（篡改文件字节、删除文件、新增多余文件、篡改 `manifest_digest`、篡改 `contract_issued`/`gate_passed`/非空 `public_extension_stable_targets`、篡改 Blueprint 摘要）。
     - `README.md`：记录 C5 闭包边界与非目标。
  2. 同步更新 C4 清单与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `contract_closure_r36` 为第 20 个 `r36_canonical` 包；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数为 29（`20 r36_canonical`）；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `20`。
- **Non-goals**：不声明 C5 已完全退出（剩余 44 项 `pending_c4_r36_migration` 在 manifest 中如实记录，不掩盖）；不声明 `ContractRevision` 已发行或 `ContractArtifactGate` 已通过；不沿用旧 CT56 55-目录装配；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e60b7b3fe4add166a93f7a87e2ac6a2ca10f2dbf`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/contract_closure_r36/README.md`
  - `spec/contract/source_inputs/contract_closure_r36/closure_manifest.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `contract_closure_r36.test_closure_manifest`、`shared_store_r36.test_sqlite_tx`、`shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、无 Git 副本摘要与仓库摘要不一致、任一负例未 fail-closed 拒绝、任一 Python 版本测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **双版本 Python 全量实跑**：`contract_closure_r36.test_closure_manifest`（4 项，覆盖确定性构建、**无 `.git` 且无 `candidates/` 隔离副本逐字节同摘要解析**、文件篡改/缺件/多余文件/符号链接/祖先符号链接逃逸/未知键注入/乱序/`float` 混淆/非法 C4 台账/成熟度标志篡改全量负例）+ `shared_store_r36.test_sqlite_tx` + `shared_store_r36.test_c4_selection_integrity`（20 个 `r36_canonical` 包全检），在 CPython 3.9.6 与 3.13.16 下均 **13/13 OK**。
- **Git 与白名单检查**：`git diff --check` 退出码 0，累计变更严格落入 CT582 白名单。
- **独立只读审查与闭环**：
  - 初审候选 `e2ab11fa` 发现 5 项 P2（未知键注入、包/文件乱序、`float`/`bool` 计数混淆、祖先目录符号链接逃逸、空/非法 `c4_status` 台账）与 2 项 P3；
  - 经修正提交 `9305bafe` 全部关闭并补齐负例回归后，原独立审查者终审结论：**通过（P1=0、P2=0、P3=0）**。

## 偏差与剩余风险

- **无范围偏差**。
- **C5 完整退出仍待后继**：本切片交付了无 Git 自包含 `ContractManifest` 生成/校验底座，并在 manifest 中如实记录剩余 `44 pending_c4_r36_migration`；完整 C5 退出与 C6 同版本 Conformance / C7 正式 `ContractArtifactGate` 仍按阶段退出条件推进。
- **成熟度边界不变**：`contract_issued=False`、`gate_passed=False`、`public_extension_stable_targets=[]` 强制写死，不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。
