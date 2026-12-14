# CT638 多租户只读容器化编排模板（`compose.multitenant.yaml`）与实时 Docker 容器验真（`veronica verify-multitenant-container`）

`in_progress`（阶段 AP00→多租户只读容器化编排与实机 Docker 隔离/恢复实证，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`9de7ae4c`）的 [CT637](CT637_P3_CLOSURE_AND_FULL_11_SUITE_REGRESSION.md)，为 `veronica serve-multitenant --require-hmac` 提供非 root `read_only: true` 容器编排模板 `compose.multitenant.yaml`、静态契约与实时 Docker 端到端验真器 `verify_multitenant_container`、`veronica verify-multitenant-container` CLI，并接入双版单测与 `container-stack` CI，同时在本机 Docker `29.9.2` 实跑验真。

## 范围与权威

- **Scope**：
  1. `compose.multitenant.yaml`：复用仓库根零依赖 `Dockerfile`，以 `read_only: true`、单数据卷 `multitenant_data:/var/lib/veronica`、`serve-multitenant --require-hmac`、`VERONICA_INTERSERVICE_SECRET` + `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 及 `127.0.0.1:${VERONICA_MULTITENANT_PORT:-8080}:8080` 编排多租户服务。
  2. `src/veronica/container_verifier.py`：
     - 扩展 `_run_compose` 与 `_wait_service_healthy` 支持可选 `compose_file='compose.yaml'`；
     - 新增 `validate_multitenant_container_contracts(repo_root)`（静态 fail-closed 校验 `Dockerfile`、`.dockerignore`、`compose.multitenant.yaml` 的 `read_only: true`、`--require-hmac`、双密钥环境变量与 SHA256 摘要）；
     - 新增 `verify_multitenant_container(repo_root, *, project_name=None, build=True, contracts_only=False)`（实机 Docker 启动 `compose.multitenant.yaml`，验证未签名 `401`、伪造主体头 `401`、跨租户 `403`、双租户独立摘要写入、`SIGKILL` 硬杀后冷启全量恢复与跨租户 `403` 保持、`/tmp/ro_probe.txt` 只读根文件系统强校验、`finally` `down -v --remove-orphans` 清理）。
  3. `src/veronica/cli.py`：新增 `veronica verify-multitenant-container` CLI（`--repo-root`/`--project-name`/`--no-build`/`--contracts-only`/`--output`）。
  4. `tests/integration/test_container_verifier.py`：新增 `--contracts-only` 确定性/诚实成熟度标志与篡改/缺失 fail-closed 双版单测。
  5. `.github/workflows/veronica-ci.yml` 与 `docs/DEPLOYMENT_PROTOTYPE.md`：将 `veronica verify-multitenant-container` 接入 `container-stack` CI 任务并补充部署手册说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不修改既有 `Dockerfile`、`compose.yaml` 或 `.dockerignore`（保证 CT620–CT634 既有容器契约摘要零漂移）；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`9de7ae4c7974c9855cb0ed015e91677178a3f47d`（从 `main` 切出的分支 `codex/ct638-multitenant-container-stack`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT638_MULTITENANT_CONTAINER_STACK.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `compose.multitenant.yaml`
  - `src/veronica/container_verifier.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_container_verifier.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机真实 Docker `29.9.2` 实跑 `veronica verify-multitenant-container` 全链路（含 `SIGKILL` 恢复与 `/tmp` 只读探针）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片交付多租户只读容器化编排与实机 Docker 隔离/恢复实证，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
