# CT585 C6 大包按模块并发分片执行与清零 `conformance_failed_packages:1`

`accepted`（阶段 D / C6 性能收口与阻断 #1 清零）。承接 [CT584 C7 预检与全 20 包基线](CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md)，为 `conformance_runner.py` 增加 `top_level` 多测试模块并发分片执行能力（每模块独立 `-B` 子进程，确定性归并计数与状态），解决 `contract_subject_r36`（26 个测试模块）单进程串行超时问题；同步吸收 CT584 审查留存的 2 项非阻断 P3，重新实跑全 20 包 C6 Conformance 与 C7 Gate 预检并刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)，清零阻断项 #1（`conformance_failed_packages:1`）。

## 范围与权威

依据 [CT584](CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md) 与 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)。

- **Scope**：
  1. 更新 `spec/contract/source_inputs/contract_closure_r36/conformance_runner.py`：
     - 为 `run_conformance(root, *, packages=None, timeout_seconds=120, exclude_self_runner=True, max_workers=None)` 增加 `max_workers` 参数（严格校验 `None` 或正 `int`）；
     - 对包含多个顶层测试模块的 `top_level` 包，使用 `ThreadPoolExecutor(max_workers=...)` 按模块独立 `-B` 子进程并发运行，并按严格 fail-closed 规则确定性归并各模块结果（任一模块 `failed` → 包 `failed`；无失败且任一模块 `blocked_host_dependency` → 包 `blocked_host_dependency`；全部模块 `passed` → 包 `passed`）；
     - 保持 `BUNDLE_TOP_KEYS`、`PKG_RESULT_KEYS` 与 `verify_conformance_bundle` 100% 兼容不变。
  2. 同步吸收 CT584 的 2 项非阻断 P3：
     - `spec/contract/source_inputs/contract_closure_r36/gate_preflight.py`：在 `canonical_json(body)` 前增加 `blockers` 列表及字符串字段类型校验，统一抛 `ValueError`；
     - `spec/contract/source_inputs/contract_closure_r36/test_gate_preflight.py`：补充 `bool` 计数混淆、`manifest_digest` 篡改、跨不同 `bundle` 拼接、保留 `blockers` 仅篡改 `ready_for_formal_gate=True` 及不可序列化 `blockers` 负例测试；
     - `spec/contract/source_inputs/contract_closure_r36/test_conformance_runner.py`：补充多模块分片归并规则与 `max_workers` 参数校验测试。
  3. 在 CPython 3.13.16 下重新实跑全 20 个 `r36_canonical` 包的 C6 同版本 Conformance 与 C7 Gate 预检，刷新 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`（目标：`18 passed / 2 blocked_host_dependency / 0 failed`，C7 阻断项由 6 降至 5）。
- **Non-goals**：不在本机安装 `rfc8785`/`cbor2`；不声明 C6/C7 退出或 `ready_for_formal_gate=True`；不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项 r36 新增架构要求状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`fa9f4cda1f7a8514a897e39eb81fe2ff3efe7700`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT585_R36_C6_SHARDED_CONFORMANCE_AND_ZERO_FAIL.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `spec/contract/source_inputs/contract_closure_r36/conformance_runner.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_conformance_runner.py`
  - `spec/contract/source_inputs/contract_closure_r36/gate_preflight.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_gate_preflight.py`
- **验证**：
  - 本机 CPython 3.13.16 实跑全 20 包 `conformance_runner` + `gate_preflight`（核验 `contract_subject_r36` 全绿、`failed_packages == 0`、`blocker_count == 5`）；
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `contract_closure_r36`（全部 3 套件）与 `shared_store_r36`（全部 2 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、`contract_subject_r36` 仍有超时或真实失败、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **全 20 包并发分片实跑（CPython 3.13.16，`max_workers=6`，总耗时 `2m46s`）**：
  - `contract_subject_r36` 全部 26 个测试模块 **245/245 全绿**（彻底清零超时）；
  - 全仓达成 **18/20 `passed`（1,046 项全绿）/ 0 `failed` / 2 `blocked_host_dependency`（77 项，总计 1,123 项测试）**；
  - C7 `ContractArtifactGate` 显式阻断由 6 项降至 **5 项**（`conformance_failed_packages:1` 清零），实时 `manifest_digest` 与 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md) 逐字节一致。
- **双版本 Python 全量单测**：`contract_closure_r36`（全部 3 套件）+ `shared_store_r36`（全部 2 套件）在 CPython 3.9.6 与 3.13.16 下均 **19/19 OK**（含 CT584 留存 2 项 P3 回归负例与分片归并单测）。
- **Git 与白名单检查**：`git diff --check` 退出码 0，全部变更严格落入 CT585 白名单。
- **独立只读审查**：未参与实现的独立审查者审查精确候选提交 `655da027`（含独立抽检 `contract_subject_r36` 245/245 全绿），首轮即通过，结论：**PASS（P1=0、P2=0、P3=1）**。

## 偏差与剩余风险

- **无范围偏差**。
- **非阻断 P3 留待后续维护切片吸收**：私有辅助函数 `_aggregate_shard_results` 可在入口补充空分片/未知状态守卫（主调用路径已由 `_discover_package_commands` 与 `_classify_unittest_output` 保证不变式，本次为保持基线报告中 `manifest_digest` 与代码逐字节一致未改写源码）。
- **C7 正式 Gate 剩余 5 项阻断**：详见 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md#3-正式-c7-contractartifactgate-剩余-5-项阻断清零清单)。
- **成熟度边界不变**：`ready_for_formal_gate=False`、`formal_gate_passed=False`、`contract_issued=False`，不改变 8,600 原父 `open`、原案例 `not_executed` 或 49 项新增架构要求未执行状态。
