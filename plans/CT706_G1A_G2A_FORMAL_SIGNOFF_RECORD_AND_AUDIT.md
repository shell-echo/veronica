# CT706 G1-A（C7 `ContractArtifactGate`）+ G2-A（`ApplicationDependencyLockGate`）全 5 制品双语言复验与正式审签收口记录

- **状态**：`in_progress`
- **阶段**：阶段 D / G1-A + G2-A 正式审签执行包收口（经仓库所有者 2026-12-15 明确批复按 G1-A + G2-A 优先推进：在 `main = 80ed3949` 基线上实机重建并跨语言验证全部 5 份不可变审签制品——新加坡 Linux `arm64` 移交包、CT706 实机 A3 只读双容器报告、A2 10 键审签包、A2+A3 统一 11 键审签包与 C7 B1/B2/B3 闭合审计卷宗——更新正式审签记录与独立审签总清单，由独立只读审签者核验四大支柱与全部摘要；本切片严格遵守 `AGENTS.md`，不越权将代码内任何正式 Gate 布尔位改为 `True`）
- **基线**：`80ed3949`（`main`，CT705 已合入，全仓零遗留 P3）
- **分支**：`codex/ct706-g1a-g2a-formal-signoff-record-and-audit`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md`
  - `plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`

## Scope（修改白名单）

1. `plans/CT706_G1A_G2A_FORMAL_SIGNOFF_RECORD_AND_AUDIT.md`（本切片计划）
2. `plans/README.md`（索引 CT706）
3. `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`（刷新至 CT705 后基线的全 5 制品 Python `3.9.6`/`3.13.16` + Go `1.26.10` 双语言零漂移核验表、补齐方案 A3 14 包锁与 21 套 CI / RBAC / Ed25519 轮换 / `/ready` 支柱事实、记录 2026-12-15 仓库所有者 G1-A + G2-A 审签执行授权与独立审签人核验栏，严格保持所有正式 Gate 诚实未签发边界）
4. `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md`（同步补充方案 A3 14 包候选锁、11 键 A2+A3 审签提交包、`veronica verify-c7-blockers` 与独立 Go `1.26.10` Witness 7 子命令离线复验命令）
5. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT706）
6. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改任何源码、依赖锁、`tools/witness_go/`、`Dockerfile*`、`.dockerignore` 或 `spec/contract/source_inputs/`。
- 不越权修改 `src/veronica/__init__.py` 中任何正式 Gate 标志（`FORMAL_CONTRACT_GATE_PASSED`、`APPLICATION_DEPENDENCY_LOCK_PASSED`、`PLATFORM_INTEGRATION_GATE_PASSED`、`PRODUCTION_APPROVED` 保持 `False`，`original_parents_open = 8600`，`r36_49_formal_status = "not_executed"`）。

## 所有权边界

- 单一 writer 仅修改白名单内文档。

## 验证

- `git diff --check` 零错误。
- 在当前 `main`（`80ed3949`）实机跑通：
  1. 裸宿主机 Apple `3.9.6` `veronica verify-a3-container-stack` 产出实时 A3 双容器报告（`sha256:c8d2bf4a...`）；
  2. Python `3.9.6` 与 `3.13.16` 逐字节一致产出 A2 10 键审签包（`sha256:c2ae9448...` 零漂移）、A2+A3 11 键审签包（`sha256:20427656...`）与 C7 B1/B2/B3 闭合卷宗（`sha256:ee93adfb...` 零漂移，`all_three_blockers_ready_for_signoff: true`）；
  3. 全部 5 份制品经 Python `3.9.6` / `3.13.16` 与独立零外部依赖 Go `1.26.10` Witness 全量离线复验 `verified: true`。
- 核对修改文档内全部相对路径链接有效、所有 SHA-256 摘要与实测一致、无越权成熟度声明。
- 未参与修改的独立只读审签者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若任一制品在 Python 3.9.6 / 3.13.16 / Go 1.26.10 间出现摘要漂移、链接失效、越权成熟度声明或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 待执行与独立审查后如实记录。
