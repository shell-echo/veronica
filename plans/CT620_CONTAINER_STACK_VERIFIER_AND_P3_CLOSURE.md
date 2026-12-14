# CT620 5 服务只读容器编排实证验证器（`veronica verify-container-stack`）、`.dockerignore` 与 CT619 P3 清零

`accepted`（阶段 AP00→容器化 5 服务物理隔离编排实证与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`a2dec3ad`）的 [CT619](CT619_TARGET_ENV_EVIDENCE_RUNNER_AND_P3_CLOSURE.md)，交付 5 服务只读容器编排自动验证器 `src/veronica/container_verifier.py` 与 `veronica verify-container-stack` CLI（实证 `Dockerfile` 构建、`compose.yaml` 5 服务启动、跨容器 HMAC `401` 防重放/防篡改、`/v1/topology/health` 聚合健康、全 8 项固定功能靶子、`bp01` 容器 `SIGKILL` 独立恢复、`gateway` 只读根文件系统探针与 `down -v` 清理），新增 `.dockerignore` 阻断 `.git`/`.venv`/`__pycache__` 进入构建上下文并优化 `compose.yaml` 可配置端口与健康检查间隔，同时一次性关闭 CT619 全部 2 项 P3。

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

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_container_verifier` + `tests.integration.test_target_env_runner` + `tests.integration.test_multiprocess_topology` + `tests.integration.test_first_loop_8_targets` **10/10 OK**，`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **10/10 OK**。
- **本机 Docker `29.9.2` 实时 5 容器编排实跑**（`veronica verify-container-stack`，耗时 `12s`）：
  - `mode = 'live_5_containers'`、`verified = true`、`services_verified = ['bp03', 'bp02', 'bp01', 'bp04', 'gateway']`、`targets_verified = [1, 2, 3, 4, 5, 6, 7, 8]`；
  - `auth_guards_verified`（未签名/篡改/重放 `401`）、`negative_guards_verified`（跨租户 `400` + 未知清理阻复用 `400`）、`bp01_container_sigkill_recovery_verified = true`、`gateway_read_only_rootfs_verified = true` 全部为 `true`；
  - Linux 容器内 `observation_digest = sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4` 与 macOS 宿主 Python 3.9/3.13 逐字节一致；`container_stack_digest = sha256:6bf76ee98925bc2e401b08eb41f07f37f28a3751781a34064418383c00607666`；5 项诚实负向成熟度标志全部为 `false`。
- **独立只读审查**（精确候选提交 `e650065270f32dd9ecf5fc273ed7cc1fdb26e475`）：**通过（P1=0, P2=0, P3=2）**；独立只读复核 6/6 全绿、AST 零测试导入与零未锁第三方依赖全绿。

## 偏差与剩余风险

- **偏差**：计划初稿第 10 行写为 `bp03`、第 16 行写为空库观察 `404`，实际实现为 `bp02` `/v1/bp02/evaluate`（与 `_decode_artifact_scan_record` 归属一致）与网关 `/v1/topology/health`（JSON 报告字段如实报告 `topology_health_verified`、无虚报）。
- **剩余风险**：
  1. 本切片提供 5 服务只读容器编排实证工具并清零 CT619 P3，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（同步 `container_verifier.py` 顶部 docstring 与计划文字，移除 `empty observation 404` 遗留表述）；P3-2（`gateway` 只读根文件系统探针改为探测 `/tmp` 或 `veronica` 家目录并显式断言 `stderr` 含 `Read-only file system`）。
