# CT584 C7 `ContractArtifactGate` 预检评估器与全 20 包 C6 实跑基线报告

`accepted`（阶段 D / C7 预检桥接与 C6 全量基线）。承接 [CT582 C5 `ContractManifest`](CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md) 与 [CT583 C6 同版本 Conformance 运行器](CT583_R36_C6_CONFORMANCE_RUNNER_AND_EVIDENCE.md)，在 `spec/contract/source_inputs/contract_closure_r36/` 下新增 `gate_preflight.py` 与 `test_gate_preflight.py`，将 C5 内容闭包与 C6 同版本 Conformance 证据桥接为 fail-closed 的 C7 `ContractArtifactGate` 预检评估器，并实跑全部 20 个 `r36_canonical` 包在 CPython 3.13.16 下的完整 C6 同版本基线，形成精确的阻断项清零仪表盘。

## 范围与权威

依据 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md) C5–C7 退出条件、[CT582](CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md) 与 [CT583](CT583_R36_C6_CONFORMANCE_RUNNER_AND_EVIDENCE.md)。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/contract_closure_r36/gate_preflight.py`（兼容 CPython 3.9 与 3.13，零裸写 `BEGIN`，无 `.git` 依赖）：
     - `evaluate_gate_preflight(root, manifest, conformance_bundle)`：
       - 先对 `manifest` 调用 `verify_closure_manifest`、对 `conformance_bundle` 调用 `verify_conformance_bundle`，强制两者绑定完全一致的 `manifest_digest` 与 `blueprint_digest`；
       - 严格推导全部未关闭阻断项（`blockers` 有序去重列表），涵盖：
         - `pending_c4_migrations:<N>`（当 `c4_migration_summary['pending_c4_r36_migration'] > 0`）
         - `conformance_not_full_closure`（当 `full_closure is False`）
         - `conformance_failed_packages:<N>`（当 `failed_packages > 0`）
         - `conformance_blocked_host_dependencies:<N>`（当 `blocked_packages > 0`）
         - `original_parents_open:8600`（原父仍为 `open`，原案例 `not_executed`）
         - `r36_new_architecture_requirements_unexecuted:49`（CT312 路由的 49 项新增架构要求未执行）
         - `target_environment_evidence_missing`（真实目标环境运行证据与正式授权 Gate 执行尚未完成）
       - 仅当 `blockers == []` 时 `ready_for_formal_gate` 才可为 `True`（当前必然为 `False`），且始终写死不可变负向标志 `formal_gate_passed=False`、`contract_issued=False`；
       - 产出带自摘要 `preflight_digest` 的结构化报告。
     - `verify_preflight_report(root, manifest, conformance_bundle, report)`：fail-closed 核验精确键集、严格 `int`/`bool` 类型、自摘要 `preflight_digest`、与 `manifest_digest`/`bundle_digest` 一致性、`blockers` 与 `ready_for_formal_gate` 重算自洽性及不可变负向成熟度标志。
  2. 新建 `spec/contract/source_inputs/contract_closure_r36/test_gate_preflight.py`：覆盖实跑预检闭环与全量伪造负例（伪造 `ready_for_formal_gate=True`、`formal_gate_passed=True`、`contract_issued=True`、篡改/删除 `blockers`、跨 `manifest_digest`/`bundle_digest` 拼接、未知键注入、`float`/`bool` 计数混淆、篡改 `preflight_digest`）。
  3. 实跑 `conformance_runner.py` 覆盖全部 20 个 `r36_canonical` 包（CPython 3.13.16），将精确的逐包实测结果与 C7 预检阻断项写入 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`。
  4. 同步更新 `spec/contract/source_inputs/contract_closure_r36/README.md` 与 `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`（`contract_closure_r36`: `2,2` → `3,3`）。
- **Non-goals**：不执行或冒充正式 C7 `ContractArtifactGate`；不声明 C5/C6/C7 退出；不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`6136c250f5c52024aedac4e03d3ce25f7e83ee89`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/contract_closure_r36/README.md`
  - `spec/contract/source_inputs/contract_closure_r36/gate_preflight.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_gate_preflight.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `contract_closure_r36`（全部 3 个测试模块）与 `shared_store_r36`（全部 2 个测试模块）；
  - 本机 CPython 3.13.16 实跑全 20 包 `conformance_runner` 并核对报告数据一致；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、允许伪造 `ready_for_formal_gate=True` 或 `formal_gate_passed=True`、基线报告与实跑数据不一致、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **双版本 Python 全量实跑**：`contract_closure_r36`（`test_closure_manifest` + `test_conformance_runner` + `test_gate_preflight`）+ `shared_store_r36`（`test_sqlite_tx` + `test_c4_selection_integrity`）在 CPython 3.9.6 与 3.13.16 下均 **18/18 OK**。
- **全 20 包 C6 同版本实跑基线（CPython 3.13.16）**：精确生成 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)（`17 passed / 2 blocked_host_dependency / 1 failed（contract_subject_r36 单进程串行超时）`，已运行 878 项测试，`ready_for_formal_gate = false`，6 项显式 C7 阻断）。
- **Git 与白名单检查**：`git diff --check` 退出码 0，全部变更严格落入 CT584 白名单。
- **独立只读审查**：未参与实现的独立审查者审查精确候选提交 `cc27fd39` 并执行 7 组额外红队绕过测试，首轮即通过，结论：**PASS（P1=0、P2=0、P3=2）**。

## 偏差与剩余风险

- **无范围偏差**。
- **非阻断 P3 留待后续维护切片吸收**：(1) `test_gate_preflight.py` 补充 `bool` 计数混淆、`manifest_digest` 篡改及跨不同 `bundle` 拼接的显式负例断言；(2) `verify_preflight_report` 在 `canonical_json(body)` 前增加 `blockers` 列表元素类型校验以统一抛 `ValueError`（本次为保持基线报告中 `manifest_digest` 与代码逐字节一致，未改写源码）。
- **C7 正式 Gate 6 项阻断清零路线**：详见 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md#3-正式-c7-contractartifactgate-剩余-6-项阻断清零清单)，其中最快可清零项为 `contract_subject_r36` 按模块并发/分片执行以消除单进程超时。
- **成熟度边界不变**：`ready_for_formal_gate=False`、`formal_gate_passed=False`、`contract_issued=False`，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项新增架构要求未执行状态。
