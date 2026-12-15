# CT704 全 31 包同版本 C5/C6/C7、双版全量回归、Go Witness 与实机 A3 双容器（含 `/ready` 与 RBAC）收官总封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 自治队列 CT701–CT704 收官总封板（在 `verify_a3_container_stack()` 实机双容器探针纳入 CT703 `GET /ready` PostgreSQL `SELECT 1` 就绪校验，不改变 `veronica-ap00-a3-container-stack-v1` 契约结构，并执行全仓最高标准 6 维实证封板：31 包锁定工具链 C5/C6/C7 预检、双版 5 核心 + 全 21 套集成 + A2/A3 双锁 + 无 `.git` 复现、隔离 A2 实机 `uvicorn` 轮换与 RBAC、Go `1.26.10` Witness 跨语言验真、以及裸宿主机实跑 `verify-a3-container-stack` → Go Witness 离线验真；非正式 Gate 声明）
- **基线**：`7864bd14`（`main`，CT703 已合入，全仓零遗留 P3）
- **分支**：`codex/ct704-31pkg-21suite-a3-go-final-seal`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/container_verifier.py`
  - `tools/contract/requirements.lock`、`tools/runtime/requirements.a2.lock.json`、`tools/runtime/requirements.a3.lock.json`
  - `tools/witness_go/`

## Scope（修改白名单）

1. `plans/CT704_31PKG_21SUITE_A3_GO_FINAL_SEAL.md`（本切片计划）
2. `plans/README.md`（索引 CT704）
3. `src/veronica/container_verifier.py`（在 `verify_a3_container_stack()` 的 `probe1_code` 与 `SIGKILL` 冷启后 `probe2_code` 中纳入 `GET /ready` 返回 `200`、`status == 'ready'`、`agent_store_backend == 'postgres'`、`rbac_enabled is True`、`checks == {'data_dir': 'ok', 'postgres': 'ok'}` 实机校验，保持报告契约与 Go Witness 100% 兼容）
4. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT704）
5. `STATUS.md`（验收时更新顶表与收官封板状态）

## Non-goals

- 不修改 `veronica-ap00-a3-container-stack-v1` 报告字段、`pyproject.toml`（保持 `dependencies = []`）、`tools/witness_go/go.mod`、`.dockerignore` 或 `spec/contract/source_inputs/`。
- 不越权签发任何正式 Gate（`formal_contract_gate_passed = false`，`original_parents_open = 8600`，`r36_49_formal_status = 'not_executed'`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

1. `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
2. 核准锁定工具链 `tools/contract/.venv/bin/python -B -m veronica.cli verify-gate-preflight --max-workers 8`：全 **31/31** `r36_canonical` 包 `passed`（0 失败 / 0 阻塞），`manifest_digest = sha256:5f8fe471...` 零漂移。
3. Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版全量回归：
   - 5 套核心测试全绿；
   - 全 21 套集成测试全绿；
   - `verify-lock-baseline --require-artifacts --runtime-lock`（同时核验 A2 13 包锁与 A3 14 包锁）跨版本摘要逐字节一致；
   - `verify-reproducible` 跨版本摘要逐字节一致。
4. 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`test_a2_live_uvicorn_ed25519`（含 3 阶段零停机公钥轮换）+ `test_rbac_policy` 全绿。
5. 零外部依赖 Go `1.26.10` Witness：`go test -v -count=1 ./...` **6/6 PASS** + 双版 Python `test_go_witness_cross_language` **2/2 OK**。
6. 裸宿主机 Apple CPython `3.9.6` 实跑 `veronica verify-a3-container-stack`（含实时 `GET /ready` `SELECT 1` + Ed25519 + 只读 RBAC 职责分离与应急吊销 + `SIGKILL` 空目录冷启后 `/ready` 与审计一致）→ Go `1.26.10` Witness `verify-a3-container-stack` 离线验真 `verified: true`，且 Docker 零残留容器与网络。
7. 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 任一核心/集成/31 包预检/双锁/复现/Go Witness/A3 双容器测试失败，或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；仅修改白名单内的 `src/veronica/container_verifier.py` 与计划/状态索引文档，`veronica-ap00-a3-container-stack-v1` 报告契约、`pyproject.toml: dependencies = []`、Go Witness、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **6 维收官封板验证与独立审查结论**：
  1. `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  2. **31 包锁定工具链 C5/C6/C7 预检**（`tools/contract/.venv`）：**31/31 `passed`（1,355/1,355 全绿，0 失败 / 0 阻塞）**，`manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` 零漂移，`conformance_bundle_digest = sha256:17dcc85d...`。
  3. **Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版全量回归**：
     - 5 套核心测试：**19/19 OK**（双版全绿）；
     - 全 21 套 CI 集成测试：**89/89 OK**（5 项可选依赖跳过，双版全绿）+ 跨语言 Go Witness 测试 **2/2 OK**（双版全绿）；
     - `verify-lock-baseline --require-artifacts --runtime-lock`：A2 13 包锁（`runtime_lock_summary_digest = sha256:8e2bdcb9...`）与 A3 14 包锁（`runtime_lock_summary_digest = sha256:a411551e...`）均 `9/9` 制品校验通过且跨版本摘要逐字节一致（`lock_baseline_digest = sha256:b58dbb40...`）；
     - `verify-reproducible`：无 `.git` 隔离构建 `file_count = 475`，`source_tree_digest = sha256:07e5c598...`、`evidence_bundle_digest = sha256:9f5b303f...` 跨版本逐字节一致。
  4. **隔离 A2 环境**（`tools/runtime/.venv`）：`test_a2_live_uvicorn_ed25519`（含真实 `uvicorn` 3 阶段零停机公钥轮换）+ `test_rbac_policy` **8/8 OK（`3.831s`）**。
  5. **零外部依赖 Go `1.26.10` Witness**：`go test -v -count=1 ./...` **6/6 PASS（`0.114s`）**。
  6. **裸宿主机实机 A3 只读双容器 + Go Witness 跨语言验真**：Apple CPython `3.9.6` 运行 `veronica verify-a3-container-stack` 全绿（实证 `SIGKILL` 空目录冷启前后均通过 `GET /ready` `SELECT 1` + `agent_store_backend == 'postgres'` + `rbac_enabled is True`、Ed25519、只读 RBAC 职责分离与应急吊销、跨租户 `403`），`a3_container_stack_digest = sha256:c8d2bf4a...`，经独立 Go Witness 离线验真 `verified: true`，Docker 零残留容器与网络。
  7. **独立只读审查**：首审指出 1 项 P2（`probe2_code` `GET /ready` 遗漏 `agent_store_backend` 与 `rbac_enabled` 断言），已于同一分支补齐并重跑实机 A3 与双版复现；独立终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**（全仓零遗留 P3）。
- **剩余风险**：所有正式 Gate 诚实状态保持未执行（`formal_contract_gate_passed = false`，`application_dependency_lock_passed = false`，`platform_integration_gate_passed = false`，`deployment_qualified = false`，`production_approved = false`，`original_parents_open = 8600`，`r36_49_formal_status = 'not_executed'`），等待仓库所有者就正式 C7 `G1-A` / `G2-A` 签发路径或真实目标集群接入作出抉择。
