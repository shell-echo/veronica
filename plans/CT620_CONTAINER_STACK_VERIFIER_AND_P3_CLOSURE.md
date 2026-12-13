# CT620 5 服务只读容器编排实证验证器（`veronica verify-container-stack`）、`.dockerignore` 与 CT619 P3 清零

`in_progress`（阶段 AP00→容器化 5 服务物理隔离编排实证与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`a2dec3ad`）的 [CT619](CT619_TARGET_ENV_EVIDENCE_RUNNER_AND_P3_CLOSURE.md)，交付 5 服务只读容器编排自动验证器 `src/veronica/container_verifier.py` 与 `veronica verify-container-stack` CLI（实证 `Dockerfile` 构建、`compose.yaml` 5 服务启动、跨容器 HMAC `401` 防重放/防篡改、全 8 项固定功能靶子、`bp01` 容器 `SIGKILL` 独立恢复、`read_only: true` 不可写验证与 `down -v` 清理），新增 `.dockerignore` 阻断 `.git`/`.venv`/`__pycache__` 进入构建上下文并优化 `compose.yaml` 可配置端口与健康检查间隔，同时一次性关闭 CT619 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT619 全部 2 项 P3：
     - `src/veronica/target_env_runner.py`：在 `resolve()` 前显式拦截指向不存在目标的悬空符号链接 `work_dir`（抛出 `ValueError('target-env-work-dir-broken-symlink')`），并在 `tests/integration/test_target_env_runner.py` 补单测；
     - `tests/integration/test_multiprocess_topology.py`：补齐真实 HTTP role handler（`bp03`）接收畸形缺键签名 JSON 返回 `400` 的端到端测试。
  2. 容器构建卫生与编排增强：
     - 新增 `.dockerignore`，屏蔽 `.git`、`.venv`、`tools/`、`__pycache__`、`*.sqlite*` 等无关/大体积内容；
     - `Dockerfile` 与 `compose.yaml`：将健康检查周期优化为 `interval=5s`、`compose.yaml` 网关映射端口支持 `127.0.0.1:${VERONICA_GATEWAY_PORT:-8080}:8080` 以支持零端口冲突并行验真。
  3. 新增 `src/veronica/container_verifier.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）与 `veronica verify-container-stack` CLI（`src/veronica/cli.py`）：
     - 自动校验 `Dockerfile`/`compose.yaml`/`.dockerignore` 静态配置契约（非 root、5 服务 `read_only: true`、4 独立卷 + `gateway` 零卷）；
     - 在调用方指定独立 `project_name` 与临时空闲端口下执行 `docker compose up -d --build` → 等待健康检查 → 未签名/篡改/重放 `401` → 空库观察 `404` → 全 8 靶签名执行（含 Target 2 跨租户 `400` 与 Target 8 `cleanup-unknown-blocks-reuse` `400`）→ `bp01` 容器 `SIGKILL` 独立重启幂等重放且 `observation_digest` 一致 → `gateway` 容器 `read_only` 写 `/app` 失败实证 → `finally` 中强制 `docker compose down -v --remove-orphans` 清理；
     - 固化全部 5 项诚实负向成熟度标志与 `original_parents_open: 8600`、`r36_49_formal_status: 'not_executed'`。
  4. 新增 `tests/integration/test_container_verifier.py`（双版 Python 无 Docker 依赖静态/fail-closed 单测），接入 `.github/workflows/veronica-ci.yml` 并更新 `docs/DEPLOYMENT_PROTOTYPE.md`；在本地 Docker 29.9.2 实跑一次真实 5 容器 `veronica verify-container-stack` 记录实证结果。
- **Non-goals**：不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态；不推送任何容器镜像至外部镜像仓库。

## 所有权、验证、停止与回滚

- **Execution baseline**：`a2dec3ad2838a9c139ae6267b70205d080a341a3`（从 `main` 切出的分支 `codex/ct620-container-stack-verifier-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT620_CONTAINER_STACK_VERIFIER_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `.dockerignore`
  - `Dockerfile`
  - `compose.yaml`
  - `src/veronica/target_env_runner.py`
  - `src/veronica/container_verifier.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_target_env_runner.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `tests/integration/test_container_verifier.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_container_verifier`、`tests.integration.test_target_env_runner`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机 Docker 29.9.2 实跑 `veronica verify-container-stack`（若镜像拉取可达则记录实证报告；若受网络限制则明确记录偏差与恢复条件，不虚构通过）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片提供 5 服务只读容器编排实证工具并清零 CT619 P3，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
