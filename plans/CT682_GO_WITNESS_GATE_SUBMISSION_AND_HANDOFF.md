# CT682 方向 3 第二片：Go 第二语言独立 Witness 扩展覆盖 C7 审签提交包与三报告移交包（跨 OS + 跨语言复验新加坡 Linux `arm64` 实机证据）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 3（将零外部依赖 Go Witness 扩展至 C7 & `ApplicationDependencyLockGate` 独立审签提交包 `veronica-c7-and-lock-gate-submission-v1` 与三报告移交包 `veronica-handoff-packet-v1`，并实机跨语言复验新加坡 Linux `arm64` 实机审签包；非正式 Gate 声明）
- **基线**：`e292a009`（`main`，CT681 已合入，全仓零遗留 P3）
- **分支**：`codex/ct682-go-witness-gate-submission-and-handoff`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/gate_submission_bundle.py`
  - `src/veronica/handoff_packet.py`
  - `tools/witness_go/main.go`

## Scope（修改白名单）

1. `plans/CT682_GO_WITNESS_GATE_SUBMISSION_AND_HANDOFF.md`（本切片计划）
2. `plans/README.md`（索引 CT682）
3. `tools/witness_go/main.go`（新增 `verify-gate-submission` 与 `verify-handoff-packet` 子命令，完整对齐 Python `verify_gate_submission_bundle` 与 `verify_handoff_packet` 的全部键集、阻断列表、内嵌 `a2_docker_report_digest` 复算、诚实成熟度与规范 SHA256 验真，保持零外部依赖）
4. `tools/witness_go/main_test.go`（补充 `verify-gate-submission` 与 `verify-handoff-packet` 正负向 Go 单元测试）
5. `tests/integration/test_go_witness_cross_language.py`（新增 Python 真实构建 `build_gate_submission_bundle` 与 `build_handoff_packet` → Go Witness 跨语言逐字节验真与篡改拒收集成测试）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT682）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何 Go 第三方模块或 Python 第三方运行时依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全绿。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language` 全绿。
- 使用编译后的独立 Go Witness 二进制离线实跑复验新加坡 Linux `arm64` 实机 `handoff_packet.json` 与 `veronica_c7_and_lock_gate_submission.json` 全部通过（跨 OS + 跨语言逐字节摘要一致）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若 Go 与 Python 摘要出现任何字节偏差、或篡改未被拦截、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全部 **5/5 PASS（`0.41s`）**，`tools/witness_go/go.mod` 保持零 `require` 外部依赖。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language` 均为 **2/2 OK**（覆盖全 5 类防篡改契约正负向跨语言验真）。
  - 独立 Go 二进制实机跨 OS + 跨语言离线复验新加坡 Linux `arm64` 实机 `handoff_packet.json`（`sha256:21e28b5e...`）与 `veronica_c7_and_lock_gate_submission.json`（`sha256:c2ae9448...`）全部 `verified: true`。
  - 未参与修改的独立只读审查者（`CT682 Independent Reviewer`）审查精确候选 commit `7b75d9e68debbf494b923f5b7dcd3bb815572cb5`，结论 **APPROVE（`P1=0, P2=0, P3=3`）**。
- **偏差与剩余低风险 P3**：
  - P3-1（计划中移交包格式名措辞 `veronica-ap00-handoff-packet-v1` -> `veronica-handoff-packet-v1`）已于本验收文档同步修正。
  - P3-2（`tools/witness_go/main.go` 顶部注释补齐 2 个新子命令）与 P3-3（`main_test.go` 补齐 `validateEmbeddedA2Docker` 篡改与 checklist 附着标志失配单测）转入 **CT683** 方向 3 零 P3 封板切片统一闭环。
- **成熟度诚实边界**：本切片仅交付 AP00 跨语言离线验真 Witness，不构成正式 Gate 签发或 `ProductionApproval`。
