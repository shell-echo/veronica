# CT696 GitHub Actions 新增 `a3-container-stack` 实机双容器 + Go Witness 跨语言 CI 流水线

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 & CI 自动化（在 `.github/workflows/veronica-ci.yml` 新增独立 `a3-container-stack` job，每次 `push`/`PR` 自动实跑 `veronica verify-a3-container-stack` 并由零外部依赖 Go Witness 离线跨语言验真报告，补齐 CI 契约测试并同步文档；非正式 Gate 声明）
- **基线**：`3e6ee6f9`（`main`，CT695 已合入，全仓零遗留 P3）
- **分支**：`codex/ct696-ci-a3-container-stack-and-go-witness`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `.github/workflows/veronica-ci.yml`
  - `src/veronica/container_verifier.py`、`tools/witness_go/main.go`、`docs/DEPLOYMENT_PROTOTYPE.md`

## Scope（修改白名单）

1. `plans/CT696_CI_A3_CONTAINER_STACK_AND_GO_WITNESS.md`（本切片计划）
2. `plans/README.md`（索引 CT696）
3. `.github/workflows/veronica-ci.yml`（新增 `a3-container-stack` job：在 `ubuntu-latest` 执行 `veronica verify-a3-container-stack --output "${RUNNER_TEMP}/veronica-a3-container-stack-report.json"`，随后调用零外部依赖 `tools/witness_go` `go run . verify-a3-container-stack` 离线跨语言验真）
4. `tests/integration/test_container_verifier.py`（补齐 `.github/workflows/veronica-ci.yml` `a3-container-stack` job 契约断言）
5. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 7 节，完整同步全部 4 个 GitHub Actions job：`verify`、`container-stack`、`go-witness`、`a3-container-stack`）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT696）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖。
- 不修改 `src/veronica/`、`tools/witness_go/`、`Dockerfile*`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_container_verifier` 与 `tests.integration.test_go_witness_cross_language` 全绿。
- Go `1.26.10` `go test -v ./...` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 CI YAML 语法或缩进异常、双版测试失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，YAML 语法与结构校验通过（4 个 job：`verify`、`container-stack`、`go-witness`、`a3-container-stack`，保持 `contents: read` 最小权限与零 `pip install`）。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：`tests.integration.test_container_verifier` + `tests.integration.test_go_witness_cross_language` **6/6 OK**；Go `1.26.10` `go test -v -count=1 ./...` **6/6 PASS**。
- 剩余风险：
  - GitHub Actions 远端实跑随推送至 `origin/main` 后自动触发，CI 绿灯属于工程级持续验证，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
