# CT683 方向 3 零 P3 封板：关闭 CT682 剩余 2 项 P3 与 Go Witness 运维手册同步

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 3（关闭 CT682 剩余 2 项低风险 P3，将 5 子命令零外部依赖 Go 第二语言 Witness 用法同步至 `docs/DEPLOYMENT_PROTOTYPE.md`，完成方向 1/2/3 全仓零 P3 封板；非正式 Gate 声明）
- **基线**：`3a6b70ad`（`main`，CT682 已合入）
- **分支**：`codex/ct683-direction3-go-witness-zero-p3-seal`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/CT682_GO_WITNESS_GATE_SUBMISSION_AND_HANDOFF.md`

## Scope（修改白名单）

1. `plans/CT683_DIRECTION3_GO_WITNESS_ZERO_P3_SEAL.md`（本切片计划）
2. `plans/README.md`（索引 CT683）
3. `tools/witness_go/main.go`（关闭 CT682 P3-2：包头注释补齐 `verify-gate-submission` 与 `verify-handoff-packet` 全部 5 个子命令）
4. `tools/witness_go/main_test.go`（关闭 CT682 P3-3：补齐 `validateEmbeddedA2Docker` 篡改与 checklist 附着标志失配单元测试）
5. `docs/DEPLOYMENT_PROTOTYPE.md`（新增第 9 节记录零外部依赖 Go 第二语言独立 Witness 5 子命令离线验真用法）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT683）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何 Go 或 Python 第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全绿。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language` 与 `verify-reproducible`（跨版本摘要逐字节一致）全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 Go 或双版 Python 测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - `cd tools/witness_go && mise exec go@1.26.10 -- go test -v -count=1 ./...` 全部 **5/5 PASS**，`tools/witness_go/go.mod` 零 `require`。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_go_witness_cross_language` 均为 **2/2 OK**，`verify-reproducible`（`file_count = 471`，`evidence_bundle_digest = sha256:9f5b303f...`）跨版本摘要逐字节一致。
  - 未参与修改的独立只读审查者（`CT683 Independent Reviewer`）审查精确候选 commit `c6a08762b7b64da87bcc22f19b6b380a7d2d2131`，确认 CT682 剩余 2 项 P3 全部闭环，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；方向 1（C7 & 依赖锁独立审签包）、方向 2（真实 DeepSeek/OpenAI 兼容 LLM + 受治理 Agent 全链路）与方向 3（零外部依赖 Go 第二语言独立 Kernel Witness）全部零 P3 封板。正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate` 与 `ProductionApproval` 仍保持诚实 `not_executed`。
