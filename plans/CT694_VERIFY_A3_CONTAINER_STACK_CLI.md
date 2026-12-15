# CT694 方案 A3 只读双容器一键验真 CLI（`veronica verify-a3-container-stack`）与防篡改报告

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 运维验真工具化（在 `src/veronica/container_verifier.py` 新增 `validate_a3_container_contracts` 与 `verify_a3_container_stack`，在 `src/veronica/cli.py` 暴露零宿主机第三方依赖的一键式 `veronica verify-a3-container-stack` CLI，实机跑通并产出 `veronica-ap00-a3-container-stack-v1` 防篡改证据报告；非正式 Gate 声明）
- **基线**：`6c4a75cd`（`main`，CT693 已合入，全仓零遗留 P3）
- **分支**：`codex/ct694-verify-a3-container-stack-cli`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/container_verifier.py`、`src/veronica/cli.py`
  - `Dockerfile.a3`、`Dockerfile.a3.dockerignore`、`compose.a3.yaml`、`tools/runtime/requirements.a3.lock.json`

## Scope（修改白名单）

1. `plans/CT694_VERIFY_A3_CONTAINER_STACK_CLI.md`（本切片计划）
2. `plans/README.md`（索引 CT694）
3. `src/veronica/container_verifier.py`（新增 `A3_CONTAINER_STACK_FORMAT = 'veronica-ap00-a3-container-stack-v1'`、`validate_a3_container_contracts` 与 `verify_a3_container_stack`，宿主机零第三方依赖即可编排 `Dockerfile.a3` + `postgres:16-alpine` 双容器 Ed25519 / 跨租户 `403` / 只读根文件系统 / `SIGKILL` 空目录冷启恢复与宿主机离线审计验真，并在 `finally` 彻底清理临时资源）
4. `src/veronica/cli.py`（新增 `veronica verify-a3-container-stack [--repo-root ...] [--contracts-only] [--no-build] [--image-tag ...] [--output ...]` 子命令）
5. `tests/integration/test_container_verifier.py`（新增 `validate_a3_container_contracts` 与 `verify-a3-container-stack --contracts-only` 正向与负向契约单测，覆盖双版 Python 零 Docker CI）
6. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节，记录 `veronica verify-a3-container-stack` 一键验真命令）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT694）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `Dockerfile`、`Dockerfile.a2`、`Dockerfile.a3`、根 `.dockerignore`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_container_verifier` 与 `veronica verify-a3-container-stack --contracts-only` 全绿且跨版本摘要逐字节一致。
- 裸宿主机 Python（不依赖宿主机 `cryptography`/`httpx`）本机 Docker 实跑 `veronica verify-a3-container-stack` 全绿（输出 `verified: true`、`sigkill_cold_recovery_verified: true`、`read_only_rootfs_verified: true` 与 `a3_container_stack_digest`，且自动清理全部容器/网络/临时镜像）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现宿主机依赖泄漏、临时容器/网络未清理、双版契约摘要漂移或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审发现 2 项 P2 与 1 项 P3（`docker run` 密钥经 `env_extra` 传递防 `argv` 暴露、只读根文件系统强断言 `Read-only file system`、`--no-build` 缺 `--image-tag` 快速失败），均已当场修复并复验，独立终审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
    - `tests.integration.test_container_verifier` 双版 **4/4 OK**；
    - `veronica verify-a3-container-stack --contracts-only` 跨版本摘要逐字节一致（`a3_container_stack_digest = sha256:0acd1765...`）。
  - 裸宿主机 Apple CPython `3.9.6`（零宿主机第三方依赖）实跑 `veronica verify-a3-container-stack` 全绿（`12s`）：自动构建 `Dockerfile.a3` 并跑通 `postgres:16-alpine` + 只读 `veronica-a3` Ed25519 `/agent/{grants,turns,audit}`、未签名 `401`、跨租户 `403`、`/tmp` 只读根文件系统强断言、`SIGKILL` 空目录冷启摘要一致（`agent_audit_snapshot_digest = sha256:524c0dfa...`）与宿主机离线防篡改验真，产出 `veronica-ap00-a3-container-stack-v1` 报告（`a3_container_stack_digest = sha256:9539b836...`），`finally` 零残留清理全部容器与网络。
- 剩余风险：
  - 本 CLI 为方案 A3 容器原型运维验真工具，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
