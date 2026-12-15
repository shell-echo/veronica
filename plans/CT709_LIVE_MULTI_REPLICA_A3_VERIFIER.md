# CT709 真实双副本只读 `Dockerfile.a3` + 共享 `postgres:16-alpine` 一键验真 CLI（`veronica verify-a3-multi-replica`）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / `PlatformIntegrationGate` 多副本实机验证（新增零宿主机第三方依赖的 `verify_a3_multi_replica_stack` 与 `veronica verify-a3-multi-replica` CLI，在隔离网络内同时拉起 **2 个只读非 root `Dockerfile.a3` 副本（`replica-a` + `replica-b`）** 共享单个 `postgres:16-alpine`，实机闭环验证双副本 `GET /ready`、跨副本并发屏障预算竞态严格 `1x200 + 1x403` 防超支、跨副本即时应急吊销、双副本逐字节同摘要审计快照、以及 `SIGKILL replica-a` 后 `replica-b` 零停机存活与审计一致；非正式 Gate 声明）
- **基线**：`e7c6dd9b`（`main`，CT708 已合入，全仓零遗留 P3）
- **分支**：`codex/ct709-live-multi-replica-a3-verifier`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/container_verifier.py`、`src/veronica/cli.py`
  - `Dockerfile.a3`、`deploy/k8s/`

## Scope（修改白名单）

1. `plans/CT709_LIVE_MULTI_REPLICA_A3_VERIFIER.md`（本切片计划）
2. `plans/README.md`（索引 CT709）
3. `src/veronica/container_verifier.py`（新增 `A3_MULTI_REPLICA_FORMAT = 'veronica-ap00-a3-multi-replica-v1'` 与 `verify_a3_multi_replica_stack`，支持 `--contracts-only`、`--no-build` 缺 `--image-tag` 快速失败、所有密钥经 `env_extra` 传递及 `finally` 零残留清理）
4. `src/veronica/cli.py`（新增 `veronica verify-a3-multi-replica` 子命令）
5. `tests/integration/test_container_verifier.py`（补齐 `verify-a3-multi-replica --contracts-only` 双版确定性摘要、CLI `--output` 及 `--no-build` 缺 `--image-tag` 快速失败测试）
6. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节补充 `veronica verify-a3-multi-replica` 双副本实机验真命令）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT709）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `tools/witness_go/go.mod`、`.dockerignore` 或 `spec/contract/source_inputs/`。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_container_verifier` 全绿，且 `--contracts-only` 产出跨版本逐字节一致的 `a3_multi_replica_digest`。
- 裸宿主机 Apple CPython `3.9.6` 实机一键运行 `veronica verify-a3-multi-replica` 全绿（实证 2 个只读副本并发屏障预算竞态严格 `1x200 + 1x403`、跨副本即时应急吊销、双副本同摘要、`SIGKILL replica-a` 后 `replica-b` 零停机存活，且 Docker 零残留容器与网络）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若双副本并发预算竞态未严格 `1x200 + 1x403`、跨副本出现缓存漂移、密钥出现在 `argv`、存在 Docker 残留或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；6 个修改文件全部落入白名单，`pyproject.toml: dependencies = []`、Go Witness、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **验证与独立审查结论**：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_container_verifier` **6/6 OK**，且 `verify-a3-multi-replica --contracts-only` 产出跨版本逐字节一致摘要（`a3_multi_replica_digest = sha256:1c679783...`、`replicas_configured = 2`）。
  - 裸宿主机 Apple CPython `3.9.6` 实机一键运行 `veronica verify-a3-multi-replica` 全绿（`11s`，`a3_multi_replica_digest = sha256:545827af...`）：实证 2 个只读非 root `Dockerfile.a3` 副本同时通过 `GET /ready`（`SELECT 1` + `postgres` + `rbac_enabled`）与 `/tmp` 只读拦截、并发屏障预算竞态严格 `1x200 (completed) + 1x403 (agent-budget-exceeded)`、跨副本应急吊销即时 `403 (agent-grant-revoked)`、双副本完整审计载荷 `ja == jb` 逐字节一致、`SIGKILL replica-a` 后 `replica-b` 零停机存活与审计一致，Docker 零残留容器与网络。
  - 独立只读审查首审给出 `P1=0 / P2=1 / P3=2`（显式校验 `403` 错误码 `agent-budget-exceeded` / `agent-grant-revoked`、`contracts_only` 改用 `replicas_configured`、跨副本完整载荷 `ja == jb`），已于同一分支闭环并重跑实机双副本验证；终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**（全仓零遗留 P3）。
- **剩余风险**：本切片为本地隔离双副本实机验证，不改变任何正式 Gate 诚实状态（`formal_contract_gate_passed = false`，`original_parents_open = 8600`）。
