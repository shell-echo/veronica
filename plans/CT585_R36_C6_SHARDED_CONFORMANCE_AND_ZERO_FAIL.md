# CT585 C6 大包按模块并发分片执行与清零 `conformance_failed_packages:1`

`in_progress`（阶段 D / C6 性能收口与阻断 #1 清零）。承接 [CT584 C7 预检与全 20 包基线](CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md)，为 `conformance_runner.py` 增加 `top_level` 多测试模块并发分片执行能力（每模块独立 `-B` 子进程，确定性归并计数与状态），解决 `contract_subject_r36`（26 个测试模块）单进程串行超时问题；同步吸收 CT584 审查留存的 2 项非阻断 P3，重新实跑全 20 包 C6 Conformance 与 C7 Gate 预检并刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)，清零阻断项 #1（`conformance_failed_packages:1`）。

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

## 偏差与剩余风险

- 待实施与验收后记录。
