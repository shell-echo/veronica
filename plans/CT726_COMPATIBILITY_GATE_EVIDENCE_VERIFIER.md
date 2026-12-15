# CT726：r36 `CompatibilityEvolutionGate` 自动化协议、契约与可复现兼容演进候选证据验真器（`veronica verify-compatibility-gate`）

## 1. Scope

- 扩展纯 stdlib 模块 `src/veronica/gate_evidence_verifiers.py`：
  - 新增 `run_compatibility_gate_evidence(repo_root)`，复用 `veronica-r36-gate-evidence-v1` 防篡改信封（`gate_name = 'CompatibilityEvolutionGate'`，绑定 `KernelBaselineRevision.kernel_baseline_digest`，`prototype_only: true`、`formal_gate_passed: false` 与 8 项诚实 `maturity`），在全隔离环境中实时执行 8 项协议/契约/演进兼容性检查：
    1. `CMP-01`：OpenAPI 3.1.0 契约稳定性（`GET /openapi.json` 返回 `openapi == '3.1.0'`、精确 `25` 条规范路径、`x-veronica-maturity` 完整、与 `build_openapi_schema()` 规范摘要逐字节一致）。
    2. `CMP-02`：OpenAI 兼容协议线级兼容性（`GET /openai/v1/models` 返回 `object == 'list'`；`POST /openai/v1/chat/completions` 返回 `object == 'chat.completion'`、`max_completion_tokens` 兼容字段、`role: 'tool'` + `tool_call_id` 往返与 `x_veronica` 溯源元数据完整）。
    3. `CMP-03`：MCP JSON-RPC 2.0 协议版本向后兼容协商（`2025-03-26`、`2024-11-05` 及未知版本回退至 `2025-03-26`、`ping`、`notifications/initialized` HTTP `202`、以及 `tools/list` / `tools/call` 全兼容调用）。
    4. `CMP-04`：既有 3 库 Agent 审计快照向后兼容（`AGENT_STORE_FILENAMES` 精确 3 库不变；创建并擦除 CT716 独立第 4 库会话 `bp01_agent_sessions.sqlite` 后，3 库审计快照 `store_sha256s` 仍精确 3 键并通过 `verify_agent_audit_snapshot`）。
    5. `CMP-05`：B08 模块清单与依赖闭包演进兼容（`modules/` 下全部 4 个模块 `echo_governed_module`、`audit_summary_module`、`workspace_search_module`、`json_policy_eval_module` 清单/入口摘要确定，且依赖 `echo_governed_module` 的 `audit_summary_module` 未准入依赖时 fail-closed 拦截、依赖就绪后正常准入调用）。
    6. `CMP-06`：依赖锁基线与多平台候选锁兼容（`collect_dependency_lock_baseline` + `verify_lock_baseline_report` 零第三方运行时依赖 `runtime_dependency_count == 0`、`requirements.a2.lock.json` 与 `requirements.a3.lock.json` 三平台候选锁验证通过、且 `tools/witness_go/go.mod` 零 `require` 外部依赖）。
    7. `CMP-07`：无 `.git` 隔离可复现构建与源码树一致性（`verify_reproducible_without_git` 实证 `isolated_has_git == False`、`source_tree_digest_matched == True`、`evidence_bundle_digest_matched == True`）。
    8. `CMP-08`：r36 非自循环 `KernelBaselineRevision` 与 8 项有序前置 Gate 链契约兼容（`evaluate_kernel_freeze_chain` + `verify_kernel_freeze_chain_report` 验真通过、`8` 项有序前置 Gate + `KernelFreezeGate` 完整、`public_activation_created == False`、`production_approved == False`）。
- 在 `src/veronica/cli.py` 新增 `veronica verify-compatibility-gate [--repo-root ...] [--output ...] [--verify-file ...]` 子命令（复用统一防重复键/非有限数/防跨 Gate/防符号链接/防 FIFO 严格离线验真路径，`expected_gate_name='CompatibilityEvolutionGate'`）。
- 扩展 `tests/integration/test_gate_evidence_verifiers.py`，覆盖 `CompatibilityEvolutionGate` 双版 Python 确定性、环境污染隔离、跨 Gate 替换阻断与 CLI `--output` / `--verify-file` 全路径。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不将本地兼容候选证据包等同于正式 `CompatibilityEvolutionGate` 通过或生产批准（显式输出 `prototype_only: true`、`formal_gate_passed: false` 与 8 项诚实标志）。
- 不修改 `spec/contract/source_inputs/` 或既有审计快照格式。

## 3. 适用权威输入与所有权边界

- 执行基线：CT725 合入后的 `main` 基线（分支 `codex/ct726-compatibility-gate-evidence-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/gate_evidence_verifiers.py`、`src/veronica/dependency_lock_verifier.py`、`src/veronica/reproducible_check.py`、`src/veronica/kernel_freeze_chain.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT726_COMPATIBILITY_GATE_EVIDENCE_VERIFIER.md`
  - `STATUS.md`
  - `src/veronica/gate_evidence_verifiers.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_gate_evidence_verifiers.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 后置 Gate 自动化证据套件（CT724–CT727 第 3 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_gate_evidence_verifiers` 及 CLI `veronica verify-compatibility-gate` 跨版本摘要逐字节一致（8/8 全绿）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一协议/锁/无 `.git` 兼容检查假阳/假阴、跨版本摘要漂移、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 6 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod` 或 8 项诚实成熟度标志）。
- **验证与审查结论**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_gate_evidence_verifiers` 均 **4/4 OK** 零警告。
  - 双版 Python 实跑 `veronica verify-compatibility-gate` 全部 `CMP-01`..`CMP-08`（8/8）全绿，跨版本产出逐字节一致 `evidence_digest`：`sha256:4a249eb7f0594a9cdcfbd87a55e58e06f7dc65d2372e1bab7d9b7a5cb97181d3`。
  - 独立只读审查首轮提出 `P2=1, P3=1`（严格白名单化 `go.mod` 零依赖校验并禁止 `go.sum`/BOM/符号链接/非白名单指令、`CMP-05` 精确依赖阻断异常匹配），全部关闭并补齐 7 项负测后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：本切片产出为非正式候选证据包（`prototype_only: true`, `formal_gate_passed: false`），不等同于正式 `CompatibilityEvolutionGate` 签批或生产批准；收官片 CT727 将补齐零外部依赖 Go `1.26.10` Witness 第 9 子命令 `verify-gate-evidence`、CI 集成、文档同步与 CT724–CT727 全仓总封板。
