# CT681 方向 3 首个切片：零外部依赖 Go 第二语言独立 Kernel Witness（跨语言审计契约复算与双语言 CI）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 3（跨语言契约可移植性验证：使用纯 Go 标准库实现独立第二语言 Witness，消费 Python 运行时生成的真实防篡改审计快照并逐字节独立复算规范摘要与诚实成熟度不变量，接入 GitHub Actions CI；非正式 Gate 声明）
- **基线**：`719eec93`（`main`，CT680 已合入，全仓零遗留 P3）
- **分支**：`codex/ct681-go-second-language-kernel-witness`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/governed_agent_runner.py`
  - `src/veronica/tenant_runtime.py`

## Scope（修改白名单）

1. `plans/CT681_GO_SECOND_LANGUAGE_KERNEL_WITNESS.md`（本切片计划）
2. `plans/README.md`（索引 CT681）
3. `tools/witness_go/go.mod`（纯 Go 标准库模块，零外部依赖）
4. `tools/witness_go/main.go`（独立第二语言 Kernel Witness CLI：实现与 Python `json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=False)` 逐字节对齐的规范 JSON 序列化器与 SHA256 摘要器，fail-closed 离线验真 `veronica-governed-agent-audit-snapshot-v1`、`veronica-ap00-module-audit-snapshot-v1`、`veronica-ap00-workorder-audit-snapshot-v1`，含防符号链接与诚实成熟度强制检查）
5. `tools/witness_go/main_test.go`（纯 Go 单元测试：规范 JSON / Unicode / HTML 字符不转义对齐、正向与篡改/成熟度造假/符号链接负向断言）
6. `tests/integration/test_go_witness_cross_language.py`（跨语言集成测试：Python `MultiTenantPlatformRuntime` 真实生成三类审计快照，调用独立 Go Witness 逐字节验真，并验证篡改任意字段后 Go Witness fail-closed 拒收；无 Go 工具链时自动跳过，有 Go 时强制实跑）
7. `.github/workflows/veronica-ci.yml`（新增 `go-witness` CI job 运行 `go test ./...` 与 Python→Go 跨语言集成测试）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT681）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何 Go 第三方模块或 Python 第三方运行时依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- `cd tools/witness_go && mise exec go@1.26.10 -- go test -v ./...` 全绿。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language`（通过 `mise exec go@1.26.10` 实跑跨语言验真）全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若 Python 与 Go 规范摘要出现任何字节偏差、或篡改未被 Go Witness 拦截、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全部 **4/4 PASS（`0.41s`）**，`tools/witness_go/go.mod` 零 `require` 外部依赖。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language` 均为 **2/2 OK**，实证 Python 真实产出工单 17 库 / 模块 B08 / Agent 3 库三类防篡改审计快照由独立 Go Witness 逐字节复算验真通过，且结构合法篡改触发精确 `*-digest-tampered` 拒收。
  - `.github/workflows/veronica-ci.yml` 新增 `go-witness` job。
  - 未参与修改的独立只读审查者（`CT681 Independent Reviewer`）首审指出 3 P2 + 2 P3（17 库精确名集合、`pointer_index_sha256` 键存在性、Agent `maturity` 精确 8 键、显式 UTF-8 转义表与单测覆盖）；全部修复提交至精确候选 commit `b7021a0171f31564a8c2529285e43ead6d3abaf1` 后终审 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；正式 Gate 仍保持诚实 `not_executed`。
