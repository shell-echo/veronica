# CT714：纯 stdlib r36 非自循环 `KernelBaselineRevision` 与 8 项 Kernel Freeze 前置 Gate 链验真器（`veronica verify-kernel-freeze-chain`）

## 1. Scope

- 新增纯 Python 3.9+ stdlib 模块 `src/veronica/kernel_freeze_chain.py`，严格按 accepted r36 Blueprint（`11_ARCHITECTURE_ACCEPTANCE.md` 与 `12_EXTENSION_AND_KERNEL_FREEZE.md`）实现：
  - `build_kernel_baseline_revision(repo_root, ...)` 与 `verify_kernel_baseline_revision(baseline)`：构建并离线验真不可变、生命周期中性的 `KernelBaselineRevision`（`veronica-r36-kernel-baseline-revision-v1`），实时绑定 C5 `manifest_digest`、依赖锁基线、方案 A2/A3 候选锁、K8s 清单契约、显式零扩展目标声明（`public_extension_targets: []`）、显式初版基线规则（`first_baseline_rule: true`）与 8 项诚实 subject 成熟度标志，封闭键集从根源禁止自循环 subject/evidence 绑定。
  - `build_gate_result(...)` 与 `verify_gate_result(result)`：构建并离线验真外部不可变 `GateResult`（`veronica-r36-gate-result-v1`），覆盖封闭目录中全部 8 项 Kernel Freeze 前置 Gate（`ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ExtensionFreezeGate`、`ReliabilityGate`、`SecurityGate`、`CompatibilityEvolutionGate`）及 `KernelFreezeGate`。
  - `evaluate_kernel_freeze_chain(baseline, gate_results, *, as_of_utc)` 与 `verify_kernel_freeze_chain_report(report)`：按 r36 有向依赖表与精确 subject/目标/有效期/未吊销规则评估并生成防篡改 `veronica-r36-kernel-freeze-chain-v1` 评估报告，严格保证 `public_activation_created` 与 `production_approved` 恒为 `False`（资格不等于公开激活或生产授权）。
- 在 `src/veronica/cli.py` 接入 `veronica verify-kernel-freeze-chain` CLI（支持默认生成当前仓库诚实基线报告、`--gate-results-file` 外部 `GateResult` 链评估、`--as-of-utc` 时间点校验、`--output` 落盘与 `--verify-file` 纯离线防篡改验真，拒绝符号链接逃逸）。
- 新增集成测试 `tests/integration/test_kernel_freeze_chain.py`，覆盖全部 r36 一致性正/负例（完整 8+1 链通过但 `public_activation_created=False`、7 过 1 缺/过期/吊销/失败/未决/错 subject、空扩展目标仍须 8 项全齐、偷渡未声明扩展目标拒绝、重复同 Gate 多头拒绝、非法时间格式拒绝、循环 subject 键拒绝、防篡改与 CLI 端到端）。

## 2. Non-goals

- 不新增任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/contract/source_inputs/`、`tools/witness_go/`（Go Witness 第 8 子命令由 CT715 交付）或任何既有诚实成熟度标志。
- 不签发任何真实的外部 `GateResult`、`KernelFreezeDecision` 或 `ProductionApprovalDecision`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT713 合入后的 `main` 基线（分支 `codex/ct714-kernel-freeze-chain-verifier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md`、`12_EXTENSION_AND_KERNEL_FREEZE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT714_KERNEL_FREEZE_CHAIN_VERIFIER.md`
  - `STATUS.md`
  - `src/veronica/kernel_freeze_chain.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_kernel_freeze_chain.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / BP05 `KernelBaselineRevision` 与 8-Gate 链验真工具链（非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对与 `src/veronica/` 零测试库导入检查。
2. 双版 Python（Apple CPython `3.9.6` 与 `mise` Python `3.13.16`）执行 `tests/integration/test_kernel_freeze_chain.py` 全绿，并验证实机 CLI `veronica verify-kernel-freeze-chain` 跨版本输出摘要逐字节一致。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何 r36 依赖规则或反循环规则缺失、双版输出漂移、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则以显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证结论**：
  - 双版 Python（Apple CPython `3.9.6` 与 `mise` Python `3.13.16`）执行 `tests/integration/test_kernel_freeze_chain.py` 均为 **5/5 OK**；实机 CLI `veronica verify-kernel-freeze-chain --as-of-utc 2026-12-15T12:00:00Z` 跨版本输出逐字节一致（`kernel_baseline_digest = sha256:162e4fe2...`、`chain_evaluation_digest = sha256:0cdaa215...`）。
  - `git diff --check` 无告警，`src/veronica/` 零测试库导入与零新增外部依赖，`spec/contract/source_inputs/` 零修改。
  - 独立只读审查首轮提出 2 项 P2 与 3 项 P3（状态/原因等价与 9 Gate 唯一摘要、严格序列与类型守卫、非可哈希 JSON 防 `TypeError`、跨分支摘要借用拦截、全量负向与符号链接测试），修正后二轮复审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：零外部依赖 Go `1.26.10` Witness 第 8 子命令 `verify-kernel-freeze-chain` 与 CI/全仓总封板接入由后继切片 CT715 交付；本切片不构成任何正式 `GateResult` 或 `KernelFreezeDecision` 签发声明。
