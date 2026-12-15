# CT729：零外部依赖 Go `1.26.10` Witness 第 10 子命令 `verify-freeze-readiness-dossier` 与跨语言验真

## 1. Scope

- 扩展零外部依赖 Go `1.26.10` 第二语言独立 Kernel Witness（[tools/witness_go/main.go](../tools/witness_go/main.go)、[tools/witness_go/main_test.go](../tools/witness_go/main_test.go)，保持 `tools/witness_go/go.mod` 零 `require` 且无 `go.sum`）：
  - 新增第 10 子命令 `verify-freeze-readiness-dossier <file>`，与 Python `verify_freeze_readiness_dossier()`（CT728）100% 规则对齐：
    - 精确 13 键顶层体校验、`format == "veronica-r36-freeze-readiness-dossier-v1"`、完整嵌入 `KernelBaselineRevision` 复验（`verifyKernelBaselineRevision`）；
    - 精确 3 份 `candidate_gate_evidences` 摘要校验（`SecurityGate` / `ReliabilityGate` / `CompatibilityEvolutionGate`，每项精确 10 键、`kernel_baseline_digest` 绑定、严格 `int`/`bool` 计数一致性、`prototype_only == true`、`formal_gate_passed == false`、跨 Gate `evidence_digest` 去重且不等同于 `kernel_baseline_digest` 防自循环）；
    - 精确 9 项有序 `eight_predecessor_gates_matrix` 校验（共享统一 `r36GateCatalog` 拓扑，核对每个 Gate 的顺序、`subject_branch`、`required_predecessors`、`bound_subject_digest`、`local_candidate_evidence_digest`、`formal_gate_status == "not_issued"`、`requires_independent_external_signoff == true`）；
    - 聚合计数核对（`candidate_evidence_gate_count == 3`、`total_candidate_checks`、`passed_candidate_checks`、`all_candidate_evidence_passed`）、4 项诚实标志（`prototype_only == true`、`formal_kernel_freeze_passed == false`、`public_activation_created == false`、`production_approved == false`）、精确 8 键 `maturity`、以及规范 UTF-8 JSON SHA-256 `freeze_readiness_dossier_digest` 复算。
  - 在 `tools/witness_go/main_test.go` 新增第 10 个单元测试 `TestVerifyFreezeReadinessDossierPositiveAndNegative`，覆盖正向验真、篡改摘要、跨 Gate 重复摘要、自循环摘要、矩阵错序/篡改状态、额外键、诚实标志/8 键 `maturity` 篡改与 CLI 重复 JSON 键拒绝。
- 扩展跨语言集成测试 [tests/integration/test_go_witness_cross_language.py](../tests/integration/test_go_witness_cross_language.py)：
  - 由 Python 实时生成 `build_freeze_readiness_dossier()`（复用实时 3 份 Gate 候选证据），经 Go `1.26.10` Witness `verify-freeze-readiness-dossier` 离线验真（`verified: true`, `witness_language: "go"`, `total_candidate_checks: 26`, 摘要逐字节一致），并覆盖篡改摘要、篡改矩阵状态与重复 JSON 键的 Go fail-closed 拦截。

## 2. Non-goals

- 不引入任何 Go 或 Python 第三方依赖（保持 `tools/witness_go/go.mod` 零 `require` 与 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/contract/source_inputs/` 或 8 项 subject 诚实成熟度标志。
- 不将准备总包的双语言验真等同于正式 Gate 签批或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT728 合入后的 `main` 基线（分支 `codex/ct729-go-witness-freeze-readiness-dossier`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/freeze_readiness_dossier.py`、`tools/witness_go/main.go`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT729_GO_WITNESS_FREEZE_READINESS_DOSSIER.md`
  - `STATUS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 8-Gate 正式审签准备总包（CT728–CT730 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`go.mod` 零外部 `require` 且无 `go.sum`。
2. Go `1.26.10`：`go vet ./...` 零警告、`go test -count=1 -v ./...` 全部 **10/10 PASS**。
3. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_go_witness_cross_language` 全绿零警告。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：Go 与 Python 规范摘要存在任意偏差、任一负测漏拦截、测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 6 个文件；未修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/go.mod`（零 `require` 且无 `go.sum`）或 8 项诚实成熟度标志）。
- **验证与审查结论**：
  - Go `1.26.10` Witness：`gofmt -l tools/witness_go/` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **10/10 PASS**（含 `math.MaxInt64` 溢出拦截、`--expected-gate` 退出码 `2`、重复/自循环摘要、矩阵错序/篡改状态、额外键与重复 JSON 键负测）。
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `tests.integration.test_go_witness_cross_language` 均 **2/2 OK** 零警告，覆盖全部 10 类制品跨语言验真与篡改外层摘要/篡改矩阵状态/重复键阻断。
  - 独立只读审查首轮提出 `P2=1, P3=1`（`math.MaxInt64` 防 `int64` 溢出绕过、补齐跨语言外层摘要篡改负测、`--expected-gate` 退出码 `2` 与 `gofmt`），全部关闭后复审确认 **`P1=0, P2=0, P3=0`**，全仓零遗留 P3。
- **剩余风险与诚实边界**：Go Witness 对准备总包的跨语言验真保持全部诚实标志（`prototype_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false`），绝不等同于正式 Gate 签批；收官片 CT730 将归档正式审签操作总包文档、同步 CI/部署文档并完成 CT728–CT730 全仓总封板。
