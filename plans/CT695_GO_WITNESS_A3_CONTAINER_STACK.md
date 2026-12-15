# CT695 零外部依赖 Go `1.26.10` Witness 扩展覆盖方案 A3 双容器防篡改报告（`verify-a3-container-stack`）

- **状态**：`in_progress`
- **阶段**：阶段 AP00 / 方向 3 & 方案 A3 跨语言验真（扩展零外部依赖纯 Go 标准库 `tools/witness_go/` 新增第 6 个子命令 `verify-a3-container-stack`，离线 fail-closed 验真 Python 产出的 `veronica-ap00-a3-container-stack-v1` 报告，补齐 Go 单测与双语言跨语言集成测试，并同步运维手册；非正式 Gate 声明）
- **基线**：`6cbee96b`（`main`，CT694 已合入，全仓零遗留 P3）
- **分支**：`codex/ct695-go-witness-a3-container-stack`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `tools/witness_go/main.go`、`tools/witness_go/main_test.go`
  - `src/veronica/container_verifier.py`、`tests/integration/test_go_witness_cross_language.py`

## Scope（修改白名单）

1. `plans/CT695_GO_WITNESS_A3_CONTAINER_STACK.md`（本切片计划）
2. `plans/README.md`（索引 CT695）
3. `tools/witness_go/main.go`（新增 `formatA3ContainerStack = "veronica-ap00-a3-container-stack-v1"` 与 `verify-a3-container-stack` 子命令，支持 `contracts_only` 与 `live_a3_container_stack` 双模式精确键集、全布尔安全与 `SIGKILL` 恢复位、5 项 `contract_digests`、7 项诚实 `maturity` 与 `a3_container_stack_digest` 逐字节复算，保持 `go.mod` 零 `require`）
4. `tools/witness_go/main_test.go`（新增 `TestVerifyA3ContainerStackPositiveAndNegative`，覆盖双模式正向及篡改 digest / `maturity` / `sigkill_cold_recovery_verified` / 额外键 / 非法 `lock_package_count` 拦截）
5. `tests/integration/test_go_witness_cross_language.py`（补齐 Python `validate_a3_container_contracts` → Go Witness 跨语言正向验真与篡改拦截测试）
6. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 9 节，同步 Go Witness 全部 6 类子命令）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT695）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何 Go 第三方依赖（`tools/witness_go/go.mod` 保持零 `require`）。
- 不修改 `pyproject.toml`、`src/veronica/`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`tools/witness_go/go.mod` 零 `require`。
- Go `1.26.10`：`go test -v ./...` 全部通过（6/6 PASS）。
- 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：`tests.integration.test_go_witness_cross_language` 全部通过（2/2 OK）。
- 实机端到端：裸宿主机 Python 运行 `veronica verify-a3-container-stack --output /tmp/...` 产出实时 `live_a3_container_stack` 报告，由独立 Go Witness `verify-a3-container-stack` 离线跨语言验真返回 `verified: true`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 Go 单测、双版跨语言测试或实机双容器报告跨语言验真失败，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 待执行与独立审查后如实记录。
