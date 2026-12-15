# CT701 `veronica verify-a3-container-stack` 实机双容器接入只读 RBAC 职责分离全链验真

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 & RBAC 容器级实证（在 `verify_a3_container_stack()` 中自动挂载只读 `rbac_policy.json` 至 `--rbac-policy-file /etc/veronica/rbac_policy.json`，在真实 `Dockerfile.a3` + `postgres:16-alpine` 只读双容器内实证 `tenant_admin` 委派 Grant → `agent_operator` `/rbac/whoami` & `/agent/turns` → `auditor` 只读 `/agent/audit` 且写操作 `403` → `tenant_admin` 应急吊销 → `SIGKILL` 空目录冷启摘要一致 + Go Witness 跨语言验真，保持 `veronica-ap00-a3-container-stack-v1` 报告格式 100% 兼容；非正式 Gate 声明）
- **基线**：`1bded129`（`main`，CT700 700 号里程碑已合入，全仓零遗留 P3）
- **分支**：`codex/ct701-a3-container-stack-live-rbac-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/container_verifier.py`、`src/veronica/adapters/rbac_boundary.py`

## Scope（修改白名单）

1. `plans/CT701_A3_CONTAINER_STACK_LIVE_RBAC_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT701）
3. `src/veronica/container_verifier.py`（在 `verify_a3_container_stack()` 生成临时只读 `rbac_policy.json` 并通过 `--rbac-policy-file /etc/veronica/rbac_policy.json` 挂载至只读 `veronica-a3` 容器，在 probe1 闭环验真 `tenant_admin` 委派 Grant、`agent_operator` `/rbac/whoami` & `/agent/turns`、`auditor` 只读 `/agent/audit` & 写操作 `403`、`tenant_admin` 应急吊销与吊销后 `agent_operator` `403`，在 `SIGKILL` 后 probe2 由 `auditor` 读取 `/agent/audit` 验证跨冷启摘要逐字节一致）
4. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节说明 `verify-a3-container-stack` 含容器级只读 RBAC 职责分离与应急吊销验真）
5. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT701）
6. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不改变 `veronica-ap00-a3-container-stack-v1` JSON 字段键集（保持与 Go `1.26.10` Witness 与 `build-gate-submission` 100% 兼容）。
- 不修改 `pyproject.toml`、`Dockerfile*`、`compose*.yaml`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 双版 Python（Apple `3.9.6` & `mise` `3.13.16`）：`tests.integration.test_container_verifier` 4/4 OK。
- 裸宿主机 Apple CPython `3.9.6` 实跑 `veronica verify-a3-container-stack --output /tmp/...` 全绿（含容器内 RBAC 职责分离与应急吊销），并由独立 Go `1.26.10` Witness `verify-a3-container-stack` 离线跨语言验真返回 `verified: true`（且零残留清理容器/网络/镜像）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若容器内 RBAC 职责分离或应急吊销未生效、Go Witness 验真失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`veronica-ap00-a3-container-stack-v1` 报告字段集 100% 保持兼容。
  - 双版 Python（Apple `3.9.6` & `mise` `3.13.16`）：`tests.integration.test_container_verifier` **4/4 OK**。
  - 裸宿主机 Apple CPython `3.9.6` 实跑 `veronica verify-a3-container-stack` 全绿（`13s`，`a3_container_stack_digest = sha256:c8d2bf4a...`）：只读 `Dockerfile.a3` + `postgres:16-alpine` 容器内挂载只读 `rbac_policy.json` 全链实证委派 Grant、`/rbac/whoami`、`auditor 403`、`tenant_admin` 应急吊销、吊销后 `403`、`SIGKILL` 空目录冷启摘要一致，并由独立 Go `1.26.10` Witness 离线跨语言验真 `verified: true`（零残留清理）。
- 剩余风险：
  - 本切片为方案 A3 双容器级 RBAC 职责分离运维验真增强，不构成正式 Gate 签发声明。
