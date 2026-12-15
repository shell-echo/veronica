# CT693 方案 A3 三平台 SHA256 候选依赖锁（`requirements.a3.lock.json`）、只读镜像 `Dockerfile.a3` 与双容器实机联调

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 容器化与依赖锁准备（生成纳入 Apache-2.0 `asyncpg` 的三平台 SHA256 候选依赖锁 `tools/runtime/requirements.a3.lock.json`，交付多阶段只读非 root 容器镜像 `Dockerfile.a3` 与 `Dockerfile.a3.dockerignore`，将 `compose.a3.yaml` 指向 `Dockerfile.a3`，接入双版 CI 自动校验，并在本机 Docker 实机构建并跑通 `veronica-a3` + `postgres:16-alpine` 双容器 Ed25519 / `SIGKILL` 恢复 / Go Witness 跨语言验真；非正式 Gate 声明）
- **基线**：`3839d674`（`main`，CT692 已合入，全仓零遗留 P3）
- **分支**：`codex/ct693-a3-triplatform-lock-dockerfile-and-live-compose-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `tools/runtime/requirements.a2.lock.json`、`tools/runtime/install_a2_container_wheels.py`
  - `Dockerfile.a2`、`Dockerfile.a2.dockerignore`、`compose.a3.yaml`
  - `src/veronica/dependency_lock_verifier.py`

## Scope（修改白名单）

1. `plans/CT693_A3_TRIPLATFORM_LOCK_DOCKERFILE_AND_LIVE_COMPOSE_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT693）
3. `tools/runtime/requirements.a3.lock.json`（新增方案 A3 三平台 CPython 3.13 候选依赖锁：复用 A2 13 个直接+传递包并新增 Apache-2.0 `asyncpg` 共 14 包，覆盖 `linux/amd64`、`linux/arm64`、`darwin/arm64`，零 GPL/LGPL、`lock_status = candidate_locked_pending_gate`）
4. `Dockerfile.a3`（新增多阶段 SHA256 验签只读非 root 容器镜像，复用 `install_a2_container_wheels.py --lock-file /build/tools/runtime/requirements.a3.lock.json`）
5. `Dockerfile.a3.dockerignore`（BuildKit 独立构建上下文忽略文件，仅放行 `requirements.a3.lock.json` 与 `install_a2_container_wheels.py`，零改动根 `.dockerignore`）
6. `compose.a3.yaml`（将 `veronica-a3` 的 `dockerfile` 指向 `Dockerfile.a3` 并更新注释）
7. `.github/workflows/veronica-ci.yml`（双版 CI 新增 `veronica verify-lock-baseline --runtime-lock tools/runtime/requirements.a3.lock.json` 自动校验）
8. `tests/integration/test_postgres_store_adapter.py`（补齐 `requirements.a3.lock.json`、`Dockerfile.a3`、`Dockerfile.a3.dockerignore` 与 `compose.a3.yaml` 静态安全/锁契约校验）
9. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节，记录 `requirements.a3.lock.json` 与 `Dockerfile.a3` 开箱即用只读构建方式）
10. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT693）
11. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `Dockerfile`、`Dockerfile.a2`、根 `.dockerignore`、`requirements.a2.lock.json`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`pyproject.toml: dependencies = []`。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行：
  - `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a3.lock.json` 跨版本摘要逐字节一致；
  - `tests.integration.test_postgres_store_adapter` 与 `tests.integration.test_dependency_lock_verifier` 全绿。
- 本机 Docker 实机构建 `Dockerfile.a3`，在隔离 Docker 网络启动 `postgres:16-alpine` + `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 的 `veronica-a3` 容器，实跑 Ed25519 签名 `/agent/{grants,turns,audit}`、跨租户 `403`、`SIGKILL` 容器冷启重建（全新空数据目录）保持审计摘要一致，以及 Python + 独立 Go `1.26.10` Witness 跨语言离线验真 `verified: true`（测完自动清理容器与网络）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 `asyncpg` 存在非合规许可证、三平台 wheel 缺失、SHA256 校验失败、双容器实跑失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`pyproject.toml: dependencies = []`，`Dockerfile`/`Dockerfile.a2`/根 `.dockerignore`/`requirements.a2.lock.json`/`spec/` 零改动。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
    - `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a3.lock.json` 跨版本摘要逐字节一致（`stack_option = A3`、`direct_package_count = 5`、`total_package_count = 14`、`runtime_lock_summary_digest = sha256:a411551e...`）；
    - `tests.integration.test_dependency_lock_verifier` + `tests.integration.test_postgres_store_adapter` 双版 **11 项全绿**。
  - 本机 Docker 实机构建 `Dockerfile.a3`（`25.5s`，全部 14 个 SHA256 锁定 wheel 含 Apache-2.0 `asyncpg 0.32.0` 验签安装通过），在隔离 Docker 网络启动 `postgres:16-alpine` + `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 非 root `veronica-a3` 容器，实跑 Ed25519 签名 `/agent/{grants,turns,audit}`、未签名 `401`、跨租户 `403`、`SIGKILL` 容器冷启重建（全新空数据目录）保持审计摘要逐字节一致（`sha256:3f9bb938...`），以及 Python + 独立 **Go `1.26.10` Witness** 跨语言离线验真 `verified: true`（`LIVE_DOCKER_A3_READONLY_ED25519_PG_SIGKILL_GO_WITNESS_VERIFIED_OK`，测完已清理临时容器、网络与镜像）。
- 剩余风险：
  - `requirements.a3.lock.json` 为 `candidate_locked_pending_gate`，正式冻结与生产使用仍需后续 `ApplicationDependencyLockGate` 及正式 C7 / 目标环境 Gate 签发。
