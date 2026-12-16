# CT742：零外部依赖 Go `1.26.10` Witness 第 13 子命令 `verify-production-readiness` 与跨语言验真

## 1. Scope

- 扩展零外部依赖 Go `1.26.10` Witness（[tools/witness_go/main.go](../tools/witness_go/main.go)，保持 `go.mod` 零第三方 `require`、无 `go.sum`），新增第 13 子命令 `verify-production-readiness <file>`：
  - 新增 `verifyProductionReadinessBundle(doc map[string]any)`，与 Python `verify_production_readiness_bundle()`（[src/veronica/production_readiness_verifier.py](../src/veronica/production_readiness_verifier.py)）100% 规则对齐：
    - 校验 `format == "veronica-r36-production-readiness-v1"`、`subject_branch == "ProductionReadinessSubjectRevision"`、精确字段集合与 5 项规范不可变锚点摘要（`kernel_baseline_digest`、`archived_keyring_digest`、`archived_signed_bundle_digest`、`deployment_qualification_digest`、`module_catalog_digest`）；
    - 强制校验全部 6 项顶层诚实标志（`prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false`、`production_approved: false`）与 8 项 subject `maturity` 标志（`verifyHonestMaturity(body, true)`）；
    - 严格按序校验 `PR-01`..`PR-08` 8 项检查条目、非空 `domain`/`detail`、布尔 `passed`、精确整数计数 `check_count`/`passed_count`/`failed_count` 与 `all_checks_passed`；
    - 独立重算规范 UTF-8 JSON SHA-256 并比对 `production_readiness_digest`；复用无符号链接、防重复 JSON 键、深度限制与 UTF-8 校验解析器；对非法标志组合（如 `--keyring` / `--expected-gate`）返回退出码 `2`。
- 在 [tools/witness_go/main_test.go](../tools/witness_go/main_test.go) 新增 `TestVerifyProductionReadinessPositiveAndNegative`（第 13 个 Go 单测，覆盖正测、摘要篡改、全部 6 项诚实标志与 `maturity` 篡改、检查顺序交换、缺项、计数错配、额外键、CLI 往返、符号链接、重复 JSON 键与非法标志退出码 `2`）。
- 扩展 [tests/integration/test_go_witness_cross_language.py](../tests/integration/test_go_witness_cross_language.py) 覆盖全部 **13** 类制品（Python `run_production_readiness_verifier` → Go Witness `verify-production-readiness` 正测 + 1 字节篡改 + 重签诚实标志篡改 + 检查顺序交换 + 重复 JSON 键 4 项负测）。

## 2. Non-goals

- 不向 `tools/witness_go/go.mod` 引入任何第三方模块，不生成 `go.sum`。
- 不修改 `src/`、`spec/contract/source_inputs/`、`plans/contract_foundation/r36_8gate_signoff/` 或 8 项 subject 诚实成熟度标志。
- 不将 Go Witness 跨语言验真宣称为正式 `ModuleAdmissionGate`、`ScenarioEvaluation`、`ProductionReadiness` 或 `ProductionApproval`。

## 3. 适用权威输入与所有权边界

- 执行基线：CT741 合入后的 `main` 基线（分支 `codex/ct742-go-witness-production-readiness`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/production_readiness_verifier.py`、`tools/witness_go/main.go`、`tests/integration/test_go_witness_cross_language.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT742_GO_WITNESS_PRODUCTION_READINESS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`
  - `STATUS.md`（仅在验收时更新）

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 生产就绪总控闭环（CT741–CT743 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `gofmt -l tools/witness_go` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **13/13 PASS**，`go.mod` 零外部依赖且无 `go.sum`。
2. 裸 Apple Python `3.9.6`、裸 Python `3.13.16` 与隔离 Option A2（`tools/runtime/.venv/bin/python`）三套环境均通过 `tests.integration.test_go_witness_cross_language`（全 13 类制品 **2/2 OK** 零警告）。
3. `git diff --check` 干净，白名单核对无越界。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：Go 测试/vet 失败、Python↔Go 摘要漂移、诚实标志偏移或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **无功能或契约偏差**；全仓零遗留 P3。
- **Go `1.26.10` 与三套 Python 跨语言实测**：
  - `gofmt -l tools/witness_go` 零差异、`go vet ./...` 零警告、`go test -count=1 -v ./...` **13/13 PASS（`0.340s`）**，`tools/witness_go/go.mod` 零第三方依赖且无 `go.sum`。
  - 裸 Apple Python `3.9.6`、裸 Python `3.13.16` 与隔离 Option A2（`tools/runtime/.venv/bin/python`）运行 `tests.integration.test_go_witness_cross_language`（全 13 类制品）全部 **2/2 OK** 零警告。
- **独立只读审查结论**：首审发现 `test_go_witness_cross_language.py:688` 唯一 1 处注释编号 `P3-1`（`# 12.` → `# 13.`），修复后复审闭环 **`APPROVED (P1=0, P2=0, P3=0)`**。
- **剩余边界（诚实成熟度）**：Go Witness 跨语言验真属于本地/CI 防篡改验证工具，不改变任何 formal Gate 状态或 `production_approved: false`。
