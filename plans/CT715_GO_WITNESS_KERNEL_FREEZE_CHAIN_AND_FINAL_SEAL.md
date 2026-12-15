# CT715：零外部依赖 Go `1.26.10` Witness 第 8 子命令 `verify-kernel-freeze-chain`、CI 接入与 CT711–CT715 全仓双版总封板

## 1. Scope

- 扩展零外部依赖纯 Go 标准库 Witness（`tools/witness_go/main.go`、`tools/witness_go/main_test.go`，`go.mod` 保持零 `require`）新增第 8 子命令 **`verify-kernel-freeze-chain`**，离线 fail-closed 跨语言验真 Python 生成的 `veronica-r36-kernel-freeze-chain-v1` 与内嵌 `veronica-r36-kernel-baseline-revision-v1`，与 Python `verify_kernel_freeze_chain_report()` 保持 100% 规则一致（封闭键集、严格 UTC 日历时间、8 项诚实成熟度、9 Gate 严格顺序与 `subject_branch`、`status=='passed'` ↔ `reason=='ok'` ↔ `active_passed==true`、非空 `gate_result_digest` 唯一且不得借用 `kernel_baseline_digest`、有向依赖前置顺序、`public_activation_created==false`、`production_approved==false`、UTF-8 规范 JSON SHA256 校验）。
- 扩展 `tests/integration/test_go_witness_cross_language.py` 纳入 Python 生成的 0/8 默认与 8+1 完整 `veronica-r36-kernel-freeze-chain-v1` 跨语言正/负向验真。
- 将 `tests.integration.test_kernel_freeze_chain` 与 `veronica verify-kernel-freeze-chain` 接入 `.github/workflows/veronica-ci.yml`（并在 `tests/integration/test_container_verifier.py` 增补 job 作用域 CI 契约断言），同步更新 `docs/DEPLOYMENT_PROTOTYPE.md` 第 9 节为全部 8 个 Go Witness 子命令。
- 执行 CT711–CT715 全仓收官双版回归封板（Apple CPython `3.9.6` & `mise` Python `3.13.16` 全部 5 套核心 + 全 22 套集成 + Go Witness **8/8 PASS** + 跨语言 **2/2 OK** + A2/A3 双锁 + K8s/KernelFreezeChain 跨版本同摘要 + 无 `.git` `verify-reproducible` 跨版本同摘要 + 隔离 A2 实跑全绿）。

## 2. Non-goals

- 不引入任何 Python 或 Go 第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不修改 `spec/contract/source_inputs/` 或根 `.dockerignore`。
- 不声明正式 `KernelFreezeDecision` 或 `ProductionApproval` 已签发。

## 3. 适用权威输入与所有权边界

- 执行基线：CT714 合入后的 `main` 基线（分支 `codex/ct715-go-witness-kernel-freeze-chain-and-final-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`plans/CT714_KERNEL_FREEZE_CHAIN_VERIFIER.md`、`src/veronica/kernel_freeze_chain.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT715_GO_WITNESS_KERNEL_FREEZE_CHAIN_AND_FINAL_SEAL.md`
  - `STATUS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`
  - `tests/integration/test_container_verifier.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / BP05 双语言 `KernelBaselineRevision` & 8-Gate 链验真封板（非正式 Gate 签发声明）

## 5. 验证计划

1. `go test -v ./...`（Go `1.26.10`，预期 **8/8 PASS**）与 `go.mod` 零 `require` 核对。
2. 双版 Python（`3.9.6` & `3.13.16`）全量 5 套核心 + 全 22 套集成 + 跨语言 Go Witness + A2/A3 双锁 + K8s/KernelFreezeChain/无 `.git` `verify-reproducible` 跨版本同摘要 + 隔离 A2 `tools/runtime/.venv` 实跑全绿。
3. `git diff --check` 与 `src/veronica/` 零测试库导入核对。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何 Python/Go 验真规则分歧、CI YAML 或全量回归失败、或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则以显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证结论**：
  - Go `1.26.10` Witness（`go.mod` 零 `require`）：`go vet ./...` 零告警、`go test -count=1 -v ./...` **8/8 PASS**（全部 8 类防篡改契约覆盖）。
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`）：5 套核心 **19/19 OK** + 全 22 套集成 **97/97 OK（6 skipped）** + 跨语言 Go Witness **2/2 OK** + 无 `.git` `verify-reproducible`（`file_count = 476`、`source_tree_digest = sha256:c2c95cb8...`、`evidence_bundle_digest = sha256:9f5b303f...`）跨版本逐字节一致 + 隔离 A2（`tools/runtime/.venv`）实跑 **6/6 OK** + 实机 Python→Go `verify-kernel-freeze-chain` 离线验真 `verified: true`。
  - `.github/workflows/veronica-ci.yml` YAML 校验通过；`git diff --check` 无告警；`src/veronica/` 零测试库导入与零新增外部依赖。
  - 独立只读审查首轮提出 2 项 P3（Go `requireValidUTCISO` 增补 `t.Year() < 1` 对齐 Python `datetime.MINYEAR == 1` 与补齐 baseline/摘要负向 Go 单测），修正后二轮终审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：外部独立 Gate 权威按 r36 8 项有序前置 Gate（`ContractArtifactGate` → `ApplicationDependencyLockGate` → `ApplicationBaselineGate` → `PlatformIntegrationGate` → `ExtensionFreezeGate` → `ReliabilityGate` → `SecurityGate` → `CompatibilityEvolutionGate` → `KernelFreezeGate`）签发不可变外部 `GateResult` 集合与 `KernelFreezeDecision`、`DeploymentQualificationGate`、`ProductionReadinessGate`、`ProductionApprovalDecision` 仍按正式治理路径另行签发；本封板不替代正式签发。
