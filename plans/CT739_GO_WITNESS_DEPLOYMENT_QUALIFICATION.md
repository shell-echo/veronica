# CT739：零外部依赖 Go `1.26.10` Witness 第 12 子命令 `verify-deployment-qualification` 与跨语言验真

## 1. Scope

- 扩展零外部依赖 Go `1.26.10` 第二语言独立 Kernel Witness（[tools/witness_go/main.go](../tools/witness_go/main.go)、[tools/witness_go/main_test.go](../tools/witness_go/main_test.go)，严格保持 `tools/witness_go/go.mod` 零 `require` 且无 `go.sum`）：
  - 新增第 12 子命令 `verify-deployment-qualification <file>`，与 Python `verify_deployment_qualification_bundle()`（CT738）100% 规则对齐：
    - 严格验证 `veronica-r36-deployment-qualification-v1` 精确 16 项 body 键 + `deployment_qualification_digest`、精确 `subject_branch == "DeploymentQualificationSubjectRevision"`、全部 4 项 `sha256:` 锚定摘要（`kernel_baseline_digest`、`k8s_a3_contracts_digest`、`archived_keyring_digest`、`archived_signed_bundle_digest`）；
    - 严格按顺序验证全部 8 项 `DQ-01`..`DQ-08` 检查条目（精确 4 键、非空 `domain` 与 `detail`、严格 `bool` `passed`）、`check_count`/`passed_count`/`failed_count` 精确整数一致（拒绝浮点/布尔）与 `all_checks_passed == (failed_count == 0)`；
    - 强制诚实边界：`prototype_only == true`、`formal_deployment_qualification_passed == false`、`public_activation_created == false`、`production_approved == false`、精确 8 键 `maturity` 与规范 SHA-256 `deployment_qualification_digest`；
    - 继承全命令防符号链接/防重复 JSON 键/深度上限/`SameFile`+`LimitReader`+`utf8.Valid` 解析器。
  - 在 `tools/witness_go/main_test.go` 新增第 12 个单元测试 `TestVerifyDeploymentQualificationPositiveAndNegative`，覆盖正向验真、摘要篡改、全部 4 项诚实标志篡改、`maturity` 篡改、检查顺序互换、数量缺失、计数不匹配、额外键与重复 JSON 键拒绝。
- 扩展跨语言集成测试 [tests/integration/test_go_witness_cross_language.py](../tests/integration/test_go_witness_cross_language.py)：
  - 实时运行 Python `run_deployment_qualification_verifier(REPO_ROOT)` 产出 `veronica-r36-deployment-qualification-v1` → 由零外部依赖 Go Witness 离线验真（`verified: true`, `witness_language: "go"`, `passed_count: 8`, `all_checks_passed: true`, `prototype_only: true`, `formal_deployment_qualification_passed: false`, `public_activation_created: false`, `production_approved: false`），并覆盖 1 字节篡改、重签诚实标志篡改、检查顺序篡改与重复 JSON 键拒绝，将跨语言覆盖提升至全 12 类制品。

## 2. Non-goals

- 不向 `tools/witness_go/go.mod` 或 `pyproject.toml` 引入任何第三方依赖（保持零 `require` 且无 `go.sum`）。
- 不修改 `spec/contract/source_inputs/`、`src/` 或 8 项 subject 诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT738 合入后的 `main` 基线（分支 `codex/ct739-go-witness-deployment-qualification`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/deployment_qualification_verifier.py`、`tools/witness_go/main.go`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT739_GO_WITNESS_DEPLOYMENT_QUALIFICATION.md`
  - `STATUS.md`
  - `tools/witness_go/main.go`
  - `tools/witness_go/main_test.go`
  - `tests/integration/test_go_witness_cross_language.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / r36 受治理部署资格验证套件与运维就绪闭环（CT738–CT740 第 2 片，非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`gofmt -l tools/witness_go/` 零差异、`go.mod` 零 `require` 且无 `go.sum`。
2. Go `1.26.10`：`go vet ./...` 零警告、`go test -count=1 -v ./...` 全部 **12/12 PASS**。
3. 裸双版 Python（`3.9.6` & `3.13.16`）与隔离 Option A2（`tools/runtime/.venv/bin/python`，`-B -W default`）执行 `tests.integration.test_go_witness_cross_language` 全绿零警告。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：Python/Go 规范校验不一致、任一负测漏拦截、`go vet`/`go test` 失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证实证**：
  - `git diff --check`、白名单核对、`gofmt -l tools/witness_go/` 零差异、`tools/witness_go/go.mod` 零外部 `require` 且无 `go.sum`。
  - Go `1.26.10`：`go vet ./...` 零警告、`go test -count=1 -v ./...` 全部 **12/12 PASS**（含 `TestVerifyDeploymentQualificationPositiveAndNegative` 覆盖 4 项诚实标志、`maturity`、检查顺序、计数、额外键、符号链接、重复键与 `--keyring`/`--expected-gate` 拒绝）。
  - 裸双版 Python（`3.9.6` & `3.13.16`）+ 隔离 Option A2（`tools/runtime/.venv/bin/python`，`-B -W default`）运行 `tests.integration.test_go_witness_cross_language` 全部 **2/2 OK** 零警告，覆盖全部 **12** 类制品的 Python→Go 跨语言验真（含 1 字节篡改、重签诚实标志篡改、检查顺序互换与重复 JSON 键拒绝）。
- **独立审查**：独立只读审查确认 Go ↔ Python 100% 规则一致，仅指出 2 项负测补全项（`P2-1` 跨语言检查顺序互换负测、`P3-1` Go CLI 符号链接与 `--expected-gate` 拒绝断言）；补全后复审确认 **`P1=0, P2=0, P3=0` APPROVED**，全仓零遗留 P3。
- **剩余风险与边界**：本切片交付第二语言 Go Witness 离线验真 `veronica-r36-deployment-qualification-v1` 能力，严守 `prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false`；后继由 CT740 归档部署资格运维手册、接入 CI/文档同步并完成 CT738–CT740 全仓总封板。
