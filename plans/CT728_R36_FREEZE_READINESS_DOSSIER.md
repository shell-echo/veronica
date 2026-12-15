# CT728：r36 8-Gate 正式审签准备总包与防篡改离线验真器（`veronica build-freeze-readiness-dossier`）

## 1. Scope

- 新增纯 stdlib 模块 `src/veronica/freeze_readiness_dossier.py`：
  - 定义统一的非自循环 r36 8-Gate 正式审签准备总包格式 `veronica-r36-freeze-readiness-dossier-v1`：
    1. 嵌入并验真完整不可变 `KernelBaselineRevision`（`verify_kernel_baseline_revision`）。
    2. 密码学聚合全部 3 份后置 Gate 候选证据摘要（`SecurityGate` 10 项、`ReliabilityGate` 8 项、`CompatibilityEvolutionGate` 8 项，支持实时执行或消费已落盘的 `--security-evidence` / `--reliability-evidence` / `--compatibility-evidence` 文件，逐一通过 `verify_gate_evidence_bundle(..., expected_gate_name=...)` 且严格绑定至同一 `kernel_baseline_digest`）。
    3. 嵌入有序 8+1 Gate 外部签发矩阵 `eight_predecessor_gates_matrix`（严格按 `ALL_KERNEL_FREEZE_CHAIN_GATES` 顺序，核定每个 Gate 的 `subject_branch`、`required_predecessors`、`bound_subject_digest`、`local_candidate_evidence_digest`、`formal_gate_status: "not_issued"` 与 `requires_independent_external_signoff: true`）。
    4. 强制诚实边界：`prototype_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false`、精确 8 项诚实 `maturity` 与规范 UTF-8 JSON SHA-256 `freeze_readiness_dossier_digest`（`allow_nan=False`）。
  - 提供严格 fail-closed 离线验真函数 `verify_freeze_readiness_dossier(dossier)`（封闭 13 键体校验、嵌套 `KernelBaselineRevision` 全量复验、3 份候选证据计数/一致性/基线绑定核验、8+1 有序矩阵拓扑与摘要核验、诚实标志与规范摘要重算）。
- 在 `src/veronica/cli.py` 新增 `veronica build-freeze-readiness-dossier [--repo-root ...] [--security-evidence ...] [--reliability-evidence ...] [--compatibility-evidence ...] [--output ...] [--verify-file ...]` 子命令，复用严格 RFC 8259 防重复键/非有限数/防符号链接/防 FIFO/目录/大小上限与 `O_NOFOLLOW` 文件读写守卫。
- 新增集成测试 `tests/integration/test_freeze_readiness_dossier.py` 并接入 `.github/workflows/veronica-ci.yml`（第 27 套集成测试）。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不自动签发任何正式 `GateResult`、`KernelFreezeGate`、公开激活或生产批准（全部显式保持 `not_issued` / `false`）。
- 不修改 `spec/contract/source_inputs/`、`tools/witness_go/go.mod` 或 8 项 subject 诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT727 合入后的 `main` 基线（分支 `codex/ct728-r36-freeze-readiness-dossier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/kernel_freeze_chain.py`、`src/veronica/gate_evidence_verifiers.py`、`src/veronica/cli.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT728_R36_FREEZE_READINESS_DOSSIER.md`
  - `STATUS.md`
  - `src/veronica/freeze_readiness_dossier.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_freeze_readiness_dossier.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 8-Gate 正式审签准备总包（CT728–CT730 第 1 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_freeze_readiness_dossier` 及 CLI `veronica build-freeze-readiness-dossier` 跨版本摘要逐字节一致（`26/26` 候选检查全绿）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一基线/证据/矩阵篡改漏拦截、跨版本摘要漂移、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 7 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod` 或 8 项诚实成熟度标志）。
- **验证与审查结论**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_freeze_readiness_dossier` 均 **2/2 OK** 零警告。
  - 双版 Python 实跑 `veronica build-freeze-readiness-dossier` 跨版本产出逐字节一致 `freeze_readiness_dossier_digest`：`sha256:4b964df92a5cd0c4e400b8adf260cb0899bce76a9e6d3e9ecb2c0712dfa06f21`（`26/26` 候选检查全绿）。
  - 独立只读审查首轮提出 `P2=1, P3=2`（禁止 `--*-evidence null.json` 静默回退实时探测、跨 Gate 证据摘要去重与防自循环、补齐 `null`/基线不匹配/失败证据退出码 `1`/篡改 `maturity` 与布尔混整型回归）及复审 1 行 `Optional` 导入（`P3-3`），全部关闭后终审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：本总包严格保留 `prototype_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false` 与 8 项诚实成熟度标志，不等同于正式 Gate 签发；CT729 将扩展 Go `1.26.10` Witness 第 10 子命令 `verify-freeze-readiness-dossier`。
