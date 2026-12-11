# CT583 C6 同版本 Conformance 运行器与结构化证据汇总（`contract_closure_r36`）

`accepted`（阶段 D / C6 同版本 Conformance 引擎）。承接 [CT582 C5 无 Git `ContractManifest`](CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md)，在 `spec/contract/source_inputs/contract_closure_r36/` 下新增 `conformance_runner.py` 与 `test_conformance_runner.py`，将全部 20 个 `r36_canonical` 包的 Conformance 执行结果精确绑定到同一个 `manifest_digest`、解释器版本与执行前后双重闭包校验，产出可独立核验的结构化 C6 证据对象，并严格区分 `passed` / `failed` / `blocked_host_dependency` / `partial_subset_passed`，为 C7 正式 `ContractArtifactGate` 提供诚实、不可伪造的输入边界。

## 范围与权威

依据 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md) C6 退出条件与 [CT582](CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md)。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/contract_closure_r36/conformance_runner.py`（兼容 CPython 3.9 与 3.13，零裸写 `BEGIN`，无 `.git` 依赖）：
     - `run_conformance(root, *, packages=None, timeout_seconds=120)`：
       - 执行前构建并校验 `ContractManifest` 锁定 `manifest_digest`；
       - 按规范升序在独立子进程（`python3 -B`）中逐包执行全部 20 个（或指定子集）`r36_canonical` 包的测试，自动识别顶层 `test_*.py` 与 `tests/test_*.py` 两种布局；
       - 精确解析运行数、失败数、错误数、跳过数，并将缺失本机第三方依赖（`ModuleNotFoundError`）显式归类为 `blocked_host_dependency`（绝不伪报 `passed`）；
       - 执行后再次调用 `verify_closure_manifest` 确认测试期间未篡改任何受管文件；
       - 产出带自摘要 `bundle_digest` 与不可变负向成熟度标志（`contract_issued=False`、`gate_passed=False`、`formal_conformance_closed=False`）的结构化证据字典，并提供 `main()` CLI 入口。
     - `verify_conformance_bundle(root, bundle)`：fail-closed 校验精确键集、严格 `int` 类型、自摘要 `bundle_digest`、与当前 `manifest_digest` 一致性、`overall_status` 推导自洽性（禁止在子集、失败或宿主依赖阻塞下伪造 `overall_status='passed'`）及不可变负向成熟度标志。
  2. 新建 `spec/contract/source_inputs/contract_closure_r36/test_conformance_runner.py`：
     - 验证实跑多包 Conformance 子集与 `verify_conformance_bundle` 闭环；
     - 验证全量 fail-closed 负例（子集伪造 `overall_status='passed'`、含 `blocked_host_dependency` 或 `failed` 伪造 `passed`、篡改 `bundle_digest`、篡改 `manifest_digest`、未知键注入、`float`/`bool` 计数混淆、篡改 `gate_passed=True` / `contract_issued=True` / `formal_conformance_closed=True`）。
  3. 同步更新 `spec/contract/source_inputs/contract_closure_r36/README.md` 与 `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv` 中 `contract_closure_r36` 的生产/测试文件计数（`1,1` → `2,2`）。
- **Non-goals**：不声明 C6 完全退出或 `ContractArtifactGate` 通过；不在本机安装缺失第三方包；不改变 8,600 原父 `open`、原案例 `not_executed` 或剩余 44 项 `pending_c4_r36_migration` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e4ae86cf3d71064b7afb72e439eb93027e910675`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT583_R36_C6_CONFORMANCE_RUNNER_AND_EVIDENCE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/contract_closure_r36/README.md`
  - `spec/contract/source_inputs/contract_closure_r36/conformance_runner.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_conformance_runner.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `contract_closure_r36.test_closure_manifest`、`contract_closure_r36.test_conformance_runner`、`shared_store_r36.test_sqlite_tx`、`shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、允许伪造 `overall_status='passed'` 或 `gate_passed=True`、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **双版本 Python 全量实跑**：`contract_closure_r36.test_closure_manifest` + `contract_closure_r36.test_conformance_runner` + `shared_store_r36.test_sqlite_tx` + `shared_store_r36.test_c4_selection_integrity` 在 CPython 3.9.6 与 3.13.16 下均 **16/16 OK**。
- **Git 与白名单检查**：`git diff --check` 退出码 0，累计变更严格落入 CT583 白名单。
- **独立只读审查与闭环**：
  - 初审候选 `07edf679` 发现 2 项 P2（混合失败/内部导入损坏误归类为 `blocked_host_dependency`、全跳过 `skipped == tests_run` 误报 `passed`）与 3 项 P3；
  - 经修正提交 `8cd3d613` 全部关闭（`stderr` 末尾精确解析 `failures`/`errors`/`skipped`、排除仓内包、强制 `0 <= skipped < tests_run`、禁止混合布局、补齐 6 类分类边界与全量负例单测）后，原独立审查者复审结论：**通过（P1=0、P2=0、P3=0）**。

## 偏差与剩余风险

- **无范围偏差**。
- **C6 完整退出与 C7 正式 Gate 前置**：本切片交付了同版本 Conformance 运行器与不可伪造的证据核验底座；全 20 包在完整宿主环境（含 `cbor2`/`jsonschema`/`referencing`/`rfc8785`）下的全量运行、剩余 44 项 `pending_c4_r36_migration` 收口与 C7 正式 `ContractArtifactGate` 仍按阶段退出条件推进。
- **成熟度边界不变**：`contract_issued=False`、`gate_passed=False`、`formal_conformance_closed=False` 强制写死，不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。
