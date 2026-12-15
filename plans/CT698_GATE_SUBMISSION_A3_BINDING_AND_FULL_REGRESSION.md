# CT698 `build-gate-submission` 可选绑定 A3 双容器实机证据、Go Witness 对齐与全仓零 P3 总封板复验

- **状态**：`accepted`
- **阶段**：阶段 D / AP00 方案 A3 & 总封板（扩展 `build-gate-submission` 与 Go `1.26.10` Witness 向后兼容支持可选绑定 `veronica-ap00-a3-container-stack-v1` 实机双容器报告，保持不传时 100% 逐字节兼容既有 10 键审签包与新加坡 Linux `arm64` 实机审签包，并完成全仓双版总封板回归；非正式 Gate 声明）
- **基线**：`9dbcf7f6`（`main`，CT697 已合入，全仓零遗留 P3）
- **分支**：`codex/ct698-gate-submission-a3-binding-and-full-regression`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/gate_submission_bundle.py`、`src/veronica/cli.py`
  - `tools/witness_go/main.go`、`tools/witness_go/main_test.go`

## Scope（修改白名单）

1. `plans/CT698_GATE_SUBMISSION_A3_BINDING_AND_FULL_REGRESSION.md`（本切片计划）
2. `plans/README.md`（索引 CT698）
3. `src/veronica/gate_submission_bundle.py`（新增可选 `a3_container_report: Optional[dict] = None` 与 fail-closed `_validate_a3_container_report`：未传入时输出 100% 原 10 键体零改动；传入时强校验 `live_a3_container_stack` 全字段与摘要并绑定 `external_a3_container_evidence` 及 `signoff_checklist['application_dependency_lock_gate']['external_a3_container_attached'] = True`，同步在 `verify_gate_submission_bundle` 强校验两者一致性与内嵌 A3 报告防篡改）
4. `src/veronica/cli.py`（为 `build-gate-submission` 新增 `--a3-container-report` 可选参数与 `--verify-file` 互斥校验）
5. `tools/witness_go/main.go` 与 `tools/witness_go/main_test.go`（`verifyGateSubmissionBundle` 向后兼容支持 10 键无 A3 与 11 键含 `external_a3_container_evidence` 两种形态，调用 `verifyA3ContainerStackReport` 强校验内嵌 A3 报告与 checklist 附着位一致性，补齐正负向 Go 单测）
6. `tests/integration/test_gate_submission_bundle.py` 与 `tests/integration/test_go_witness_cross_language.py`（补齐 A3 证据绑定正负向单测与 Python→Go 跨语言验真）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT698）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 或 `tools/witness_go/go.mod` 引入任何第三方依赖。
- 不破坏既有 10 键审签提交包格式（新加坡 Linux `arm64` 实机提交包必须保持 Python + Go 双语言零漂移 `verified: true`）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 全仓双版总封板回归（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
  - 全 5 套核心测试 **19/19 OK**；
  - 全 20 套集成测试全绿；
  - `veronica verify-reproducible` 跨版本摘要逐字节一致；
  - `veronica verify-lock-baseline --require-artifacts --runtime-lock` 同时通过 A2 与 A3 双锁且跨版本摘要逐字节一致；
  - 隔离 A2 `tools/runtime/.venv` `test_a2_live_uvicorn_ed25519` 全绿；
  - Go `1.26.10` Witness `go test -v -count=1 ./...` 全绿 + 双版 `test_go_witness_cross_language` 全绿；
  - 实机端到端：`veronica verify-a3-container-stack` → `veronica build-gate-submission --runtime-lock tools/runtime/requirements.a3.lock.json --a3-container-report ...` → Python + Go 双语言离线验真 `verified: true`；
  - 零漂移复验既有新加坡 Linux `arm64` 审签提交包（Python + Go 均 `verified: true`）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若破坏既有 10 键新加坡 `arm64` 审签包兼容、任一全量回归失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审发现 1 项 P3（`adl_a3_ok` 前置守卫 `type(adl) is dict` 防畸形 JSON 抛 `AttributeError`/`TypeError`），已当场修复并补齐 `--a3-container-report` 互斥测试，独立终审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成全仓总封板验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`，`tools/witness_go/go.mod` 零 `require`。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
    - 5 套核心：**19/19 OK**；
    - 全 20 套集成：**86/86 OK**（裸环境 5 项可选依赖跳过）；
    - `veronica verify-lock-baseline --require-artifacts --runtime-lock`：A2（`sha256:8e2bdcb9...`）与 A3（`sha256:a411551e...`）双锁跨版本摘要逐字节一致；
    - `veronica verify-reproducible`：`file_count = 474`、`source_tree_digest = sha256:49f80740...`、`evidence_bundle_digest = sha256:9f5b303f...` 跨版本逐字节一致；
    - 隔离 A2 `tools/runtime/.venv`：`test_a2_live_uvicorn_ed25519` **5/5 OK（`1.071s`）**；
    - Go `1.26.10` Witness：`go test -v -count=1 ./...` **6/6 PASS** + 双版 `test_go_witness_cross_language` **2/2 OK**。
  - 实机端到端：`veronica verify-a3-container-stack` → `veronica build-gate-submission --runtime-lock tools/runtime/requirements.a3.lock.json --a3-container-report ...` → Python + Go 双语言离线验真均通过（`verified: true`、`external_a3_container_attached: true`、`submission_bundle_digest = sha256:b6987ccc...`）。
  - 向后兼容零漂移复验：既有新加坡 Linux `arm64` 10 键审签提交包（`sha256:c2ae9448...`）在 Python + Go 双语言离线验真中均保持 `verified: true`。
- 剩余风险：
  - 本切片为审签提交包能力扩展与全仓工程级回归封板，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
