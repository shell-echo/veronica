# CT710 多副本 A3 与 Kubernetes 契约接入 GitHub Actions CI 及全仓双版总封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / `PlatformIntegrationGate` 多主机与 K8s 就绪队列（CT707–CT710）收官总封板（将 `veronica verify-k8s-contracts` 与 `veronica verify-a3-multi-replica` 接入 `.github/workflows/veronica-ci.yml` 双版与实机 Docker 流水线，补齐 CI 契约测试与文档第 7 节，并执行全仓双版 5 核心 + 全 21 套集成 + 跨语言 Go Witness + 隔离 A2 + 无 `.git` 复现 + 裸宿主机实机双副本 A3 总封板复验；非正式 Gate 声明）
- **基线**：`24bf2961`（`main`，CT709 已合入，全仓零遗留 P3）
- **分支**：`codex/ct710-multi-replica-k8s-final-seal`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `.github/workflows/veronica-ci.yml`
  - `tests/integration/test_container_verifier.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## Scope（修改白名单）

1. `plans/CT710_MULTI_REPLICA_K8S_CI_AND_FINAL_SEAL.md`（本切片计划）
2. `plans/README.md`（索引 CT710）
3. `.github/workflows/veronica-ci.yml`（在 `verify` 双版矩阵新增 `verify-k8s-contracts` 与 `verify-a3-multi-replica --contracts-only`，在 `a3-container-stack` 实机 job 新增 `verify-a3-multi-replica` 双副本实跑）
4. `tests/integration/test_container_verifier.py`（补齐 CI 断言校验 `verify-k8s-contracts`、`verify-a3-multi-replica --contracts-only` 与实机 `verify-a3-multi-replica`）
5. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 7 节准确同步 21 套集成、K8s 契约与双副本 A3 CI 流水线）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT710）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改任何业务源码、`pyproject.toml`（保持 `dependencies = []`）、`tools/witness_go/go.mod`、`.dockerignore` 或 `spec/contract/source_inputs/`。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

1. `git diff --check` 零错误，`.github/workflows/veronica-ci.yml` 与 `deploy/k8s/*.yaml` YAML 语法全部合法。
2. Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版全量回归：
   - 5 套核心测试全绿（**19/19 OK**）；
   - 全 21 套 CI 集成测试全绿 + 跨语言 Go Witness 测试（**2/2 OK**）；
   - `verify-lock-baseline --require-artifacts --runtime-lock`（A2 13 包锁与 A3 14 包锁）跨版本同摘要；
   - `verify-k8s-contracts` 与 `verify-a3-multi-replica --contracts-only` 跨版本逐字节同摘要；
   - `verify-reproducible` 无 `.git` 隔离构建跨版本同摘要。
3. 隔离 A2 环境（`tools/runtime/.venv`）：`test_a2_live_uvicorn_ed25519` + `test_rbac_policy` 全绿（**8/8 OK**）。
4. 零外部依赖 Go `1.26.10` Witness：`go test -v -count=1 ./...` **7/7 PASS**。
5. 裸宿主机 Apple `3.9.6` 实跑 `veronica verify-a3-multi-replica` 全绿（2 副本只读容器 + `postgres:16-alpine` 并发预算竞态 `1x200 + 1x403`、跨副本吊销、`SIGKILL` 切换，Docker 零残留）。
6. 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 任一测试/复现/双副本实机/YAML 检查失败或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；仅修改白名单内 5 个 CI/测试/文档与计划索引文件，零业务源码、零依赖锁、`pyproject.toml: dependencies = []`、Go Witness、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **全仓收官总封板验证与独立审查结论**：
  1. `git diff --check` 零错误，`.github/workflows/veronica-ci.yml` 与全部 5 份 `deploy/k8s/*.yaml` YAML 语法校验通过。
  2. **Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版全量回归**：
     - 5 套核心测试：**19/19 OK**（双版全绿）；
     - 全 21 套 CI 集成测试：**92/92 OK**（6 项可选依赖跳过，双版全绿）+ Go Witness 跨语言测试 **2/2 OK**（双版全绿）；
     - `verify-lock-baseline --require-artifacts --runtime-lock`：A2 13 包锁（`sha256:8e2bdcb9...`）与 A3 14 包锁（`sha256:a411551e...`）均 `9/9` 制品验真通过且跨版本同摘要（`lock_baseline_digest = sha256:b58dbb40...`）；
     - `verify-k8s-contracts`（`sha256:8b3edd69...`）与 `verify-a3-multi-replica --contracts-only`（`sha256:1c679783...`）跨版本逐字节同摘要；
     - `verify-reproducible`：无 `.git` 隔离构建 `file_count = 475`，`source_tree_digest = sha256:84d06c11...`、`evidence_bundle_digest = sha256:9f5b303f...` 跨版本逐字节一致。
  3. **隔离 A2 环境**（`tools/runtime/.venv`）：`test_a2_live_uvicorn_ed25519` + `test_rbac_policy` **8/8 OK（`2.427s`）**。
  4. **零外部依赖 Go `1.26.10` Witness**：`go test -v -count=1 ./...` **7/7 PASS（`0.106s`）**。
  5. **裸宿主机 Apple `3.9.6` 实机双副本 A3**：`veronica verify-a3-multi-replica` 全绿（`a3_multi_replica_digest = sha256:545827af...`，2 个只读 `Dockerfile.a3` 副本 + 共享 `postgres:16-alpine` 并发预算 `1x200 + 1x403`、跨副本应急吊销、`SIGKILL` 零停机切换，Docker 零残留）。
  6. **独立只读审查**：首审指出 1 项 P2（`test_container_verifier.py` 需按 job 分区校验 `verify` 与 `a3-container-stack` 避免子串同义重复），已于同一分支闭环；终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**（全仓零遗留 P3）。
- **剩余风险**：严格遵守 `AGENTS.md`，全部正式 Gate 诚实标志保持未翻绿（`formal_contract_gate_passed = false`，`application_dependency_lock_passed = false`，`platform_integration_gate_passed = false`，`deployment_qualified = false`，`production_approved = false`，`original_parents_open = 8600`，`r36_49_formal_status = "not_executed"`），等待外部独立 Gate 签发或接入您指定的真实多主机生产集群推进 `PlatformIntegrationGate`。
