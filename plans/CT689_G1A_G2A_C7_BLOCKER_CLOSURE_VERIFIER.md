# CT689 登记 G1-A + G2-A 推进顺序与 C7 三项显式阻断机器核验器（`veronica verify-c7-blockers`）

- **状态**：`accepted`
- **阶段**：阶段 D / C7 正式审签前置收口（按仓库所有者授权选定 `G1-A + G2-A` 合理推进顺序：登记方案 A2 三平台候选锁技术核准并严守 `Blueprint -> Contract -> Application` 顺序，新增纯 stdlib `src/veronica/c7_blocker_verifier.py` 与 `veronica verify-c7-blockers` CLI 对 B1 8,600 原父、B2 49 项 r36 新要求与 B3 目标环境实机证据进行机器可复验闭合度审计并输出防篡改审签卷宗；不越权签发任何正式 Gate）
- **基线**：`b40d4fef`（`main`，CT688 已合入，全仓零遗留 P3）
- **分支**：`codex/ct689-g1a-g2a-c7-blocker-closure-verifier`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/traceability/r36_parent_disposition_inventory.csv`
  - `plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md`

## Scope（修改白名单）

1. `plans/CT689_G1A_G2A_C7_BLOCKER_CLOSURE_VERIFIER.md`（本切片计划）
2. `plans/README.md`（索引 CT689）
3. `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`（登记所有者授权的 `G1-A + G2-A` 顺序批示，明确保持全部正式 Gate 为 `not_executed` 直至独立 Gate 权威签发）
4. `src/veronica/c7_blocker_verifier.py`（新增纯 stdlib C7 三项显式阻断机器核验器 `collect_c7_blocker_closure_dossier` 与 `verify_c7_blocker_closure_dossier`：fail-closed 核验 B1 `r36_parent_disposition_inventory.csv` 精确 8,600 唯一原父、B2 `R36_49_REQUIREMENTS_COVERAGE_MAP.md` 精确 49 项要求与 97 处真实路径、B3 可选外部 `handoff_packet` 与 C5 `manifest_digest` 一致性，生成防篡改 `c7_blocker_dossier_digest`）
5. `src/veronica/cli.py`（新增 `veronica verify-c7-blockers` CLI，支持 `--handoff-packet`、`--output` 与互斥 `--verify-file`）
6. `tests/integration/test_c7_blocker_verifier.py`（新增双版 Python 集成测试，接入 `.github/workflows/veronica-ci.yml` 第 19 套集成测试）
7. `.github/workflows/veronica-ci.yml`（纳入 `tests.integration.test_c7_blocker_verifier`）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT689）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不将 `formal_contract_gate_passed`、`contract_issued`、`application_dependency_lock_passed` 或 `production_approved` 改为 `True`。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_c7_blocker_verifier` 全绿，且实机运行 `veronica verify-c7-blockers --handoff-packet <新加坡 arm64 handoff_packet.json>` 跨版本摘要逐字节一致并通过 `--verify-file` 离线验真。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 B1/B2/B3 任一项存在未解释计数漂移或越权 Gate 声明，或双版测试失败，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_c7_blocker_verifier` 均为 **2/2 OK**（已接入双版 CI 第 19 套集成测试）。
  - 实机绑定新加坡 Linux `arm64` `handoff_packet.json` 执行 `veronica verify-c7-blockers` 双版输出逐字节一致（`c7_blocker_dossier_digest = sha256:ee93adfb...`、`target_env_evidence_attached = true`、`all_three_blockers_ready_for_signoff = true`）并通过 `--verify-file` 离线验真。
  - 未参与修改的独立只读审查者（`CT689 Independent Reviewer`）首审指出 1 P2 + 2 P3（嵌套键集/`type is int`/`target_environment_scope`/B3 未附着 `ready` 校验、B1 逐行与去重校验、B3 `target_env_evidence_attached` 显式绑定）；全部修复并补齐重算哈希负向单测提交至精确候选 commit `d11aef8cc1baebc364072cf32551c089791158cc` 后终审 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；所有正式 Gate 标志仍保持诚实 `False` / `not_executed`，待独立 Gate 权威按 `G1-A + G2-A` 卷宗正式签发。
