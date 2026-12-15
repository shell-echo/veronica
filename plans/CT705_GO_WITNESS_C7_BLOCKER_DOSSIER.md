# CT705 零外部依赖 Go `1.26.10` Witness 扩展第 7 子命令 `verify-c7-blockers`（B1/B2/B3 闭合审计卷宗跨语言验真）

- **状态**：`accepted`
- **阶段**：阶段 D / G1-A + G2-A 正式审签前跨语言完备性补齐（扩展零外部依赖 `tools/witness_go/` 新增第 7 子命令 `verify-c7-blockers` 离线 fail-closed 验真 `veronica-c7-blocker-closure-dossier-v1`，使 C7 & 依赖锁全部 4 类正式审签制品均具备 Python + Go 双语言独立离线验真；非正式 Gate 声明）
- **基线**：`17dc4c55`（`main`，CT704 已合入，全仓零遗留 P3）
- **分支**：`codex/ct705-go-witness-c7-blocker-dossier`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/c7_blocker_verifier.py`
  - `tools/witness_go/main.go`、`tools/witness_go/main_test.go`、`tools/witness_go/go.mod`
  - `tests/integration/test_go_witness_cross_language.py`

## Scope（修改白名单）

1. `plans/CT705_GO_WITNESS_C7_BLOCKER_DOSSIER.md`（本切片计划）
2. `plans/README.md`（索引 CT705）
3. `tools/witness_go/main.go`（新增第 7 子命令 `verify-c7-blockers` 与 `verifyC7BlockerClosureDossier`，严格校验 11 键顶层体、B1/B2/B3 嵌套精确键集与不变量、8 键诚实 `maturity` 及规范 SHA-256 `c7_blocker_dossier_digest`，保持 `go.mod` 零外部 `require`）
4. `tools/witness_go/main_test.go`（新增 `TestVerifyC7BlockerClosureDossierPositiveAndNegative` 覆盖外挂/未外挂正向与篡改/缺键/伪造成熟度/B3 状态冲突等负向用例）
5. `tests/integration/test_go_witness_cross_language.py`（纳入 `verify-c7-blockers` 跨语言正向与篡改拒绝用例）
6. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 9 节同步 Go Witness 全部 7 类契约与 CLI 示例）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT705）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `tools/witness_go/go.mod` 引入任何 `require`，不修改 `pyproject.toml: dependencies = []`。
- 不改变任何正式 Gate 诚实状态（`formal_contract_gate_passed = false`，`original_parents_open = 8600`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`tools/witness_go/go.mod` 零 `require`。
- `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全部 **7/7 PASS**。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests/integration/test_go_witness_cross_language.py` 与 `tests/integration/test_c7_blocker_verifier.py` 全绿。
- 使用独立 Go Witness 二进制实机离线验真既有新加坡 Linux `arm64` `veronica_c7_blocker_closure_dossier.json` 返回 `verified: true`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 Go Witness 校验规则与 `src/veronica/c7_blocker_verifier.py` 存在语义漂移，或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；仅修改白名单内 Go Witness 源码/单测、跨语言测试、文档与索引，`tools/witness_go/go.mod`（零 `require`）、`pyproject.toml: dependencies = []`、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **验证与审查结论**：
  - `git diff --check` 零错误，`go vet ./...` 零警告。
  - 零外部依赖 Go `1.26.10` Witness：`go test -v -count=1 ./...` **7/7 PASS（`0.104s`）**。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_go_witness_cross_language` + `test_c7_blocker_verifier` **4/4 OK**。
  - 使用独立 Go Witness 二进制实机离线验真新加坡 Linux `arm64` `veronica_c7_blocker_closure_dossier.json` 返回 `verified: true`（`c7_blocker_dossier_digest = sha256:ee93adfb...`，`all_three_blockers_ready_for_signoff: true`）。
  - 未参与修改的独立只读审查者首审给出 `P1=0 / P2=0 / P3=2`（Go 负测补齐缺键/多键与伪造成熟度标志 + 文档第 9 节标题补充 `/ CT705`），已于同一分支闭环，终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**（全仓零遗留 P3）。
- **剩余风险**：本切片仅补齐跨语言离线验真能力，不改变任何正式 Gate 诚实状态（`formal_contract_gate_passed = false`，`original_parents_open = 8600`）。
